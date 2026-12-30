#include "CBJQLoginSpine.h"
#include "Engine/Texture2D.h"
#include "ImageUtils.h"
#include "Misc/FileHelper.h"
#include "Misc/Paths.h"
#include "Rendering/RenderingCommon.h"
#include "Layout/Geometry.h"

#include <spine/spine.h>

namespace spine
{
	// spine-cpp expects the integration to provide the default extension (malloc/free/file reader used by the runtime).
	SpineExtension* getDefaultExtension()
	{
		return new DefaultSpineExtension();
	}
}

namespace
{
	class FCBJQSpineTextureLoader : public spine::TextureLoader
	{
	public:
		FString Dir;
		UTexture2D* Loaded = nullptr;
		virtual void load(spine::AtlasPage& page, const spine::String& path) override
		{
			const FString File = FPaths::Combine(Dir, FString(UTF8_TO_TCHAR(path.buffer())));
			TArray<uint8> Data;
			if (FFileHelper::LoadFileToArray(Data, *File))
			{
				Loaded = FImageUtils::ImportBufferAsTexture2D(Data);
			}
			if (Loaded)
			{
				page.width = Loaded->GetSizeX();
				page.height = Loaded->GetSizeY();
			}
			page.setRendererObject(Loaded);
		}
		virtual void unload(void* texture) override {}
	};

	/** Uses a pre-uploaded texture (created from background-decoded pixels); lives in FImpl so the Atlas destructor has a valid loader. */
	class FCBJQSpinePreparedLoader : public spine::TextureLoader
	{
	public:
		UTexture2D* Tex = nullptr;
		virtual void load(spine::AtlasPage& page, const spine::String& path) override
		{
			if (Tex)
			{
				page.width = Tex->GetSizeX();
				page.height = Tex->GetSizeY();
			}
			page.setRendererObject(Tex);
		}
		virtual void unload(void* texture) override {}
	};
}

struct FCBJQLoginSpineInstance::FImpl
{
	FCBJQSpineTextureLoader Loader;
	FCBJQSpinePreparedLoader PreparedLoader;
	spine::Atlas* Atlas = nullptr;
	spine::SkeletonData* Data = nullptr;
	spine::AnimationStateData* StateData = nullptr;
	spine::AnimationState* State = nullptr;
	spine::Skeleton* Skeleton = nullptr;
};

FCBJQLoginSpineInstance::FCBJQLoginSpineInstance() : Impl(new FImpl())
{
}

FCBJQLoginSpineInstance::~FCBJQLoginSpineInstance()
{
	if (Impl)
	{
		delete Impl->State;
		delete Impl->StateData;
		delete Impl->Skeleton;
		if (Impl->Atlas) delete Impl->Atlas; // also deletes SkeletonData
		delete Impl;
		Impl = nullptr;
	}
}

bool FCBJQLoginSpineInstance::IsLoaded() const
{
	return Impl && Impl->Skeleton && Impl->State;
}

const FString& FCBJQLoginSpineInstance::GetAnimationName() const
{
	return AnimationName;
}

UTexture2D* FCBJQLoginSpineInstance::GetTexture() const
{
	return Texture.Get();
}

