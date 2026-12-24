// Copyright CBJQ Project. Plugin glue code is project-owned (MIT-compatible); OpenSR runtime itself is GPL-3.0-or-later.

using System.IO;
using UnrealBuildTool;

public class CBJQUpscale : ModuleRules
{
	public CBJQUpscale(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;

		PublicDependencyModuleNames.AddRange(new string[]
		{
			"Core",
			"CoreUObject",
			"Engine",
			"RenderCore",
			"RHI",
			"Renderer",
			"Projects",
			"DeveloperSettings"
		});

		// Header-only C ABI copied locally; no static OpenSR library or DLL import library is linked.
		string OpenSRIncludeDir = Path.GetFullPath(Path.Combine(ModuleDirectory, "..", "..", "ThirdParty", "OpenSR", "includes"));
		PublicSystemIncludePaths.Add(OpenSRIncludeDir);

		if (Target.Platform == UnrealTargetPlatform.Win64)
		{
			PrivateDependencyModuleNames.Add("D3D12RHI");
		}
	}
}
