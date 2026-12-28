# 尘白禁区复刻资产与 ID 总映射（asset ↔ id ↔ 路径 ↔ 导入状态）

> 自动生成：`Pipeline/build_asset_id_map.py`（重跑覆盖本目录三个文件；数字来自真实文件/报告，未手写猜测）。生成于 2026-12-28 20:36:25，repo HEAD `a621c9c`。

## 0. 对账数字

| 项目 | 数字 |
|---|---|
| 角色 unit（已接） | 10 |
| 时装置装 outfit（10 unit 内） | 30（已接 30 / 缺武器 0 / 不全 0 / 未导 0） |
| 已导入变体目录（26 变体） | 26 |
| 其他未接角色（girl003..024） | 18 角色 / 44 形态 / 144 时装 |
| 技能行（unit_skills.json） | 30（verified 29 / 占位或未证实 1） |
| 武器族 | 4（已导入 4：wp04a/wp01a/wp10a/wp07a） |
| 已导入动画资产 | 290（Body+Face，源映射命中 290） |
| 未导入可用源 PSA | 5743（face_other=3, fight_body=138, gacha_face=2, house_body_or_extra=201, house_dialogue_face=92, manifestation_ikbsface=6, other=5301） |
| house_girlXXX 地图 | 21（已导入 1 = girl001；有 RingLock 8；有 3DRoom 文本 21） |
| girl001 场景已导入 | 48 mesh / 72 实例 / 78 贴图 / 44 MI / fallback 2 / 动画 14 |
| 音频资产 / UI 资产 / icon_src | 14 / 50 / 196 |
| 缺口条目 | 46 |


## A. 角色 / 形态 / 时装（10 unit / 30 outfit）

