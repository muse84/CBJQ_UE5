# 缺口清单（asset_id_map gaps）

自动生成，共 46 条（按 area 分组）。


## anim

- **G041** `variant_house_*` — girl001 之外的 house 身体/对话动画未导入；girl001 已导 3+3 条身体（stand/knee/watchtv + thank/controller_stand/pub_idle）+ 4 条对话脸，QTE 成功用 house_thank01  
  后续：从 anka_pack/animations/<girl>_01/Anim/house 与 characters_unpack/anims/<variant>/AnimPart00 按需导入；名字见 animations 节点
- **G042** `manifestation_ikbsface / ul_shy / gacha` — 源里可用但未导入（见 animations.notableUnimportedSamples，共 7 类 5743 条未导源 PSA）  
  后续：做对应 unit 演出/技能/展示时，从 characters_unpack/anims/<variant>/AnimPart00 或 anka_pack/animations/<variant>/AnimPart00 导入对应 PSA
- **G043** `montage` — SkillInfo 的 AM_girlXXX_skill/NN 蒙太奇未导入，C++ 使用 MontageLength 时间轴  
  后续：如要真实动作演出，解包 Montage+对应 Sequence 资产后绑定

## audio

- **G037** `voice_src wem<->Vo_wav` — 6 个 wem 与 6 个 Vo_girl002/007_{burst,enter,skill}.wav 只有组级对应，逐条文件对应未落盘  
  后续：重新用 vgmstream 解码时输出 hash/name 映射表或读原 bnk 事件表
- **G038** `SFX_Hit` — 是受击人声不是武器命中拟音；Weapon.bnk/Character_Common.bnk 媒体 ID 未解析  
  后续：解析 bnk media id 或从 anka_pack/voice/wav 找武器命中音

## house_scene

- **G020** `girl002..girl023 (20 maps)` — 数据层已补齐（21/21 有 3DRoom 文本来源 dorm_pack；env/interact/solo/wj 目录与动画数量入表），但仍未导入场景：dorm_unpack 只导出了 house_girl001_rich.json，其余 20 个场景没有 rich.json（需用 DormGeoExtract + DormMatExtract + DormTexExport 逐场景重跑，且缺各自灯光/机位标定）  
  后续：先对 girl002/girl007 运行 DormGeoExtract（读 D:/cbjq/game paks）产出 rich geometry，再用 import_house_scene 参数化导入；当前 C++ CBJQHouseGameMode 已支持 -CBJQHouse=<girl>（缺该场景地图会落回 girl001 逻辑）
- **G021** `girl001` — 原纹理缺失：house_girl001_wj002_video_d（只读源 raw_textures 无 house_girl001_wj002_video_d.png）  
  后续：已导入替代贴图 house_girl001_wj002_t01_d 并建 MI_House_house_girl001_wj002_video_inst / MI_House_BasicShapeMaterial；地图实际引用 WorldOpaque 槽位 0（见 video_material_fix_report），原视频贴图需从原版视频屏/PAK 另取
- **G022** `girl001` — 导入报告计材质回退 WorldOpaque：BasicShapeMaterial（rich.json 中无 mesh slot 引用；地图实际引用 0 槽位）  
  后续：如需真实画面：替换替代贴图为原版视频屏贴图；BasicShape 占位可不处理
- **G023** `girl001` — 导入报告计材质回退 WorldOpaque：house_girl001_wj002_video_inst（rich.json 中无 mesh slot 引用；地图实际引用 0 槽位）  
  后续：如需真实画面：替换替代贴图为原版视频屏贴图；BasicShape 占位可不处理
- **G045** `lighting` — girl001 场景用自建简化日光+4 点光，非原 house 光照/后处理  
  后续：若要还原原版氛围，从 house_girl001.umap / house001_light 导出灯光与 postprocess 参数