bool FCBJQLoginSpineInstance::Load(const FString& AtlasPath, const FString& SkeletonPath, const FString& TexturePath)
{
	if (!Impl) return false;
	TArray<uint8> AtlasBytes;
	TArray<uint8> SkelBytes;
	if (!FFileHelper::LoadFileToArray(AtlasBytes, *AtlasPath) || !FFileHelper::LoadFileToArray(SkelBytes, *SkeletonPath))
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN_SPINE load_failed atlas=%s skel=%s"), *AtlasPath, *SkeletonPath);
		return false;
	}
	// Atlas PNG texture (path comes from the exported atlas page name; use the explicit texture path when given).
	if (!TexturePath.IsEmpty())
	{
		TArray<uint8> PngBytes;
		if (FFileHelper::LoadFileToArray(PngBytes, *TexturePath))
		{
			Texture.Reset(FImageUtils::ImportBufferAsTexture2D(PngBytes));
		}
	}
	Impl->Loader.Dir = FPaths::GetPath(AtlasPath);
	const FString AtlasDirAnsi = Impl->Loader.Dir;
	TArray<uint8> AtlasCopy = AtlasBytes;
	AtlasCopy.Add(0);
	Impl->Atlas = new spine::Atlas(reinterpret_cast<const char*>(AtlasCopy.GetData()), AtlasBytes.Num(), TCHAR_TO_UTF8(*AtlasDirAnsi), &Impl->Loader, true);
	if (!Impl->Atlas) return false;
	if (!Texture.IsValid()) Texture.Reset(Impl->Loader.Loaded);
	SkelBytes.Add(0);
	spine::SkeletonJson Json(Impl->Atlas);
	Impl->Data = Json.readSkeletonData(reinterpret_cast<const char*>(SkelBytes.GetData()));
	if (!Impl->Data)
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN_SPINE json_failed skel=%s"), *SkeletonPath);
		return false;
	}
	BoundsX = Impl->Data->getX();
	BoundsY = Impl->Data->getY();
	BoundsW = FMath::Max(1.f, Impl->Data->getWidth());
	BoundsH = FMath::Max(1.f, Impl->Data->getHeight());
	Impl->Skeleton = new spine::Skeleton(Impl->Data);
	Impl->Skeleton->setX(0.f);
	Impl->Skeleton->setY(0.f);
	Impl->StateData = new spine::AnimationStateData(Impl->Data);
	Impl->StateData->setDefaultMix(0.2f);
	Impl->State = new spine::AnimationState(Impl->StateData);
	// Choose animations: chain "<x>_open" (once) -> "<x>_stand" (loop) when present; otherwise prefer any "_stand".
	const char* OpenName = nullptr;
	const char* StandName = nullptr;
	spine::Vector<spine::Animation*>& Anims = Impl->Data->getAnimations();
	for (size_t ai = 0; ai < Anims.size(); ++ai)
	{
		spine::Animation* Anim = Anims[ai];
		const FString N = UTF8_TO_TCHAR(Anim->getName().buffer());
		if (N.EndsWith(TEXT("_stand"))) StandName = Anim->getName().buffer();
		else if (N.EndsWith(TEXT("_open"))) OpenName = Anim->getName().buffer();
	}
	AnimationName.Reset();
	if (OpenName && StandName)
	{
		Impl->State->setAnimation(0, OpenName, false);
		Impl->State->addAnimation(0, StandName, true, 0.f);
		AnimationName = FString(UTF8_TO_TCHAR(OpenName)) + TEXT(" -> ") + UTF8_TO_TCHAR(StandName);
	}
	else if (StandName)
	{
		Impl->State->setAnimation(0, StandName, true);
		AnimationName = UTF8_TO_TCHAR(StandName);
	}
	else if (Impl->Data->getAnimations().size() > 0)
	{
		spine::Animation* First = Impl->Data->getAnimations()[0];
		Impl->State->setAnimation(0, First, true);
		AnimationName = UTF8_TO_TCHAR(First->getName().buffer());
	}
	OpenAnimName = OpenName ? FString(UTF8_TO_TCHAR(OpenName)) : FString();
	StandAnimName = StandName ? FString(UTF8_TO_TCHAR(StandName)) : FString();
	Impl->State->update(0.f);
	Impl->State->apply(*Impl->Skeleton);
	Impl->Skeleton->updateWorldTransform();
	UE_LOG(LogTemp, Display, TEXT("CBJQ_LOGIN_SPINE loaded anim=%s bones=%d slots=%d bounds=%.0fx%.0f tex=%dx%d"),
		*AnimationName, static_cast<int32>(Impl->Data->getBones().size()), static_cast<int32>(Impl->Data->getSlots().size()), BoundsW, BoundsH,
		Texture.IsValid() ? Texture->GetSizeX() : 0, Texture.IsValid() ? Texture->GetSizeY() : 0);
	return true;
}


