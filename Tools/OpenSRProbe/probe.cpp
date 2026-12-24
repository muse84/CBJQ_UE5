#include <windows.h>
#include <d3d12.h>
#include <dxgi1_6.h>
#include <wrl/client.h>
#include <cstdio>
#include <cstring>
#include <cstdint>
#include <cmath>
#include <vector>
#include <string>
#include <chrono>
#include <algorithm>
#include <fstream>
#include "opensr_api.h"

using Microsoft::WRL::ComPtr;
using Clock = std::chrono::steady_clock;
static double ms_since(Clock::time_point t0) {
    return std::chrono::duration<double, std::milli>(Clock::now() - t0).count();
}
static std::wstring wconv(const std::string& s) {
    int n = MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, nullptr, 0);
    std::wstring w(n > 0 ? n - 1 : 0, L'\0');
    if (n > 1) MultiByteToWideChar(CP_UTF8, 0, s.c_str(), -1, &w[0], n);
    return w;
}
static std::string jesc(const std::string& s) {
    std::string o;
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { o += '\\'; o += char(c); }
        else if (c >= 32) o += char(c);
    }
    return o;
}
static uint16_t f2h(float f) {
    uint32_t x; memcpy(&x, &f, 4);
    uint32_t sign = (x >> 16) & 0x8000u;
    int exp = int((x >> 23) & 0xff) - 127 + 15;
    uint32_t man = x & 0x7fffffu;
    if (exp <= 0) return uint16_t(sign);
    if (exp >= 31) return uint16_t(sign | 0x7c00u);
    return uint16_t(sign | (uint32_t(exp) << 10) | (man >> 13));
}
static D3D12_RESOURCE_DESC texDesc(uint32_t w, uint32_t h, DXGI_FORMAT f, D3D12_RESOURCE_FLAGS fl) {
    D3D12_RESOURCE_DESC d{};
    d.Dimension = D3D12_RESOURCE_DIMENSION_TEXTURE2D;
    d.Width = w; d.Height = h; d.DepthOrArraySize = 1; d.MipLevels = 1;
    d.Format = f; d.SampleDesc.Count = 1; d.SampleDesc.Quality = 0; d.Flags = fl;
    return d;
}
static D3D12_RESOURCE_DESC bufDesc(uint64_t sz) {
    D3D12_RESOURCE_DESC d{};
    d.Dimension = D3D12_RESOURCE_DIMENSION_BUFFER;
    d.Width = sz; d.Height = 1; d.DepthOrArraySize = 1; d.MipLevels = 1;
    d.Format = DXGI_FORMAT_UNKNOWN; d.SampleDesc.Count = 1; d.Layout = D3D12_TEXTURE_LAYOUT_ROW_MAJOR;
    return d;
}
static D3D12_RESOURCE_BARRIER barrier(ID3D12Resource* r, D3D12_RESOURCE_STATES a, D3D12_RESOURCE_STATES b) {
    D3D12_RESOURCE_BARRIER br{};
    br.Type = D3D12_RESOURCE_BARRIER_TYPE_TRANSITION;
    br.Transition.pResource = r; br.Transition.Subresource = D3D12_RESOURCE_BARRIER_ALL_SUBRESOURCES;
    br.Transition.StateBefore = a; br.Transition.StateAfter = b;
    return br;
}

