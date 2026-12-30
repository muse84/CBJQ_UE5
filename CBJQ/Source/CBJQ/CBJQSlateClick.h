#pragma once
#include "CoreMinimal.h"
#include "Framework/Application/SlateApplication.h"
#include "Input/Events.h"
#include "Widgets/SViewport.h"
#include "Engine/GameViewportClient.h"
#include "Engine/Engine.h"

/** Inject a synthetic left click at a viewport-local position through FSlateApplication (real Slate hit-test path). */
namespace CBJQSlateClick
{
	inline bool InjectViewportLocal(const FVector2D& LocalPos)
	{
		if (!GEngine || !GEngine->GameViewport) return false;
		TSharedPtr<SViewport> VP = GEngine->GameViewport->GetGameViewportWidget();
		if (!VP.IsValid()) return false;
		const FGeometry Geo = VP->GetCachedGeometry();
		const FVector2D Screen = Geo.LocalToAbsolute(LocalPos);
		FSlateApplication& App = FSlateApplication::Get();
		const FModifierKeysState Mods;
		TSet<FKey> None;
		App.ProcessMouseMoveEvent(FPointerEvent(0, Screen, Screen, None, EKeys::Invalid, 0.f, Mods));
		TSet<FKey> Down;
		Down.Add(EKeys::LeftMouseButton);
		App.ProcessMouseButtonDownEvent(nullptr, FPointerEvent(0, Screen, Screen, Down, EKeys::LeftMouseButton, 0.f, Mods));
		App.ProcessMouseButtonUpEvent(FPointerEvent(0, Screen, Screen, None, EKeys::LeftMouseButton, 0.f, Mods));
		return true;
	}
}