bool FCBJQLoginSpineInstance::PrepareFromDisk(const FString& AtlasPath, const FString& SkeletonPath, const FString& TexturePath, FCBJQSpinePrepared& Out)
{
	if (!FFileHelper::LoadFileToArray(Out.AtlasBytes, *AtlasPath) || !FFileHelper::LoadFileToArray(Out.SkelBytes, *SkeletonPath))
	{
		return false;
	}
	Out.AtlasDir = FPaths::GetPath(AtlasPath);
	Out.SkeletonPath = SkeletonPath;
	if (!TexturePath.IsEmpty())
	{
		TArray<uint8> PngBytes;
		if (FFileHelper::LoadFileToArray(PngBytes, *TexturePath))
		{
			FImage Img;
			if (FImageUtils::DecompressImage(PngBytes.GetData(), PngBytes.Num(), Img) && Img.RawData.Num() > 0)
			{
				Out.AtlasRaw = MoveTemp(Img.RawData);
				Out.AtlasW = Img.SizeX;
				Out.AtlasH = Img.SizeY;
			}
		}
	}
	return true;
}

bool FCBJQLoginSpineInstance::LoadPrepared(const FCBJQSpinePrepared& Prepared)
{
	if (!Impl) return false;
	Texture.Reset();
	if (Prepared.AtlasW > 0 && Prepared.AtlasH > 0 && Prepared.AtlasRaw.Num() > 0)
	{
		UTexture2D* Tex = UTexture2D::CreateTransient(Prepared.AtlasW, Prepared.AtlasH, PF_B8G8R8A8);
		if (Tex && Tex->GetPlatformData() && Tex->GetPlatformData()->Mips.Num() > 0)
		{
			Tex->SRGB = true;
			void* Data = Tex->GetPlatformData()->Mips[0].BulkData.Lock(LOCK_READ_WRITE);
			FMemory::Memcpy(Data, Prepared.AtlasRaw.GetData(), Prepared.AtlasRaw.Num());
			Tex->GetPlatformData()->Mips[0].BulkData.Unlock();
			Tex->UpdateResource();
			Texture.Reset(Tex);
		}
	}
	Impl->Loader.Dir = Prepared.AtlasDir;
	Impl->PreparedLoader.Tex = Texture.Get();
	const FString AtlasDirAnsi = Prepared.AtlasDir;
	TArray<uint8> AtlasCopy = Prepared.AtlasBytes;
	AtlasCopy.Add(0);
	Impl->Atlas = new spine::Atlas(reinterpret_cast<const char*>(AtlasCopy.GetData()), Prepared.AtlasBytes.Num(), TCHAR_TO_UTF8(*AtlasDirAnsi), &Impl->PreparedLoader, true);
	if (!Impl->Atlas) return false;
	TArray<uint8> SkelCopy = Prepared.SkelBytes;
	SkelCopy.Add(0);
	spine::SkeletonJson Json(Impl->Atlas);
	Impl->Data = Json.readSkeletonData(reinterpret_cast<const char*>(SkelCopy.GetData()));
	if (!Impl->Data)
	{
		UE_LOG(LogTemp, Warning, TEXT("CBJQ_LOGIN_SPINE json_failed skel=%s"), *Prepared.SkeletonPath);
		return false;
	}
	BoundsX = Impl->Data->getX();
	BoundsY = Impl->Data->getY();
	BoundsW = FMath::Max(1.f, Impl->Data->getWidth());
	BoundsH = FMath::Max(1.f, Impl->Data->getHeight());
	Impl->Skeleton = new spine::Skeleton(Impl->Data);
	Impl->Skeleton->setX(0.f);
	Impl->Skeleton->setY(0.f);
	Impl->StateData = new spine::AnimationStateData(Impl->Data);
	Impl->StateData->setDefaultMix(0.2f);
	Impl->State = new spine::AnimationState(Impl->StateData);
	const char* OpenName = nullptr;
	const char* StandName = nullptr;
	spine::Vector<spine::Animation*>& Anims = Impl->Data->getAnimations();
	for (size_t ai = 0; ai < Anims.size(); ++ai)
	{
		spine::Animation* Anim = Anims[ai];
		const FString N = UTF8_TO_TCHAR(Anim->getName().buffer());
		if (N.EndsWith(TEXT("_stand"))) StandName = Anim->getName().buffer();
		else if (N.EndsWith(TEXT("_open"))) OpenName = Anim->getName().buffer();
	}
	AnimationName.Reset();
	if (OpenName && StandName)
	{
		Impl->State->setAnimation(0, OpenName, false);
		Impl->State->addAnimation(0, StandName, true, 0.f);
		AnimationName = FString(UTF8_TO_TCHAR(OpenName)) + TEXT(" -> ") + UTF8_TO_TCHAR(StandName);
	}
	else if (StandName)
	{
		Impl->State->setAnimation(0, StandName, true);
		AnimationName = UTF8_TO_TCHAR(StandName);
	}
	else if (Anims.size() > 0)
	{
		spine::Animation* First = Anims[0];
		Impl->State->setAnimation(0, First, true);
		AnimationName = UTF8_TO_TCHAR(First->getName().buffer());
	}
	OpenAnimName = OpenName ? FString(UTF8_TO_TCHAR(OpenName)) : FString();
	StandAnimName = StandName ? FString(UTF8_TO_TCHAR(StandName)) : FString();
	Impl->State->update(0.f);
	Impl->State->apply(*Impl->Skeleton);
	Impl->Skeleton->updateWorldTransform();
	return true;
}