int main(int argc, char** argv) {
    setvbuf(stdout, nullptr, _IONBF, 0);
    std::string mode = argc > 1 ? argv[1] : "run";
    std::string extDir = R"(G:\CBJQ_UE5\ReferenceCache\opensr\upstream_v0.1.4\extracted)";
    std::string dlssPath = R"(D:\cbjq\game\Game\snowbreak\game\Game\Binaries\Win64\nvngx_dlss.dll)";
    std::string outDir = R"(G:\CBJQ_UE5\Evidence\opensr)";
    std::string cacheDir = R"(G:\CBJQ_UE5\Generated\opensr_cache)";
    int preset = 0, rw = 1280, rh = 720, ow = 1920, oh = 1080, nframes = 32;
    std::string tag = "K_q";
    for (int i = 2; i < argc; i++) {
        std::string k = argv[i];
        auto next = [&]() -> std::string { return (i + 1 < argc) ? argv[++i] : ""; };
        if (k == "--preset") preset = std::stoi(next());
        else if (k == "--rw") rw = std::stoi(next());
        else if (k == "--rh") rh = std::stoi(next());
        else if (k == "--ow") ow = std::stoi(next());
        else if (k == "--oh") oh = std::stoi(next());
        else if (k == "--frames") nframes = std::stoi(next());
        else if (k == "--tag") tag = next();
        else if (k == "--outdir") outDir = next();
        else if (k == "--cache") cacheDir = next();
        else if (k == "--ext") extDir = next();
        else if (k == "--dlss") dlssPath = next();
    }
    CreateDirectoryA(outDir.c_str(), nullptr);
    CreateDirectoryA(cacheDir.c_str(), nullptr);
    CoInitializeEx(nullptr, COINIT_MULTITHREADED);

    ComPtr<IDXGIFactory6> factory;
    HRESULT hr = CreateDXGIFactory2(0, IID_PPV_ARGS(&factory));
    if (FAILED(hr)) { fprintf(stderr, "CreateDXGIFactory2 failed\n"); return 2; }
    ComPtr<IDXGIAdapter1> chosen;
    LUID chosenLuid{}; std::string adapterName; uint32_t vendor = 0, deviceId = 0;
    for (UINT i = 0; ; i++) {
        ComPtr<IDXGIAdapter1> ad;
        if (factory->EnumAdapters1(i, &ad) == DXGI_ERROR_NOT_FOUND) break;
        DXGI_ADAPTER_DESC1 d{}; ad->GetDesc1(&d);
        char buf[128] = {0}; WideCharToMultiByte(CP_UTF8, 0, d.Description, -1, buf, sizeof(buf) - 1, nullptr, nullptr);
        printf("Adapter[%u]: %s vendor=%04x dev=%04x flags=%x\n", i, buf, d.VendorId, d.DeviceId, d.Flags);
        if (!(d.Flags & DXGI_ADAPTER_FLAG_SOFTWARE) && d.VendorId == 0x1002 && !chosen) {
            chosen = ad; chosenLuid = d.AdapterLuid; adapterName = buf; vendor = d.VendorId; deviceId = d.DeviceId;
        }
    }
    if (!chosen) { fprintf(stderr, "No AMD hardware adapter found\n"); return 2; }

    HMODULE hmod = LoadLibraryW((wconv(extDir) + L"\\OpenSrRuntime.dll").c_str());
    if (!hmod) { fprintf(stderr, "LoadLibrary failed err=%lu\n", GetLastError()); return 3; }
    PFN_OsrGetApi getApi = (PFN_OsrGetApi)GetProcAddress(hmod, "OsrGetApi");
    if (!getApi) { fprintf(stderr, "OsrGetApi not found\n"); return 4; }
    OsrApi api{}; memset(&api, 0, sizeof(api));
    int32_t gaRc = getApi(OSR_ABI_VERSION, &api);
    printf("OsrGetApi rc=%d abi=%u\n", gaRc, api.abi_version);
    auto lastErr = [&]() -> std::string {
        char b[1024] = {0}; api.GetLastError(b, sizeof(b)); return b;
    };
    char luidHex[32]; snprintf(luidHex, sizeof(luidHex), "%08x%08x", chosenLuid.HighPart, chosenLuid.LowPart);

    auto tc0 = Clock::now();
    int32_t checkRc = api.Check(&chosenLuid, wconv(dlssPath).c_str());
    double checkMs = ms_since(tc0);
    std::string checkErr = lastErr();
    printf("Check rc=%d (%.2f ms) msg='%s'\n", checkRc, checkMs, checkErr.c_str());

    if (mode == "check") {
        std::ofstream f(outDir + "\\check.json");
        f << "{\n  \"ok\": " << ((checkRc == 0 && gaRc == 0) ? "true" : "false")
          << ",\n  \"osr_get_api_rc\": " << gaRc << ",\n  \"api_abi\": " << api.abi_version
          << ",\n  \"check_rc\": " << checkRc << ",\n  \"check_ms\": " << checkMs
          << ",\n  \"check_last_error\": \"" << jesc(checkErr) << "\""
          << ",\n  \"adapter_name\": \"" << jesc(adapterName) << "\""
          << ",\n  \"adapter_luid_hex\": \"" << luidHex << "\""
          << ",\n  \"vendor_id\": " << vendor << ",\n  \"device_id\": " << deviceId << "\n}\n";
        return 0;
    }

    ComPtr<ID3D12Device> dev;
    hr = D3D12CreateDevice(chosen.Get(), D3D_FEATURE_LEVEL_12_0, IID_PPV_ARGS(&dev));
    if (FAILED(hr)) { fprintf(stderr, "D3D12CreateDevice failed %08x\n", hr); return 5; }
    D3D12_COMMAND_QUEUE_DESC qd{}; qd.Type = D3D12_COMMAND_LIST_TYPE_DIRECT;
    ComPtr<ID3D12CommandQueue> queue;
    dev->CreateCommandQueue(&qd, IID_PPV_ARGS(&queue));
    ComPtr<ID3D12CommandAllocator> alloc;
    dev->CreateCommandAllocator(D3D12_COMMAND_LIST_TYPE_DIRECT, IID_PPV_ARGS(&alloc));
    ComPtr<ID3D12GraphicsCommandList> list;
    dev->CreateCommandList(0, D3D12_COMMAND_LIST_TYPE_DIRECT, alloc.Get(), nullptr, IID_PPV_ARGS(&list));
    list->Close();
    ComPtr<ID3D12Fence> fence;
    dev->CreateFence(0, D3D12_FENCE_FLAG_NONE, IID_PPV_ARGS(&fence));
    HANDLE ev = CreateEventW(nullptr, FALSE, FALSE, nullptr);
    uint64_t fenceVal = 0;
    auto submit_wait = [&]() -> bool {
        ID3D12CommandList* ls[] = { list.Get() };
        queue->ExecuteCommandLists(1, ls);
        fence->Signal(++fenceVal);
        if (fence->GetCompletedValue() < fenceVal) {
            fence->SetEventOnCompletion(fenceVal, ev);
            if (WaitForSingleObject(ev, 180000) != WAIT_OBJECT_0) return false;
        }
        return true;
    };

    D3D12_HEAP_PROPERTIES defhp{}; defhp.Type = D3D12_HEAP_TYPE_DEFAULT;
    ComPtr<ID3D12Resource> color, depth, motion, output;
    auto cd = texDesc(rw, rh, DXGI_FORMAT_R16G16B16A16_FLOAT, D3D12_RESOURCE_FLAG_NONE);
    auto dd = texDesc(rw, rh, DXGI_FORMAT_R32_FLOAT, D3D12_RESOURCE_FLAG_NONE);
    auto md = texDesc(rw, rh, DXGI_FORMAT_R16G16_FLOAT, D3D12_RESOURCE_FLAG_NONE);
    auto od = texDesc(ow, oh, DXGI_FORMAT_R16G16B16A16_FLOAT, D3D12_RESOURCE_FLAG_ALLOW_UNORDERED_ACCESS);
    dev->CreateCommittedResource(&defhp, D3D12_HEAP_FLAG_NONE, &cd, D3D12_RESOURCE_STATE_COMMON, nullptr, IID_PPV_ARGS(&color));
    dev->CreateCommittedResource(&defhp, D3D12_HEAP_FLAG_NONE, &dd, D3D12_RESOURCE_STATE_COMMON, nullptr, IID_PPV_ARGS(&depth));
    dev->CreateCommittedResource(&defhp, D3D12_HEAP_FLAG_NONE, &md, D3D12_RESOURCE_STATE_COMMON, nullptr, IID_PPV_ARGS(&motion));
    dev->CreateCommittedResource(&defhp, D3D12_HEAP_FLAG_NONE, &od, D3D12_RESOURCE_STATE_COMMON, nullptr, IID_PPV_ARGS(&output));

    D3D12_PLACED_SUBRESOURCE_FOOTPRINT cfp{}, dfp{}, mfp{};
    UINT64 cbSz = 0, dbSz = 0, mbSz = 0;
    dev->GetCopyableFootprints(&cd, 0, 1, 0, &cfp, nullptr, nullptr, &cbSz);
    dev->GetCopyableFootprints(&dd, 0, 1, 0, &dfp, nullptr, nullptr, &dbSz);
    dev->GetCopyableFootprints(&md, 0, 1, 0, &mfp, nullptr, nullptr, &mbSz);
    auto makeUpload = [&](uint64_t sz) {
        D3D12_HEAP_PROPERTIES hp{}; hp.Type = D3D12_HEAP_TYPE_UPLOAD;
        auto rd = bufDesc(sz);
        ComPtr<ID3D12Resource> r;
        dev->CreateCommittedResource(&hp, D3D12_HEAP_FLAG_NONE, &rd, D3D12_RESOURCE_STATE_GENERIC_READ, nullptr, IID_PPV_ARGS(&r));
        return r;
    };
    ComPtr<ID3D12Resource> cb = makeUpload(cbSz), db = makeUpload(dbSz), mb = makeUpload(mbSz);
    uint16_t* cp = nullptr; float* dp = nullptr; uint16_t* mp = nullptr;
    cb->Map(0, nullptr, (void**)&cp); db->Map(0, nullptr, (void**)&dp); mb->Map(0, nullptr, (void**)&mp);
    for (uint32_t y = 0; y < (uint32_t)rh; y++) {
        uint16_t* rowC = (uint16_t*)((uint8_t*)cp + y * cfp.Footprint.RowPitch);
        float* rowD = (float*)((uint8_t*)dp + y * dfp.Footprint.RowPitch);
        uint16_t* rowM = (uint16_t*)((uint8_t*)mp + y * mfp.Footprint.RowPitch);
        for (uint32_t x = 0; x < (uint32_t)rw; x++) {
            float srgbR = 0.15f + 0.75f * float(x) / float(rw);
            float srgbG = 0.20f + 0.60f * float(y) / float(rh);
            float srgbB = 0.30f + 0.40f * float((x + y) % 97) / 97.0f;
            bool box1 = (x > 120 && x < 520 && y > 90 && y < 410);
            bool box2 = (x > 700 && x < 1100 && y > 350 && y < 640);
            bool edge = ((x / 8) % 2 == 0) && (x > 560 && x < 680);
            bool grid = (x % 32 == 0) || (y % 32 == 0);
            if (box1) { srgbR = 0.95f; srgbG = 0.85f; srgbB = 0.2f; }
            if (box2) { srgbR = 0.12f; srgbG = 0.55f; srgbB = 0.95f; }
            if (edge) { srgbR = 0.02f; srgbG = 0.02f; srgbB = 0.02f; }
            float r = powf(srgbR, 2.2f) * (box1 ? 2.5f : 1.0f);
            float g = powf(srgbG, 2.2f);
            float b = powf(srgbB, 2.2f);
            if (grid) { r *= 1.4f; g *= 1.4f; b *= 1.4f; }
            rowC[x * 4 + 0] = f2h(r); rowC[x * 4 + 1] = f2h(g);
            rowC[x * 4 + 2] = f2h(b); rowC[x * 4 + 3] = f2h(1.0f);
            rowD[x] = 0.1f + 0.85f * float(x + y) / float(rw + rh);
            rowM[x * 2 + 0] = f2h(0.0f); rowM[x * 2 + 1] = f2h(0.0f);
        }
    }
    cb->Unmap(0, nullptr); db->Unmap(0, nullptr); mb->Unmap(0, nullptr);

    D3D12_PLACED_SUBRESOURCE_FOOTPRINT ofp{};
    UINT64 obSz = 0;
    dev->GetCopyableFootprints(&od, 0, 1, 0, &ofp, nullptr, nullptr, &obSz);
    D3D12_HEAP_PROPERTIES rhp{}; rhp.Type = D3D12_HEAP_TYPE_READBACK;
    auto rrd = bufDesc(obSz);
    ComPtr<ID3D12Resource> rb;
    dev->CreateCommittedResource(&rhp, D3D12_HEAP_FLAG_NONE, &rrd, D3D12_RESOURCE_STATE_COPY_DEST, nullptr, IID_PPV_ARGS(&rb));

    alloc->Reset(); list->Reset(alloc.Get(), nullptr);
    { D3D12_RESOURCE_BARRIER b1 = barrier(color.Get(), D3D12_RESOURCE_STATE_COMMON, D3D12_RESOURCE_STATE_COPY_DEST);
      D3D12_RESOURCE_BARRIER b2 = barrier(depth.Get(), D3D12_RESOURCE_STATE_COMMON, D3D12_RESOURCE_STATE_COPY_DEST);
      D3D12_RESOURCE_BARRIER b3 = barrier(motion.Get(), D3D12_RESOURCE_STATE_COMMON, D3D12_RESOURCE_STATE_COPY_DEST);
      D3D12_RESOURCE_BARRIER bb[] = { b1, b2, b3 };
      list->ResourceBarrier(3, bb); }
    D3D12_TEXTURE_COPY_LOCATION dstC{ color.Get(), D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX, {0} }, srcC{ cb.Get(), D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT, {} };
    srcC.PlacedFootprint = cfp; list->CopyTextureRegion(&dstC, 0, 0, 0, &srcC, nullptr);
    D3D12_TEXTURE_COPY_LOCATION dstD{ depth.Get(), D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX, {0} }, srcD{ db.Get(), D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT, {} };
    srcD.PlacedFootprint = dfp; list->CopyTextureRegion(&dstD, 0, 0, 0, &srcD, nullptr);
    D3D12_TEXTURE_COPY_LOCATION dstM{ motion.Get(), D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX, {0} }, srcM{ mb.Get(), D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT, {} };
    srcM.PlacedFootprint = mfp; list->CopyTextureRegion(&dstM, 0, 0, 0, &srcM, nullptr);
    { D3D12_RESOURCE_BARRIER b1 = barrier(color.Get(), D3D12_RESOURCE_STATE_COPY_DEST, D3D12_RESOURCE_STATE_COPY_SOURCE);
      D3D12_RESOURCE_BARRIER b2 = barrier(depth.Get(), D3D12_RESOURCE_STATE_COPY_DEST, D3D12_RESOURCE_STATE_COPY_SOURCE);
      D3D12_RESOURCE_BARRIER b3 = barrier(motion.Get(), D3D12_RESOURCE_STATE_COPY_DEST, D3D12_RESOURCE_STATE_COPY_SOURCE);
      D3D12_RESOURCE_BARRIER b4 = barrier(output.Get(), D3D12_RESOURCE_STATE_COMMON, D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
      D3D12_RESOURCE_BARRIER bb[] = { b1, b2, b3, b4 };
      list->ResourceBarrier(4, bb); }
    list->Close(); submit_wait();

    OsrCreateInfo ci{}; memset(&ci, 0, sizeof(ci));
    ci.size = sizeof(ci); ci.preset = (uint32_t)preset;
    ci.flags = OSR_CREATE_HDR | OSR_CREATE_MV_LOW_RES | OSR_CREATE_AUTO_EXPOSURE;
    ci.backend = OSR_BACKEND_D3D12; ci.d3d12_device = dev.Get();
    ci.max_render_width = (uint32_t)std::max(rw, 1920); ci.max_render_height = (uint32_t)std::max(rh, 1080);
    ci.output_width = (uint32_t)ow; ci.output_height = (uint32_t)oh;
    std::wstring dlssW = wconv(dlssPath), cacheW = wconv(cacheDir), dataW = wconv(extDir + "\\opensr");
    std::string logStr = outDir + "\\opensr_" + tag + ".log";
    std::wstring logW = wconv(logStr);
    ci.dlss_path = dlssW.c_str(); ci.cache_dir = cacheW.c_str(); ci.data_dir = dataW.c_str(); ci.log_path = logW.c_str();
    ci.options = 0;

    void* ctx = nullptr;
    auto cr0 = Clock::now();
    int32_t createRc = api.Create(&ci, &ctx);
    double createMs = ms_since(cr0);
    std::string createErr = lastErr();
    printf("Create preset=%d rc=%d %.1f ms err='%s'\n", preset, createRc, createMs, createErr.c_str());

    auto saveJson = [&](bool ok, int32_t failStage, const std::string& failErr,
                        const std::vector<double>& gpuMs, const std::vector<double>& wallMs,
                        const OsrInfo& fi, const std::string& endErr, const std::vector<std::string>& saved) {
        std::vector<double> s = gpuMs; std::sort(s.begin(), s.end());
        double p50 = s.empty() ? 0 : s[(size_t)((s.size() - 1) * 0.50)];
        double p95 = s.empty() ? 0 : s[(size_t)((s.size() - 1) * 0.95)];
        double avg = 0; for (double v : gpuMs) avg += v; if (!gpuMs.empty()) avg /= gpuMs.size();
        double wavg = 0; for (double v : wallMs) wavg += v; if (!wallMs.empty()) wavg /= wallMs.size();
        std::ofstream f(outDir + "\\" + tag + ".json");
        f << "{\n  \"ok\": " << (ok ? "true" : "false")
          << ",\n  \"tag\": \"" << tag << "\",\n  \"preset\": " << preset
          << ",\n  \"render_width\": " << rw << ",\n  \"render_height\": " << rh
          << ",\n  \"output_width\": " << ow << ",\n  \"output_height\": " << oh
          << ",\n  \"check_rc\": " << checkRc << ",\n  \"create_rc\": " << createRc
          << ",\n  \"create_ms\": " << createMs
          << ",\n  \"fail_stage\": " << failStage << ",\n  \"fail_error\": \"" << jesc(failErr) << "\""
          << ",\n  \"info_message\": \"" << jesc(fi.message) << "\""
          << ",\n  \"info_state\": " << fi.state << ",\n  \"info_frames\": " << fi.frames
          << ",\n  \"network_width\": " << fi.network_width << ",\n  \"network_height\": " << fi.network_height
          << ",\n  \"gpu_ms_last\": " << fi.gpu_ms_last << ",\n  \"gpu_ms_average_info\": " << fi.gpu_ms_average
          << ",\n  \"gpu_ms_parts_avg\": [" << fi.gpu_ms_parts[0] << "," << fi.gpu_ms_parts[1] << "," << fi.gpu_ms_parts[2] << "," << fi.gpu_ms_parts[3] << "]"
          << ",\n  \"steady_frames_measured\": " << gpuMs.size()
          << ",\n  \"gpu_ms_p50\": " << p50 << ",\n  \"gpu_ms_p95\": " << p95 << ",\n  \"gpu_ms_avg_steady\": " << avg
          << ",\n  \"wall_eval_wait_avg_ms\": " << wavg
          << ",\n  \"last_error_end\": \"" << jesc(endErr) << "\""
          << ",\n  \"saved_raw\": [";
        for (size_t i = 0; i < saved.size(); i++) { if (i) f << ","; f << "\"" << saved[i] << "\""; }
        f << "]\n}\n";
    };

    OsrInfo info{}; info.size = sizeof(info);
    if (createRc != OSR_OK || !ctx) {
        api.GetInfo(nullptr, &info);
        saveJson(false, 1, createErr, {}, {}, info, lastErr(), {});
        return 10;
    }

    const uint32_t statesC = D3D12_RESOURCE_STATE_COPY_SOURCE;
    uint32_t flagsArr[64]; for (int i = 0; i < 64; i++) flagsArr[i] = 0;
    int total = nframes;
    std::vector<double> gpuMs, wallMs;
    std::vector<std::string> saved;
    bool ok = true; int failStage = 0; std::string failErr;
    // run nframes history frames + 1 reset frame at index nframes
    for (int i = 0; i <= total; i++) {
        bool isReset = (i == total);
        OsrFrame fr{}; memset(&fr, 0, sizeof(fr));
        fr.size = sizeof(fr); fr.flags = isReset ? OSR_FRAME_RESET : 0;
        fr.render_width = (uint32_t)rw; fr.render_height = (uint32_t)rh;
        // deterministic subpixel jitter (pixels), cycle 8 samples
        static const float jx[8] = {0.125f, -0.375f, 0.125f, 0.375f, -0.125f, -0.625f, -0.125f, 0.625f};
        static const float jy[8] = {-0.375f, 0.125f, 0.375f, -0.125f, 0.125f, 0.375f, -0.625f, 0.125f};
        fr.jitter_x = isReset ? 0.0f : jx[i % 8];
        fr.jitter_y = isReset ? 0.0f : jy[i % 8];
        fr.mv_scale_x = 1.0f; fr.mv_scale_y = 1.0f;
        fr.pre_exposure = 0.0f; fr.exposure_scale = 0.0f;
        fr.color = OsrTexture{ color.Get(), statesC, 0, 0 };
        fr.depth = OsrTexture{ depth.Get(), statesC, 0, 0 };
        fr.motion = OsrTexture{ motion.Get(), statesC, 0, 0 };
        fr.exposure = OsrTexture{ nullptr, 0, 0, 0 };
        fr.output = OsrTexture{ output.Get(), D3D12_RESOURCE_STATE_UNORDERED_ACCESS, 0, 0 };

        alloc->Reset(); list->Reset(alloc.Get(), nullptr);
        auto ew0 = Clock::now();
        int32_t erc = api.Evaluate(ctx, &fr, list.Get());
        list->Close();
        bool wok = submit_wait();
        double wms = ms_since(ew0);
        OsrInfo fi{}; fi.size = sizeof(fi);
        api.GetInfo(ctx, &fi);
        printf("frame %d reset=%d eval_rc=%d wok=%d gpu_ms=%.3f state=%u msg='%s'\n",
               i, (int)isReset, erc, (int)wok, fi.gpu_ms_last, fi.state, fi.message);
        if (erc != OSR_OK || !wok || fi.state == OSR_STATE_FAILED) {
            ok = false; failStage = 2; failErr = lastErr();
            if (failErr.empty()) failErr = fi.message;
            break;
        }
        if (i >= 4 && !isReset) { gpuMs.push_back(fi.gpu_ms_last); wallMs.push_back(wms); }
        bool wantSave = (i == 0 || i == 1 || i == 7 || i == nframes - 1 || isReset);
        if (wantSave) {
            alloc->Reset(); list->Reset(alloc.Get(), nullptr);
            { D3D12_RESOURCE_BARRIER b = barrier(output.Get(), D3D12_RESOURCE_STATE_UNORDERED_ACCESS, D3D12_RESOURCE_STATE_COPY_SOURCE);
              list->ResourceBarrier(1, &b); }
            D3D12_TEXTURE_COPY_LOCATION dst{ rb.Get(), D3D12_TEXTURE_COPY_TYPE_PLACED_FOOTPRINT, {} };
            dst.PlacedFootprint = ofp;
            D3D12_TEXTURE_COPY_LOCATION src{ output.Get(), D3D12_TEXTURE_COPY_TYPE_SUBRESOURCE_INDEX, {0} };
            list->CopyTextureRegion(&dst, 0, 0, 0, &src, nullptr);
            { D3D12_RESOURCE_BARRIER b = barrier(output.Get(), D3D12_RESOURCE_STATE_COPY_SOURCE, D3D12_RESOURCE_STATE_UNORDERED_ACCESS);
              list->ResourceBarrier(1, &b); }
            list->Close(); submit_wait();
            void* mpOut = nullptr; rb->Map(0, nullptr, &mpOut);
            std::string fname = tag + "_f" + std::to_string(i) + (isReset ? "_reset" : "") + ".rgba16f";
            std::ofstream raw(outDir + "\\" + fname, std::ios::binary);
            for (uint32_t y = 0; y < (uint32_t)oh; y++) {
                raw.write((const char*)mpOut + (size_t)y * ofp.Footprint.RowPitch, (size_t)ow * 8);
            }
            raw.close(); rb->Unmap(0, nullptr);
            saved.push_back(fname);
        }
    }
    api.GetInfo(ctx, &info);
    std::string endErr = lastErr();
    // device idle before Destroy
    dev->GetDeviceRemovedReason();
    int32_t drc = api.Destroy(ctx);
    printf("Destroy rc=%d\n", drc);
    saveJson(ok && drc == OSR_OK, failStage, failErr, gpuMs, wallMs, info, endErr, saved);
    CloseHandle(ev);
    return (ok && drc == OSR_OK) ? 0 : 11;
}

