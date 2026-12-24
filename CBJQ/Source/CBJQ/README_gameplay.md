# CBJQ 三人轮换 + 射击/技能原型

## 文件与数据

- `CBJQTypes.h/.cpp`：来源结构（`ECBJQVerification`: Verified/Inferred/Placeholder/AssumedCppDefault）、资源 Scope、CDType、技能定义与纯值语义运行时状态、可注入 `Now` 的 `CBJQSkillRules` 纯函数、武器占位参数与 JSON 覆盖接口、队伍纯状态核心 `FCBJQTeamStateCore`。
- `CBJQTeamCore.cpp`：9 行已核 `SkillInfo` 硬编码保底、Content JSON 加载器、资源路由/扣费、切槽保持 HP 与后台绝对时间 CD、BackSkill 索引接口。所有数值来自 `Game_Content_Blueprints_Ability_SkillInfo.json` 的 `exports[0].extra.Value`（该 JSON 中直接就是 RowMap 字典）。
- `CBJQTeamSubsystem.h/.cpp`：`UWorldSubsystem`，持有 `TeamState`、3 个槽位 Actor 池、Possess 与隐藏/碰撞/输入切换；`SwitchToSlot` 不改写槽位 HP/能量。已发射效果用 `FCBJQCastOwnership`（槽位、`CharacterId`、TeamId、伤害快照）记录，不依赖隐藏 Actor 指针。
- `CBJQOperativeCharacter.h/.cpp`：SpringArm(450，安卡已证)+Camera(90 为引擎默认/配置，不宣称原作)、3D `LineTraceMultiByChannel(ECC_Visibility)` 弹道与弹着点 debug draw、瞄准 FOV/臂长插值、换弹、临时闪避冲量、E/Q/数字键/Z/X/C 等输入转发；`SetOperativeMeshFromSoftPath` 外部指定模型，不硬编码三名角色 SkeletalMesh 路径，未加载模型时画调试胶囊不崩。
- 静态配置：`Content/CBJQ/Config/three_operator_skills.json`（UTF-8）。`UCBJQTeamSubsystem::Initialize` 先建硬编码保底，再尝试加载该 JSON 覆盖 9 行；加载失败保留硬编码并在日志/返回值说明。

## 已核规则如何落地

1. 数字 `One/Two/Three` 的 ActionMappings 名 `Switch_F/Switch_B/Switch_C` 映射内部槽 `0/1/2`（UI 文案“切换1/2/3号位队友”）。
2. 键位严格为：`Fire=LeftMouseButton`、`Aim=RightMouseButton`、`Dodge=SpaceBar`、`Jump=LeftControl`、`Rush=LeftShift`、`Reload=R`、`Skill2=E`（UI `TxtKeySkill1`）、`Skill3=Q`（`TxtKeySkill2`→`Skill3`→`SupperSkill`）；`Z/X/C=BackSkill1/2/3`，`Alt+One/Two/Three=BackSuperSkill1/2/3`（ini 中用 `bAlt=True`），`T/F/G/H/Escape` 对应交互/地图/UI/暂停。
3. `SupportSkillL/R` 原作 PC 键 `None` 且 `bAllowKeyboard=false`：不写 ini 绑定，Character 也不 BindAction；纯测试验证 `IsSupportKeyboardCastAllowed` 永远 false。`Z/X/C` 是 BackSkill 键，但原型默认 `bBindBackSkillKeysToSupportRows=false`，按下只走接口返回“未自动绑 Support 行”的明确原因，绝不偷放 Support 数据。显式打开该开关后首期也只执行 Support 行的状态/能量/CD 校验，QTE 切人仅广播 `OnBackSkillQTE` 回调。
4. BackSkill API 明确区分 `BackSkillIndex0To2`（BackSkill1/2/3 的 0/1/2）与 `TargetSlotIndex`（角色槽 0/1/2），两个独立参数不混用。
5. `CharacterEnergy` 固定 `TeamShared`，默认 0、上限 100；花费计算 `SpendAmount = Value<0 ? -Value : Value`，扣减为 `-SpendAmount`（`-100` 实测扣 100，不会负负得正）。`Health` Scope 默认 `CharacterSelf`（设计默认待实例确认）；`FightPower`、`NormalEnergy` 默认 `CharacterSelf`，来源字段均为 `unverified_cpp_default_assumed_self`，可改 `TeamShared`。
6. CDType 大小写不敏感支持 `Begin`（提交接受即计时）、`CastSuccess`（提交只扣充能/置待确认；`NotifyCastSuccess(Handle)` 才起 CD；取消默认不记正式 CD；切人取消不退已耗能量）、`MarkedRunning`（先建标记状态，`NotifyMarkedRunningFinished` 后才起 CD）。`1001301` 的 `CDTimes=100` **绝不**当 100 秒标记持续时间；标记未确认结束时返回 `bBlockedByMarkedRunning=true` 与原因。`bSandboxIgnoreMarkedRunning` 默认 false，仅供沙盒调试显式忽略。1007401 原表 `CDType=End` 未在首期三种已证语义中，安全映射 `Unknown` 并拒绝盲放。
7. 充能恢复只对 `MaxChargeTimes>1` 按 `CDTimes` 逐次恢复，存绝对 `ReadyWorldTime`，后台槽无需 Tick 不丢 CD。`bCanMove=true`（如 1001101）只用 `ShortCastLockDuration`（0.25s 沙盒短锁）而不用 CD 锁移动；`bCanMove=false` 的动作锁与 CD 分开，1001301 默认 `MontageLength=4.2333s`。

## 9 行技能核对摘要