| slot | unitId | 名称 | skinId | 时装名 | 变体目录 | 状态 | 武器 | 资产根 | 本地资产计数 |
|---|---|---|---|---|---|---|---|---|---|
| 0 | girl001 | 安卡希雅 | skin01101 | 安卡希雅 | (base) | 已接 | wp04a | /Game/CBJQ/Operators/girl001 | body=1 face=1 mats=15 derived=15 anims=18/17 |
| 0 | girl001 | 安卡希雅 | skin01102 | 不灭榜首 | girl001_02 | 已接 | wp04a | /Game/CBJQ/Characters/girl001/Skins/girl001_02 | body=1 face=1 mats=9 derived=7 anims=5/2 |
| 0 | girl001 | 安卡希雅 | skin01103 | 叶荫闲趣 | girl001_03 | 已接 | wp04a | /Game/CBJQ/Characters/girl001/Skins/girl001_03 | body=1 face=1 mats=12 derived=7 anims=2/1 |
| 0 | girl001a | 安卡希雅-辉夜 | skin01201 | 辉夜 | girl001a | 已接 | wp04a | /Game/CBJQ/Characters/girl001/Skins/girl001a | body=1 face=1 mats=10 derived=7 anims=6/3 |
| 0 | girl001a | 安卡希雅-辉夜 | skin01202 | 次元追忆 | girl001a_02 | 已接 | wp04a | /Game/CBJQ/Characters/girl001/Skins/girl001a_02 | body=1 face=1 mats=10 derived=7 anims=6/3 |
| 0 | girl001a | 安卡希雅-辉夜 | skin01203 | 东流映荷 | girl001a_03 | 已接 | wp04a | /Game/CBJQ/Characters/girl001/Skins/girl001a_03 | body=1 face=1 mats=10 derived=7 anims=6/3 |
| 0 | girl001b | 安卡希雅-时之重奏 | skin01301 | 时之重奏 | girl001b | 已接 | wp10a | /Game/CBJQ/Characters/girl001/Skins/girl001b | body=1 face=1 mats=13 derived=7 anims=6/2 |
| 0 | girl001b | 安卡希雅-时之重奏 | skin01302 | 缘音回响 | girl001b_02 | 已接 | wp10a | /Game/CBJQ/Characters/girl001/Skins/girl001b_02 | body=1 face=1 mats=13 derived=7 anims=11/6 |
| 1 | girl002 | 里芙 | skin02101 | 里芙 | (base) | 已接 | wp01a | /Game/CBJQ/Operators/girl002 | body=1 face=1 mats=19 derived=15 anims=11/16 |
| 1 | girl002 | 里芙 | skin02102 | 星宇巡游 | girl002_02 | 已接 | wp01a | /Game/CBJQ/Characters/girl002/Skins/girl002_02 | body=1 face=1 mats=9 derived=7 anims=3/1 |
| 1 | girl002 | 里芙 | skin02103 | 归航一心 | girl002_03 | 已接 | wp01a | /Game/CBJQ/Characters/girl002/Skins/girl002_03 | body=1 face=1 mats=11 derived=7 anims=2/1 |
| 1 | girl002 | 里芙 | skin02104 | 不灭银星 | girl002_04 | 已接 | wp01a | /Game/CBJQ/Characters/girl002/Skins/girl002_04 | body=1 face=1 mats=11 derived=7 anims=2/1 |
| 1 | girl002a | 里芙-狂猎 | skin02201 | 狂猎 | girl002a | 已接 | wp01a | /Game/CBJQ/Characters/girl002/Skins/girl002a | body=1 face=1 mats=13 derived=7 anims=6/3 |
| 1 | girl002a | 里芙-狂猎 | skin02202 | 宵宴绯盏 | girl002a_02 | 已接 | wp01a | /Game/CBJQ/Characters/girl002/Skins/girl002a_02 | body=1 face=1 mats=12 derived=7 anims=6/2 |
| 1 | girl002a | 里芙-狂猎 | skin02203 | 霜舞盛典 | girl002a_03 | 已接 | wp01a | /Game/CBJQ/Characters/girl002/Skins/girl002a_03 | body=1 face=1 mats=13 derived=7 anims=6/2 |
| 1 | girl002a | 里芙-狂猎 | skin02204 | 街头规则 | girl002a_04 | 已接 | wp01a | /Game/CBJQ/Characters/girl002/Skins/girl002a_04 | body=1 face=1 mats=12 derived=7 anims=2/1 |
| 1 | girl002b | 里芙-无限之视 | skin02301 | 无限之视 | girl002b | 已接 | wp07a | /Game/CBJQ/Characters/girl002/Skins/girl002b | body=1 face=1 mats=13 derived=7 anims=5/5 |
| 1 | girl002b | 里芙-无限之视 | skin02302 | 爱意凝晶 | girl002b_02 | 已接 | wp07a | /Game/CBJQ/Characters/girl002/Skins/girl002b_02 | body=1 face=1 mats=14 derived=7 anims=5/2 |
| 1 | girl002b | 里芙-无限之视 | skin02303 | 引风飒意 | girl002b_03 | 已接 | wp07a | /Game/CBJQ/Characters/girl002/Skins/girl002b_03 | body=1 face=1 mats=10 derived=7 anims=2/1 |
| 2 | girl007 | 琴诺 | skin07101 | 琴诺 | (base) | 已接 | wp01a | /Game/CBJQ/Operators/girl007 | body=1 face=1 mats=17 derived=15 anims=11/17 |
| 2 | girl007a | 琴诺-悖谬 | skin07201 | 悖谬 | girl007a | 已接 | wp01a | /Game/CBJQ/Characters/girl007/Skins/girl007a | body=1 face=1 mats=14 derived=7 anims=6/5 |
| 2 | girl007a | 琴诺-悖谬 | skin07202 | 见习侍奉 | girl007a_02 | 已接 | wp01a | /Game/CBJQ/Characters/girl007/Skins/girl007a_02 | body=1 face=1 mats=13 derived=7 anims=5/2 |
| 2 | girl007a | 琴诺-悖谬 | skin07203 | 静聆潮韵 | girl007a_04 | 已接 | wp01a | /Game/CBJQ/Characters/girl007/Skins/girl007a_04 | body=1 face=1 mats=11 derived=7 anims=2/1 |
| 2 | girl007a | 琴诺-悖谬 | skin07204 | 清荷雅弈 | girl007a_05 | 已接 | wp01a | /Game/CBJQ/Characters/girl007/Skins/girl007a_05 | body=1 face=1 mats=12 derived=7 anims=5/2 |
| 3 | girl020 | 卜卜-小天师 | skin20101 | 卜卜-小天师 | (base) | 已接 | wp04a | /Game/CBJQ/Operators/girl020 | body=1 face=1 mats=18 derived=7 anims=6/15 |
| 3 | girl020 | 卜卜-小天师 | skin20102 | 元气愈养 | girl020_02 | 已接 | wp04a | /Game/CBJQ/Characters/girl020/Skins/girl020_02 | body=1 face=1 mats=11 derived=7 anims=5/2 |
| 3 | girl020 | 卜卜-小天师 | skin20103 | 畅饮狂欢 | girl020_03 | 已接 | wp04a | /Game/CBJQ/Characters/girl020/Skins/girl020_03 | body=1 face=1 mats=12 derived=7 anims=5/2 |
| 3 | girl020 | 卜卜-小天师 | skin20104 | 雨沁轻衫 | girl020_04 | 已接 | wp04a | /Game/CBJQ/Characters/girl020/Skins/girl020_04 | body=1 face=1 mats=12 derived=7 anims=2/1 |
| 3 | girl020a | 卜卜-灵鉴 | skin20201 | 卜卜-灵鉴 | girl020a | 已接 | wp07a | /Game/CBJQ/Characters/girl020/Skins/girl020a | body=1 face=1 mats=13 derived=7 anims=5/2 |
| 3 | girl020a | 卜卜-灵鉴 | skin20202 | 绮恋星灵 | girl020a_02 | 已接 | wp07a | /Game/CBJQ/Characters/girl020/Skins/girl020a_02 | body=1 face=1 mats=10 derived=7 anims=5/2 |


- skin↔variant 映射依据：`CBJQCharacterUnit.cpp` Outfit 表（26 个变体由 `Evidence/m6/character_skins/import_report.json` 与 `derived_work_manifest.json` 证实）；`cardskin.txt` 仅核对名称；`resource.txt` 的 `icon_<unit>_fashionNN` 后缀与 outfits 号对应（脚本各项已列在 JSON `confirmed.fashionIconSuffixes`）。

- 其他未接角色清单（girl003..024，只列不导）：

