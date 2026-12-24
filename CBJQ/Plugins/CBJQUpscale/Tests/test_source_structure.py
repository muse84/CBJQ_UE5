#!/usr/bin/env python3
"""Offline static checks for CBJQUpscale. Does not build or start Unreal Engine."""
import pathlib
import re
import sys

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
SRC = PLUGIN / "Source" / "CBJQUpscale"
private_cpp = "\n".join(p.read_text(encoding="utf-8") for p in (SRC / "Private").glob("*.cpp"))
build_cs = (SRC / "CBJQUpscale.Build.cs").read_text(encoding="utf-8")
runtime_cpp = (SRC / "Private" / "CBJQOpenSRRuntime.cpp").read_text(encoding="utf-8")
ext_cpp = (SRC / "Private" / "CBJQOpenSRSceneViewExtension.cpp").read_text(encoding="utf-8")

errors = []

# 1. SkipRenderPass must never be mixed with Compute (and is unnecessary here).
if "SkipRenderPass" in private_cpp:
    for line in private_cpp.splitlines():
        if "SkipRenderPass" in line and not line.strip().startswith("//"):
            errors.append(f"SkipRenderPass used outside comment: {line.strip()}")

# 2. Evaluate must be immediately followed by RHIFinishExternalComputeWork (restores root sig/heaps).
pattern = r"Api\.Evaluate\([^;]*\);\s*D3D12RHI->RHIFinishExternalComputeWork\([^;]*\);"
if not re.search(pattern, runtime_cpp):
    errors.append("Evaluate -> RHIFinishExternalComputeWork adjacency not found")

# 3. No hard-coded G: drive paths in plugin source or Build.cs.
for label, text in [("Build.cs", build_cs), ("PrivateSources", private_cpp)]:
    if re.search(r'[Gg]:[\\/]', text):
        errors.append(f"Hard-coded G: drive path found in {label}")

# 4. OpenSR runtime loaded dynamically, not linked via import lib or static library.
if re.search(r'OpenSrRuntime\.(lib|a)|opensr\.lib', build_cs, re.IGNORECASE):
    errors.append("Build.cs statically links OpenSR")
if "LoadLibraryW" not in runtime_cpp or "GetProcAddress" not in runtime_cpp:
    errors.append("Dynamic LoadLibraryW/GetProcAddress loading missing")

# 5. Copied C ABI header present in plugin ThirdParty; Create runs inside FRunnable worker Run().
if not (PLUGIN / "ThirdParty" / "OpenSR" / "includes" / "opensr_api.h").is_file():
    errors.append("Missing ThirdParty/OpenSR/includes/opensr_api.h")
if "class FOpenSRCreateWorker final : public FRunnable" not in runtime_cpp:
    errors.append("Worker-thread Create runnable missing")

if errors:
    for err in errors:
        print("FAIL:", err)
    sys.exit(1)
print("PASS: CBJQOpenSR offline source structure checks (5 groups).")
