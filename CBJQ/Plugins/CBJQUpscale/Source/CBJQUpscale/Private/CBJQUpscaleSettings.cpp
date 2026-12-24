#include "CBJQUpscaleSettings.h"

UCBJQUpscaleSettings::UCBJQUpscaleSettings()
{
	// Machine-verified default from OpenSRProbe; override with config or r.CBJQ.OpenSR.DlssPath on other hosts.
	NvngxDllPath = TEXT("D:\\cbjq\\game\\Game\\snowbreak\\game\\Game\\Binaries\\Win64\\nvngx_dlss.dll");
}