| 角色 | 名字 | 形态 | 形态名 | 时装数 | 时装示例（skinId 名称 [源网格]） |
|---|---|---|---|---|---|
| girl003 | 妮塔 | 1 | 妮塔 | 1 | skin03101 妮塔 |
| girl003 | 妮塔 | 2 | 妮塔-悸响 | 3 | skin03201 妮塔-悸响; skin03202 林间潋滟; skin03203 轻罗曼舞 |
| girl004 | 芙提雅 | 1 | 芙提雅 | 5 | skin04101 芙提雅; skin04102 炽热御护; skin04103 不灭耀心(源缺); skin04104 青叶密裹; skin04105 炽灼迸裂 |
| girl004 | 芙提雅 | 2 | 芙提雅-缄默 | 3 | skin04201 芙提雅-缄默; skin04202 行疾脱兔; skin04203 狂曲雅跃 |
| girl004 | 芙提雅 | 3 | 芙提雅-驰掣 | 4 | skin04301 芙提雅-驰掣; skin04302 毛绒派对; skin04303 草莓甜心; skin04304 泳池护卫 |
| girl004 | 芙提雅 | 4 | 芙提雅-炬芯 | 2 | skin04401 芙提雅-炬芯; skin04402 国主驾到 |
| girl005 | 茉莉安 | 1 | 茉莉安 | 1 | skin05101 茉莉安 |
| girl005 | 茉莉安 | 2 | 茉莉安-雨燕 | 3 | skin05201 茉莉安-雨燕; skin05202 一掷千金; skin05203 绯染夜幕 |
| girl005 | 茉莉安 | 3 | 茉莉安-幽潮 | 4 | skin05301 茉莉安-幽潮; skin05302 灿阳一刻; skin05303 绒尾迷梦; skin05304 甜蜜困扰 |
| girl005 | 茉莉安 | 4 | 茉莉安-霄鹰 | 2 | skin05401 茉莉安-霄鹰; skin05402 纯白恋羽 |
| girl006 | 晴 | 1 | 鸣濑晴 | 2 | skin06101 鸣濑晴; skin06102 不灭锋铭 |
| girl006 | 晴 | 2 | 晴-藏锋 | 3 | skin06201 晴-藏锋; skin06202 凛冽冬花; skin06203 循风谍舞 |
| girl006 | 晴 | 3 | 晴-霆光 | 3 | skin06301 晴-霆光; skin06302 清光虔愿; skin06303 剑意逍遥 |
| girl008 | 芬妮 | 1 | 芬妮 | 4 | skin08101 芬妮; skin08102 妄想新星; skin08103 不灭傲姿; skin08104 璨夜华彩(源缺) |
| girl008 | 芬妮 | 2 | 芬妮-咎冠 | 5 | skin08201 芬妮-咎冠; skin08202 蜂刺蔷薇; skin08203 初晴金雪; skin08204 甜蜜统治; skin08205 甜蜜统治·出行 |
| girl008 | 芬妮 | 3 | 芬妮-辉耀 | 5 | skin08301 芬妮-辉耀; skin08302 绽于恋时; skin08303 金狮舞瑞; skin08304 疾速耀星; skin08305 破焰傲绽 |
| girl008 | 芬妮 | 4 | 芬妮-澄意 | 4 | skin08401 芬妮-澄意; skin08402 夕晖蜜约; skin08403 颂夜欢歌; skin08404 轻纱暖寐 |
| girl010 | 肴 | 1 | 肴 | 4 | skin10101 肴; skin10102 工作宗旨; skin10103 不灭残辉; skin10104 生活宗旨 |
| girl010 | 肴 | 2 | 肴-冬至 | 4 | skin10201 肴-冬至; skin10202 雪岭焰行; skin10203 粼粼尾浪; skin10204 暧馨侍奉 |
| girl010 | 肴 | 3 | 肴-夜天光 | 4 | skin10301 肴-夜天光; skin10302 暖夜情醺; skin10303 共待曙明; skin10304 暖雾凝眸 |
| girl011 | 恩雅 | 1 | 恩雅 | 3 | skin11101 恩雅; skin11102 情迷炎日; skin11103 不灭柔情 |
| girl011 | 恩雅 | 2 | 恩雅-羽蜕 | 4 | skin11201 恩雅-羽蜕; skin11202 轻语疗法; skin11203 浅憩之处; skin11204 专属教练 |
| girl011 | 恩雅 | 3 | 恩雅-澜风 | 4 | skin11301 恩雅-澜风; skin11302 望云清咏; skin11303 秘密侍奉; skin11304 恋恋秋行 |
| girl012 | 猫汐尔 | 1 | 猫汐尔 | 3 | skin12101 猫汐尔; skin12102 魂灵缚痕; skin12103 不灭灵影 |
| girl012 | 猫汐尔 | 2 | 猫汐尔-溯影 | 3 | skin12201 猫汐尔-溯影; skin12202 灼阳假期; skin12203 喵步巧跃 |
| girl012 | 猫汐尔 | 3 | 猫汐尔-莲驱 | 2 | skin12301 猫汐尔-莲驱; skin12302 喵语祈念 |
| girl013 | 瑟瑞斯 | 1 | 瑟瑞斯 | 2 | skin13101 瑟瑞斯; skin13103 不灭恒忆 |
| girl013 | 瑟瑞斯 | 2 | 瑟瑞斯-瞬刻 | 5 | skin13201 瑟瑞斯-瞬刻; skin13202 须臾蹁跹; skin13203 瞬刻妩态; skin13204 斑斓水色; skin13205 纯白午后 |
| girl013 | 瑟瑞斯 | 3 | 瑟瑞斯-悠游 | 3 | skin13301 瑟瑞斯-悠游; skin13302 碧波浮游; skin13303 霄倾君怀 |
| girl014 | 辰星 | 1 | 辰星 | 2 | skin14101 辰星; skin14102 不灭守望 |
| girl014 | 辰星 | 2 | 辰星-云篆 | 4 | skin14201 辰星-云篆; skin14202 丹翎野鹤; skin14203 波光倩影; skin14204 点墨化龙 |
| girl014 | 辰星 | 3 | 辰星-琼弦 | 4 | skin14301 辰星-琼弦; skin14302 欣描红妆; skin14303 慵倚花阴; skin14304 柔倚身畔 |
| girl015 | 凯茜娅 | 1 | 凯茜娅-蓝闪 | 6 | skin15101 凯茜娅-蓝闪; skin15102 远曲独舞; skin15103 日常出行; skin15104 贴身特助; skin15105 精练特助; skin15106 幽闪魅踪 |
| girl015 | 凯茜娅 | 2 | 凯茜娅-朝翼 | 4 | skin15201 凯茜娅-朝翼; skin15202 沐浪倦姿; skin15203 秘密彩蛋; skin15204 绮锦流韵 |
| girl015 | 凯茜娅 | 3 | 凯茜娅-狂诗 | 3 | skin15301 凯茜娅-狂诗; skin15302 星抚恋音; skin15303 花间蝶踪 |
| girl016 | 伊切尔 | 1 | 伊切尔-豹豹 | 4 | skin16101 伊切尔-豹豹; skin16102 迟到花蕾; skin16103 绒绒漫步; skin16104 捕猎演习 |
| girl017 | 苔丝 | 1 | 苔丝-魔术师 | 3 | skin17101 苔丝-魔术师; skin17102 流放欢愉; skin17103 秘密约会(源缺) |
| girl017 | 苔丝 | 2 | 苔丝-绮幻 | 2 | skin17201 苔丝-绮幻; skin17202 恋如花舞 |
| girl018 | 薇蒂雅 | 1 | 薇蒂雅-龙舌兰 | 3 | skin18101 薇蒂雅-龙舌兰; skin18102 翠翎倩姿; skin18103 舞夜与焰 |
| girl018 | 薇蒂雅 | 2 | 薇蒂雅-天鹅座 | 3 | skin18201 薇蒂雅-天鹅座; skin18202 云端之邀; skin18203 海境鲛梦 |
| girl021 | 奈莉德 | 1 | 奈莉德-冥河代理人 | 4 | skin21101 奈莉德-冥河代理人; skin21102 晨曦统令; skin21103 热沙激浪; skin21104 游闲心舒 |
| girl022 | 克罗瑞娜 | 1 | 克罗瑞娜-绯月 | 2 | skin22101 克罗瑞娜-绯月; skin22102 皎月幽祈 |
| girl023 | 米娅 | 1 | 米娅-星彩 | 3 | skin23101 米娅-星彩; skin23102 暗空魅影; skin23103 祥云徜戏 |
| girl024 |  | 1 | 胧嫣 | 2 | skin24101 胧嫣; skin24102 珠光曳影 |