| 槽 | 类别 | SkillId | CDTimes（已导出值） | CDType | Cost（负=扣） | 其他 |
|---|---|---|---|---|---|---|
| 0 | normal | 1001101 轮回剃刀 | [4,3.8,3.6,3.4,3.2,3.0] | CastSuccess | NormalEnergy [-4..-3] 分级 | MaxCharge=3, ChargeChangeable=true, bCanMove=true |
| 0 | burst | 1001301 月夜观众生 | [100]（不作标记时长） | MarkedRunning | CharacterEnergy -100 | bApplyTeam=true, MaxCharge=1, bCanMove=false, 蒙太奇4.2333s |
| 0 | support数据 | 1001401 | [25] | Begin | NormalEnergy -25 | 不自动绑键盘 |
| 1 | normal | 1002201 渡鸦指令 | [25] `level1_verified_only` | Begin | NormalEnergy -30 | bCanMove=true |
| 1 | burst | 1002301 于九夜狂风倒悬 | [30] `level1_verified_only` | MarkedRunning | CharacterEnergy -60 | bCanMove=false |
| 1 | support数据 | 1002401 永恒之枪 | [30,27,24,22,20] | Begin | NormalEnergy -35 | 不自动绑键盘 |
| 2 | normal | 1007201 防御心理 | [15] `level1_verified_only` | CastSuccess | NormalEnergy -20 | bCanMove=true |
| 2 | burst | 1007301 整齐又空虚的白昼 | [10] `level1_verified_only` | MarkedRunning | CharacterEnergy -80 | bCanMove=false |
| 2 | support数据 | 1007401 黑暗蔓延 | [25]（因CDType未知不使用） | End→Unknown | NormalEnergy -30 | 默认安全拒放 |

## 未确认/临时占位项清单（禁止当原作已证值）

- **武器**：`DefaultGame.ini` 中 ScatterSigma 不等于射速，`AutoReloadDelayTime` 不是总换弹，`PreFireTime=0.04` 不是 FireInterval。`FCBJQWeaponSpec` 的 `FireInterval=0.12`、`ReloadDuration=1.8`、`MagazineSize=24` 全部标 `placeholder_provenance="sandbox_placeholder"`。可用 `OverrideWeaponSpec` 或 `ImportWeaponOverrideJson` 导入实测/SkillInfo 导出 JSON 覆盖。
- **移动/相机**：移动速度 600/900、瞄准 FOV 65、瞄准臂长 300、闪避冲量 1200 都是 `sandbox_placeholder`；FOV 90 是引擎默认配置值，非原作已证。翻滚目前是临时 `LaunchCharacter` 冲量，不是原作翻滚技能链；FightPower -50 来自候选证据默认可配置，能量耗尽拒绝。
- **资源 AttachType**：只有 `CharacterEnergy/Max` 在资产中序列化为 Team 且上限100/默认0已证；Health/FightPower/NormalEnergy 资产里 null 只代表未序列化，不代表 C++ 默认值已证。`NormalEnergyMax=100` 也是占位。
- **切人打断与后台技能**：`bSwitchCancelsActiveCast=false`（assumption，原规则未确认）；设为 true 时显式 `CancelActiveCast`，不退已耗能量，Begin 已起 CD 保持、CastSuccess 取消不起 CD、MarkedRunning 取消按结束标记处理。BackSkill 到 Support 行的对应关系与 QTE 切人细节待原作规则补齐。
- **输入重建 provenance**：Saved 非手柄 `AxisMappings` 中 WASD/MouseXY 为 0（原 C++ 绑定），因此 ini 里我们补的 `MoveForward/MoveRight/Turn/LookUp` 明确注释 `provenance=rebuild_binding`，不是原作原生 axis。Character 使用传统 `BindAction/BindAxis`（DefaultInputComponentClass 为 EnhancedInputComponent 时仍走 `UInputComponent` 绑定接口；未启动引擎验证运行时行为）。

## 如何编译与运行自动化测试

本次按约束未启动 UE、未执行 Build.bat。待 MSVC 安装完成后：

1. 用 UE5.9 的 `Build.bat CBJQEditor Win64 Development -Project="G:\CBJQ_UE5\CBJQ\CBJQ.uproject"` 编译（不要改 `.uproject` 加插件）。
2. 打开编辑器后在 **Tools → Session Frontend → Automation** 搜索 `CBJQ.`，全选运行；或在编辑器命令行/控制台执行：
   - `Automation RunTests CBJQ.`
3. 测试共 16 个 `IMPLEMENT_SIMPLE_AUTOMATION_TEST`（Flag `EditorContext | EngineFilter`），全部调用纯 `FCBJQTeamStateCore` / `CBJQSkillRules` 并传 `double Now`，不 Spawn 世界、不依赖 GameInstance。覆盖：键位到槽映射、3槽隔离、切人HP保持+后台CD流逝、CharacterEnergy共享-100、3充能第4拒、逐个回充不超Max、CastSuccess通知才计时、取消不进CastSuccess CD、MarkedRunning不拿100当标记秒数+句柄/结束后CD+沙盒开关、负cost不反加、CDType大小写与Unknown拒放、切人ownership快照不变、Support键不误放、BackSkill索引与槽位区分、9行关键字段、Scope可切换路由。

## 已知后续编译注意点

- 源码以 UTF-8 保存（含中文 `TEXT(...)` 字面量），UE5 工具链默认 `/utf-8` 可处理。
- 运行测试不依赖地图或模型资产；要在 PIE 里看三人轮换，需要在开局对 `UCBJQTeamSubsystem` 调 `SpawnAndBindSlotActors` 并调用一次 `SwitchToSlot(0, Reason)` 让 PlayerController Possess 槽0。
