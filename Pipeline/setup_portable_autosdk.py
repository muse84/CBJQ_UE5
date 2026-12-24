#!/usr/bin/env python3
"""Download official VS2022 MSVC + WinSDK payloads from the verified manifest and lay them out as UE AutoSDK.
No Visual Studio Installer, no VC_redist installer, no registry write, no system-wide env changes.
"""
import concurrent.futures as cf
import hashlib, json, os, re, shutil, subprocess, sys, time, zipfile
from pathlib import Path

WORK = Path(r'G:\CBJQ_UE5')
STAGE = WORK / 'ReferenceCache' / 'vs_portable'
AUTOSDK = WORK / 'Toolchains' / 'AutoSDK'
HOST_DIR = AUTOSDK / 'HostWin64'
TC_PARENT = HOST_DIR / 'Win64' / 'VS2022'
SDK_ROOT = HOST_DIR / 'Win64' / 'Windows Kits' / '10'
LOG_DIR = WORK / 'Logs'
EV_DIR = WORK / 'Evidence'
for d in (STAGE / 'vsix', STAGE / 'sdk_media', TC_PARENT, SDK_ROOT, LOG_DIR, EV_DIR):
    d.mkdir(parents=True, exist_ok=True)
LOG_PATH = LOG_DIR / 'portable_autosdk_setup.log'


def log(msg):
    line = f'[{time.strftime("%H:%M:%S")}] {msg}'
    print(line, flush=True)
    with open(LOG_PATH, 'a', encoding='utf-8') as f:
        f.write(line + '\n')


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(4 << 20), b''):
            h.update(b)
    return h.hexdigest()


def manifest_payloads():
    mf = Path(r'G:\CBJQ_UE5\ReferenceCache\vs_channel\manifest.json')
    data = json.loads(mf.read_text(encoding='utf-8-sig'))
    byid = {p['id']: p for p in data['packages'] if 'id' in p}
    roots = ['Microsoft.VisualStudio.Component.VC.Tools.x86.x64',
             'Microsoft.VisualStudio.Component.Windows11SDK.26100']
    seen, stack, leaves = set(), list(roots), []
    while stack:
        pid = stack.pop()
        if pid in seen or pid not in byid:
            continue
        seen.add(pid)
        p = byid[pid]
        if pid.startswith('Microsoft.VisualCpp.Redist.14') or pid == 'Microsoft.VisualStudio.Component.VC.Redist.14.Latest':
            continue
        if p.get('payloads'):
            leaves.append(p)
        stack.extend((p.get('dependencies') or {}).keys())

    vsix_items = {}
    for p in leaves:
        pid = p['id']
        is_core_compiler = ('HostX64.TargetX64' in pid and not any(x in pid.lower() for x in ('targetx86', 'hostx86', 'arm64', 'ca.ext')))
        is_core_crt = ('CRT.Headers' in pid and '.cht' not in pid and 'Servicing.CrtHeaders' not in pid) or ('CRT.x64.Desktop' in pid and '.cht' not in pid and 'Servicing' not in pid)
        if not (is_core_compiler or is_core_crt):
            continue
        for pl in p.get('payloads') or []:
            u = pl.get('url', '')
            ext = os.path.splitext(u.split('?')[0])[1].lower()
            if ext != '.vsix':
                continue
            fn = os.path.basename((pl.get('fileName') or u.split('?')[0]).replace('\\', '/'))
            if fn.endswith('.cht.vsix'):
                continue
            # Many packages name their payload simply payload.vsix -> key by unique URL hash.
            uniq = f"{hashlib.sha256(u.encode()).hexdigest()[:12]}__{fn}"
            # Keep base archives first; overlay non-base wrapper archives last for newer servicing files.
            order_rank = 1 if ('.base.' in fn or is_core_crt and fn.endswith('.base.vsix')) else 2
            if is_core_compiler and '.base.' in fn:
                order_rank = 1
            vsix_items[u] = (uniq, pl, order_rank)

    sdk_items = {}
    for p in leaves:
        if p['id'] != 'Win11SDK_10.0.26100':
            continue
        for pl in p.get('payloads') or []:
            rel = (pl.get('fileName') or pl['url'].split('?')[0]).replace('\\', '/').lstrip('/')
            ext = os.path.splitext(rel)[1].lower()
            if ext == '.exe':
                continue
            # Keep all cabs + all non-ARM/AppVerifier MSIs so any external CAB lookup succeeds.
            if ext == '.cab':
                sdk_items[rel] = pl
            elif ext == '.msi':
                low = rel.lower()
                if any(s in low for s in ('arm64', 'application verifier', 'msi development tools', 'orca-', 'sdk signing tools')):
                    continue
                sdk_items[rel] = pl
    return sorted(vsix_items.items(), key=lambda kv: kv[1][2]), list(sdk_items.items())