## B. 技能 / 图标 / 武器

| unit | 角色 | skillId | 名称 | 状态 | icon_src 文件名 | src存在 | 导入图标 | 已导入 | 备注 |
|---|---|---|---|---|---|---|---|---|---|
| girl001 | Normal | 1001101 | 轮回剃刀 | verified | icon_skill_girl001_001_png | Y | /Game/CBJQ/UI/T_Unit_girl001_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001 | Burst | 1001301 | 月夜观众生 | verified | icon_skill_girl001_003_png | Y | /Game/CBJQ/UI/T_Unit_girl001_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001 | Support | 1001401 | 支援1001401 | verified | icon_skill_girl001_005_png | Y | /Game/CBJQ/UI/T_Unit_girl001_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001a | Normal | 1101101 | 绕地飞行 | verified | icon_skill_girl001a_001_png | Y | /Game/CBJQ/UI/T_Unit_girl001a_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001a | Burst | 1101301 | 月食 | verified | icon_skill_girl001a_003_png | Y | /Game/CBJQ/UI/T_Unit_girl001a_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001a | Support | 1101401 | 月晕 | verified | icon_skill_girl001a_004_png | Y | /Game/CBJQ/UI/T_Unit_girl001a_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001b | Normal | 1201101 | 圆缺有律 | verified | icon_skill_girl001b_001a_png | Y | /Game/CBJQ/UI/T_Unit_girl001b_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001b | Burst | 1201301 | 朔望之期 | verified | icon_skill_girl001b_003a_png | Y | /Game/CBJQ/UI/T_Unit_girl001b_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl001b | Support | 1201401 | 月震星陨 | verified | icon_skill_girl001b_004_png | Y | /Game/CBJQ/UI/T_Unit_girl001b_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002 | Normal | 1002201 | 渡鸦指令 | verified | icon_skill_girl002_001_png | Y | /Game/CBJQ/UI/T_Unit_girl002_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002 | Burst | 1002301 | 于九夜狂风倒悬 | verified | icon_skill_girl002_003_png | Y | /Game/CBJQ/UI/T_Unit_girl002_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002 | Support | 1002401 | 永恒之枪 | verified | icon_skill_girl002_005_png | Y | /Game/CBJQ/UI/T_Unit_girl002_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002a | Normal | 1102101 | 群狼踏雪 | verified | icon_skill_girl002a_001_png | Y | /Game/CBJQ/UI/T_Unit_girl002a_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002a | Burst | 1102301 | 雪原，无尽狩猎 | verified | icon_skill_girl002a_003_png | Y | /Game/CBJQ/UI/T_Unit_girl002a_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002a | Support | 1102401 | 冰狼利牙 | verified | icon_skill_girl002a_005_png | Y | /Game/CBJQ/UI/T_Unit_girl002a_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002b | Normal | 1202101 | 无尽霜刃 | verified | icon_skill_girl002b_001_png | Y | /Game/CBJQ/UI/T_Unit_girl002b_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002b | Burst | 1202301 | 吞噬神座 | verified | icon_skill_girl002b_003_png | Y | /Game/CBJQ/UI/T_Unit_girl002b_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl002b | Support | 1202401 | 冻沙激流 | verified | icon_skill_girl002b_004_png | Y | /Game/CBJQ/UI/T_Unit_girl002b_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl007 | Normal | 1007201 | 防御心理 | verified | icon_skill_girl007_001_png | Y | /Game/CBJQ/UI/T_Unit_girl007_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl007 | Burst | 1007301 | 整齐又空虚的白昼 | verified | icon_skill_girl007_003_png | Y | /Game/CBJQ/UI/T_Unit_girl007_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl007 | Support | 1007401 | 黑暗蔓延 | verified | icon_skill_girl007_004_png | Y | /Game/CBJQ/UI/T_Unit_girl007_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl007a | Normal | 1107101 | 厌恶心理 | verified | icon_skill_girl007a_001a_png | Y | /Game/CBJQ/UI/T_Unit_girl007a_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl007a | Burst | 1107301 | 于光明中湮灭 | verified | icon_skill_girl007a_003_png | Y | /Game/CBJQ/UI/T_Unit_girl007a_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl007a | Support | 1107401 | 光芒渗透 | verified | icon_skill_girl007a_004_png | Y | /Game/CBJQ/UI/T_Unit_girl007a_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl020 | Normal | 1020108 | 签香三段 | verified | icon_skill_girl020_001_png | Y | /Game/CBJQ/UI/T_Unit_girl020_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl020 | Burst | 1020301 | 印承三宝 | placeholder_cost_mapping | icon_skill_girl020_003_png | Y | /Game/CBJQ/UI/T_Unit_girl020_Q | Y | unsupported_cost_attribute_sangzhi_Shot_mapped_to_0_placehol |
| girl020 | Support | 1020401 | 蓬尺十寸 | verified | icon_skill_girl020_004_png | Y | /Game/CBJQ/UI/T_Unit_girl020_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl020a | Normal | 1120101 | 镜涌万象 | verified | icon_skill_girl020a_001_02_png | Y | /Game/CBJQ/UI/T_Unit_girl020a_E | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl020a | Burst | 1120301 | 吉煞映照 | verified | icon_skill_girl020a_003_01_png | Y | /Game/CBJQ/UI/T_Unit_girl020a_Q | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |
| girl020a | Support | 1120401 | 异镜来物 | verified | icon_skill_girl020a_004_png | Y | /Game/CBJQ/UI/T_Unit_girl020a_Sup | Y | SkillInfo montage path is preserved; real UE AnimMontage ass |


