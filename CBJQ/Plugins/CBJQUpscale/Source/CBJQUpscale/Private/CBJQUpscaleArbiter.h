#pragma once

#include "CoreMinimal.h"

class FCBJQOpenSRRuntime;

/**
 * Applies r.CBJQ.Upscaler once per process after all PostEngineInit plugin modules have loaded.
 * All backend switches are optional: missing console variables simply mean that backend is absent.
 */
namespace CBJQUpscaleArbiter
{
	/** Keeps every external backend off between OnPostEngineInit and the first-frame arbitration tick. */
	void HoldAllBackendsDisabled();
	void ApplyOnFirstFrame(FCBJQOpenSRRuntime* Runtime);
}