def download_one(url, dest, expected_size=None, expect_zip=False):
    import threading
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    if dest.exists() and dest.stat().st_size > 0:
        if not expect_zip or zipfile.is_zipfile(dest):
            return True, dest, 'cached'
    tmp = dest.with_name(dest.name + f'.{threading.get_ident()}.part')
    if tmp.exists():
        try:
            tmp.unlink()
        except OSError:
            pass
    for attempt in range(3):
        r = subprocess.run(['curl.exe', '-L', '--fail', '--connect-timeout', '30', '--retry', '2', '-sS', '-o', str(tmp), url],
                           capture_output=True, text=True)
        if r.returncode == 0 and tmp.exists() and tmp.stat().st_size > 0:
            if expect_zip and not zipfile.is_zipfile(tmp):
                log(f'NOT A ZIP retry {attempt}: {url} bytes={tmp.stat().st_size}')
                time.sleep(2)
                continue
            tmp.replace(dest)
            return True, dest, 'downloaded'
        log(f'curl rc={r.returncode} attempt {attempt} {url}: {(r.stderr or "")[-200:]}')
        time.sleep(2)
    return False, dest, 'failed'


def copy_tree_merge(src, dst):
    src, dst = Path(src), Path(dst)
    copied = 0
    for root, _, files in os.walk(src):
        rel = Path(root).relative_to(src)
        out = dst / rel
        out.mkdir(parents=True, exist_ok=True)
        for f in files:
            s = Path(root) / f
            d = out / f
            shutil.copy2(s, d)
            copied += 1
    return copied


def extract_vsix(tc_version_dir, vsix_files):
    log('Extracting MSVC VSIX payloads into ' + str(tc_version_dir))
    extracted_files = 0
    for zp in vsix_files:
        with zipfile.ZipFile(zp, 'r') as z:
            for info in z.infolist():
                if info.is_dir():
                    continue
                name = info.filename.replace('\\', '/')
                low = '/' + name.lower().lstrip('/') + '/'
                marker = '/vc/tools/msvc/'
                pos = low.find(marker)
                if pos < 0:
                    continue
                after = low[pos + len(marker):].rstrip('/')
                parts = after.split('/')
                if len(parts) < 2:
                    continue
                ver = parts[0]
                rel = Path(*parts[1:])
                if '..' in rel.parts:
                    continue
                out = tc_version_dir / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                if out.exists() and out.stat().st_size == info.file_size:
                    continue
                try:
                    with z.open(info) as src, open(out, 'wb') as dst:
                        shutil.copyfileobj(src, dst)
                except PermissionError:
                    if out.exists() and out.stat().st_size == info.file_size:
                        continue
                    raise
                extracted_files += 1
    cl = tc_version_dir / 'bin' / 'Hostx64' / 'x64' / 'cl.exe'
    if not cl.exists():
        raise RuntimeError(f'MSVC extraction did not produce cl.exe at {cl}; files={extracted_files}')
    # Ensure x64 lib layout exists where VCEnvironment expects it.
    if not (tc_version_dir / 'lib' / 'x64').exists():
        for alt in (tc_version_dir / 'lib' / 'x64' / 'um', tc_version_dir / 'lib' / 'amd64'):
            if alt.exists():
                copy_tree_merge(alt, tc_version_dir / 'lib' / 'x64')
                break
    return extracted_files