武器：

| weaponId | 使用 unit | 已导入 | 已导入资产 | 源候选目录 |
|---|---|---|---|---|
| wp01a | girl002, girl002a, girl007, girl007a | Y | /Game/CBJQ/Operators/girl007/Weapons/SM_girl007_Weapon | G:\cbjq_recon\work\characters_unpack\anims\girl002_02\Anim\wp01a; G:\cbjq_recon\work\characters_unpack\anims\girl002a\Anim\wp01a; G:\cbjq_recon\work\characters_unpack\anims\girl002a_02\Anim\wp01a; G:\cbjq_recon\work\characters_unpack\anims\girl002a_03\Anim\wp01a; G:\cbjq_recon\work\characters_unpack\anims\girl007a\Anim\wp01a; G:\cbjq_recon\work\characters_unpack\anims\girl007a_02\Anim\wp01a; G:\cbjq_recon\work\characters_unpack\anims\girl007a_05\Anim\wp01a |
| wp04a | girl001, girl001a, girl020 | Y | /Game/CBJQ/Operators/girl001/Weapons/SM_girl001_Weapon | G:\cbjq_recon\work\characters_unpack\anims\girl001_02\Anim\wp04a; G:\cbjq_recon\anka_pack\animations\girl001_02\Anim\wp04a; G:\cbjq_recon\work\characters_unpack\anims\girl001a\Anim\wp04a; G:\cbjq_recon\anka_pack\animations\girl001a\Anim\wp04a; G:\cbjq_recon\work\characters_unpack\anims\girl001a_02\Anim\wp04a; G:\cbjq_recon\anka_pack\animations\girl001a_02\Anim\wp04a; G:\cbjq_recon\work\characters_unpack\anims\girl001a_03\Anim\wp04a; G:\cbjq_recon\anka_pack\animations\girl001a_03\Anim\wp04a; G:\cbjq_recon\work\characters_unpack\anims\girl020_02\Anim\wp04a; G:\cbjq_recon\work\characters_unpack\anims\girl020_03\Anim\wp04a |
| wp07a | girl002b, girl020a | Y | /Game/CBJQ/Weapons/WP07A/SM_WP07A_Weapon | G:\cbjq_recon\work\characters_unpack\anims\girl002b\Anim\wp07a; G:\cbjq_recon\work\characters_unpack\anims\girl002b_02\Anim\wp07a; G:\cbjq_recon\work\characters_unpack\anims\girl020a\Anim\wp07a; G:\cbjq_recon\work\characters_unpack\anims\girl020a_02\Anim\wp07a; G:\CBJQ_UE5\Evidence\m6\weapon_models\wp07a |
| wp10a | girl001b | Y | /Game/CBJQ/Weapons/WP10A/SM_WP10A_Weapon | G:\cbjq_recon\work\characters_unpack\anims\girl001b\Anim\wp10a; G:\cbjq_recon\anka_pack\animations\girl001b\Anim\wp10a; G:\cbjq_recon\work\characters_unpack\anims\girl001b_02\Anim\wp10a; G:\cbjq_recon\anka_pack\animations\girl001b_02\Anim\wp10a; G:\CBJQ_UE5\Evidence\m6\weapon_models\wp10a |


## C. 动画（每 unit 已导入 Body/Face 与源映射）