void FCBJQLoginSpineInstance::Restart()
{
	if (!Impl || !Impl->State || !Impl->Skeleton || !Impl->Data) return;
	Impl->State->clearTracks();
	if (!OpenAnimName.IsEmpty() && !StandAnimName.IsEmpty())
	{
		Impl->State->setAnimation(0, TCHAR_TO_UTF8(*OpenAnimName), false);
		Impl->State->addAnimation(0, TCHAR_TO_UTF8(*StandAnimName), true, 0.f);
	}
	else if (!StandAnimName.IsEmpty())
	{
		Impl->State->setAnimation(0, TCHAR_TO_UTF8(*StandAnimName), true);
	}
	else if (Impl->Data->getAnimations().size() > 0)
	{
		Impl->State->setAnimation(0, Impl->Data->getAnimations()[0], true);
	}
	Impl->State->update(0.f);
	Impl->State->apply(*Impl->Skeleton);
	Impl->Skeleton->updateWorldTransform();
}

void FCBJQLoginSpineInstance::Advance(float DeltaSeconds)
{
	if (!IsLoaded()) return;
	Impl->State->update(FMath::Clamp(DeltaSeconds, 0.f, 0.1f));
	Impl->State->apply(*Impl->Skeleton);
	Impl->Skeleton->updateWorldTransform();
}