SDK_CORE_KEYWORDS = [
    'universal crt headers libraries and sources',
    'windows sdk desktop headers',
    'windows sdk for windows store apps headers',
    'windows sdk for windows store apps headers onecoreuap',
    'windows sdk onecoreuap headers x64',
    'windows sdk desktop libs x64',
    'windows sdk for windows store apps libs',
    'windows sdk desktop tools x64',
    'windows sdk modern versioned developer tools',
    'universal crt tools x64',
    'windows sdk modern non-versioned developer tools',
    'windows sdk for windows store apps metadata',
]


def is_sdk_satisfied():
    inc = SDK_ROOT / 'Include'
    lib = SDK_ROOT / 'Lib'
    b = SDK_ROOT / 'bin'
    if not inc.exists():
        return None, []
    vers = sorted([d.name for d in inc.iterdir() if d.is_dir() and re.match(r'^10\.\d+', d.name)], reverse=True)
    for v in vers:
        checks = [
            inc / v / 'um' / 'windows.h',
            inc / v / 'ucrt' / 'corecrt.h',
            # Match UBT's real requirement; SDK 26100 ships winnt.h under um/.
            lib / v / 'um' / 'x64' / 'kernel32.lib',
            lib / v / 'ucrt' / 'x64' / 'ucrt.lib',
            b / v / 'x64' / 'rc.exe',
        ]
        missing = [str(p) for p in checks if not p.exists()]
        if not missing:
            return v, []
    return (vers[0] if vers else None), (missing if vers else ['no version dir'])


def extract_one_msi(msi_path, idx):
    out = STAGE / 'msi_extract' / f'{idx:03d}'
    out.mkdir(parents=True, exist_ok=True)
    # Administrative install extracts files only; TARGETDIR on G avoids Program Files/registry.
    cmd = ['msiexec.exe', '/a', str(msi_path), '/qn', '/norestart', f'TARGETDIR={out}']
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    return r.returncode, out, (r.stdout or '') + (r.stderr or '')


def merge_sdk_tree(ext_root):
    ext_root = Path(ext_root)
    moved = 0
    for root, dirs, _ in os.walk(ext_root):
        depth = len(Path(root).relative_to(ext_root).parts)
        if depth > 5:
            dirs[:] = []
            continue
        base = Path(root).name.lower()
        if base in ('include', 'lib', 'bin'):
            for sub in list(Path(root).iterdir()):
                if sub.is_dir() and re.match(r'^10\.\d+', sub.name):
                    dest_name = 'Include' if base == 'include' else ('Lib' if base == 'lib' else 'bin')
                    moved += copy_tree_merge(sub, SDK_ROOT / dest_name / sub.name)
            dirs[:] = []  # already merged version dirs