| unit | outfit变体 | 已导 Body | 已导 Face | 未导源PSA | 未导分类 |
|---|---|---|---|---|---|
| girl001 | base | 18 | 17 | 78 | fight_body=2, house_body_or_extra=42, house_dialogue_face=34 |
| girl001 | girl001_02 | 5 | 2 | 274 | fight_body=6, house_body_or_extra=68, other=200 |
| girl001 | girl001_03 | 2 | 1 | 14 | fight_body=6, other=8 |
| girl001a | girl001a | 6 | 3 | 270 | fight_body=6, other=264 |
| girl001a | girl001a_02 | 6 | 3 | 252 | fight_body=8, other=244 |
| girl001a | girl001a_03 | 6 | 3 | 230 | fight_body=6, other=224 |
| girl001b | girl001b | 6 | 2 | 252 | fight_body=6, other=246 |
| girl001b | girl001b_02 | 11 | 6 | 340 | fight_body=6, house_body_or_extra=8, other=326 |
| girl002 | base | 11 | 16 | 298 | fight_body=4, house_body_or_extra=24, house_dialogue_face=16, other=254 |
| girl002 | girl002_02 | 3 | 1 | 12 | fight_body=3, other=9 |
| girl002 | girl002_03 | 2 | 1 | 8 | fight_body=3, other=5 |
| girl002 | girl002_04 | 2 | 1 | 8 | fight_body=3, other=5 |
| girl002a | girl002a | 6 | 3 | 396 | fight_body=3, other=393 |
| girl002a | girl002a_02 | 6 | 2 | 393 | fight_body=3, other=390 |
| girl002a | girl002a_03 | 6 | 2 | 389 | fight_body=3, other=386 |
| girl002a | girl002a_04 | 2 | 1 | 7 | fight_body=3, gacha_face=1, other=3 |
| girl002b | girl002b | 5 | 5 | 140 | fight_body=3, other=137 |
| girl002b | girl002b_02 | 5 | 2 | 238 | face_other=3, fight_body=3, manifestation_ikbsface=6, other=226 |
| girl002b | girl002b_03 | 2 | 1 | 9 | fight_body=3, other=6 |
| girl007 | base | 11 | 17 | 291 | fight_body=4, house_body_or_extra=21, house_dialogue_face=14, other=252 |
| girl007a | girl007a | 6 | 5 | 359 | fight_body=3, other=356 |
| girl007a | girl007a_02 | 5 | 2 | 361 | fight_body=3, other=358 |
| girl007a | girl007a_04 | 2 | 1 | 18 | fight_body=3, other=15 |
| girl007a | girl007a_05 | 5 | 2 | 361 | fight_body=3, other=358 |
| girl020 | base | 6 | 15 | 191 | fight_body=3, gacha_face=1, house_body_or_extra=38, house_dialogue_face=28, other=121 |
| girl020 | girl020_02 | 5 | 2 | 121 | fight_body=3, other=118 |
| girl020 | girl020_03 | 5 | 2 | 122 | fight_body=3, other=119 |
| girl020 | girl020_04 | 2 | 1 | 9 | fight_body=3, other=6 |
| girl020a | girl020a | 5 | 2 | 152 | fight_body=19, other=133 |
| girl020a | girl020a_02 | 5 | 2 | 150 | fight_body=11, other=139 |


- 未导入但可用源按分类合计：face_other=3, fight_body=138, gacha_face=2, house_body_or_extra=201, house_dialogue_face=92, manifestation_ikbsface=6, other=5301

- `gacha_face` 示例（2 条）：girl002a_face_gacha_show01.psa, girl020_gacha_show01_face.psa
- `house_body_or_extra` 示例（40 条）：girl001_01_house_bed_sleep01.psa, girl001_01_house_massage_success01.psa, girl001_01_house_arcade_cp01.psa, girl001_01_house_beach_FW01.psa, girl001_01_house_beach_FW02.psa, girl001_01_house_beach_cp01.psa, girl001_01_house_bed_sit01.psa, girl001_01_house_chair_sit01.psa, girl001_01_house_massage_fail01.psa, girl001_01_house_shower.psa, girl001_01_house_sofa_sit01.psa, girl001_01_house_stool_sit01.psa
- `house_dialogue_face` 示例（40 条）：girl001_01_house_dialogue_Tpose.psa, girl001_01_house_dialogue_armshug.psa, girl001_01_house_dialogue_armshug_end01.psa, girl001_01_house_dialogue_armshug_end02.psa, girl001_01_house_dialogue_armshug_loop.psa, girl001_01_house_dialogue_armshug_start.psa, girl001_01_house_dialogue_barsit_end.psa, girl001_01_house_dialogue_barsit_loop.psa, girl001_01_house_dialogue_barsit_start.psa, girl001_01_house_dialogue_deny.psa, girl001_01_house_dialogue_depressed.psa, girl001_01_house_dialogue_depressed02.psa
- `manifestation_ikbsface` 示例（6 条）：girl002b_02_ma_ikbsface_idle03.psa, girl002b_02_ma_ikbsface_idle04.psa, girl002b_02_ma_ikbsface_idle05.psa, girl002b_02_ma_ikbsface_idle06.psa, girl002b_02_ma_ikbsface_idle07.psa, girl002b_02_ma_ikbsface_idle08.psa

- 每条已导入动画的 asset↔源 PSA 映射见 JSON `animations.byUnit.<unit>.outfits.<variant>.importedBody/importedFace`（含 sourceExists 标志）。


## D. 场景 / 互动（house_girlXXX）

