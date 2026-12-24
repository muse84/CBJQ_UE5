# M3 技能时间轴 + 最小战斗闭环验证

日期：2026-12-24
范围：M3 在灰盒训练场上跑通「武器真实参数、射速/换弹、技能时间轴、MarkedRunning、掩体 T、三人切换与归属快照」，并用自动 soak 验证 900 世界秒。

## 交付内容

- 真实武器参数：`CBJQ/Content/CBJQ/Config/weapon_stats.json`
  - girl001：FireInterval 0.8 s、Magazine 6、Damage 22、Range 10000、Reload 1.5 s、FireSpeed 75。
  - girl002/girl007：FireInterval 0.0632 s、Magazine 40、Damage 22、Range 6000、Reload 1.8 s、FireSpeed 950。
  - 来源：`G:\cbjq_recon\ue5_rebuild_resource_pack\indexes\config_index.sqlite` 的 `item/templates/weapon.txt` + `item/weapon/grow.txt`（grow 4256 / 1256）。
  - `FireInterval/BulletNum/Range` 有表值；`Damage` 由 `Attack level1=22` 映射（推断）；`ReloadDuration` 由对应 `*_base_reloadstand` 动画时长推断；`ShotSpreadDeg=0.25`、`RecoilPitchPerShot=0.15` 是明确的 sandbox Placeholder，不冒充 `CV_ScatterAdd`/`DT_WeaponRecoilConfig` 原作值。
- 技能时间轴：`ACBJQOperativeCharacter` 成功施放后按 SkillInfo `MontageLength`（缺失则 `GetCastLockDuration`，JSON 已标 Placeholder）推进 `SkillTimeline`；`CastSuccess` 在时间轴结束发 `NotifyCastSuccess`，`MarkedRunning` 在结束发 `NotifyMarkedRunningFinished`（终结后 Marked 清零），`Begin` 不额外通知。
  - 安卡 `1001101` E：0.9667 s，真实 Montage 路径 `.../AM_girl001_skill01`，耗 NormalEnergy 4，3 充能，完成扣充能并起 CD。
  - 安卡 `1001301` Q：4.2333 s，`.../AM_girl001_skill03`，耗 CharacterEnergy 100，运行中 `Marked=1`，重放拒绝且不重复扣能量，结束后 `Marked=0`。
  - 安卡 `1001401` 支援：0.7808 s；真实 UE AnimMontage 资产未导出，C++ 用 SkillInfo 时间轴与真实路径字符串，不伪造动画资产。
  - girl002/girl007 的 montageLength 仍为 JSON Placeholder fallback（已标注）。
- 掩体：T（`OnBunkerInteract` → `ToggleCoverInternal`）向前 250 cm 找带 `CBJQCover` 标签的 Actor，命中后贴靠 `ImpactPoint+ImpactNormal*60`，瞄准时侧移探头 35 cm 并回位；再次 T 退出。仅灰盒遮挡，不等于完整原作掩体系统。
- 训练靶：`ACBJQTrainingTarget`（Cube，Health 100，记录 HitCount/LastHitSlot/LastHitCharacterId/LastDamage）。
- 三人切换/归属：`FireOnceForTest`、ApplyDamage、`RecordCastOwnership` 记录槽位/角色/Damage=22 快照；切换后 ownership 前缀不变、各槽弹药/能量保持。
- PIE 自动验证脚本：`Pipeline/ue/training_ground_verify.py` + `Pipeline/run_pie_training_ground.ps1`。

## 验证证据

报告：`Evidence/training_ground/report.json`
截图：`Evidence/training_ground/shots/training_ground_wide.png`（1280x720；4 掩体/4 靶/灰盒地板/girl001 真实服装材质；材质绑定修复后 30s 短跑真看通过；角色为 ACBJQOperativeCharacter 身体网格，不带头部脸 Actor）。

### 30 s smoke
`CBJQ_TRAIN_SOAK_SECONDS=30; Pipeline/run_pie_training_ground.ps1 -TimeoutSec 240` 通过：
- 前置流程全过：slot0 active/pawn0；girl001 两发命中（ammo 6→5→4，射速间隔拦截，换弹 4→6）；E 耗能 100→96 且 0.9667 s 后 CD 开始；Q 100→0、4.2333 s Marked 结束、重放拒绝；掩体进入/瞄准探头/回位/退出；切 girl002/girl007 命中与 ammo=40；切回 girl001 能量 96 保持。
- soak：shots 30 / hits 20 / misses 10 / switches 14 / timelineStarts 6 / finishes 6 / markedSeen 24 / markedCleared 4 / negEnergy 0 / badAmmo 0 / badOwnership 0。

### 900 世界秒 soak（验收）
`Pipeline/run_pie_training_ground.ps1 -TimeoutSec 300` 通过：`ok=true`、`elapsedSec=106.71`、`soakSecondsRequested=900`、`errors=[]`、`warnings=[]`、`failedChecks=0`。
- shots=1484, hits=892, misses=592
- switches=449, timelineStarts=166, timelineFinishes=166
- markedSeen=808, markedCleared=108
- maxNormalEnergy=340, maxCharacterEnergy=100
- negEnergy=0, badAmmo=0, ownershipChecks=1484, badOwnership=0
- samples=5400, worldSeconds=900.33
- 3 槽最终资源非负、ammo 在界、Marked=0、无残留 active timeline。

**Caveat**：900 秒是脚本内 `slomo 10` 加速后的逻辑世界时间自动 soak（墙钟约 107 秒），不是人工实时 15 分钟；也没有人手输入/真人视觉节奏验证。脚本循环包含自动切人、开火、换弹、E/Q、资源注入与断言。

## 已知不完整 / 未做

- 真实 UE AnimMontage 资产、完整技能伤害/陷阱/子弹字段、完整后坐/散布曲线表值未导出；当前是 SkillInfo 时间轴 + 真实路径映射，spread/recoil 是 Placeholder。
- 视觉上训练场角色只挂了身体网格，没有把 M2 的 face Actor/武器挂到 ACBJQOperativeCharacter；M2 的正脸/三人展示仍由 `showcase_team3_rig.py` 负责。
- 独立训练的 4 个灰盒掩体与 4 个靶不是正式关卡。
- 没有做实时 15 分钟手工试玩；没有 Behave/UMG/音频。

## 测试与编译

- `Pipeline/build_and_test_cpp.ps1 -ExpectedMinTests 16` 通过（16/16）。
- M3 改动待提交后由 git 记录 commit hash。