void FCBJQLoginSpineInstance::AppendScreenVerts(const FGeometry& Geometry, float CanvasOriginX, float CanvasOriginY, float CanvasScale, float Zoom, float PanX, float PanY,
	TArray<FSlateVertex>& OutVerts, TArray<SlateIndex>& OutIndices) const
{
	if (!IsLoaded()) return;
	// Shared 2400x1080 virtual canvas: fit skeleton height to 1080, centre at canvas (1200,540), then apply cover transform.
	const float Scale = (1080.f / BoundsH) * Zoom;
	const float CX = BoundsX + BoundsW * 0.5f;
	const float CY = BoundsY + BoundsH * 0.5f;
	const float BaseX = 1200.f + PanX;
	const float BaseY = 540.f + PanY;
	auto ToLocal = [&](float X, float Y) -> FVector2f
	{
		const float CanvasX = BaseX + (X - CX) * Scale;
		const float CanvasY = BaseY - (Y - CY) * Scale;
		return FVector2f(CanvasOriginX + CanvasX * CanvasScale, CanvasOriginY + CanvasY * CanvasScale);
	};
	TArray<float> WorldVerts;
	spine::Vector<spine::Slot*>& DrawOrder = Impl->Skeleton->getDrawOrder();
	for (size_t di = 0; di < DrawOrder.size(); ++di)
	{
		spine::Slot* Slot = DrawOrder[di];
		if (!Slot) continue;
		spine::Attachment* Att = Slot->getAttachment();
		if (!Att) continue;
		const spine::Color& SC = Slot->getColor();
		if (Att->getRTTI().isExactly(spine::MeshAttachment::rtti))
		{
			spine::MeshAttachment* Mesh = static_cast<spine::MeshAttachment*>(Att);
			const int32 NumVerts = static_cast<int32>(Mesh->getWorldVerticesLength()) / 2;
			if (NumVerts <= 0) continue;
			WorldVerts.SetNumUninitialized(NumVerts * 2);
			Mesh->computeWorldVertices(*Slot, WorldVerts.GetData());
			spine::Vector<float>& UVs = Mesh->getUVs();
			spine::Vector<unsigned short>& Tris = Mesh->getTriangles();
			const spine::Color& AC = Mesh->getColor();
			const FLinearColor Col(SC.r * AC.r, SC.g * AC.g, SC.b * AC.b, SC.a * AC.a);
			const FColor FCol = Col.ToFColor(true);
			const int32 BaseIndex = OutVerts.Num();
			for (int32 i = 0; i < NumVerts; ++i)
			{
				const FVector2f L = ToLocal(WorldVerts[i * 2], WorldVerts[i * 2 + 1]);
				const FVector2D Abs = Geometry.LocalToAbsolute(FVector2D(L.X, L.Y));
				FSlateVertex V;
				FMemory::Memzero(V);
				V.Position = FVector2f(static_cast<float>(Abs.X), static_cast<float>(Abs.Y));
				const float U = (i * 2 + 1 < static_cast<int32>(UVs.size())) ? UVs[i * 2] : 0.f;
				const float Vv = (i * 2 + 1 < static_cast<int32>(UVs.size())) ? UVs[i * 2 + 1] : 0.f;
				V.TexCoords[0] = U;
				V.TexCoords[1] = Vv;
				V.TexCoords[2] = 1.f;
				V.TexCoords[3] = 1.f;
				V.Color = FCol;
				OutVerts.Add(V);
			}
			for (int32 t = 0; t + 2 < static_cast<int32>(Tris.size()); t += 3)
			{
				OutIndices.Add(static_cast<SlateIndex>(BaseIndex + Tris[t]));
				OutIndices.Add(static_cast<SlateIndex>(BaseIndex + Tris[t + 1]));
				OutIndices.Add(static_cast<SlateIndex>(BaseIndex + Tris[t + 2]));
			}
		}
		else if (Att->getRTTI().isExactly(spine::RegionAttachment::rtti))
		{
			spine::RegionAttachment* Reg = static_cast<spine::RegionAttachment*>(Att);
			float Wv[8];
			Reg->computeWorldVertices(Slot->getBone(), Wv, 0, 2);
			spine::Vector<float>& UVs = Reg->getUVs();
			const spine::Color& AC = Reg->getColor();
			const FLinearColor Col(SC.r * AC.r, SC.g * AC.g, SC.b * AC.b, SC.a * AC.a);
			const FColor FCol = Col.ToFColor(true);
			const int32 BaseIndex = OutVerts.Num();
			for (int32 i = 0; i < 4; ++i)
			{
				const FVector2f L = ToLocal(Wv[i * 2], Wv[i * 2 + 1]);
				const FVector2D Abs = Geometry.LocalToAbsolute(FVector2D(L.X, L.Y));
				FSlateVertex V;
				FMemory::Memzero(V);
				V.Position = FVector2f(static_cast<float>(Abs.X), static_cast<float>(Abs.Y));
				V.TexCoords[0] = UVs[i * 2];
				V.TexCoords[1] = UVs[i * 2 + 1];
				V.TexCoords[2] = 1.f;
				V.TexCoords[3] = 1.f;
				V.Color = FCol;
				OutVerts.Add(V);
			}
			const SlateIndex Tri[6] = { 0, 1, 2, 2, 3, 0 };
			for (int32 i = 0; i < 6; ++i) OutIndices.Add(static_cast<SlateIndex>(BaseIndex + Tri[i]));
		}
	}
}