| girl | 名字 | umap | BedRoom | RingLock 解锁条件 | 3DRoom文本数 | wj | interact | solo | knee | house动画 face/body | 状态 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| girl001 | 安卡希雅 | Y | GirlBedRoom_1 | 获得安卡希雅-时之重奏【缘音回响】时装后解锁 | 23 | 9 | 17 | 9 | 1 | 60/322 | 已导入 |
| girl002 | 里芙 | Y | GirlBedRoom_2 | 获得里芙-无限之视【爱意凝晶】时装后解锁 | 18 | 2 | 10 | 9 | 1 | 31/71 | 未导 |
| girl003 | 妮塔 | Y | GirlBedRoom_3 | - | 22 | 8 | 5 | 8 | 0 | 31/56 | 未导 |
| girl004 | 芙提雅 | Y | GirlBedRoom_4 | - | 22 | 4 | 10 | 5 | 1 | 31/49 | 未导 |
| girl005 | 茉莉安 | Y | GirlBedRoom_5 | 获得茉莉安-霄鹰【纯白恋羽】时装后解锁 | 22 | 8 | 9 | 4 | 3 | 31/138 | 未导 |
| girl006 | 晴 | Y | GirlBedRoom_6 | - | 20 | 5 | 6 | 6 | 1 | 28/48 | 未导 |
| girl007 | 琴诺 | Y | GirlBedRoom_7 | - | 20 | 4 | 13 | 6 | 0 | 30/57 | 未导 |
| girl008 | 芬妮 | Y | GirlBedRoom_8 | 获得芬妮-辉耀【绽于恋时】时装后解锁 | 20 | 8 | 9 | 8 | 1 | 30/108 | 未导 |
| girl010 | 肴 | Y | GirlBedRoom_10 | 获得肴-夜天光【暖夜情醺】时装后解锁 | 22 | 4 | 7 | 5 | 1 | 39/157 | 未导 |
| girl011 | 恩雅 | Y | GirlBedRoom_11 | - | 25 | 8 | 5 | 4 | 1 | 40/89 | 未导 |
| girl012 | 猫汐尔 | Y | GirlBedRoom_12 | - | 23 | 10 | 5 | 5 | 0 | 33/48 | 未导 |
| girl013 | 瑟瑞斯 | Y | GirlBedRoom_13 | - | 22 | 16 | 9 | 5 | 0 | 36/147 | 未导 |
| girl014 | 辰星 | Y | GirlBedRoom_14 | 获得辰星-琼弦【欣描红妆】时装后解锁 | 23 | 10 | 9 | 4 | 1 | 45/92 | 未导 |
| girl015 | 凯茜娅 | Y | GirlBedRoom_15 | 获得凯茜娅-狂诗【星抚恋音】时装后解锁 | 15 | 5 | 6 | 5 | 1 | 32/97 | 未导 |
| girl016 | 伊切尔 | Y | GirlBedRoom_16 | - | 15 | 4 | 5 | 5 | 0 | 36/50 | 未导 |
| girl017 | 苔丝 | Y | GirlBedRoom_17 | 获得苔丝-绮幻【恋如花舞】时装后解锁 | 16 | 7 | 6 | 5 | 1 | 31/126 | 未导 |
| girl018 | 薇蒂雅 | Y | GirlBedRoom_18 | - | 14 | 5 | 5 | 5 | 0 | 41/89 | 未导 |
| girl020 | 卜卜 | Y | GirlBedRoom_20 | - | 8 | 4 | 6 | 5 | 0 | 40/105 | 未导 |
| girl021 | 奈莉德 | Y | GirlBedRoom_21 | - | 8 | 1 | 6 | 5 | 0 | 33/122 | 未导 |
| girl022 | 克罗瑞娜 | Y | GirlBedRoom_22 | - | 6 | 4 | 5 | 5 | 0 | 35/42 | 未导 |
| girl023 | 米娅 | Y | GirlBedRoom_23 | - | 6 | 5 | 6 | 5 | 0 | 20/85 | 未导 |


- girl001 已导入：{"ok": true, "source_meshes": 48, "source_instances": 72, "source_materials": 46, "meshes": 48, "instances_placed": 72, "textures": 78, "textures_missing": ["house_girl001_wj002_video_d"], "materials": 44, "fallback_count": 2, "fallback_materials": ["BasicShapeMaterial", "house_girl001_wj002_video_inst"], "anims_imported": 14, "map_saved": true}

- girl001 磁盘核对：{"meshes": 48, "textures": 79, "materials": 47, "mapExists": true}

- 未导入其他角色可复用：{"ui": ["Script/UMG/GirlRoom (Lua, not decompiled)", "uw_dorm_master_ring.lua (RingLock UI)"], "dialogues": "3DRoom* text packs: girl001 (24 RM files), plus girl002/003/006/013/014/015/016 in DLC folders", "anims": "anka_pack/animations/<girl>_01 house_dialogue_* (face) / Anim/house house_* (body) + characters_unpack/anims/<variant> AnimPart00 house_clips", "blueprints": "G:/cbjq_recon/dorm_pack/raw/Blueprints/House/InteractItems (BP_HouseCanInteractActor etc), Script/House/{House,HouseBedroom,HouseGirlLove,HouseTalk}.lua"}


## E. 音频 / UI / Spine

| 音频资产 | 来源 | 源存在 | 类别 |
|---|---|---|---|
| SFX_Burst | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Burst_Slot0.wav | Y | decoded_wem_or_voice_src |
| SFX_Burst_Slot0 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Burst_Slot0.wav | Y | decoded_wem_or_voice_src |
| SFX_Burst_Slot1 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Burst_Slot1.wav | Y | decoded_wem_or_voice_src |
| SFX_Burst_Slot2 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Burst_Slot2.wav | Y | decoded_wem_or_voice_src |
| SFX_Fire | G:\cbjq_recon\anka_pack\voice\wav\Play_Mo_girl001_fire01_072.wav | Y | real_voice_clip |
| SFX_Hit | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Hit.wav | Y | decoded_wem_or_voice_src |
| SFX_Skill | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Skill_Slot0.wav | Y | decoded_wem_or_voice_src |
| SFX_Skill_Slot0 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Skill_Slot0.wav | Y | decoded_wem_or_voice_src |
| SFX_Skill_Slot1 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Skill_Slot1.wav | Y | decoded_wem_or_voice_src |
| SFX_Skill_Slot2 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Skill_Slot2.wav | Y | decoded_wem_or_voice_src |
| SFX_Voice | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Voice_Slot0.wav | Y | decoded_wem_or_voice_src |
| SFX_Voice_Slot0 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Voice_Slot0.wav | Y | decoded_wem_or_voice_src |
| SFX_Voice_Slot1 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Voice_Slot1.wav | Y | decoded_wem_or_voice_src |
| SFX_Voice_Slot2 | G:\CBJQ_UE5\Pipeline\ue\voice_src\SFX_Voice_Slot2.wav | Y | decoded_wem_or_voice_src |


