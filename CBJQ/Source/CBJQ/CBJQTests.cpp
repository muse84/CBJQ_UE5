#include "CoreMinimal.h"
#include "Misc/AutomationTest.h"
#include "CBJQTypes.h"
#include "CBJQMission.h"
#include "CBJQEnemy.h"
#include "CBJQCharacterLife.h"
#include "CBJQFaceExpr.h"
#include "CBJQBodyAnim.h"
#include "CBJQEyeV3.h"
#include "CBJQAnimBlend.h"
#include "CBJQCharacterSkin.h"
#include "CBJQCharacterUnit.h"
#include "CBJQHouse.h"
#include "CBJQSkillAnim.h"
#include "CBJQLoginFlow.h"
#include "CBJQMainMenu.h"

#if WITH_DEV_AUTOMATION_TESTS

#define CBJQ_SIMPLE_TEST(ClassName, PrettyName) \
	IMPLEMENT_SIMPLE_AUTOMATION_TEST(ClassName, PrettyName, EAutomationTestFlags::EditorContext | EAutomationTestFlags::EngineFilter) \
	bool ClassName::RunTest(const FString& Parameters)

CBJQ_SIMPLE_TEST(FCBJQSwitchMappingTest, "CBJQ.Team.SwitchActionMapsToSlot0_1_2")
{
	TestEqual(TEXT("Switch_F=One->slot0"), FCBJQTeamStateCore::MapSwitchActionToSlot(TEXT("Switch_F")), 0);
	TestEqual(TEXT("Switch_B=Two->slot1"), FCBJQTeamStateCore::MapSwitchActionToSlot(TEXT("Switch_B")), 1);
	TestEqual(TEXT("Switch_C=Three->slot2"), FCBJQTeamStateCore::MapSwitchActionToSlot(TEXT("Switch_C")), 2);
	TestEqual(TEXT("未知动作不映射"), FCBJQTeamStateCore::MapSwitchActionToSlot(TEXT("Skill2")), INDEX_NONE);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQInitialSlotIsolationTest, "CBJQ.Team.InitialThreeSlotsAreIsolated")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam(false);
	TestEqual(TEXT("3槽(NoFourthSlot模式)"), Core.Slots.Num(), 3);
	TestEqual(TEXT("槽0 girl001"), Core.Slots[0].CharacterId, FString(TEXT("girl001")));
	TestEqual(TEXT("槽1 girl002"), Core.Slots[1].CharacterId, FString(TEXT("girl002")));
	TestEqual(TEXT("槽2 girl007"), Core.Slots[2].CharacterId, FString(TEXT("girl007")));
	Core.Slots[0].HP = 41.f; Core.Slots[0].NormalEnergy = 12.f;
	TestEqual(TEXT("槽1HP不受影响"), Core.Slots[1].HP, 100.f);
	TestEqual(TEXT("槽2HP不受影响"), Core.Slots[2].HP, 100.f);
	TestEqual(TEXT("槽1NormalEnergy不受影响"), Core.Slots[1].NormalEnergy, 0.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSwitchPreservesStateAndBackgroundCDTest, "CBJQ.Team.SwitchPreservesHPAndBackgroundCDClockRuns")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	Core.Slots[0].HP = 63.f; Core.Slots[0].NormalEnergy = 48.f;
	FString Reason;
	TestTrue(TEXT("切到1"), Core.SwitchToSlot(1, TEXT("测试"), 1.0, Reason));
	TestTrue(TEXT("再切回0"), Core.SwitchToSlot(0, TEXT("测试"), 2.0, Reason));
	TestEqual(TEXT("HP保持"), Core.Slots[0].HP, 63.f);
	TestEqual(TEXT("NormalEnergy保持"), Core.Slots[0].NormalEnergy, 48.f);
	// girl002 1002201 CDType=Begin CD=25，切到后台后ReadyWorldTime仍是绝对时间，不靠Tick。
	Core.Slots[1].NormalEnergy = 100.f;
	const FCBJQSkillCastResult R = Core.CastSkill(1, ECBJQSkillSlotKind::Normal, 1, 10.0, 101);
	TestTrue(TEXT("后台/切人施放Begin技成功"), R.bSuccess);
	Core.SwitchToSlot(0, TEXT("离场"), 11.0, Reason);
	CBJQSkillRules::Advance(Core.Slots[1].NormalSkill, Core.Slots[1].NormalRuntime, 35.0);
	TestTrue(TEXT("World=35时绝对CD已自然走完"), Core.Slots[1].NormalRuntime.ReadyWorldTime < 0.0);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSharedCharacterEnergyDeductTest, "CBJQ.Resource.CharacterEnergyMinus100IsSharedDeduction")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	Core.SharedCharacterEnergy = 100.f;
	const FCBJQSkillCastResult R = Core.CastSkill(0, ECBJQSkillSlotKind::Burst, 1, 1.0, 201);
	TestTrue(TEXT("满共享能量放1001301成功"), R.bSuccess);
	TestEqual(TEXT("扣100后全队共享为0而非200"), Core.SharedCharacterEnergy, 0.f);
	TestEqual(TEXT("切到槽1看到的共享能量也是0"), Core.GetResource(1, ECBJQResourceKind::CharacterEnergy), 0.f);
	TestEqual(TEXT("槽0自身NormalEnergy未被误扣"), Core.Slots[0].NormalEnergy, 0.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQThreeChargesFourthRejectedTest, "CBJQ.Skill.Charge3AllowsThreeThenRejectsFourth")
{
	FCBJQSkillDef Def = BuildDefaultCBJQSkillDefs()[0]; // 1001101 MaxCharge=3 CD4 CastSuccess
	FCBJQSkillRuntimeState S; S.InitializeFromDef(Def);
	double Now = 0.0;
	for (int32 i = 1; i <= 3; ++i)
	{
		FString Reason;
		TestTrue(FString::Printf(TEXT("第%d次可放"), i), CBJQSkillRules::CanCast(Def, S, Now, false, Reason));
		CBJQSkillRules::CommitCast(Def, S, Now, 300 + i);
		TestTrue(TEXT("模拟动作完成"), CBJQSkillRules::NotifyCastSuccess(Def, S, 300 + i, Now + 0.05, Reason));
		Now += 0.3; // 只越过0.25短锁，不越过4秒CD
	}
	TestEqual(TEXT("3次后Charges=0"), S.Charges, 0);
	FString FourthReason;
	TestFalse(TEXT("第4次拒绝"), CBJQSkillRules::CanCast(Def, S, Now, false, FourthReason));
	TestTrue(TEXT("原因说明充能不足"), FourthReason.Contains(TEXT("充能不足")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQChargeRecoveryOneByOneTest, "CBJQ.Skill.ChargesRecoverOneByOneAndCapAtMax")
{
	FCBJQSkillDef Def = BuildDefaultCBJQSkillDefs()[0];
	FCBJQSkillRuntimeState S; S.InitializeFromDef(Def);
	FString R;
	CBJQSkillRules::CommitCast(Def, S, 0.0, 1); CBJQSkillRules::NotifyCastSuccess(Def, S, 1, 0.0, R);
	CBJQSkillRules::CommitCast(Def, S, 0.3, 2); CBJQSkillRules::NotifyCastSuccess(Def, S, 2, 0.3, R);
	CBJQSkillRules::CommitCast(Def, S, 0.6, 3); CBJQSkillRules::NotifyCastSuccess(Def, S, 3, 0.6, R);
	TestEqual(TEXT("三次后0充能"), S.Charges, 0);
	CBJQSkillRules::Advance(Def, S, 3.99); TestEqual(TEXT("3.99秒未回第1层"), S.Charges, 0);
	CBJQSkillRules::Advance(Def, S, 4.0); TestEqual(TEXT("4秒回第1层"), S.Charges, 1);
	CBJQSkillRules::Advance(Def, S, 8.0); TestEqual(TEXT("8秒回第2层"), S.Charges, 2);
	CBJQSkillRules::Advance(Def, S, 12.0); TestEqual(TEXT("12秒回满3层"), S.Charges, 3);
	CBJQSkillRules::Advance(Def, S, 100.0); TestEqual(TEXT("满充能永不超Max"), S.Charges, 3);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQCastSuccessTimingTest, "CBJQ.Skill.CastSuccessStartsOnlyOnNotifySuccess")
{
	FCBJQSkillDef Def = BuildDefaultCBJQSkillDefs()[0]; Def.MaxChargeTimes = 1; Def.CDTimes = {4.0};
	FCBJQSkillRuntimeState S; S.InitializeFromDef(Def);
	FString Reason;
	CBJQSkillRules::CommitCast(Def, S, 10.0, 77);
	TestTrue(TEXT("提交后仍在等成功，不进入正式CD"), S.bAwaitingCastSuccess);
	TestEqual(TEXT("提交时ReadyWorldTime未按CD设置"), S.ReadyWorldTime, -1.0);
	CBJQSkillRules::Advance(Def, S, 20.0);
	TestFalse(TEXT("未通知成功，10秒后也不能当CD完成"), CBJQSkillRules::CanCast(Def, S, 20.0, false, Reason));
	TestTrue(TEXT("原因是施放中而非冷却"), Reason.Contains(TEXT("施放中")));
	TestTrue(TEXT("通知CastSuccess"), CBJQSkillRules::NotifyCastSuccess(Def, S, 77, 22.0, Reason));
	TestEqual(TEXT("CD从22秒成功时刻起算到26秒"), S.ReadyWorldTime, 26.0);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQCancelledCastTest, "CBJQ.Skill.CancelDoesNotEnterCastSuccessCooldown")
{
	FCBJQSkillDef Def = BuildDefaultCBJQSkillDefs()[0]; Def.MaxChargeTimes = 1;
	FCBJQSkillRuntimeState S; S.InitializeFromDef(Def);
	FString Reason;
	CBJQSkillRules::CommitCast(Def, S, 5.0, 88);
	TestTrue(TEXT("中断成功"), CBJQSkillRules::NotifyCastInterrupted(Def, S, 88, 6.0, true, &Reason));
	TestFalse(TEXT("清掉待成功标志"), S.bAwaitingCastSuccess);
	TestEqual(TEXT("未进入正式CD"), S.ReadyWorldTime, -1.0);
	TestTrue(TEXT("动作取消后可重新放"), CBJQSkillRules::CanCast(Def, S, 6.1, false, Reason));
	// 切人取消配置路径同样不退已耗能量（此处只验CD语义）。
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQMarkedRunningTest, "CBJQ.Skill.MarkedRunningNeverUses100AsRunningSeconds")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	Core.SharedCharacterEnergy = 100.f;
	const FCBJQSkillCastResult First = Core.CastSkill(0, ECBJQSkillSlotKind::Burst, 1, 1000.0, 555);
	TestTrue(TEXT("首次爆发提交成功并创建MarkedRunning"), First.bSuccess);
	TestTrue(TEXT("标记为运行中"), Core.Slots[0].BurstRuntime.bMarkedRunning);
	TestEqual(TEXT("标记期间CD未开始"), Core.Slots[0].BurstRuntime.ReadyWorldTime, -1.0);

	Core.SharedCharacterEnergy = 100.f; // 排除能量不足干扰
	FCBJQSkillCastResult After100s = Core.CastSkill(0, ECBJQSkillSlotKind::Burst, 1, 1100.0, 556);
	TestFalse(TEXT("过100秒但标记未结束仍拒绝"), After100s.bSuccess);
	TestTrue(TEXT("明确返回bBlockedByMarkedRunning=true"), After100s.bBlockedByMarkedRunning);
	TestTrue(TEXT("原因提到MarkedRunning"), After100s.Reason.Contains(TEXT("MarkedRunning")));

	FString Reason;
	TestFalse(TEXT("错误句柄不能结束标记"), Core.NotifyMarkedRunningFinished(0, ECBJQSkillSlotKind::Burst, 999, 1150.0, Reason));
	TestTrue(TEXT("正确通知结束标记"), Core.NotifyMarkedRunningFinished(0, ECBJQSkillSlotKind::Burst, 555, 1200.0, Reason));
	TestFalse(TEXT("标记结束后才进入CD，1299仍冷却"), Core.CastSkill(0, ECBJQSkillSlotKind::Burst, 1, 1299.0, 557).bSuccess);
	Core.SharedCharacterEnergy = 100.f;
	TestTrue(TEXT("结束时刻1200+表CD100=1300后可再次施放"), Core.CastSkill(0, ECBJQSkillSlotKind::Burst, 1, 1300.0, 558).bSuccess);
	Core.SharedCharacterEnergy = 100.f;
	TestFalse(TEXT("新标记即使表值100又过100也不结束"), Core.CastSkill(0, ECBJQSkillSlotKind::Burst, 1, 1400.0, 559).bSuccess);

	// 沙盒调试开关默认false；显式打开才忽略标记。
	Core.bSandboxIgnoreMarkedRunning = true;
	Core.SharedCharacterEnergy = 100.f;
	TestTrue(TEXT("显式沙盒开关可忽略标记调试"), Core.CastSkill(0, ECBJQSkillSlotKind::Burst, 1, 1401.0, 560).bSuccess);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQNegativeCostTest, "CBJQ.Resource.NegativeSkillCostNeverAddsEnergy")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	Core.Slots[0].NormalEnergy = 50.f;
	FCBJQSkillCost C; C.ResourceKind = ECBJQResourceKind::NormalEnergy; C.Value = -30.f;
	FString Reason;
	TestTrue(TEXT("-30扣30"), Core.TrySpendSkillCost(0, C, -30.f, Reason));
	TestEqual(TEXT("50变20而不是80"), Core.Slots[0].NormalEnergy, 20.f);
	TestFalse(TEXT("再扣40能量不足拒绝"), Core.TrySpendSkillCost(0, C, -40.f, Reason));
	TestEqual(TEXT("失败不改数值"), Core.Slots[0].NormalEnergy, 20.f);
	TestTrue(TEXT("正数配置cost=10也按扣10解释"), Core.TrySpendSkillCost(0, C, 10.f, Reason));
	TestEqual(TEXT("剩10"), Core.Slots[0].NormalEnergy, 10.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQCDTypeMappingTest, "CBJQ.Skill.CDTypeCaseInsensitiveAndUnknownSafe")
{
	TestTrue(TEXT("小写begin"), ParseCBJQCDType(TEXT("ecdtype::begin")) == ECBJQCDType::Begin);
	TestTrue(TEXT("混合Begin"), ParseCBJQCDType(TEXT("BEGIN")) == ECBJQCDType::Begin);
	TestTrue(TEXT("CastSuccess大小写"), ParseCBJQCDType(TEXT("castSUCCESS")) == ECBJQCDType::CastSuccess);
	TestTrue(TEXT("MarkedRunning"), ParseCBJQCDType(TEXT("ECDTYPE::MARKEDRUNNING")) == ECBJQCDType::MarkedRunning);
	TestTrue(TEXT("End未实现安全Unknown"), ParseCBJQCDType(TEXT("ECDType::End")) == ECBJQCDType::Unknown);
	TestTrue(TEXT("未知串Unknown"), ParseCBJQCDType(TEXT("SomethingElse")) == ECBJQCDType::Unknown);

	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	Core.Slots[0].SupportSkill = BuildDefaultCBJQSkillDefs()[8]; // 1007401 ECDType::End
	Core.Slots[0].NormalEnergy = 100.f;
	const FCBJQSkillCastResult R = Core.CastSkill(0, ECBJQSkillSlotKind::Support, 1, 0.0, 77);
	TestFalse(TEXT("Unknown CDType禁止盲放"), R.bSuccess);
	TestTrue(TEXT("返回明确CDType原因"), R.Reason.Contains(TEXT("CDType")));
	TestEqual(TEXT("拒绝前不扣能量"), Core.Slots[0].NormalEnergy, 100.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQOwnershipSnapshotTest, "CBJQ.Team.CastOwnershipSnapshotSurvivesSwitch")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	FCBJQCastOwnership Own; Own.OperatorSlotIndex = 0; Own.CharacterId = TEXT("girl001"); Own.TeamId = 7; Own.DamageSnapshot = 25.f;
	Core.SpawnedOwnerships.Add(Own);
	FString Reason;
	Core.SwitchToSlot(1, TEXT("切换后角色隐藏"), 10.0, Reason);
	Core.Slots[0].HP = 10.f;
	TestEqual(TEXT("所有权槽位不变"), Core.SpawnedOwnerships[0].OperatorSlotIndex, 0);
	TestEqual(TEXT("所有权CharacterId不变"), Core.SpawnedOwnerships[0].CharacterId, FString(TEXT("girl001")));
	TestEqual(TEXT("伤害快照不随Actor状态改变"), Core.SpawnedOwnerships[0].DamageSnapshot, 25.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQUnboundSupportKeyTest, "CBJQ.Input.UnimplementedSupportKeysCannotCast")
{
	TestFalse(TEXT("SupportSkillL键盘禁放"), FCBJQTeamStateCore::IsSupportKeyboardCastAllowed(TEXT("SupportSkillL")));
	TestFalse(TEXT("SupportSkillR键盘禁放"), FCBJQTeamStateCore::IsSupportKeyboardCastAllowed(TEXT("SupportSkillR")));
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	Core.Slots[0].NormalEnergy = 50.f;
	FCBJQSkillCastResult R; FString Reason;
	TestFalse(TEXT("默认不把BackSkill键盘偷绑到Support行"), Core.TryCastBackSkillAtIndex(0, 0, 1.0, false, R, Reason));
	TestEqual(TEXT("未偷扣Support能量"), Core.Slots[0].NormalEnergy, 50.f);
	TestTrue(TEXT("给出未绑定原因"), Reason.Contains(TEXT("未自动绑键盘")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQBackSkillIndexVsSlotTest, "CBJQ.BackSkill.KeyIndexIsDistinctFromSlotIndex")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	FCBJQSkillCastResult R; FString Reason;
	TestFalse(TEXT("BackSkillIndex只接受0..2"), Core.TryCastBackSkillAtIndex(3, 0, 1.0, true, R, Reason));
	Core.Slots[0].NormalEnergy = 50.f; Core.Slots[1].NormalEnergy = 50.f;
	// BackSkillIndex=0 与 TargetSlotIndex=1 分开传：扣槽1能量而非槽0。
	TestTrue(TEXT("显式启用状态/CD验证后可执行"), Core.TryCastBackSkillAtIndex(0, 1, 1.0, true, R, Reason));
	TestEqual(TEXT("槽0未扣"), Core.Slots[0].NormalEnergy, 50.f);
	TestEqual(TEXT("槽1按girl002 Support(1002401)扣NormalEnergy35剩15"), Core.Slots[1].NormalEnergy, 15.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQVerifiedSkillTableValuesTest, "CBJQ.Data.VerifiedNineSkillCostsAndProvenance")
{
	const TArray<FCBJQSkillDef> D = BuildDefaultCBJQSkillDefs();
	TestEqual(TEXT("共9行"), D.Num(), 9);
	TestEqual(TEXT("1002301消耗CharacterEnergy -60"), D[4].GetCostValue(1), -60.f);
	TestTrue(TEXT("1002301也是MarkedRunning"), D[4].CDType == ECBJQCDType::MarkedRunning);
	TestEqual(TEXT("1007301消耗-80"), D[7].GetCostValue(1), -80.f);
	TestEqual(TEXT("1002401 CD数组首值30"), D[5].CDTimes[0], 30.0);
	TestEqual(TEXT("level1 provenance明确"), D[3].LevelProvenanceNote, FString(TEXT("level1_verified_only")));
	TestEqual(TEXT("安卡爆发蒙太奇长4.2333与CD分开"), D[1].MontageLength, 4.2333);
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	TestEqual(TEXT("FightPower/NormalEnergy scope来源标记"), Core.Slots[0].NormalEnergyScopeProvenance, FString(TEXT("unverified_cpp_default_assumed_self")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQResourceScopePolicyTest, "CBJQ.Resource.ConfigurableScopeAndCharacterEnergyFixedTeam")
{
	FCBJQTeamStateCore Core; Core.InitializeDefaultTeam();
	TestEqual(TEXT("CharacterEnergy共享上限固定100"), Core.GetMaxResource(0, ECBJQResourceKind::CharacterEnergy), 100.f);
	Core.SharedCharacterEnergy = 80.f;
	FString Reason;
	Core.SpendResource(1, ECBJQResourceKind::CharacterEnergy, 10.f, Reason);
	TestEqual(TEXT("任意槽花CharacterEnergy都扣共享池"), Core.GetResource(0, ECBJQResourceKind::CharacterEnergy), 70.f);
	TestEqual(TEXT("NormalEnergy默认Self"), (int32)Core.Slots[0].NormalEnergyScope, (int32)ECBJQResourceScope::CharacterSelf);
	TestEqual(TEXT("来源字符串按规范"), Core.Slots[0].FightPowerScopeProvenance, FString(TEXT("unverified_cpp_default_assumed_self")));
	Core.Slots[0].NormalEnergy = 20.f; Core.Slots[1].NormalEnergy = 40.f;
	Core.Slots[0].NormalEnergyScope = ECBJQResourceScope::TeamShared;
	Core.Slots[1].NormalEnergyScope = ECBJQResourceScope::TeamShared;
	Core.ApplyResourceDelta(0, ECBJQResourceKind::NormalEnergy, 5.f, Reason);
	TestEqual(TEXT("切TeamShared后两槽路由到共享NormalEnergy"), Core.GetResource(1, ECBJQResourceKind::NormalEnergy), Core.SharedNormalEnergy);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM5MissionPacingTest, "CBJQ.M5.Mission.WavePacingAndBossGate")
{
	FCBJQMissionRules M; M.Start();
	TestTrue(TEXT("开局可刷第一波"), M.ShouldSpawnWave(0, 0.f));
	TestFalse(TEXT("同帧不重复刷"), M.ShouldSpawnWave(0, 0.f));
	TestFalse(TEXT("存活达上限不刷"), M.ShouldSpawnWave(6, 8.f));
	M.Tick(539.f, 1);
	TestFalse(TEXT("540s前无Boss"), M.bBossSpawned);
	M.Tick(1.5f, 1);
	TestTrue(TEXT("540s后Boss已触发"), M.bBossSpawned);
	TestFalse(TEXT("Boss未死不清关"), M.IsCleared());
	M.NotifyBossDead();
	M.Tick(60.f, 1);
	TestFalse(TEXT("仍有小怪不清关"), M.IsCleared());
	M.Tick(0.1f, 0);
	TestTrue(TEXT("时间到+Boss死+清场=通关"), M.IsCleared());
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM5EnemyShieldTest, "CBJQ.M5.Enemy.ShieldAbsorbsThenHealth")
{
	float Health = 260.f, Shield = 120.f;
	const float A0 = FCBJQEnemyRules::ApplyDamage(Health, Shield, 50.f);
	TestEqual(TEXT("护盾吸收时健康不掉"), Health, 260.f);
	TestEqual(TEXT("护盾剩70"), Shield, 70.f);
	TestEqual(TEXT("Applied只算健康损失"), A0, 0.f);
	const float A1 = FCBJQEnemyRules::ApplyDamage(Health, Shield, 100.f);
	TestEqual(TEXT("破盾后溢出50"), Shield, 0.f);
	TestEqual(TEXT("健康230"), Health, 230.f);
	TestEqual(TEXT("第二击健康损失30"), A1, 30.f);
	FCBJQEnemyRules::ApplyDamage(Health, Shield, 999.f);
	TestEqual(TEXT("健康归零"), Health, 0.f);
	TestEqual(TEXT("死亡后不重复扣"), FCBJQEnemyRules::ApplyDamage(Health, Shield, 10.f), 0.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM5EnemyProfilesTest, "CBJQ.M5.Enemy.TypeProfilesDistinct")
{
	const FCBJQEnemyRules R = FCBJQEnemyRules::Get(ECBJQEnemyType::Ranged);
	const FCBJQEnemyRules M = FCBJQEnemyRules::Get(ECBJQEnemyType::Melee);
	const FCBJQEnemyRules E = FCBJQEnemyRules::Get(ECBJQEnemyType::ShieldElite);
	TestTrue(TEXT("远程射程最远"), R.AttackRange > M.AttackRange && R.AttackRange > E.AttackRange);
	TestTrue(TEXT("近战速度最快"), M.MoveSpeed > R.MoveSpeed && M.MoveSpeed > E.MoveSpeed);
	TestTrue(TEXT("精英有护盾且标记"), E.MaxShield > 0.f && E.bIsElite && R.MaxShield <= 0.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM5MissionFailTest, "CBJQ.M5.Mission.FailureIsTerminal")
{
	FCBJQMissionRules M; M.Start();
	M.Fail();
	TestTrue(TEXT("失败态"), M.IsFailed());
	TestFalse(TEXT("失败后不再推进波次"), M.ShouldSpawnWave(0, 100.f));
	M.Tick(700.f, 0);
	M.NotifyBossDead();
	TestFalse(TEXT("失败后不会变通关"), M.IsCleared());
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6DemoPacingTest, "CBJQ.M6.Mission.ConfigureOverridesPacing")
{
	FCBJQMissionRules M; M.Start();
	M.Configure(180.f, 120.f, 5.f, 4);
	TestTrue(TEXT("slice first wave ready"), M.ShouldSpawnWave(0, 0.f));
	TestFalse(TEXT("maxAlive override enforced"), M.ShouldSpawnWave(4, 10.f));
	M.Tick(119.f, 0);
	TestFalse(TEXT("boss not before 120s"), M.bBossSpawned);
	M.Tick(1.f, 0);
	TestTrue(TEXT("boss spawned at 120s"), M.bBossSpawned);
	M.NotifyBossDead();
	M.Tick(60.f, 0);
	TestTrue(TEXT("cleared at 180s after boss and no alive enemies"), M.IsCleared());
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6CharacterIdlePoseTest, "CBJQ.M6.Character.IdlePose")
{
	using namespace CBJQCharacterLife;
	for (int32 Slot = 0; Slot < 3; ++Slot)
	{
		const FIdlePose P0 = EvaluateIdle(0.f, Slot);
		TestTrue(TEXT("idle t=0 is exactly neutral"), P0.IsNearlyZero());
	}
	const FIdlePose P0 = EvaluateIdle(0.85f, 0);
	const FIdlePose P1 = EvaluateIdle(0.85f, 1);
	const FIdlePose P2 = EvaluateIdle(0.85f, 2);
	TestTrue(TEXT("breathing reaches expected amplitude"), FMath::Abs(P0.Breath) > 0.5f);
	TestTrue(TEXT("slots use different periods (not synchronised)"), FMath::Abs(P0.Breath - P1.Breath) > 0.01f || FMath::Abs(P0.Sway - P1.Sway) > 0.01f);
	TestTrue(TEXT("slot 2 differs from slot 0"), FMath::Abs(P2.Breath - P0.Breath) > 0.01f || FMath::Abs(P2.Sway - P0.Sway) > 0.01f);
	TestTrue(TEXT("spine pitch stays under 1 degree"), FMath::Abs(P0.SpinePitchDeg) <= 0.56f && FMath::Abs(P0.ChestPitchDeg) <= 0.36f);
	TestTrue(TEXT("weight shift stays sub-centimetre"), FMath::Abs(P0.SwayCm) <= 0.66f && FMath::Abs(P0.BreathCm) <= 0.16f);
	// Blink schedule: deterministic intervals in [3,6), 90ms close, no overlap between slots.
	for (int32 Slot = 0; Slot < 3; ++Slot)
	{
		float Prev = -1.f;
		for (int32 i = 0; i < 8; ++i)
		{
			const float Iv = BlinkInterval(Slot, i);
			TestTrue(TEXT("blink interval within 3-6s"), Iv >= BlinkMinInterval && Iv < BlinkMaxInterval);
			if (Prev > 0.f) TestTrue(TEXT("consecutive intervals vary"), FMath::Abs(Iv - Prev) > 0.005f);
			Prev = Iv;
		}
	}
	const float Start = BlinkInterval(2, 0);
	const FBlinkState Peak = EvaluateBlink(Start + BlinkDuration * 0.5f, 2);
	TestTrue(TEXT("mid-blink is closed"), Peak.Close > 0.95f && Peak.IsClosed());
	TestEqual(TEXT("first blink index is 0"), Peak.Index, 0);
	const FBlinkState Before = EvaluateBlink(Start - 0.1f, 2);
	TestTrue(TEXT("before blink is open"), Before.Close == 0.f && Before.Index == -1);
	const FBlinkState After = EvaluateBlink(Start + BlinkDuration + 0.01f, 2);
	TestTrue(TEXT("after blink reopens"), After.Close == 0.f);
	const FBlinkState DetA = EvaluateBlink(Start + 0.03f, 2);
	const FBlinkState DetB = EvaluateBlink(Start + 0.03f, 2);
	TestTrue(TEXT("blink evaluation is deterministic"), FMath::Abs(DetA.Close - DetB.Close) < 1e-6f && DetA.Index == DetB.Index);
	TestTrue(TEXT("closed duration is 60-100ms"), BlinkDuration >= 0.06f && BlinkDuration <= 0.10f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6CharacterFaceExprTest, "CBJQ.M6.Character.FaceExpr")
{
	using namespace CBJQFaceExpr;
	// State priority and mapping (pure, no world).
	TestTrue(TEXT("preset wins over everything"), DetermineState(true, true, true, true, true, true, true) == ECBJQFaceExprState::Preset);
	TestTrue(TEXT("hit wins over victory/combat"), DetermineState(false, true, true, true, true, true, true) == ECBJQFaceExprState::Hit);
	TestTrue(TEXT("victory after hit"), DetermineState(false, true, true, true, true, false, true) == ECBJQFaceExprState::Victory);
	TestTrue(TEXT("opening keeps a_stand01 window"), DetermineState(false, false, true, true, true, false, true) == ECBJQFaceExprState::Opening);
	TestTrue(TEXT("boss before combat"), DetermineState(false, false, true, true, false, false, true) == ECBJQFaceExprState::Boss);
	TestTrue(TEXT("combat"), DetermineState(false, false, false, true, false, false, true) == ECBJQFaceExprState::Combat);
	TestTrue(TEXT("light idle"), DetermineState(false, false, false, false, false, false, true) == ECBJQFaceExprState::IdleLight);
	TestTrue(TEXT("plain idle"), DetermineState(false, false, false, false, false, false, false) == ECBJQFaceExprState::Idle);

	const FCBJQFaceExprDecision Idle = Decide(ECBJQFaceExprState::Idle, 0, 0);
	TestEqual(TEXT("idle uses rest_idle01"), Idle.Suffix, FString(TEXT("rest_idle01")));
	TestTrue(TEXT("idle loops and allows procedural blink"), Idle.bLoop && Idle.bBlinkProg && !Idle.bOneShot && !Idle.bLegacy);

	const TCHAR* LightNames[4] = { TEXT("smile01"), TEXT("happy01"), TEXT("doubt01"), TEXT("stand01") };
	for (int32 V = 0; V < 4; ++V)
	{
		const FCBJQFaceExprDecision L = Decide(ECBJQFaceExprState::IdleLight, 1, V);
		TestEqual(FString::Printf(TEXT("light idle variant %d"), V), L.Suffix, FString(LightNames[V]));
		TestTrue(TEXT("light expression loops and disables procedural blink"), L.bLoop && !L.bBlinkProg && !L.bOneShot);
	}
	const FCBJQFaceExprDecision Combat = Decide(ECBJQFaceExprState::Combat, 0, 0);
	TestEqual(TEXT("combat serious01"), Combat.Suffix, FString(TEXT("serious01")));
	TestTrue(TEXT("combat blink off"), !Combat.bBlinkProg && Combat.bLoop);
	const FCBJQFaceExprDecision Boss = Decide(ECBJQFaceExprState::Boss, 0, 0);
	TestEqual(TEXT("boss angry01"), Boss.Suffix, FString(TEXT("angry01")));
	TestTrue(TEXT("boss blink off"), !Boss.bBlinkProg);
	const FCBJQFaceExprDecision HitA = Decide(ECBJQFaceExprState::Hit, 0, 0);
	const FCBJQFaceExprDecision HitB = Decide(ECBJQFaceExprState::Hit, 1, 1);
	TestEqual(TEXT("hit A complain01"), HitA.Suffix, FString(TEXT("complain01")));
	TestEqual(TEXT("hit B doubt01"), HitB.Suffix, FString(TEXT("doubt01")));
	TestTrue(TEXT("hit one-shot non-loop blink off"), !HitA.bLoop && HitA.bOneShot && !HitA.bBlinkProg && !HitB.bLoop && HitB.bOneShot);
	TestEqual(TEXT("victory happy01"), Decide(ECBJQFaceExprState::Victory, 0, 0).Suffix, FString(TEXT("happy01")));
	TestEqual(TEXT("victory smile01"), Decide(ECBJQFaceExprState::Victory, 1, 1).Suffix, FString(TEXT("smile01")));
	TestTrue(TEXT("victory loops blink off"), Decide(ECBJQFaceExprState::Victory, 0, 0).bLoop && !Decide(ECBJQFaceExprState::Victory, 0, 0).bBlinkProg);
	const FCBJQFaceExprDecision Preset = Decide(ECBJQFaceExprState::Preset, 0, 0);
	TestTrue(TEXT("preset/opening keeps legacy a_stand01 loop, blink off"), Preset.bLegacy && Preset.Suffix == TEXT("a_stand01") && Preset.bLoop && !Preset.bBlinkProg);
	TestTrue(TEXT("opening keeps a_stand01"), Decide(ECBJQFaceExprState::Opening, 0, 0).bLegacy);
	TestTrue(TEXT("off keeps legacy blink on"), Decide(ECBJQFaceExprState::Off, 0, 0).bBlinkProg);

	FCBJQFaceExprDecision F;
	TestTrue(TEXT("forced smile01 valid"), ResolveForced(TEXT("smile01"), F) && F.Suffix == TEXT("smile01") && !F.bLegacy && !F.bBlinkProg && F.bLoop);
	TestTrue(TEXT("forced gacha_show02 valid"), ResolveForced(TEXT("gacha_show02"), F) && F.Suffix == TEXT("gacha_show02") && !F.bLegacy && !F.bBlinkProg);
	TestTrue(TEXT("forced a_stand01 legacy"), ResolveForced(TEXT("a_stand01"), F) && F.Suffix == TEXT("a_stand01") && F.bLegacy);
	TestFalse(TEXT("unknown forced rejected"), ResolveForced(TEXT("not_an_expression"), F));

	TestEqual(TEXT("girl001 legacy path"), LegacyAssetPath(TEXT("girl001")), FString(TEXT("/Game/Girl001/Upgrade/Face/Animations/FA_a_stand01")));
	TestEqual(TEXT("girl002 legacy path"), LegacyAssetPath(TEXT("girl002")), FString(TEXT("/Game/CBJQ/Operators/girl002/Animations/Face/girl002_a_stand01")));
	TestEqual(TEXT("expression path uses dlg_ prefix"), ExpressionAssetPath(TEXT("girl002"), TEXT("rest_idle01"), false),
		FString(TEXT("/Game/CBJQ/Characters/girl002/Anims/Face/girl002_dlg_rest_idle01")));
	TestEqual(TEXT("gacha path"), ExpressionAssetPath(TEXT("girl007"), TEXT("gacha_show03"), false),
		FString(TEXT("/Game/CBJQ/Characters/girl007/Anims/Face/girl007_gacha_show03")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6CharacterBodyAnimTest, "CBJQ.M6.Character.BodyAnim")
{
	using namespace CBJQBodyAnim;
	TestTrue(TEXT("preset wins"), DetermineState(true, true, true, true, true, true, true) == ECBJQBodyAnimState::Preset);
	TestTrue(TEXT("reload before shoot"), DetermineState(false, true, true, true, true, true, true) == ECBJQBodyAnimState::Reload);
	TestTrue(TEXT("shoot before victory"), DetermineState(false, false, true, true, true, true, true) == ECBJQBodyAnimState::Shoot);
	TestTrue(TEXT("victory before opening"), DetermineState(false, false, false, true, true, true, true) == ECBJQBodyAnimState::Victory);
	TestTrue(TEXT("opening window"), DetermineState(false, false, false, false, true, true, true) == ECBJQBodyAnimState::Opening);
	TestTrue(TEXT("boss"), DetermineState(false, false, false, false, false, true, true) == ECBJQBodyAnimState::Boss);
	TestTrue(TEXT("combat"), DetermineState(false, false, false, false, false, false, true) == ECBJQBodyAnimState::Combat);
	TestTrue(TEXT("idle"), DetermineState(false, false, false, false, false, false, false) == ECBJQBodyAnimState::Idle);

	const FCBJQBodyAnimDecision I0 = Decide(ECBJQBodyAnimState::Idle, 0, 0);
	const FCBJQBodyAnimDecision I1 = Decide(ECBJQBodyAnimState::Idle, 0, 1);
	TestTrue(TEXT("idle alternates base_idle01/02"), (I0.Suffix == TEXT("base_idle01") && I1.Suffix == TEXT("base_idle02")) || (I0.Suffix == TEXT("base_idle02") && I1.Suffix == TEXT("base_idle01")));
	TestTrue(TEXT("real idle disables procedural body idle"), !I0.bBodyProg && I0.bLoop && !I0.bLegacy);
	const FCBJQBodyAnimDecision C = Decide(ECBJQBodyAnimState::Combat, 0, 0);
	TestTrue(TEXT("combat aim_stand + procedural body micro-motion"), C.Suffix == TEXT("aim_stand") && C.bBodyProg && C.bLoop && !C.bLegacy);
	const FCBJQBodyAnimDecision B = Decide(ECBJQBodyAnimState::Boss, 0, 0);
	TestTrue(TEXT("boss aim_stand"), B.Suffix == TEXT("aim_stand") && B.bBodyProg);
	const FCBJQBodyAnimDecision S = Decide(ECBJQBodyAnimState::Shoot, 0, 0);
	TestTrue(TEXT("shoot uses shoot_stand and bodyProg off"), S.Suffix == TEXT("shoot_stand") && !S.bBodyProg && S.bLoop);
	const FCBJQBodyAnimDecision R = Decide(ECBJQBodyAnimState::Reload, 0, 0);
	TestTrue(TEXT("reload uses reloadstand and bodyProg off"), R.Suffix == TEXT("reloadstand") && !R.bBodyProg && R.bLoop);
	const FCBJQBodyAnimDecision V = Decide(ECBJQBodyAnimState::Victory, 0, 0);
	TestTrue(TEXT("victory uses show_victory_stand"), V.Suffix == TEXT("show_victory_stand") && V.bLoop && !V.bBodyProg && !V.bLegacy);
	const FCBJQBodyAnimDecision P = Decide(ECBJQBodyAnimState::Preset, 0, 0);
	TestTrue(TEXT("preset keeps legacy aim_stand frozen"), P.Suffix == TEXT("aim_stand") && P.bLegacy && !P.bBodyProg && P.bLoop);
	const FCBJQBodyAnimDecision O = Decide(ECBJQBodyAnimState::Opening, 0, 0);
	TestTrue(TEXT("opening keeps legacy aim_stand with bodyProg"), O.Suffix == TEXT("aim_stand") && O.bLegacy && O.bBodyProg && O.bLoop);
	const FCBJQBodyAnimDecision Off = Decide(ECBJQBodyAnimState::Off, 0, 0);
	TestTrue(TEXT("off legacy aim_stand bodyProg on"), Off.Suffix == TEXT("aim_stand") && Off.bLegacy && Off.bBodyProg);

	FCBJQBodyAnimDecision F;
	TestTrue(TEXT("forced show_idle01"), ResolveForced(TEXT("show_idle01"), F) && F.Suffix == TEXT("show_idle01") && !F.bBodyProg && F.bLoop);
	TestTrue(TEXT("forced ui_shy01 valid name"), ResolveForced(TEXT("ui_shy01"), F) && F.Suffix == TEXT("ui_shy01"));
	TestTrue(TEXT("forced aim_stand"), ResolveForced(TEXT("aim_stand"), F) && F.Suffix == TEXT("aim_stand"));
	TestFalse(TEXT("unknown forced rejected"), ResolveForced(TEXT("rest_idle01"), F));

	TestEqual(TEXT("legacy path girl001"), LegacyAssetPath(TEXT("girl001")),
		FString(TEXT("/Game/Girl001/Library/girl001_anim_library/SkeletalMeshes/Girl001AnimLibrarygirl001_wp04a_aim_stand")));
	TestEqual(TEXT("legacy path girl002"), LegacyAssetPath(TEXT("girl002")),
		FString(TEXT("/Game/CBJQ/Operators/girl002/Animations/Body/girl002_wp01a_aim_stand")));
	TestEqual(TEXT("new body path"), BodyAssetPath(TEXT("girl007"), TEXT("base_idle01"), false),
		FString(TEXT("/Game/CBJQ/Characters/girl007/Anims/Body/girl007_base_idle01")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6CharacterEyeSaccadeTest, "CBJQ.M6.Character.EyeSaccade")
{
	using namespace CBJQEyeV3;
	TestTrue(TEXT("EyeSaccade CVar default enabled"), IsSaccadeEnabled());
	for (int32 Slot = 0; Slot < 3; ++Slot)
	{
		for (int32 i = 0; i < 8; ++i)
		{
			const float Iv = SaccadeInterval(Slot, i);
			TestTrue(TEXT("saccade interval within 1-4s"), Iv >= SaccadeMinInterval && Iv < SaccadeMaxInterval);
		}
		const FCBJQEyeSaccadeState Z = EvaluateSaccade(0.f, Slot);
		TestTrue(TEXT("saccade t=0 neutral"), Z.Index == 0 && Z.YawDeg == 0.f && Z.PitchDeg == 0.f);
	}
	// Find a non-zero target from deterministic intervals and verify angle bounds + zero-return intervals.
	bool bSawNonZero = false;
	float Cursor = 0.f;
	for (int32 k = 0; k < 10; ++k)
	{
		const float Dur = SaccadeInterval(1, k);
		const FCBJQEyeSaccadeState S = EvaluateSaccade(Cursor + Dur * 0.5f, 1);
		TestEqual(FString::Printf(TEXT("interval index %d"), k), S.Index, k);
		TestTrue(TEXT("conjugate target magnitude within limits"), FMath::Abs(S.YawDeg) <= SaccadeMaxYawDeg + 1e-4f && FMath::Abs(S.PitchDeg) <= SaccadeMaxPitchDeg + 1e-4f);
		if (k == 0 || (k % 3) == 2) TestTrue(TEXT("every third interval returns to zero"), S.YawDeg == 0.f && S.PitchDeg == 0.f);
		if (FMath::Abs(S.YawDeg) > 0.1f || FMath::Abs(S.PitchDeg) > 0.1f) bSawNonZero = true;
		Cursor += Dur;
	}
	TestTrue(TEXT("micro-saccade produces a non-zero target"), bSawNonZero);
	const float T = SaccadeInterval(2, 1) * 1.5f;
	const FCBJQEyeSaccadeState A = EvaluateSaccade(T, 2);
	const FCBJQEyeSaccadeState B = EvaluateSaccade(T, 2);
	TestTrue(TEXT("saccade evaluation deterministic"), A.YawDeg == B.YawDeg && A.PitchDeg == B.PitchDeg && A.Index == B.Index);

	// Conflict rules from probe_character_eye_v3: rest_idle01 safe all; light clips only where eye motion <=0.5 deg.
	TestTrue(TEXT("girl001 rest_idle allowed"), IsSuffixAllowedForSaccade(TEXT("girl001"), TEXT("rest_idle01")));
	TestTrue(TEXT("girl001 light clips allowed"), IsSuffixAllowedForSaccade(TEXT("girl001"), TEXT("smile01")) && IsSuffixAllowedForSaccade(TEXT("girl001"), TEXT("stand01")));
	TestFalse(TEXT("girl001 dlg serious disallowed"), IsSuffixAllowedForSaccade(TEXT("girl001"), TEXT("serious01")));
	TestTrue(TEXT("girl002 happy allowed"), IsSuffixAllowedForSaccade(TEXT("girl002"), TEXT("happy01")));
	TestFalse(TEXT("girl002 smile drives eye -> disallowed"), IsSuffixAllowedForSaccade(TEXT("girl002"), TEXT("smile01")));
	TestFalse(TEXT("girl007 light drives eye -> disallowed"), IsSuffixAllowedForSaccade(TEXT("girl007"), TEXT("smile01")));
	TestTrue(TEXT("girl007 rest allowed"), IsSuffixAllowedForSaccade(TEXT("girl007"), TEXT("rest_idle01")));
	TestFalse(TEXT("a_stand01 drives eye -> disallowed"), IsSuffixAllowedForSaccade(TEXT("girl001"), TEXT("a_stand01")));
	TestTrue(TEXT("idle rest state allowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::Idle, TEXT("girl002"), TEXT("rest_idle01"), false));
	TestTrue(TEXT("idle_light happy girl002 allowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::IdleLight, TEXT("girl002"), TEXT("happy01"), false));
	TestFalse(TEXT("idle_light smile girl002 disallowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::IdleLight, TEXT("girl002"), TEXT("smile01"), false));
	TestFalse(TEXT("combat serious disallowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::Combat, TEXT("girl001"), TEXT("serious01"), false));
	TestFalse(TEXT("hit disallowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::Hit, TEXT("girl001"), TEXT("rest_idle01"), false));
	TestFalse(TEXT("forced disallowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::Forced, TEXT("girl001"), TEXT("rest_idle01"), false));
	TestFalse(TEXT("preset frozen disallowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::Idle, TEXT("girl001"), TEXT("rest_idle01"), true));
	TestFalse(TEXT("preset state disallowed"), IsSaccadeAllowedForFaceState(ECBJQFaceExprState::Preset, TEXT("girl001"), TEXT("rest_idle01"), false));
	return true;
}

#endif

CBJQ_SIMPLE_TEST(FCBJQM6CharacterAnimBlendTest, "CBJQ.M6.Character.AnimBlend")
{
	using namespace CBJQAnimBlend;
	TestTrue(TEXT("AnimBlend CVar default enabled"), IsEnabled());
	TestTrue(TEXT("face blend within 0.15-0.25s"), FaceBlendSeconds >= 0.15f && FaceBlendSeconds <= 0.25f);
	TestTrue(TEXT("body blend around 0.2s"), BodyBlendSeconds >= 0.18f && BodyBlendSeconds <= 0.24f);
	TestTrue(TEXT("alpha at start is 0"), FMath::IsNearlyEqual(EvaluateAlpha(100.0, 100.0, 0.2f), 0.f, 1e-4f));
	TestTrue(TEXT("alpha at t=0.1 is 0.5"), FMath::IsNearlyEqual(EvaluateAlpha(100.1, 100.0, 0.2f), 0.5f, 1e-4f));
	TestTrue(TEXT("alpha at t=0.2 is 1"), FMath::IsNearlyEqual(EvaluateAlpha(100.2, 100.0, 0.2f), 1.f, 1e-4f));
	TestTrue(TEXT("alpha clamps after end"), FMath::IsNearlyEqual(EvaluateAlpha(101.0, 100.0, 0.2f), 1.f, 1e-4f));
	TestTrue(TEXT("zero duration snaps"), FMath::IsNearlyEqual(EvaluateAlpha(100.0, 100.0, 0.f), 1.f, 1e-4f));
	TestTrue(TEXT("probe alpha off by default"), GetProbeAlpha() < 0.f);

	const FTransform A(FQuat(FRotator(0.f, 0.f, 0.f)), FVector(0.f, 0.f, 0.f), FVector(1.f));
	const FTransform B(FQuat(FRotator(0.f, 90.f, 0.f)), FVector(10.f, 0.f, 0.f), FVector(2.f));
	const FTransform Mid = BlendTransform(A, B, 0.5f);
	TestTrue(TEXT("blend translation lerp"), FMath::IsNearlyEqual(Mid.GetTranslation().X, 5.0, 1e-3));
	TestTrue(TEXT("blend rotation slerp ~45deg"), FMath::IsNearlyEqual(Mid.GetRotation().Rotator().Yaw, 45.f, 0.5f));
	TestTrue(TEXT("blend scale lerp"), FMath::IsNearlyEqual(Mid.GetScale3D().X, 1.5, 1e-4));
	const FTransform F0 = BlendTransform(A, B, 0.f);
	const FTransform F1 = BlendTransform(A, B, 1.f);
	TestTrue(TEXT("blend alpha0 = from"), F0.GetTranslation().X == 0.0 && F0.GetScale3D().X == 1.0);
	TestTrue(TEXT("blend alpha1 = to"), F1.GetTranslation().X == 10.0 && F1.GetScale3D().X == 2.0);

	TArray<FTransform> CS; CS.Add(B); CS.Add(B);
	TArray<FTransform> Snap; Snap.Add(A); Snap.Add(A);
	BlendPose(CS, Snap, 1.f);
	TestTrue(TEXT("BlendPose alpha1 keeps current"), CS[1].GetTranslation().X == 10.0);
	BlendPose(CS, Snap, 0.5f);
	TestTrue(TEXT("BlendPose mid"), FMath::IsNearlyEqual(CS[1].GetTranslation().X, 5.0, 1e-3));
	BlendPose(CS, Snap, 0.f);
	TestTrue(TEXT("BlendPose alpha0 uses snapshot"), CS[0].GetTranslation().X == 0.0 && CS[1].GetScale3D().X == 1.0);
	TArray<FTransform> CS2; CS2.Add(B);
	BlendPose(CS2, Snap, 0.5f);
	TestTrue(TEXT("BlendPose size mismatch no-op"), CS2[0].GetTranslation().X == 10.0);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6CharacterSkinResolveTest, "CBJQ.M6.Character.SkinResolve")
{
	int32 N1 = 0, N2 = 0, N7 = 0, N20 = 0;
	for (const FCBJQSkinEntry& E : FCBJQCharacterSkin::Entries())
	{
		const FString G(E.Girl);
		if (G == TEXT("girl001")) ++N1; else if (G == TEXT("girl002")) ++N2; else if (G == TEXT("girl007")) ++N7; else if (G == TEXT("girl020")) ++N20;
	}
	TestEqual(TEXT("girl001 skin variants = 7"), N1, 7);
	TestEqual(TEXT("girl002 skin variants = 10"), N2, 10);
	TestEqual(TEXT("girl007 skin variants = 4"), N7, 4);
	TestEqual(TEXT("girl020 skin variants = 5"), N20, 5);
	TestEqual(TEXT("total skins = 26"), FCBJQCharacterSkin::Entries().Num(), 26);

	TestEqual(TEXT("normalize trims+lowercases"), FCBJQCharacterSkin::NormalizeToken(TEXT("  Skin01201 ")), FString(TEXT("skin01201")));
	TestEqual(TEXT("normalize base -> 0"), FCBJQCharacterSkin::NormalizeToken(TEXT("base")), FString(TEXT("0")));
	TestEqual(TEXT("match girl001"), FCBJQCharacterSkin::MatchGirl(TEXT("girl001")), FString(TEXT("girl001")));
	TestEqual(TEXT("match girl002"), FCBJQCharacterSkin::MatchGirl(TEXT("girl002")), FString(TEXT("girl002")));
	TestEqual(TEXT("match girl007"), FCBJQCharacterSkin::MatchGirl(TEXT("girl007")), FString(TEXT("girl007")));
	TestEqual(TEXT("no match girl999"), FCBJQCharacterSkin::MatchGirl(TEXT("girl999")), FString());
	TestEqual(TEXT("girl020 family is matched by the skin path helpers"), FCBJQCharacterSkin::MatchGirl(TEXT("girl020")), FString(TEXT("girl020")));

	TestEqual(TEXT("skin id -> variant"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("skin01201"), false), FString(TEXT("girl001a")));
	TestEqual(TEXT("variant -> itself"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("girl001b_02"), false), FString(TEXT("girl001b_02")));
	TestEqual(TEXT("case-insensitive skin id"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("SKIN01201"), false), FString(TEXT("girl001a")));
	TestEqual(TEXT("index 0 -> base"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("0"), false), FString());
	TestEqual(TEXT("index 1 -> first table entry"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("1"), false), FString(TEXT("girl001_02")));
	TestEqual(TEXT("index 3 -> girl001a"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("3"), false), FString(TEXT("girl001a")));
	TestEqual(TEXT("index maps per girl"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl007"), TEXT("1"), false), FString(TEXT("girl007a")));
	TestEqual(TEXT("girl002 last skin"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl002"), TEXT("skin02303"), false), FString(TEXT("girl002b_03")));
	TestEqual(TEXT("girl007 last skin"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl007"), TEXT("skin07204"), false), FString(TEXT("girl007a_05")));
	TestEqual(TEXT("variant index"), FCBJQCharacterSkin::VariantIndexForGirl(TEXT("girl001"), TEXT("skin01201")), 3);
	TestEqual(TEXT("base index"), FCBJQCharacterSkin::VariantIndexForGirl(TEXT("girl001"), TEXT("0")), 0);
	TestEqual(TEXT("variant for index 0 empty"), FCBJQCharacterSkin::VariantForIndex(TEXT("girl001"), 0), FString());
	// girl020 family entries (A.2): r.CBJQ.Skin / -CBJQSkin now resolves all 5 outfits.
	TestEqual(TEXT("girl020 skin id -> variant"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl020"), TEXT("skin20102"), false), FString(TEXT("girl020_02")));
	TestEqual(TEXT("girl020 unit skin id -> girl020a"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl020"), TEXT("skin20201"), false), FString(TEXT("girl020a")));
	TestEqual(TEXT("girl020 last skin"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl020"), TEXT("skin20202"), false), FString(TEXT("girl020a_02")));
	TestEqual(TEXT("girl020 index 1 -> girl020_02"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl020"), TEXT("1"), false), FString(TEXT("girl020_02")));
	TestEqual(TEXT("girl020 index 5 -> girl020a_02"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl020"), TEXT("5"), false), FString(TEXT("girl020a_02")));
	TestEqual(TEXT("girl020 variant index"), FCBJQCharacterSkin::VariantIndexForGirl(TEXT("girl020"), TEXT("skin20202")), 5);
	TestEqual(TEXT("girl020 skin dir"), FCBJQCharacterSkin::SkinDir(TEXT("girl020"), TEXT("girl020_02")), FString(TEXT("/Game/CBJQ/Characters/girl020/Skins/girl020_02")));
	TestEqual(TEXT("girl020 body mesh path"), FCBJQCharacterSkin::BodyMeshPath(TEXT("girl020"), TEXT("girl020_02")), FString(TEXT("/Game/CBJQ/Characters/girl020/Skins/girl020_02/Meshes/girl020_02_Body.girl020_02_Body")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQBoneCompareTest, "CBJQ.SkillAnim.CompareBones")
{
	FCBJQBoneCompareResult R = CBJQSkillAnim::CompareBones({ TEXT("root"), TEXT("spine"), TEXT("head") }, { TEXT("root"), TEXT("spine"), TEXT("head") });
	TestTrue(TEXT("same order"), R.bSameOrder);
	TestTrue(TEXT("same set"), R.bSameSet);
	TestEqual(TEXT("matched 3/3"), R.Matched, 3);
	TestEqual(TEXT("mesh total"), R.MeshTotal, 3);
	TestEqual(TEXT("anim total"), R.AnimTotal, 3);
	R = CBJQSkillAnim::CompareBones({ TEXT("root"), TEXT("head"), TEXT("spine") }, { TEXT("root"), TEXT("spine"), TEXT("head") });
	TestFalse(TEXT("shuffled not same order"), R.bSameOrder);
	TestTrue(TEXT("shuffled same set"), R.bSameSet);
	TestEqual(TEXT("shuffled matched 3/3"), R.Matched, 3);
	R = CBJQSkillAnim::CompareBones({ TEXT("root"), TEXT("spine") }, { TEXT("root"), TEXT("spine"), TEXT("head") });
	TestFalse(TEXT("missing bone not same order"), R.bSameOrder);
	TestFalse(TEXT("missing bone not same set"), R.bSameSet);
	TestEqual(TEXT("missing matched 2/3"), R.Matched, 2);
	R = CBJQSkillAnim::CompareBones({ TEXT("root"), TEXT("spine"), TEXT("head"), TEXT("extra") }, { TEXT("root"), TEXT("spine"), TEXT("head") });
	TestFalse(TEXT("extra bone not same order"), R.bSameOrder);
	TestFalse(TEXT("extra bone not same set"), R.bSameSet);
	TestEqual(TEXT("extra matched 3/4"), R.Matched, 3);
	R = CBJQSkillAnim::CompareBones({}, {});
	TestTrue(TEXT("empty same order"), R.bSameOrder);
	TestTrue(TEXT("empty same set"), R.bSameSet);
	// outfit variant skeleton vs owning unit skeleton (probe values: girl001a_02 has 262 bones, 221 matched against 228).
	R = CBJQSkillAnim::CompareBones({ TEXT("A"), TEXT("B"), TEXT("C") }, { TEXT("A"), TEXT("D"), TEXT("B") });
	TestFalse(TEXT("partial overlap not same order"), R.bSameOrder);
	TestFalse(TEXT("partial overlap not same set"), R.bSameSet);
	TestEqual(TEXT("partial matched 2/3"), R.Matched, 2);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6CharacterSkinOutfitUnitTest, "CBJQ.SkillAnim.OutfitVariantStaysInOwningUnit")
{
	// An outfit token selects an outfit inside the owning unit; the skill montage is always AM_<unit>_<role>.
	FCBJQCharacterUnit::FResolved R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl001a"), TEXT("skin01202"), false);
	TestTrue(TEXT("outfit resolves"), R.Unit != nullptr && R.Outfit != nullptr);
	if (R.Unit && R.Outfit)
	{
		TestEqual(TEXT("unit id girl001a"), FString(R.Unit->UnitId), FString(TEXT("girl001a")));
		TestEqual(TEXT("outfit variant girl001a_02"), FString(R.Outfit->Variant), FString(TEXT("girl001a_02")));
		TestEqual(TEXT("montage still AM_girl001a_Burst"), CBJQSkillAnim::MontageAssetPath(R.Unit->UnitId, ECBJQSkillSlotKind::Burst),
			FString(TEXT("/Game/CBJQ/Characters/girl001/Montages/AM_girl001a_Burst")));
		TestEqual(TEXT("native skin entry resolves same variant"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("skin01202"), false), FString(TEXT("girl001a_02")));
	}
	R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl020"), TEXT("girl020a"), TEXT("skin20202"), false);
	TestTrue(TEXT("girl020a outfit resolves"), R.Unit != nullptr && R.Outfit != nullptr);
	if (R.Unit && R.Outfit)
	{
		TestEqual(TEXT("unit id girl020a"), FString(R.Unit->UnitId), FString(TEXT("girl020a")));
		TestEqual(TEXT("outfit variant girl020a_02"), FString(R.Outfit->Variant), FString(TEXT("girl020a_02")));
		TestEqual(TEXT("montage AM_girl020a_Support"), CBJQSkillAnim::MontageAssetPath(R.Unit->UnitId, ECBJQSkillSlotKind::Support),
			FString(TEXT("/Game/CBJQ/Characters/girl020/Montages/AM_girl020a_Support")));
	}
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6CharacterSkinFallbackTest, "CBJQ.M6.Character.SkinFallback")
{
	// Unknown / foreign / out-of-range tokens resolve to empty (= base fallback) and are rejected by the validator.
	TestEqual(TEXT("foreign girl skin rejected"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("skin02102"), false), FString());
	TestFalse(TEXT("foreign skin invalid"), FCBJQCharacterSkin::IsValidTokenForGirl(TEXT("girl001"), TEXT("skin02102")));
	TestEqual(TEXT("unknown variant rejected"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl001"), TEXT("nosuchskin"), false), FString());
	TestEqual(TEXT("unknown variant index"), FCBJQCharacterSkin::VariantIndexForGirl(TEXT("girl001"), TEXT("nosuchskin")), INDEX_NONE);
	TestEqual(TEXT("index out of range rejected"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl007"), TEXT("99"), false), FString());
	TestEqual(TEXT("index out of range"), FCBJQCharacterSkin::VariantIndexForGirl(TEXT("girl007"), TEXT("99")), INDEX_NONE);
	TestEqual(TEXT("negative index rejected"), FCBJQCharacterSkin::VariantIndexForGirl(TEXT("girl007"), TEXT("-1")), INDEX_NONE);
	TestEqual(TEXT("unknown girl id rejected"), FCBJQCharacterSkin::ResolveTokenForGirl(TEXT("girl999"), TEXT("skin01201"), false), FString());

	// Asset path layout produced by Pipeline/ue/import_character_skins.py.
	TestEqual(TEXT("skin dir"), FCBJQCharacterSkin::SkinDir(TEXT("girl001"), TEXT("girl001a")), FString(TEXT("/Game/CBJQ/Characters/girl001/Skins/girl001a")));
	TestEqual(TEXT("body mesh object path"), FCBJQCharacterSkin::BodyMeshPath(TEXT("girl001"), TEXT("girl001a")), FString(TEXT("/Game/CBJQ/Characters/girl001/Skins/girl001a/Meshes/girl001a_Body.girl001a_Body")));
	TestEqual(TEXT("face mesh object path"), FCBJQCharacterSkin::FaceMeshPath(TEXT("girl002"), TEXT("girl002a")), FString(TEXT("/Game/CBJQ/Characters/girl002/Skins/girl002a/Meshes/girl002a_Face.girl002a_Face")));
	TestEqual(TEXT("body anim path"), FCBJQCharacterSkin::BodyAnimPath(TEXT("girl001"), TEXT("girl001a"), TEXT("aim_stand")), FString(TEXT("/Game/CBJQ/Characters/girl001/Skins/girl001a/Anims/Body/girl001a_aim_stand.girl001a_aim_stand")));
	TestEqual(TEXT("face a_stand01 path"), FCBJQCharacterSkin::FaceAnimPath(TEXT("girl001"), TEXT("girl001a"), TEXT("a_stand01")), FString(TEXT("/Game/CBJQ/Characters/girl001/Skins/girl001a/Anims/Face/girl001a_a_stand01.girl001a_a_stand01")));
	TestEqual(TEXT("face dlg path"), FCBJQCharacterSkin::FaceAnimPath(TEXT("girl001"), TEXT("girl001a"), TEXT("rest_idle01")), FString(TEXT("/Game/CBJQ/Characters/girl001/Skins/girl001a/Anims/Face/girl001a_dlg_rest_idle01.girl001a_dlg_rest_idle01")));
	TestEqual(TEXT("face gacha path"), FCBJQCharacterSkin::FaceAnimPath(TEXT("girl001"), TEXT("girl001a"), TEXT("gacha_show01")), FString(TEXT("/Game/CBJQ/Characters/girl001/Skins/girl001a/Anims/Face/girl001a_gacha_show01.girl001a_gacha_show01")));

	// With the default token (base outfit) remapping keeps the base path unchanged.
	if (FCBJQCharacterSkin::GetActiveToken() == TEXT("0"))
	{
		const FString Base = TEXT("/Game/CBJQ/Characters/girl001/Anims/Body/girl001_aim_stand.girl001_aim_stand");
		TestEqual(TEXT("base token keeps body base path"), FCBJQCharacterSkin::RemapBodyPath(TEXT("girl001"), Base, TEXT("aim_stand"), false), Base);
		const FString FaceBase = TEXT("/Game/CBJQ/Characters/girl001/Anims/Face/girl001_a_stand01.girl001_a_stand01");
		TestEqual(TEXT("base token keeps face base path"), FCBJQCharacterSkin::RemapFacePath(TEXT("girl001"), FaceBase, TEXT("a_stand01"), false), FaceBase);
	}
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6FourthSlotTeamTest, "CBJQ.Team.FourthSlotGirl020AndNoFourthFallback")
{
	// 4th slot config (default): girl020 appended after the three base operators.
	TArray<FCBJQOperativeRuntimeConfig> C4;
	MakeDefaultThreeOperatorConfigs(C4, true);
	TestEqual(TEXT("4 slot configs"), C4.Num(), 4);
	TestEqual(TEXT("slot0 girl001"), C4[0].CharacterId, FString(TEXT("girl001")));
	TestEqual(TEXT("slot1 girl002"), C4[1].CharacterId, FString(TEXT("girl002")));
	TestEqual(TEXT("slot2 girl007"), C4[2].CharacterId, FString(TEXT("girl007")));
	TestEqual(TEXT("slot3 girl020"), C4[3].CharacterId, FString(TEXT("girl020")));
	TestEqual(TEXT("slot3 index"), C4[3].SlotIndex, 3);
	TestEqual(TEXT("girl020 normal skill id (SkillInfo 1020108)"), C4[3].NormalSkill.SkillId, 1020108);
	TestEqual(TEXT("girl020 burst skill id (SkillInfo 1020301)"), C4[3].BurstSkill.SkillId, 1020301);
	TestEqual(TEXT("girl020 support skill id (SkillInfo 1020401)"), C4[3].SupportSkill.SkillId, 1020401);
	TestTrue(TEXT("girl020 skill values come from SkillInfo (Verified)"), C4[3].NormalSkill.Provenance.Verification == ECBJQVerification::Verified);
	TestTrue(TEXT("girl020 normal skill cost is zeroed placeholder (sangzhi_Shot unsupported)"), C4[3].NormalSkill.SkillCost.Value == 0.f);
	TestTrue(TEXT("girl020 support row is data-only"), C4[3].SupportSkill.bIsSupportDataOnly);
	TestTrue(TEXT("girl020 support row is data-only"), C4[3].SupportSkill.bIsSupportDataOnly);
	TestEqual(TEXT("base slots unchanged: girl001 normal id"), C4[0].NormalSkill.SkillId, 1001101);

	// 3-slot fallback (-CBJQNoFourthSlot path).
	TArray<FCBJQOperativeRuntimeConfig> C3;
	MakeDefaultThreeOperatorConfigs(C3, false);
	TestEqual(TEXT("3 slot configs"), C3.Num(), 3);

	FCBJQTeamStateCore Core4; Core4.InitializeDefaultTeam(true);
	TestEqual(TEXT("core 4 slots"), Core4.Slots.Num(), 4);
	TestEqual(TEXT("core slot3 id"), Core4.Slots[3].CharacterId, FString(TEXT("girl020")));
	TestEqual(TEXT("core slot3 hp"), Core4.Slots[3].HP, 100.f);
	FString Reason;
	TestTrue(TEXT("switch to slot3"), Core4.SwitchToSlot(3, TEXT("key4"), 1.0, Reason));
	TestEqual(TEXT("active slot is 3"), Core4.ActiveSlot, 3);
	TestFalse(TEXT("switch to slot4 rejected"), Core4.SwitchToSlot(4, TEXT("x"), 2.0, Reason));
	TestTrue(TEXT("reject reason mentions 0..3"), Reason.Contains(TEXT("0..3")));
	TestTrue(TEXT("switch back to slot2 still works"), Core4.SwitchToSlot(2, TEXT("key3"), 3.0, Reason));

	// 3-slot fallback: slot 3 does not exist and is rejected.
	FCBJQTeamStateCore Core3; Core3.InitializeDefaultTeam(false);
	TestEqual(TEXT("core 3 slots"), Core3.Slots.Num(), 3);
	TestFalse(TEXT("slot3 rejected in 3-slot mode"), Core3.SwitchToSlot(3, TEXT("key4"), 1.0, Reason));

	// Input mapping: key 4 maps to slot index 3.
	TestEqual(TEXT("Switch_D=Four->slot3"), FCBJQTeamStateCore::MapSwitchActionToSlot(TEXT("Switch_D")), 3);
	TestEqual(TEXT("Switch_F still slot0"), FCBJQTeamStateCore::MapSwitchActionToSlot(TEXT("Switch_F")), 0);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6UnitOutfitResolutionTest, "CBJQ.M6.Unit.UnitAndOutfitResolution")
{
	TestEqual(TEXT("10 units"), FCBJQCharacterUnit::AllUnits().Num(), 10);
	TestEqual(TEXT("30 outfits"), FCBJQCharacterUnit::Outfits().Num(), 30);
	TestEqual(TEXT("default unit girl001"), FString(FCBJQCharacterUnit::DefaultUnitForGirl(TEXT("girl001"))->UnitId), FString(TEXT("girl001")));
	TestEqual(TEXT("default unit girl020"), FString(FCBJQCharacterUnit::DefaultUnitForGirl(TEXT("girl020"))->UnitId), FString(TEXT("girl020")));
	TestTrue(TEXT("find unit by id"), FCBJQCharacterUnit::FindUnit(TEXT("girl001a")) != nullptr);
	TestTrue(TEXT("find unit by short zh alias"), FCBJQCharacterUnit::FindUnit(TEXT("辉夜")) != nullptr && FString(FCBJQCharacterUnit::FindUnit(TEXT("辉夜"))->UnitId) == FString(TEXT("girl001a")));
	TestTrue(TEXT("find unit by full zh name"), FCBJQCharacterUnit::FindUnit(TEXT("安卡希雅-时之重奏")) != nullptr);
	TestTrue(TEXT("unknown unit token"), FCBJQCharacterUnit::FindUnit(TEXT("nosuchunit")) == nullptr);

	// unit selection tokens
	{
		auto R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("1"), TEXT("0"), false);
		TestEqual(TEXT("slot0 unit index 1 = girl001a"), FString(R.Unit->UnitId), FString(TEXT("girl001a")));
		TestEqual(TEXT("unit base outfit"), FString(R.Outfit->SkinId), FString(TEXT("skin01201")));
		TestEqual(TEXT("unit base outfit variant"), FString(R.Outfit->Variant), FString(TEXT("girl001a")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl001b"), TEXT("0"), false);
		TestEqual(TEXT("unit by id"), FString(R.Unit->UnitId), FString(TEXT("girl001b")));
		TestEqual(TEXT("girl001b skill normal"), FString(R.Unit->NormalSkillId), FString(TEXT("1201101")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl002a"), TEXT("0"), false);
		TestEqual(TEXT("cross-slot unit token falls back to slot default"), FString(R.Unit->UnitId), FString(TEXT("girl001")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl007"), TEXT("1"), TEXT("0"), false);
		TestEqual(TEXT("slot2 unit index 1 = girl007a"), FString(R.Unit->UnitId), FString(TEXT("girl007a")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl020"), TEXT("1"), TEXT("0"), false);
		TestEqual(TEXT("slot3 unit index 1 = girl020a"), FString(R.Unit->UnitId), FString(TEXT("girl020a")));
		TestEqual(TEXT("girl020a normal skill"), FString(R.Unit->NormalSkillId), FString(TEXT("1120101")));
	}

	// outfit constraint inside a unit
	{
		auto R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl001a"), TEXT("skin01202"), false);
		TestEqual(TEXT("outfit skin id inside unit"), FString(R.Outfit->Variant), FString(TEXT("girl001a_02")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl001a"), TEXT("1"), false);
		TestEqual(TEXT("outfit index 1 inside unit"), FString(R.Outfit->SkinId), FString(TEXT("skin01202")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl001a"), TEXT("skin01102"), false);
		TestEqual(TEXT("cross-unit outfit falls back to unit base outfit"), FString(R.Outfit->SkinId), FString(TEXT("skin01201")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl001a"), TEXT("girl001b_02"), false);
		TestEqual(TEXT("cross-unit variant name falls back to unit base outfit"), FString(R.Outfit->Variant), FString(TEXT("girl001a")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("girl001a"), TEXT("9"), false);
		TestEqual(TEXT("out of range outfit index falls back to unit base outfit"), FString(R.Outfit->SkinId), FString(TEXT("skin01201")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl020"), TEXT("girl020"), TEXT("skin20103"), false);
		TestEqual(TEXT("girl020 outfit variant"), FString(R.Outfit->Variant), FString(TEXT("girl020_03")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl002"), TEXT("girl002b"), TEXT("skin02302"), false);
		TestEqual(TEXT("girl002b outfit variant"), FString(R.Outfit->Variant), FString(TEXT("girl002b_02")));
	}

	// legacy compatibility: no unit token + old skin id / variant adopts the owning unit
	{
		auto R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("0"), TEXT("skin01201"), false);
		TestEqual(TEXT("legacy skin id adopts owning unit"), FString(R.Unit->UnitId), FString(TEXT("girl001a")));
		TestEqual(TEXT("legacy skin id outfit"), FString(R.Outfit->Variant), FString(TEXT("girl001a")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl001"), TEXT("0"), TEXT("girl001a_02"), false);
		TestEqual(TEXT("legacy variant name adopts owning unit"), FString(R.Unit->UnitId), FString(TEXT("girl001a")));
		TestEqual(TEXT("legacy variant outfit"), FString(R.Outfit->SkinId), FString(TEXT("skin01202")));
		R = FCBJQCharacterUnit::ResolveForGirl(TEXT("girl007"), TEXT("0"), TEXT("skin07101"), false);
		TestEqual(TEXT("legacy base skin stays default unit"), FString(R.Unit->UnitId), FString(TEXT("girl007")));
		TestEqual(TEXT("legacy base outfit has empty variant"), FString(R.Outfit->Variant), FString());
	}
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6HouseUnlockTest, "CBJQ.M6.House.RingLockOutfitUnlock")
{
	auto U = CBJQHouse::ResolveOutfit(TEXT("girl001"), true);
	TestEqual(TEXT("unlocked unit"), U.UnitId, FString(TEXT("girl001b")));
	TestEqual(TEXT("unlocked outfit skin"), U.OutfitSkinId, FString(TEXT("skin01302")));
	TestEqual(TEXT("unlocked outfit name"), U.OutfitName, FString(TEXT("缘音回响")));
	TestEqual(TEXT("unlocked variant"), U.Variant, FString(TEXT("girl001b_02")));
	TestTrue(TEXT("unlocked flag"), U.bRingLockUnlocked);
	TestFalse(TEXT("unlocked not fallback"), U.bFallbackBase);
	auto L = CBJQHouse::ResolveOutfit(TEXT("girl001"), false);
	TestEqual(TEXT("locked falls back to slot base unit"), L.UnitId, FString(TEXT("girl001")));
	TestEqual(TEXT("locked falls back to base outfit"), L.OutfitSkinId, FString(TEXT("skin01101")));
	TestTrue(TEXT("locked marks fallback"), L.bFallbackBase);
	TestFalse(TEXT("locked not unlocked"), L.bRingLockUnlocked);
	TestTrue(TEXT("locked note mentions unlock"), L.UnlockNote.Contains(TEXT("needs unlock")));
	TestTrue(TEXT("ringlock girl001 skin01302"), CBJQHouse::RingLockOutfitUnlocked(TEXT("girl001"), TEXT("skin01302")));
	TestFalse(TEXT("ringlock girl001 other outfit"), CBJQHouse::RingLockOutfitUnlocked(TEXT("girl001"), TEXT("skin01301")));
	TestFalse(TEXT("ringlock other girl"), CBJQHouse::RingLockOutfitUnlocked(TEXT("girl002"), TEXT("skin01302")));
	const FString Hud = CBJQHouse::HudLine(U);
	TestTrue(TEXT("hud has display name"), Hud.Contains(TEXT("安卡希雅-时之重奏")));
	TestTrue(TEXT("hud has outfit name"), Hud.Contains(TEXT("缘音回响")));
	TestTrue(TEXT("hud has variant"), Hud.Contains(TEXT("girl001b_02")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6HouseInteractionTest, "CBJQ.M6.House.InteractionStateMachine")
{
	CBJQHouse::FInteraction I;
	TestTrue(TEXT("starts idle"), I.State == CBJQHouse::EInteractState::Idle);
	TestFalse(TEXT("idle ignores interact"), I.PressInteract());
	TestEqual(TEXT("idle face"), I.FaceSuffix(), FString(TEXT("house_dialogue_rest_idle01")));
	TestEqual(TEXT("idle body"), I.BodySuffix(), FString(TEXT("house_stand01")));
	TestTrue(TEXT("start"), I.Start());
	TestTrue(TEXT("talking"), I.State == CBJQHouse::EInteractState::Talking);
	TestEqual(TEXT("talk face"), I.FaceSuffix(), FString(TEXT("house_dialogue_talk01")));
	TestEqual(TEXT("talk body"), I.BodySuffix(), FString(TEXT("house_watchtv_idle01")));
	TestEqual(TEXT("line 0"), CBJQHouse::FInteraction::LineText(0), FString(TEXT("来得正好，我有事问你。")));
	TestTrue(TEXT("advance line 1"), I.PressInteract());
	TestEqual(TEXT("line index 1"), I.LineIndex, 1);
	TestTrue(TEXT("advance line 2"), I.PressInteract());
	TestEqual(TEXT("line index 2"), I.LineIndex, 2);
	TestTrue(TEXT("advance to qte"), I.PressInteract());
	TestTrue(TEXT("qte pending"), I.State == CBJQHouse::EInteractState::QTEPending);
	TestEqual(TEXT("qte key"), CBJQHouse::FInteraction::QtePromptKey(), FString(TEXT("F")));
	TestEqual(TEXT("qte face"), I.FaceSuffix(), FString(TEXT("house_dialogue_happy01")));
	TestFalse(TEXT("qte wrong key fails"), I.PressQte(false));
	TestEqual(TEXT("qte fail count"), I.QteFails, 1);
	TestTrue(TEXT("still qte"), I.State == CBJQHouse::EInteractState::QTEPending);
	TestTrue(TEXT("qte correct"), I.PressQte(true));
	TestTrue(TEXT("qte result"), I.State == CBJQHouse::EInteractState::QTEResult);
	TestEqual(TEXT("result face smile"), I.FaceSuffix(), FString(TEXT("house_dialogue_smile01")));
	TestFalse(TEXT("result face not looped"), I.bFaceLoop());
	I.Advance(1.0);
	TestTrue(TEXT("result holds before 1.6s"), I.State == CBJQHouse::EInteractState::QTEResult);
	I.Advance(0.7);
	TestTrue(TEXT("returns idle"), I.State == CBJQHouse::EInteractState::Idle);
	TestEqual(TEXT("idle line reset"), I.LineIndex, 0);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQM6HouseReturnPathTest, "CBJQ.M6.House.ReturnToMainPath")
{
	TestEqual(TEXT("house map"), CBJQHouse::HouseMapPath(), FString(TEXT("/Game/Maps/L_House_Girl001")));
	TestEqual(TEXT("main map"), CBJQHouse::MainMapPath(), FString(TEXT("/Game/Maps/L_M5_Mission")));
	TestEqual(TEXT("back map"), CBJQHouse::BackMapPath(), FString(TEXT("/Game/Maps/L_M5_Mission")));
	TestEqual(TEXT("entry girl001"), CBJQHouse::EntryMapFor(TEXT("girl001")), FString(TEXT("/Game/Maps/L_House_Girl001")));
	TestEqual(TEXT("entry other girl defers to house001 scene"), CBJQHouse::EntryMapFor(TEXT("girl002")), FString(TEXT("/Game/Maps/L_House_Girl001")));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSkillAnimPathTest, "CBJQ.SkillAnim.UnitRoleMontageAndSequencePaths")
{
	const TCHAR* Units[] = { TEXT("girl001"), TEXT("girl001a"), TEXT("girl001b"), TEXT("girl002"), TEXT("girl002a"), TEXT("girl002b"), TEXT("girl007"), TEXT("girl007a"), TEXT("girl020"), TEXT("girl020a") };
	const ECBJQSkillSlotKind Kinds[] = { ECBJQSkillSlotKind::Normal, ECBJQSkillSlotKind::Burst, ECBJQSkillSlotKind::Support };
	TSet<FString> Seen;
	for (const TCHAR* Unit : Units)
	{
		const FString Girl = CBJQSkillAnim::GirlFolder(Unit);
		for (ECBJQSkillSlotKind Kind : Kinds)
		{
			const FString Path = CBJQSkillAnim::MontageAssetPath(Unit, Kind);
			TestEqual(FString::Printf(TEXT("%s %s montage path"), Unit, CBJQSkillAnim::RoleName(Kind)), Path,
				FString::Printf(TEXT("/Game/CBJQ/Characters/%s/Montages/AM_%s_%s"), *Girl, Unit, CBJQSkillAnim::RoleName(Kind)));
			TestFalse(FString::Printf(TEXT("%s %s unique"), Unit, CBJQSkillAnim::RoleName(Kind)), Seen.Contains(Path));
			Seen.Add(Path);
		}
	}
	TestEqual(TEXT("girl001a folder"), CBJQSkillAnim::GirlFolder(TEXT("girl001a")), FString(TEXT("girl001")));
	TestEqual(TEXT("girl020a folder"), CBJQSkillAnim::GirlFolder(TEXT("girl020a")), FString(TEXT("girl020")));
	TestEqual(TEXT("sequence path"), CBJQSkillAnim::SequenceAssetPath(TEXT("girl001b"), ECBJQSkillSlotKind::Burst, TEXT("skill03")),
		FString(TEXT("/Game/CBJQ/Characters/girl001/Anims/Skill/girl001b_Burst_skill03")));
	TestEqual(TEXT("sequence path support"), CBJQSkillAnim::SequenceAssetPath(TEXT("girl020a"), ECBJQSkillSlotKind::Support, TEXT("skill04")),
		FString(TEXT("/Game/CBJQ/Characters/girl020/Anims/Skill/girl020a_Support_skill04")));
	TestEqual(TEXT("empty unit no path"), CBJQSkillAnim::MontageAssetPath(TEXT(""), ECBJQSkillSlotKind::Normal), FString());
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSkillAnimDecideTest, "CBJQ.SkillAnim.DecideAndMissingFallback")
{
	FCBJQSkillDef Def;
	Def.bCanMove = false;
	Def.TurnType = TEXT("ESkillTurn::FaceToSkillAim");
	FCBJQSkillAnimDecision D = CBJQSkillAnim::Decide(TEXT("girl001"), ECBJQSkillSlotKind::Burst, Def, true, true);
	TestTrue(TEXT("enabled+exists plays"), D.bPlay);
	TestEqual(TEXT("montage path"), D.MontagePath, FString(TEXT("/Game/CBJQ/Characters/girl001/Montages/AM_girl001_Burst")));
	TestEqual(TEXT("role name"), D.RoleName, FString(TEXT("Burst")));
	TestTrue(TEXT("bCanMove=false locks move"), D.bLockMove);
	TestTrue(TEXT("FaceToSkillAim turns"), D.bFaceToSkillAim);
	FCBJQSkillAnimDecision Missing = CBJQSkillAnim::Decide(TEXT("girl001"), ECBJQSkillSlotKind::Burst, Def, true, false);
	TestFalse(TEXT("missing montage falls back"), Missing.bPlay);
	TestTrue(TEXT("missing path empty"), Missing.MontagePath.IsEmpty());
	FCBJQSkillAnimDecision Off = CBJQSkillAnim::Decide(TEXT("girl001"), ECBJQSkillSlotKind::Burst, Def, false, true);
	TestFalse(TEXT("disabled falls back"), Off.bPlay);
	TestTrue(TEXT("disabled path empty"), Off.MontagePath.IsEmpty());
	Def.bCanMove = true;
	FCBJQSkillAnimDecision Move = CBJQSkillAnim::Decide(TEXT("girl001a"), ECBJQSkillSlotKind::Normal, Def, true, true);
	TestFalse(TEXT("bCanMove=true keeps move"), Move.bLockMove);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSkillAnimMoveTurnTest, "CBJQ.SkillAnim.CanMoveAndTurnRules")
{
	TestTrue(TEXT("FaceToSkillAim"), CBJQSkillAnim::ShouldTurnToSkillAim(TEXT("ESkillTurn::FaceToSkillAim")));
	TestTrue(TEXT("FaceToAim"), CBJQSkillAnim::ShouldTurnToSkillAim(TEXT("ESkillTurn::FaceToAim")));
	TestFalse(TEXT("FaceToCamera"), CBJQSkillAnim::ShouldTurnToSkillAim(TEXT("ESkillTurn::FaceToCamera")));
	TestFalse(TEXT("None"), CBJQSkillAnim::ShouldTurnToSkillAim(TEXT("ESkillTurn::None")));
	TestFalse(TEXT("empty"), CBJQSkillAnim::ShouldTurnToSkillAim(TEXT("")));
	// Real unit_skills.json values: 1001301 bCanMove=false FaceToAim; 1001101 bCanMove=true FaceToSkillAim.
	FCBJQSkillDef Burst; Burst.bCanMove = false; Burst.TurnType = TEXT("ESkillTurn::FaceToAim");
	FCBJQSkillDef Normal; Normal.bCanMove = true; Normal.TurnType = TEXT("ESkillTurn::FaceToSkillAim");
	TestTrue(TEXT("1001301 locks move"), CBJQSkillAnim::Decide(TEXT("girl001"), ECBJQSkillSlotKind::Burst, Burst, true, true).bLockMove);
	TestFalse(TEXT("1001101 keeps move"), CBJQSkillAnim::Decide(TEXT("girl001"), ECBJQSkillSlotKind::Normal, Normal, true, true).bLockMove);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSkillAnimInterruptTest, "CBJQ.SkillAnim.InterruptOnHitSwitchDeathFinish")
{
	TestFalse(TEXT("no event"), CBJQSkillAnim::ShouldInterruptOnEvent(false, false, false, false));
	TestTrue(TEXT("hit"), CBJQSkillAnim::ShouldInterruptOnEvent(true, false, false, false));
	TestTrue(TEXT("slot switch"), CBJQSkillAnim::ShouldInterruptOnEvent(false, true, false, false));
	TestTrue(TEXT("death"), CBJQSkillAnim::ShouldInterruptOnEvent(false, false, true, false));
	TestTrue(TEXT("finished"), CBJQSkillAnim::ShouldInterruptOnEvent(false, false, false, true));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSkillVfxTimingTest, "CBJQ.SkillAnim.VfxTriggerTime")
{
	// multi-segment: start of the last segment; single segment: 50%; clamp [0.05, len-0.05].
	TestEqual(TEXT("multi uses last segment start"), CBJQSkillAnim::ComputeVfxTriggerTime(true, 1.25f, 2.5f), 1.25f);
	TestEqual(TEXT("single uses half length"), CBJQSkillAnim::ComputeVfxTriggerTime(false, 0.f, 2.0f), 1.0f);
	TestEqual(TEXT("single girl001 Burst 3.2s -> 1.6"), CBJQSkillAnim::ComputeVfxTriggerTime(false, 0.f, 3.2f), 1.6f);
	TestEqual(TEXT("clamp low"), CBJQSkillAnim::ComputeVfxTriggerTime(false, 0.f, 0.04f), 0.05f);
	TestEqual(TEXT("clamp high"), CBJQSkillAnim::ComputeVfxTriggerTime(true, 5.0f, 1.0f), 0.95f);
	TestEqual(TEXT("zero length clamps to low"), CBJQSkillAnim::ComputeVfxTriggerTime(false, 0.f, 0.f), 0.05f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQSkillAnimYawTest, "CBJQ.SkillAnim.StepYawTowardSkill")
{
	TestEqual(TEXT("0->90 step 54"), CBJQSkillAnim::StepYawTowardSkill(0.f, 90.f, 0.1f), 54.f);
	TestEqual(TEXT("0->90 reaches target"), CBJQSkillAnim::StepYawTowardSkill(0.f, 90.f, 1.0f), 90.f);
	TestEqual(TEXT("wrap 350->10 reaches 10"), CBJQSkillAnim::StepYawTowardSkill(350.f, 10.f, 0.1f), 10.f);
	TestEqual(TEXT("wrap 350->90 shortest +100 step 54 -> 44"), CBJQSkillAnim::StepYawTowardSkill(350.f, 90.f, 0.1f), 44.f);
	TestEqual(TEXT("zero dt keeps yaw"), CBJQSkillAnim::StepYawTowardSkill(12.f, 90.f, 0.f), 12.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginFlowTest, "CBJQ.Login.StateMachineAndFlags")
{
	using namespace CBJQLogin;
	TestEqual(TEXT("start Login->Connecting"), Transition(EState::Login, EAction::Start), EState::Connecting);
	TestEqual(TEXT("start ignored when Connecting"), Transition(EState::Connecting, EAction::Start), EState::Connecting);
	TestEqual(TEXT("connect ok -> Logined"), Transition(EState::Connecting, EAction::ConnectOk), EState::Logined);
	TestEqual(TEXT("connect fail -> ConnectFail"), Transition(EState::Connecting, EAction::ConnectFail), EState::ConnectFail);
	TestEqual(TEXT("close dialog ConnectFail -> Login"), Transition(EState::ConnectFail, EAction::CloseDialog), EState::Login);
	TestEqual(TEXT("open notice Login -> Notice"), Transition(EState::Login, EAction::OpenNotice), EState::Notice);
	TestEqual(TEXT("close dialog Notice -> Login"), Transition(EState::Notice, EAction::CloseDialog), EState::Login);
	TestEqual(TEXT("switch account stays Login"), Transition(EState::Login, EAction::SwitchAccount), EState::Login);
	TestEqual(TEXT("connect ok ignored in Login"), Transition(EState::Login, EAction::ConnectOk), EState::Login);
	TestTrue(TEXT("login required default"), IsLoginRequired(false, 1));
	TestFalse(TEXT("-CBJQNoLogin skips"), IsLoginRequired(true, 1));
	TestFalse(TEXT("cvar 0 skips"), IsLoginRequired(false, 0));
	TestEqual(TEXT("parse -CBJQLogin=off"), ParseLoginCVarArg(TEXT("off"), true), 0);
	TestEqual(TEXT("parse -CBJQLogin=0"), ParseLoginCVarArg(TEXT("0"), true), 0);
	TestEqual(TEXT("parse -CBJQLogin=1"), ParseLoginCVarArg(TEXT("1"), true), 1);
	TestEqual(TEXT("parse -CBJQLogin empty"), ParseLoginCVarArg(TEXT(""), true), 1);
	TestEqual(TEXT("parse absent"), ParseLoginCVarArg(TEXT("0"), false), -1);
	EState S = EState::Notice;
	TestTrue(TEXT("parse state"), ParseState(TEXT("connectfail"), S));
	TestEqual(TEXT("parsed ConnectFail"), S, EState::ConnectFail);
	TestFalse(TEXT("parse bogus"), ParseState(TEXT("nope"), S));
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginTokenTest, "CBJQ.Login.TokenGenerateAndNormalize")
{
	using namespace CBJQLogin;
	TestEqual(TEXT("token format"), GenerateToken(1700000000), FString(TEXT("Tgame_1700000000")));
	TestTrue(TEXT("token prefix"), GenerateToken(42).StartsWith(TEXT("Tgame_")));
	TestEqual(TEXT("normalize trims"), NormalizeAccount(TEXT("  Tgame_7 \n")), FString(TEXT("Tgame_7")));
	TestEqual(TEXT("empty stays empty"), NormalizeAccount(TEXT("   ")), FString());
	TestEqual(TEXT("empty token means auto generate"), NormalizeAccount(FString()), FString());
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginPersistenceTest, "CBJQ.Login.TokenPersistenceRoundTrip")
{
	using namespace CBJQLogin;
	const FString TempIni = FPaths::ProjectSavedDir() / TEXT("LoginFlowTest.ini");
	TestTrue(TEXT("write temp ini"), WriteIniString(TEXT("CBJQ"), TEXT("LoginToken"), TEXT("Tgame_12345"), *TempIni));
	TestEqual(TEXT("read temp ini"), ReadIniString(TEXT("CBJQ"), TEXT("LoginToken"), *TempIni), FString(TEXT("Tgame_12345")));
	WriteIniString(TEXT("CBJQ"), TEXT("LoginToken"), TEXT("  Tgame_678  "), *TempIni);
	TestEqual(TEXT("normalized load"), NormalizeAccount(ReadIniString(TEXT("CBJQ"), TEXT("LoginToken"), *TempIni)), FString(TEXT("Tgame_678")));
	const FString Prev = LoadSavedToken();
	TestTrue(TEXT("save saved token"), SaveSavedToken(TEXT("Tgame_99999")));
	TestEqual(TEXT("load saved token"), LoadSavedToken(), FString(TEXT("Tgame_99999")));
	SaveSavedToken(Prev);
	TestEqual(TEXT("restored saved token"), LoadSavedToken(), Prev);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginMiscTest, "CBJQ.Login.VersionMapAndPreset")
{
	using namespace CBJQLogin;
	TestEqual(TEXT("main map"), MainMapPath(), FString(TEXT("/Game/Maps/L_M5_Mission")));
	TestEqual(TEXT("login map"), LoginMapPath(), FString(TEXT("/Game/Maps/L_Login")));
	const FString V = VersionText();
	TestTrue(TEXT("version starts with W"), V.StartsWith(TEXT("W")));
	TestTrue(TEXT("version has digits"), V.Len() >= 2);
	TestTrue(TEXT("connect seconds positive"), GetConnectSeconds() > 0.f);
	const FString G = GetLoginGirl();
	TestTrue(TEXT("login girl valid"), G == TEXT("girl001") || G == TEXT("girl002") || G == TEXT("girl007"));
	const FString P = GetPresetStateName();
	TestTrue(TEXT("preset state empty or valid"), P.IsEmpty() || P == TEXT("Login") || P == TEXT("Connecting") || P == TEXT("Notice") || P == TEXT("ConnectFail"));
	TestTrue(TEXT("shot delay positive"), GetShotDelay() > 0.f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginArtTest, "CBJQ.Login.BackgroundVersionsAndLogo")
{
	using namespace CBJQLogin;
	const TArray<FString>& Keys = LoginBGKeys();
	TestEqual(TEXT("43 original versions"), Keys.Num(), 43);
	TestEqual(TEXT("empty -> video index 0"), FindLoginBGIndex(TEXT("")), 0);
	TestEqual(TEXT("video -> 0"), FindLoginBGIndex(TEXT("video")), 0);
	TestEqual(TEXT("001 -> 1"), FindLoginBGIndex(TEXT("001")), 1);
	TestEqual(TEXT("025 -> 24"), FindLoginBGIndex(TEXT("025")), 24);
	TestEqual(TEXT("dlc24 index"), FindLoginBGIndex(TEXT("dlc24")), 41);
	TestEqual(TEXT("case-insensitive"), FindLoginBGIndex(TEXT(" DLC01 ")), 25);
	TestEqual(TEXT("invalid -> -1"), FindLoginBGIndex(TEXT("nope")), -1);
	TestEqual(TEXT("asset path"), LoginBGAssetPath(TEXT("002")), FString(TEXT("/Game/CBJQ/Login/BG/T_BG_002")));
	TestEqual(TEXT("next wraps forward"), NextLoginBGIndex(43, 1, 43), 0);
	TestEqual(TEXT("next wraps backward"), NextLoginBGIndex(0, -1, 43), 43);
	TestEqual(TEXT("next plain"), NextLoginBGIndex(5, 1, 43), 6);
	TestTrue(TEXT("video path non-empty"), !GetLoginVideoPath().IsEmpty());
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginSpineRegistryTest, "CBJQ.Login.SpineRegistryBgAndLayers")
{
	using namespace CBJQLogin;
	const FString Sample = TEXT("{\"bgRoot\": \"../Bg/\", \"versions\": {\"001\": {\"bg\": \"bg_PlotLogin_001.png\", \"layers\": [{\"atlas\": \"a.atlas\", \"skel\": \"a.skel\", \"png\": \"a.png\"}]}, \"002\": {\"bg\": \"bg_PlotLogin_002.png\", \"layers\": [{\"atlas\": \"l1.atlas\", \"skel\": \"l1.skel\", \"png\": \"l1.png\"}, {\"atlas\": \"l2.atlas\", \"skel\": \"l2.skel\", \"png\": \"l2.png\"}]}, \"legacy\": {\"atlas\": \"x.atlas\", \"skel\": \"x.skel\", \"png\": \"x.png\"}}}");
	TMap<FString, FSpineVersionSpec> Versions;
	FString BgRoot;
	TestTrue(TEXT("parse sample registry"), ParseSpineRegistryJson(Sample, Versions, BgRoot));
	TestEqual(TEXT("bgRoot"), BgRoot, FString(TEXT("../Bg/")));
	TestEqual(TEXT("3 versions"), Versions.Num(), 3);
	if (const FSpineVersionSpec* V1 = Versions.Find(TEXT("001")))
	{
		TestEqual(TEXT("001 bg"), V1->Bg, FString(TEXT("bg_PlotLogin_001.png")));
		TestEqual(TEXT("001 layers"), V1->Layers.Num(), 1);
		TestEqual(TEXT("001 atlas"), V1->Layers.Num() > 0 ? V1->Layers[0].Atlas : FString(), FString(TEXT("a.atlas")));
	}
	if (const FSpineVersionSpec* V2 = Versions.Find(TEXT("002")))
	{
		TestEqual(TEXT("002 bg"), V2->Bg, FString(TEXT("bg_PlotLogin_002.png")));
		TestEqual(TEXT("002 two layers"), V2->Layers.Num(), 2);
		TestEqual(TEXT("002 layer order 1"), V2->Layers.Num() > 1 ? V2->Layers[0].Atlas : FString(), FString(TEXT("l1.atlas")));
		TestEqual(TEXT("002 layer order 2"), V2->Layers.Num() > 1 ? V2->Layers[1].Atlas : FString(), FString(TEXT("l2.atlas")));
	}
	if (const FSpineVersionSpec* VL = Versions.Find(TEXT("legacy")))
	{
		TestEqual(TEXT("legacy fallback single layer"), VL->Layers.Num(), 1);
		TestEqual(TEXT("legacy atlas"), VL->Layers.Num() > 0 ? VL->Layers[0].Atlas : FString(), FString(TEXT("x.atlas")));
	}
	TestFalse(TEXT("garbage rejected"), ParseSpineRegistryJson(TEXT("not json"), Versions, BgRoot));
	// Real registry on disk (local Evidence): all versions carry a bg picture and >=1 Spine layer.
	const FString Real = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectDir(), TEXT("../Evidence/m6/login/orig/spine/login_spine_registry.json")));
	FString RealText;
	if (FFileHelper::LoadFileToString(RealText, *Real))
	{
		TMap<FString, FSpineVersionSpec> RealVersions;
		FString RealBgRoot;
		TestTrue(TEXT("real registry parses"), ParseSpineRegistryJson(RealText, RealVersions, RealBgRoot));
		TestTrue(TEXT("real registry >= 26 versions"), RealVersions.Num() >= 26);
		int32 WithBg = 0, TotalLayers = 0, MissingLayer = 0;
		for (const auto& Pair : RealVersions)
		{
			if (!Pair.Value.Bg.IsEmpty()) ++WithBg;
			TotalLayers += Pair.Value.Layers.Num();
			if (Pair.Value.Layers.Num() < 1) ++MissingLayer;
		}
		TestEqual(TEXT("all versions have bg"), WithBg, RealVersions.Num());
		TestEqual(TEXT("no version without layer"), MissingLayer, 0);
		TestTrue(TEXT("26+ layers total (002 has 2)"), TotalLayers >= RealVersions.Num() + 1);
		if (const FSpineVersionSpec* V2 = RealVersions.Find(TEXT("002")))
		{
			TestEqual(TEXT("real 002 two layers"), V2->Layers.Num(), 2);
		}
		if (const FSpineVersionSpec* V1 = RealVersions.Find(TEXT("001")))
		{
			TestEqual(TEXT("real 001 bg"), V1->Bg, FString(TEXT("bg_PlotLogin_001.png")));
		}
	}
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginSimpleStartTest, "CBJQ.Login.SimpleStartClickToEnter")
{
	using namespace CBJQLogin;
	TestTrue(TEXT("default is simple start"), IsSimpleStart(false));
	TestFalse(TEXT("full login flag disables simple start"), IsSimpleStart(true));
	TestTrue(TEXT("first click in Login enters"), CanEnterOnInput(EState::Login, false));
	TestFalse(TEXT("second click ignored (no double trigger)"), CanEnterOnInput(EState::Login, true));
	TestFalse(TEXT("click ignored while Connecting"), CanEnterOnInput(EState::Connecting, false));
	TestFalse(TEXT("click ignored after Logined"), CanEnterOnInput(EState::Logined, false));
	TestFalse(TEXT("click ignored in Notice"), CanEnterOnInput(EState::Notice, false));
	TestFalse(TEXT("click ignored in ConnectFail"), CanEnterOnInput(EState::ConnectFail, false));
	TestTrue(TEXT("Login + Start = Connecting"), Transition(EState::Login, EAction::Start) == EState::Connecting);
	TestFalse(TEXT("-CBJQFullLogin not set by default"), IsFullLogin());
	TestTrue(TEXT("sim input empty by default"), GetSimInput().IsEmpty());
	TestTrue(TEXT("sim delay default >= 0.1"), GetSimInputDelay() >= 0.1f);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQMainMenuFlowTest, "CBJQ.Main.LobbyLayoutAndSelection")
{
	using namespace CBJQMain;
	// Post-login map routing: default lobby, -CBJQLoginToMission keeps the direct mission entry.
	TestEqual(TEXT("lobby map"), LobbyMapPath(), FString(TEXT("/Game/Maps/L_Main")));
	TestEqual(TEXT("post login -> lobby"), CBJQLogin::PostLoginMapPath(false), FString(TEXT("/Game/Maps/L_Main")));
	TestEqual(TEXT("post login -> mission"), CBJQLogin::PostLoginMapPath(true), FString(TEXT("/Game/Maps/L_M5_Mission")));
	TestEqual(TEXT("mission map"), MissionMapPath(), CBJQLogin::MainMapPath());
	TestEqual(TEXT("login map"), LoginMapPath(), FString(TEXT("/Game/Maps/L_Login")));
	TestEqual(TEXT("house map"), HouseMapPath(), FString(TEXT("/Game/Maps/L_House_Girl001")));

	// 10 units, outfits grouped per unit (table consistency + wrap boundaries).
	const TArray<FCBJQUnitDef>& Units = FCBJQCharacterUnit::AllUnits();
	const TArray<FCBJQOutfitDef>& Outfits = FCBJQCharacterUnit::Outfits();
	TestEqual(TEXT("10 units"), NumUnits(), 10);
	int32 Sum = 0;
	for (const FCBJQUnitDef& U : Units)
	{
		TestTrue(TEXT("unit outfit range valid"), U.OutfitBegin >= 0 && U.OutfitCount >= 1 && U.OutfitBegin + U.OutfitCount <= Outfits.Num());
		TestEqual(TEXT("OutfitsOf count matches"), FCBJQCharacterUnit::OutfitsOf(U).Num(), U.OutfitCount);
		Sum += U.OutfitCount;
	}
	TestEqual(TEXT("outfit rows total"), Sum, Outfits.Num());
	TestEqual(TEXT("wrap prev from 0"), WrapIndex(0, -1, 10), 9);
	TestEqual(TEXT("wrap next from 9"), WrapIndex(9, 1, 10), 0);
	TestEqual(TEXT("wrap step 2"), WrapIndex(3, 2, 10), 5);
	TestEqual(TEXT("wrap empty"), WrapIndex(3, 1, 0), 0);

	// Unit lookup: id, display name, index, invalid.
	TestEqual(TEXT("find girl001"), FindUnitIndex(TEXT("girl001")), 0);
	TestEqual(TEXT("find girl002a"), FindUnitIndex(TEXT("girl002a")), 4);
	TestEqual(TEXT("find by zh name"), FindUnitIndex(TEXT("安卡希雅-辉夜")), 1);
	TestEqual(TEXT("find by index"), FindUnitIndex(TEXT("9")), 9);
	TestEqual(TEXT("find invalid"), FindUnitIndex(TEXT("nope")), -1);
	TestEqual(TEXT("find out of range index"), FindUnitIndex(TEXT("10")), -1);

	// Outfit lookup/clamp/step stay inside the owning unit range (cross-unit tokens rejected -> base outfit).
	const int32 U0Begin = Units[0].OutfitBegin;
	const int32 U7Begin = Units[7].OutfitBegin;
	TestEqual(TEXT("unit0 base"), FindOutfitIndex(0, TEXT("")), U0Begin);
	TestEqual(TEXT("unit0 outfit by skin id"), FindOutfitIndex(0, TEXT("skin01103")), U0Begin + 2);
	TestEqual(TEXT("unit0 outfit by variant"), FindOutfitIndex(0, TEXT("girl001_02")), U0Begin + 1);
	TestEqual(TEXT("unit0 outfit by local index"), FindOutfitIndex(0, TEXT("1")), U0Begin + 1);
	TestEqual(TEXT("unit0 cross-unit token -> base"), FindOutfitIndex(0, TEXT("skin02101")), U0Begin);
	TestEqual(TEXT("unit0 unknown -> base"), FindOutfitIndex(0, TEXT("bogus")), U0Begin);
	TestEqual(TEXT("clamp inside unit"), ClampOutfitIndex(0, U0Begin + 1), U0Begin + 1);
	TestEqual(TEXT("clamp from another unit -> base"), ClampOutfitIndex(0, U7Begin + 2), U0Begin);
	TestEqual(TEXT("step wrap forward"), StepOutfitIndex(0, U0Begin + 2, 1), U0Begin);
	TestEqual(TEXT("step wrap backward"), StepOutfitIndex(0, U0Begin, -1), U0Begin + 2);
	TestEqual(TEXT("single-outfit unit keeps base"), StepOutfitIndex(6, Units[6].OutfitBegin, 1), Units[6].OutfitBegin);
	TestEqual(TEXT("single-outfit unit keeps base backward"), StepOutfitIndex(6, Units[6].OutfitBegin, -1), Units[6].OutfitBegin);
	TestEqual(TEXT("step from foreign global falls back to base"), StepOutfitIndex(0, U7Begin, 0), U0Begin);

	// Button layout hit test at 1600x900 and scaled 1280x720.
	const FMainLayout L = MakeMainLayout(FVector2D(1600.f, 900.f), 0);
	FVector2D LevelCenter(-1.f, -1.f);
	FVector2D SettingCenter(-1.f, -1.f);
	for (const FButtonHit& B : L.Buttons)
	{
		if (B.Action == EAction::Level) LevelCenter = B.Box.GetCenter();
		if (B.Action == EAction::Setting) SettingCenter = B.Box.GetCenter();
	}
	TestEqual(TEXT("level button"), HitTestMain(L, LevelCenter), EAction::Level);
	TestEqual(TEXT("setting button center"), HitTestMain(L, SettingCenter), EAction::Setting);
	TestEqual(TEXT("role button (original 1651,736,206,76)"), HitTestMain(L, FVector2D(1754.f, 774.f) * (900.f / 1080.f)), EAction::Role);
	TestEqual(TEXT("setting button (original 1788,5,110,84)"), HitTestMain(L, FVector2D(1843.f, 47.f) * (900.f / 1080.f)), EAction::Setting);
	TestEqual(TEXT("dorm button (original 1411,736,206,76)"), HitTestMain(L, FVector2D(1514.f, 774.f) * (900.f / 1080.f)), EAction::Dorm);
	TestEqual(TEXT("notice button (original 28,361,166,97)"), HitTestMain(L, FVector2D(111.f, 409.f) * (900.f / 1080.f)), EAction::Notice);
	TestEqual(TEXT("mail button (original 199,361,162,97)"), HitTestMain(L, FVector2D(280.f, 409.f) * (900.f / 1080.f)), EAction::Mail);
	TestEqual(TEXT("activity banner (original 43,632,472,88)"), HitTestMain(L, FVector2D(279.f, 676.f) * (900.f / 1080.f)), EAction::NewTask);
	TestEqual(TEXT("mission strip (original 1235,176,631,98)"), HitTestMain(L, FVector2D(1550.f, 225.f) * (900.f / 1080.f)), EAction::Mission);
	TestEqual(TEXT("welfare (original 1345,580,512,128)"), HitTestMain(L, FVector2D(1600.f, 644.f) * (900.f / 1080.f)), EAction::Gacha);
	TestEqual(TEXT("bottom handbook (original 1263,983,200,65)"), HitTestMain(L, FVector2D(1363.f, 1015.f) * (900.f / 1080.f)), EAction::Handbook);
	TestEqual(TEXT("bottom bag (original 1461,983,200,65)"), HitTestMain(L, FVector2D(1561.f, 1015.f) * (900.f / 1080.f)), EAction::Bag);
	TestEqual(TEXT("bottom shop (original 1656,983,200,65)"), HitTestMain(L, FVector2D(1756.f, 1015.f) * (900.f / 1080.f)), EAction::Shop);
	TestEqual(TEXT("empty corner"), HitTestMain(L, FVector2D(5.f, 5.f)), EAction::None);
	TestEqual(TEXT("touch zone over board character"), HitTestMain(L, FVector2D(1100.f, 700.f) * (900.f / 1080.f)), EAction::None);
	for (const FButtonHit& A : L.Buttons)
	{
		for (const FButtonHit& B : L.Buttons)
		{
			if (&A == &B) continue;
			TestFalse(TEXT("buttons do not overlap"), A.Box.Intersect(B.Box));
		}
	}
	const FMainLayout L2 = MakeMainLayout(FVector2D(1280.f, 720.f), 0);
	TestEqual(TEXT("scaled role button"), HitTestMain(L2, FVector2D(1754.f, 774.f) * (720.f / 1080.f)), EAction::Role);
	// Role panel: unit cards (10) + outfit rows limited to the selected unit.
	TestEqual(TEXT("10 unit cards"), L.UnitCards.Num(), 10);
	TestEqual(TEXT("unit0 outfit rows"), L.OutfitRows.Num(), Units[0].OutfitCount);
	EAction Act = EAction::None;
	TestEqual(TEXT("unit0 card 2 hit"), HitTestRolePanel(L, L.UnitCards[2].Box.GetCenter(), Act), 2);
	TestEqual(TEXT("unit card action"), Act, EAction::UnitCard);
	TestEqual(TEXT("panel outfit row hit"), HitTestRolePanel(L, L.OutfitRows[1].Box.GetCenter(), Act), U0Begin + 1);
	TestEqual(TEXT("panel outfit row action"), Act, EAction::OutfitRow);
	const FMainLayout L7 = MakeMainLayout(FVector2D(1600.f, 900.f), 7);
	TestEqual(TEXT("unit7 outfit rows = 4"), L7.OutfitRows.Num(), 4);
	TestEqual(TEXT("panel close"), HitTestRolePanel(L, L.RolePanelClose.GetCenter(), Act), INDEX_NONE);
	TestEqual(TEXT("panel close action"), Act, EAction::PanelClose);
	// Settings dialog hit test.
	TestEqual(TEXT("dialog back"), HitTestSettings(L, L.DialogBack.GetCenter()), 0);
	TestEqual(TEXT("dialog quit"), HitTestSettings(L, L.DialogQuit.GetCenter()), 1);
	TestEqual(TEXT("dialog close"), HitTestSettings(L, L.SettingClose.GetCenter()), 2);
	TestEqual(TEXT("dialog outside"), HitTestSettings(L, FVector2D(20.f, 20.f)), -1);
	// Board character idle clips exist per family.
	TestTrue(TEXT("girl001 idle clip"), !BodyIdleSuffixFor(TEXT("girl001")).IsEmpty());
	TestTrue(TEXT("girl020 uses base idle"), BodyIdleSuffixFor(TEXT("girl020")) == TEXT("base_idle01"));
	TestTrue(TEXT("girl001 touch clips >= 3"), TouchAnimSuffixesFor(TEXT("girl001")).Num() >= 3);
	TestTrue(TEXT("girl020 touch clips >= 2"), TouchAnimSuffixesFor(TEXT("girl020")).Num() >= 2);
	return true;
}

CBJQ_SIMPLE_TEST(FCBJQLoginSpineOnlyTest, "CBJQ.Login.SpineOnlyVersions")
{
	using namespace CBJQLogin;
	const TArray<FString>& All = LoginBGKeys();
	TSet<FString> Fake;
	Fake.Add(TEXT("001")); Fake.Add(TEXT("005")); Fake.Add(TEXT("013")); Fake.Add(TEXT("025")); Fake.Add(TEXT("dlc01"));
	TArray<int32> V = SpineOnlyBGIndexes(All, Fake);
	TestEqual(TEXT("5 fake spine keys"), V.Num(), 5);
	TestTrue(TEXT("013 included"), V.Contains(FindLoginBGIndex(TEXT("013"))));
	TestEqual(TEXT("next from first"), NextSpineBGIndex(V[0], 1, V), V[1]);
	TestEqual(TEXT("prev from first wraps"), NextSpineBGIndex(V[0], -1, V), V.Last());
	TestEqual(TEXT("next from last wraps"), NextSpineBGIndex(V.Last(), 1, V), V[0]);
	TestEqual(TEXT("from video index 0 -> first"), NextSpineBGIndex(0, 1, V), V[0]);
	TestEqual(TEXT("from static start backward -> last"), NextSpineBGIndex(0, -1, V), V.Last());
	TestFalse(TEXT("dlc02 static excluded"), Fake.Contains(TEXT("dlc02")) && V.Contains(FindLoginBGIndex(TEXT("dlc02"))));
	// Real registry: 26 spine versions -> 26 valid indexes out of 43 keys; static keys excluded; 013 valid.
	const FString Real = FPaths::ConvertRelativePathToFull(FPaths::Combine(FPaths::ProjectDir(), TEXT("../Evidence/m6/login/orig/spine/login_spine_registry.json")));
	FString RealText;
	if (FFileHelper::LoadFileToString(RealText, *Real))
	{
		TMap<FString, FSpineVersionSpec> Versions;
		FString BgRoot;
		TestTrue(TEXT("registry parse"), ParseSpineRegistryJson(RealText, Versions, BgRoot));
		TSet<FString> SpineKeys;
		for (const auto& Pair : Versions) SpineKeys.Add(Pair.Key);
		TArray<int32> RV = SpineOnlyBGIndexes(All, SpineKeys);
		TestEqual(TEXT("26 spine versions valid"), RV.Num(), 26);
		TestTrue(TEXT("013 valid"), RV.Contains(FindLoginBGIndex(TEXT("013"))));
		TestFalse(TEXT("dlc02 excluded"), RV.Contains(FindLoginBGIndex(TEXT("dlc02"))));
		TestFalse(TEXT("plotlogin_1 excluded"), RV.Contains(FindLoginBGIndex(TEXT("plotlogin_1"))));
		TestEqual(TEXT("25 -> next is dlc01"), NextSpineBGIndex(FindLoginBGIndex(TEXT("025")), 1, RV), FindLoginBGIndex(TEXT("dlc01")));
		TestEqual(TEXT("001 prev wraps to last spine"), NextSpineBGIndex(FindLoginBGIndex(TEXT("001")), -1, RV), RV.Last());
	}
	return true;
}