- **G046** `house_map_count discrepancy` — 任务简报称 23 个 house_girlXXX，但 raw Maps/House 实际 21 个（girl001-008,010-018,020-023）；Environment/09House 另有 girl000 公共家具 7 个目录  
  后续：以实测 21 个为准；若新版游戏新增 girl019/girl009，请重新解包对照

## house_unlock

- **G024** `girl003` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl003 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G025** `girl004` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl004 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G026** `girl006` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl006 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G027** `girl007` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl007 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G028** `girl011` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl011 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G029** `girl012` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl012 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G030** `girl013` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl013 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G031** `girl016` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl016 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G032** `girl018` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl018 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G033** `girl020` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl020 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G034** `girl021` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl021 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G035** `girl022` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl022 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件
- **G036** `girl023` — house.txt（all_language/ui 与 language 两份）均无 RingLock.girl023 行；推断为默认解锁/无门槛  
  后续：以当前推断处理；如新版 PAK 出现该行再补条件

## other_character

- **G002** `girl003` — 未接角色（妮塔）：2 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G003** `girl004` — 未接角色（芙提雅）：4 形态 / 14 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G004** `girl005` — 未接角色（茉莉安）：4 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G005** `girl006` — 未接角色（晴）：3 形态 / 8 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G006** `girl008` — 未接角色（芬妮）：4 形态 / 18 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G007** `girl010` — 未接角色（肴）：3 形态 / 12 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G008** `girl011` — 未接角色（恩雅）：3 形态 / 11 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G009** `girl012` — 未接角色（猫汐尔）：3 形态 / 8 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G010** `girl013` — 未接角色（瑟瑞斯）：3 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G011** `girl014` — 未接角色（辰星）：3 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G012** `girl015` — 未接角色（凯茜娅）：3 形态 / 13 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G013** `girl016` — 未接角色（伊切尔）：1 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G014** `girl017` — 未接角色（苔丝）：2 形态 / 5 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G015** `girl018` — 未接角色（薇蒂雅）：2 形态 / 6 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G016** `girl021` — 未接角色（奈莉德）：1 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G017** `girl022` — 未接角色（克罗瑞娜）：1 形态 / 2 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G018** `girl023` — 未接角色（米娅）：1 形态 / 3 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G019** `girl024` — 未接角色（）：1 形态 / 2 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补

## ref

- **G044** `AnitAmend resource ID table` — AnitAmend 仓库只有 ResourceAmend.lua + 模型/House/Scene 局部资产，没有资源 ID→路径表；无法用它核对 skin/skill ID  
  后续：需要时用资源 ID 表可从 Riki-Universal 的 resource.txt（PR17 中已移除）或官方配置表另取；当前以本地 cardskin/resource/SkillInfo 为准

## skill

- **G001** `1020301` — girl020 / 印承三宝 标记 placeholder_cost_mapping: unsupported_cost_attribute_sangzhi_Shot_mapped_to_0_placeholder  
  后续：核对 SkillInfo costKind=sangzhi_Shot 对应的真实资源类型；若为占位需补 CBJQTypes 资源枚举与 HUD 显示

## ui

- **G039** `portraits` — 10 个 T_UnitPortrait_* 与 4 个 T_Portrait_Girl* 仍为自渲染占位；只读源里只有 anka_pack/images/Game/Spine/Hero/Girl001b 的 Spine 贴图（Live2D），icon_src 196 张仅 skill 图标 + 1 张战斗背景，无原版 FashionHead/Portrait 图；ue4tool cutsprite 批量导出需另起 PAK_UI 流程  
  后续：如需原版头像：对 PAK_Game_UI_* 用 ue4tool cutsprite 导出 Icon/FashionHead 与 Icon/FashionIcon 图集后替换（参考 icon_src 导出流程）
- **G040** `T_Skill_girl00X_E/Q` — 早期自绘后被原版 skill 图标裁切替换，仍非完整 HUD 布局/等级框  
  后续：如需原版 HUD 外观从 PAK_UI 解完整图集，当前 HUD 视觉已够用