- voice_src wem（6）：1049139920.wem, 181064393.wem, 70669005.wem, 825839145.wem, 863989797.wem, 882923689.wem；voice_wav（6）：Vo_girl002_burst.wav, Vo_girl002_enter.wav, Vo_girl002_skill.wav, Vo_girl007_burst.wav, Vo_girl007_enter.wav, Vo_girl007_skill.wav

- UI 资产（50）：T_Portrait_Girl001[自渲染占位（三槽/四槽头像，来源角色], T_Portrait_Girl002[自渲染占位（三槽/四槽头像，来源角色], T_Portrait_Girl007[自渲染占位（三槽/四槽头像，来源角色], T_Portrait_Girl020[自渲染占位（三槽/四槽头像，来源角色], T_Skill_girl001_E[早期自绘/后替换为原版 skill ], T_Skill_girl001_Q[早期自绘/后替换为原版 skill ], T_Skill_girl002_E[早期自绘/后替换为原版 skill ], T_Skill_girl002_Q[早期自绘/后替换为原版 skill ], T_Skill_girl007_E[早期自绘/后替换为原版 skill ], T_Skill_girl007_Q[早期自绘/后替换为原版 skill ], T_UnitPortrait_girl001[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl001a[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl001b[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl002[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl002a[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl002b[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl007[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl007a[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl020[自渲染占位（各 unit 角色近景裁], T_UnitPortrait_girl020a[自渲染占位（各 unit 角色近景裁], T_Unit_girl001_E[原版 Paper2D SkillIn], T_Unit_girl001_Q[原版 Paper2D SkillIn], T_Unit_girl001_Sup[unknown], T_Unit_girl001a_E[原版 Paper2D SkillIn], T_Unit_girl001a_Q[原版 Paper2D SkillIn], T_Unit_girl001a_Sup[unknown], T_Unit_girl001b_E[原版 Paper2D SkillIn], T_Unit_girl001b_Q[原版 Paper2D SkillIn], T_Unit_girl001b_Sup[unknown], T_Unit_girl002_E[原版 Paper2D SkillIn], T_Unit_girl002_Q[原版 Paper2D SkillIn], T_Unit_girl002_Sup[unknown], T_Unit_girl002a_E[原版 Paper2D SkillIn], T_Unit_girl002a_Q[原版 Paper2D SkillIn], T_Unit_girl002a_Sup[unknown], T_Unit_girl002b_E[原版 Paper2D SkillIn], T_Unit_girl002b_Q[原版 Paper2D SkillIn], T_Unit_girl002b_Sup[unknown], T_Unit_girl007_E[原版 Paper2D SkillIn], T_Unit_girl007_Q[原版 Paper2D SkillIn], T_Unit_girl007_Sup[unknown], T_Unit_girl007a_E[原版 Paper2D SkillIn], T_Unit_girl007a_Q[原版 Paper2D SkillIn], T_Unit_girl007a_Sup[unknown], T_Unit_girl020_E[原版 Paper2D SkillIn], T_Unit_girl020_Q[原版 Paper2D SkillIn], T_Unit_girl020_Sup[unknown], T_Unit_girl020a_E[原版 Paper2D SkillIn], T_Unit_girl020a_Q[原版 Paper2D SkillIn], T_Unit_girl020a_Sup[unknown]

- Spine/Live2D：{"dirs": [{"path": "G:\\cbjq_recon\\anka_pack\\images\\Game\\Spine", "fileCount": 13}, {"path": "G:\\cbjq_recon\\dorm_pack\\raw\\Environment\\09House", "fileCount": 16742}, {"path": "G:\\cbjq_recon\\export\\text\\Settings\\item\\spine", "fileCount": 2}], "toolsRecorded": ["CBUnpack3", "live2dhub scripts（仅记录，未导入）"], "notes": "Spine/Live2D 资源未导入；dorm_pack 仅 house_girl020_interact002/SPINE 已解包，anka_pack/images/Game/Spine 为立绘 Spine 源目录"}


## 外部交叉核对（AnitAmend）

- 快照：`C:\Users\曹力文\AppData\Local\Temp\anitamend\tree.json` available=True；PR17 `tools/build_36227.py`（3.6.0.227 覆盖包构建脚本，289 行）。

- 核对结果：{"modelGirlDirs": 87, "modelDirSample": ["girl001_01", "girl001_01a", "girl001_03", "girl001b_02", "girl002_01", "girl002_03", "girl002_04", "girl002a_02", "girl002a_03", "girl002a_04", "girl002b", "girl002b_02", "girl003_01", "girl004_01", "girl004_01a", "girl004_04", "girl004_05", "girl004_06", "girl004a_02", "girl004a_03"], "localVariantsChecked": 36, "localModelDirMatches": 21, "matchedSample": ["girl001_03", "girl001b_02", "girl002_03", "girl002_04", "girl002a_02", "girl002a_03", "girl002a_04", "girl002b", "girl002b_02", "girl007a", "girl007a_02", "girl001_01(alias)", "girl001_01(alias)", "girl001_01(alias)", "girl002_01(alias)"], "sceneInteractionShowDirs": 8, "sceneDirSample": ["Girl002b_02", "Girl003a_02", "Girl005b_02", "Girl008b", "Girl010b_02", "Girl011a", "Girl014b_02", "Girl015a_02"], "anitSubLevelBeds": 21, "localSubLevelBeds": 21, "subLevelSetsEqual": true, "resourceIdTabl


## 缺口

- 共 46 条，详见 `gaps.md` 与 JSON `gaps`。
