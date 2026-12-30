#pragma once

#include "CoreMinimal.h"
#include "UObject/StrongObjectPtr.h"
#include "Rendering/RenderingCommon.h"

class UTexture2D;
struct FGeometry;

/**
 * Offline login Spine animation playback (route A, original CGSpine look):
 * spine-cpp 3.8 runtime (ThirdParty/spine) evaluates the original per-version Spine 3.8.86 skeletons
 * (exported read-only via umodel: *.skel JSON + *.atlas + atlas *.png) and exposes the resulting
 * textured mesh triangles, drawn by UCBJQLoginWidget with Slate custom vertices.
 */
class FCBJQLoginSpineInstance
{
public:
	FCBJQLoginSpineInstance();
	~FCBJQLoginSpineInstance();

	/** Load atlas + skeleton JSON (+ atlas PNG texture) and start the looping "_stand" animation (chains "_open" -> "_stand" when present). */
	bool Load(const FString& AtlasPath, const FString& SkeletonPath, const FString& TexturePath);
	void Advance(float DeltaSeconds);
	/** Emit window-space Slate vertices/indices for the full-screen fit (with zoom/pan camera approximation). */
	void AppendScreenVerts(const FGeometry& Geometry, float Zoom, float PanX, float PanY, TArray<FSlateVertex>& OutVerts, TArray<SlateIndex>& OutIndices) const;

	bool IsLoaded() const;
	const FString& GetAnimationName() const;
	UTexture2D* GetTexture() const;
	float GetBoundsWidth() const { return BoundsW; }
	float GetBoundsHeight() const { return BoundsH; }

private:
	struct FImpl;
	FImpl* Impl = nullptr;
	TStrongObjectPtr<UTexture2D> Texture;
	FString AnimationName;
	float BoundsX = 0.f;
	float BoundsY = 0.f;
	float BoundsW = 1.f;
	float BoundsH = 1.f;
};