def main():
    t0 = time.time()
    log('=== Portable AutoSDK setup started ===')
    vsix_items, sdk_items = manifest_payloads()
    log(f'Payload selection: {len(vsix_items)} non-cht VSIX, {len(sdk_items)} SDK MSI/CAB media files')

    # Use a clean v2 cache directory (v1 had colliding payload.vsix basenames).
    vsix_cache = STAGE / 'vsix_v2'
    if vsix_cache.exists():
        shutil.rmtree(vsix_cache, ignore_errors=True)
    vsix_cache.mkdir(parents=True, exist_ok=True)
    vsix_jobs = [(u, vsix_cache / meta[0], None, True) for u, meta in vsix_items]
    dl_ok, dl_fail = 0, []
    with cf.ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(download_one, *j): j for j in vsix_jobs}
        for fut in cf.as_completed(futs):
            ok, p, msg = fut.result()
            if ok:
                dl_ok += 1
            else:
                dl_fail.append(str(p))
            if (dl_ok + len(dl_fail)) % 10 == 0:
                log(f'VSIX download progress {dl_ok} ok / {len(dl_fail)} fail')
    if dl_fail:
        raise RuntimeError('VSIX download failures: ' + ', '.join(dl_fail))

    # Select MSVC version folder from VSIX paths by locating extracted version segment.
    # Prefer the version reported by cl.exe after extraction; find candidate version from main tool VSIX.
    candidate_ver = None
    ordered_vsix = sorted(vsix_cache.glob('*.vsix'), key=lambda p: (1 if '.base.' in p.name else 2, p.name))
    # Map URL hash names back to desired overlay order (base first, wrapper last).
    order_by_name = {meta[0]: idx for idx, (_, meta) in enumerate(vsix_items)}
    ordered_vsix = sorted(vsix_cache.glob('*.vsix'), key=lambda p: order_by_name.get(p.name, 999))
    for zp in ordered_vsix:
        with zipfile.ZipFile(zp, 'r') as z:
            for n in z.namelist():
                m = re.search(r'VC/Tools/MSVC/([^/]+)/bin/Hostx64/x64/cl\.exe$', n.replace('\\', '/'), re.I)
                if m:
                    candidate_ver = m.group(1)
                    break
        if candidate_ver:
            break
    if not candidate_ver:
        raise RuntimeError('Could not determine MSVC version from selected core VSIX')
    tc_dir = TC_PARENT / candidate_ver
    tc_dir.mkdir(parents=True, exist_ok=True)
    files_ext = extract_vsix(tc_dir, ordered_vsix)
    # Dynamic CRT import libs (msvcrt.lib, oldnames.lib) and English clui.dll live in companion packages.
    comp_manifest = json.loads(Path(r'G:\CBJQ_UE5\ReferenceCache\vs_channel\manifest.json').read_text(encoding='utf-8-sig'))
    comp_packages = comp_manifest['packages']
    extra_zips = []
    extra_cache = STAGE / 'vsix_companion'
    extra_cache.mkdir(parents=True, exist_ok=True)
    for p in comp_packages:
        pid = p['id']
        for pl in p.get('payloads') or []:
            fn = (pl.get('fileName') or '').replace('\\', '/').split('/')[-1]
            u = pl.get('url', '')
            is_store_crt = pid == 'Microsoft.VC.14.44.17.14.CRT.x64.Store.base' and fn.endswith('.vsix') and '.cht' not in fn and '.enu' not in fn
            is_enu_res = fn in ('Microsoft.VC.14.44.17.14.Tools.HostX64.TargetX64.Res.base.enu.vsix',
                                'Microsoft.VC.14.44.17.14.CRT.Headers.Resources.base.enu.vsix')
            if not (is_store_crt or is_enu_res):
                continue
            dest = extra_cache / (hashlib.sha256(u.encode()).hexdigest()[:12] + '_' + fn)
            ok, _, _ = download_one(u, dest, None, True)
            if ok:
                with zipfile.ZipFile(dest) as z:
                    for n in z.namelist():
                        nn = n.replace('\\', '/')
                        if nn.endswith('/'):
                            continue
                        rel = None
                        if 'VC/Tools/MSVC/' in nn:
                            rel = nn.split('VC/Tools/MSVC/', 1)[1].split('/', 1)[-1]
                        if is_store_crt and rel and re.match(r'^lib/x64/[^/]+\.lib$', rel, re.I):
                            out = tc_dir / rel
                            out.parent.mkdir(parents=True, exist_ok=True)
                            data = z.read(n)
                            if not out.exists() or out.stat().st_size != len(data):
                                out.write_bytes(data)
                        elif is_enu_res and 'VC/Tools/MSVC/' in nn and rel and not rel.endswith('.rtf'):
                            # Preserve ver-independent path below MSVC version root.
                            out = tc_dir / rel
                            out.parent.mkdir(parents=True, exist_ok=True)
                            data = z.read(n)
                            if not out.exists() or out.stat().st_size != len(data):
                                out.write_bytes(data)
                files_ext += 1
    log(f'MSVC files extracted: {files_ext} (including dynamic CRT + enu companions), toolchain dir: {tc_dir}')

    # Download SDK MSI/CAB media preserving relative Installers/... layout for external CAB lookup.
    sdk_dl_ok, sdk_dl_fail = 0, []
    sdk_root_media = STAGE / 'sdk_media' / 'Win11SDK_10.0.26100'
    sdk_jobs = [(pl['url'], sdk_root_media / rel.replace('/', os.sep), None) for rel, pl in sdk_items]
    with cf.ThreadPoolExecutor(max_workers=10) as ex:
        futs = {ex.submit(download_one, *j): j for j in sdk_jobs}
        for fut in cf.as_completed(futs):
            ok, p, msg = fut.result()
            if ok:
                sdk_dl_ok += 1
            else:
                sdk_dl_fail.append(str(p))
            if (sdk_dl_ok + len(sdk_dl_fail)) % 40 == 0:
                log(f'SDK media download progress {sdk_dl_ok} ok / {len(sdk_dl_fail)} fail')
    if sdk_dl_fail:
        log(f'WARNING: {len(sdk_dl_fail)} SDK media files failed; MSI extraction will attempt with cached/available cabs')

    # Order core MSIs first, then remaining header/lib/tools MSIs only if verification needs more.
    msis = [p for p in sdk_root_media.rglob('*.msi')]
    def prio(p):
        low = p.name.lower()
        for i, kw in enumerate(SDK_CORE_KEYWORDS):
            if kw in low:
                return i
        return 999
    msis.sort(key=prio)
    extract_failures = []
    idx = 0
    used = []
    for p in msis:
        low = p.name.lower()
        core_or_build_related = prio(p) < 999 or any(k in low for k in ('header', 'lib', 'tools'))
        if not core_or_build_related:
            continue
        v, missing = is_sdk_satisfied()
        if v and not missing and len(used) >= len(SDK_CORE_KEYWORDS) - 2:
            break
        if prio(p) == 999 and v and not missing:
            break
        if not p.exists():
            continue
        idx += 1
        try:
            rc, out, txt = extract_one_msi(p, idx)
            if rc != 0:
                extract_failures.append({'msi': str(p), 'rc': rc, 'tail': txt[-400:]})
                log(f'MSI rc={rc}: {p.name}')
                continue
            merge_sdk_tree(out)
            used.append(str(p))
            v, missing = is_sdk_satisfied()
            log(f'MSI extracted {p.name}: current sdk={v}, ready={v is not None and not missing}, missing={len(missing)}')
        except subprocess.TimeoutExpired:
            extract_failures.append({'msi': str(p), 'rc': 'timeout'})
            log(f'MSI TIMEOUT: {p.name}')

    sdk_ver, missing = is_sdk_satisfied()
    ok = tc_dir.joinpath('bin', 'Hostx64', 'x64', 'cl.exe').exists() and sdk_ver is not None and not missing
    # Convenience wrapper sets per-process UE_SDKS_ROOT + SDK bin path only for its child build.
    wrapper = WORK / 'Toolchains' / 'run_ue_build_with_autosdk.ps1'
    wrapper.write_text(
        "param([string]$UProject = 'G:\\CBJQ_UE5\\CBJQ\\CBJQ.uproject', [string]$Target = 'CBJQEditor', "
        "[string]$Configuration = 'Development', [string]$Platform = 'Win64')\n"
        f"$env:UE_SDKS_ROOT = '{AUTOSDK}'\n"
        f"$env:PATH = '{SDK_ROOT / 'bin' / (sdk_ver or '') / 'x64'};{tc_dir / 'bin' / 'Hostx64' / 'x64'};' + $env:PATH\n"
        "$ErrorActionPreference = 'Stop'\n"
        "& 'D:\\Epic Games\\UE_5.9\\UE_5.9\\Engine\\Build\\BatchFiles\\Build.bat' $Target $Platform $Configuration \"-Project=$UProject\" -WaitMutex -NoHotReload\n"
        "exit $LASTEXITCODE\n", encoding='utf-8')

    report = {
        'ok': bool(ok), 'elapsedSec': round(time.time() - t0, 1), 'ueSdkRoot': str(AUTOSDK),
        'hostAutoSdkDir': str(HOST_DIR), 'toolChainDir': str(tc_dir), 'windowsSdkRoot': str(SDK_ROOT),
        'sdkVersion': sdk_ver, 'missingSdkItems': missing, 'vcixCount': len(vsix_jobs), 'vsixExtractedFiles': files_ext,
        'sdkMediaCount': len(sdk_jobs), 'sdkMediaFailedCount': len(sdk_dl_fail), 'msisExtractedCount': len(used),
        'msiExtractFailures': extract_failures, 'wrapper': str(wrapper),
    }
    (EV_DIR / 'portable_autosdk_report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    log('FINAL ok=' + str(ok) + ' sdk=' + str(sdk_ver) + ' elapsedSec=' + str(report['elapsedSec']))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
