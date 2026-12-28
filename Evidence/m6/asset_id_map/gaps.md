# 缺口清单（asset_id_map gaps）

自动生成，共 79 条（按 area 分组）。


## anim

- **G073** `variant_house_*` — girl001 之外的 house 身体/对话动画未导入；girl001 也只导了 3 条身体 + 4 条对话脸  
  后续：从 anka_pack/animations/<girl>_01/Anim/house 与 characters_unpack/anims/<variant>/AnimPart00 按需导入；名字见 animations 节点
- **G074** `manifestation_ikbsface / ul_shy / gacha` — 源里可用但未导入（见 animations.notableUnimportedSamples，共 7 类 5747 条未导源 PSA）  
  后续：做对应 unit 演出/技能/展示时，从 characters_unpack/anims/<variant>/AnimPart00 或 anka_pack/animations/<variant>/AnimPart00 导入对应 PSA
- **G075** `montage` — SkillInfo 的 AM_girlXXX_skill/NN 蒙太奇未导入，C++ 使用 MontageLength 时间轴  
  后续：如要真实动作演出，解包 Montage+对应 Sequence 资产后绑定

## audio

- **G069** `voice_src wem<->Vo_wav` — 6 个 wem 与 6 个 Vo_girl002/007_{burst,enter,skill}.wav 只有组级对应，逐条文件对应未落盘  
  后续：重新用 vgmstream 解码时输出 hash/name 映射表或读原 bnk 事件表
- **G070** `SFX_Hit` — 是受击人声不是武器命中拟音；Weapon.bnk/Character_Common.bnk 媒体 ID 未解析  
  后续：解析 bnk media id 或从 anka_pack/voice/wav 找武器命中音

## house_scene

- **G032** `girl002` — 场景未导入（house_girl002.umap 存在，env 目录 22 个，3DRoom 文本 1 个，house 动画 face=31/body=71）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl002RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G033** `girl003` — 场景未导入（house_girl003.umap 存在，env 目录 21 个，3DRoom 文本 1 个，house 动画 face=31/body=56）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl003RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G034** `girl004` — 场景未导入（house_girl004.umap 存在，env 目录 20 个，3DRoom 文本 0 个，house 动画 face=31/body=49）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl004RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G035** `girl005` — 场景未导入（house_girl005.umap 存在，env 目录 24 个，3DRoom 文本 0 个，house 动画 face=31/body=138）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl005RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G036** `girl006` — 场景未导入（house_girl006.umap 存在，env 目录 18 个，3DRoom 文本 1 个，house 动画 face=28/body=48）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl006RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G037** `girl007` — 场景未导入（house_girl007.umap 存在，env 目录 23 个，3DRoom 文本 0 个，house 动画 face=30/body=57）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl007RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G038** `girl008` — 场景未导入（house_girl008.umap 存在，env 目录 26 个，3DRoom 文本 0 个，house 动画 face=30/body=108）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl008RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G039** `girl010` — 场景未导入（house_girl010.umap 存在，env 目录 17 个，3DRoom 文本 0 个，house 动画 face=39/body=157）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl010RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G040** `girl011` — 场景未导入（house_girl011.umap 存在，env 目录 18 个，3DRoom 文本 0 个，house 动画 face=40/body=89）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl011RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G041** `girl012` — 场景未导入（house_girl012.umap 存在，env 目录 20 个，3DRoom 文本 0 个，house 动画 face=33/body=48）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl012RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G042** `girl013` — 场景未导入（house_girl013.umap 存在，env 目录 30 个，3DRoom 文本 1 个，house 动画 face=36/body=147）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl013RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G043** `girl014` — 场景未导入（house_girl014.umap 存在，env 目录 24 个，3DRoom 文本 2 个，house 动画 face=45/body=92）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl014RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G044** `girl015` — 场景未导入（house_girl015.umap 存在，env 目录 17 个，3DRoom 文本 1 个，house 动画 face=32/body=97）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl015RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G045** `girl016` — 场景未导入（house_girl016.umap 存在，env 目录 14 个，3DRoom 文本 1 个，house 动画 face=36/body=50）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl016RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G046** `girl017` — 场景未导入（house_girl017.umap 存在，env 目录 19 个，3DRoom 文本 0 个，house 动画 face=31/body=126）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl017RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G047** `girl018` — 场景未导入（house_girl018.umap 存在，env 目录 15 个，3DRoom 文本 0 个，house 动画 face=41/body=89）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl018RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G048** `girl020` — 场景未导入（house_girl020.umap 存在，env 目录 15 个，3DRoom 文本 0 个，house 动画 face=40/body=105）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl020RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G049** `girl021` — 场景未导入（house_girl021.umap 存在，env 目录 12 个，3DRoom 文本 0 个，house 动画 face=33/body=122）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl021RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G050** `girl022` — 场景未导入（house_girl022.umap 存在，env 目录 14 个，3DRoom 文本 0 个，house 动画 face=35/body=42）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl022RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G051** `girl023` — 场景未导入（house_girl023.umap 存在，env 目录 17 个，3DRoom 文本 0 个，house 动画 face=20/body=85）  
  后续：参考 girl001 流程：用同一 rich.json 导出/导入，按需取 3DRoom Girl023RM*.txt 与 RingLock 条件；先评估源是否齐全
- **G052** `girl001` — 纹理缺失：house_girl001_wj002_video_d  
  后续：从原版 House/09House 对应目录或 AnitAmend House 模块取；当前回退 WorldOpaque
- **G053** `girl001` — 材质回退 WorldOpaque：BasicShapeMaterial  
  后续：补对应的纹理/材质参数（BasicShapeMaterial 可忽略；video 屏需视频贴图或占位）
- **G054** `girl001` — 材质回退 WorldOpaque：house_girl001_wj002_video_inst  
  后续：补对应的纹理/材质参数（BasicShapeMaterial 可忽略；video 屏需视频贴图或占位）
- **G078** `lighting` — girl001 场景用自建简化日光+4 点光，非原 house 光照/后处理  
  后续：若要还原原版氛围，从 house_girl001.umap / house001_light 导出灯光与 postprocess 参数
- **G079** `house_map_count discrepancy` — 任务简报称 23 个 house_girlXXX，但 raw Maps/House 实际 21 个（girl001-008,010-018,020-023）；Environment/09House 另有 girl000 公共家具 7 个目录  
  后续：以实测 21 个为准；若新版游戏新增 girl019/girl009，请重新解包对照

## house_text

- **G068** `girl004,girl005,girl007,girl008,girl010,girl011,girl012,girl017,girl018,girl020,girl021,girl022,girl023` — 这些 house 角色无 3DRoom 文本（recon 3DRoom* 只含 girl001/002/003/006/013/014/015/016）  
  后续：从新版 PAK 的 Settings/all_language/cartoon/3DRoom_DLC* 或 AnitAmend Plot 模块补；当前不要假设有台词

## house_unlock

- **G055** `girl003` — house.txt 无 RingLock.girl003 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G056** `girl004` — house.txt 无 RingLock.girl004 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G057** `girl006` — house.txt 无 RingLock.girl006 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G058** `girl007` — house.txt 无 RingLock.girl007 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G059** `girl011` — house.txt 无 RingLock.girl011 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G060** `girl012` — house.txt 无 RingLock.girl012 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G061** `girl013` — house.txt 无 RingLock.girl013 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G062** `girl016` — house.txt 无 RingLock.girl016 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G063** `girl018` — house.txt 无 RingLock.girl018 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G064** `girl020` — house.txt 无 RingLock.girl020 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G065** `girl021` — house.txt 无 RingLock.girl021 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G066** `girl022` — house.txt 无 RingLock.girl022 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处
- **G067** `girl023` — house.txt 无 RingLock.girl023 行（无解锁门槛记录）  
  后续：在 house.txt / 任务配置里核对是否默认解锁或条件在别处

## other_character

- **G014** `girl003` — 未接角色（妮塔）：2 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G015** `girl004` — 未接角色（芙提雅）：4 形态 / 14 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G016** `girl005` — 未接角色（茉莉安）：4 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G017** `girl006` — 未接角色（晴）：3 形态 / 8 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G018** `girl008` — 未接角色（芬妮）：4 形态 / 18 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G019** `girl010` — 未接角色（肴）：3 形态 / 12 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G020** `girl011` — 未接角色（恩雅）：3 形态 / 11 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G021** `girl012` — 未接角色（猫汐尔）：3 形态 / 8 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G022** `girl013` — 未接角色（瑟瑞斯）：3 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G023** `girl014` — 未接角色（辰星）：3 形态 / 10 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G024** `girl015` — 未接角色（凯茜娅）：3 形态 / 13 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G025** `girl016` — 未接角色（伊切尔）：1 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G026** `girl017` — 未接角色（苔丝）：2 形态 / 5 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G027** `girl018` — 未接角色（薇蒂雅）：2 形态 / 6 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G028** `girl021` — 未接角色（奈莉德）：1 形态 / 4 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G029** `girl022` — 未接角色（克罗瑞娜）：1 形态 / 2 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G030** `girl023` — 未接角色（米娅）：1 形态 / 3 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补
- **G031** `girl024` — 未接角色（）：1 形态 / 2 时装，未导入骨骼网格/贴图/技能  
  后续：只在需要时按 girl001/002/007/020 流程从 work/characters_unpack/{meshes,anims} 导入；源缺的变体到原版 PAK 或 AnitAmend Model 目录补

## ref

- **G077** `AnitAmend resource ID table` — AnitAmend 仓库只有 ResourceAmend.lua + 模型/House/Scene 局部资产，没有资源 ID→路径表；无法用它核对 skin/skill ID  
  后续：需要时用资源 ID 表可从 Riki-Universal 的 resource.txt（PR17 中已移除）或官方配置表另取；当前以本地 cardskin/resource/SkillInfo 为准

## skill

- **G011** `1020301` — girl020 / 印承三宝 标记 placeholder_cost_mapping: unsupported_cost_attribute_sangzhi_Shot_mapped_to_0_placeholder  
  后续：核对 SkillInfo costKind=sangzhi_Shot 对应的真实资源类型；若为占位需补 CBJQTypes 资源枚举与 HUD 显示

## skill_icon

- **G003** `1001401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G004** `1101401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G005** `1201401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G006** `1002401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G007** `1102401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G008** `1202401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G009** `1007401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G010** `1107401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G012** `1020401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S
- **G013** `1120401` — Support 图标未导入（HUD 只用了 E/Q 两图标）  
  后续：从 icon_src 中找该 unit 的 Support 图标候选或解包后导入 T_Unit_<unit>_S

## ui

- **G071** `portraits` — 10 个 T_UnitPortrait_* 与 4 个 T_Portrait_Girl* 为自渲染占位，非原版头像  
  后续：从 PAK_UI 或 anka_pack/images 取原版 portrait 图替换（可选）
- **G072** `T_Skill_girl00X_E/Q` — 早期自绘后被原版 skill 图标裁切替换，仍非完整 HUD 布局/等级框  
  后续：如需原版 HUD 外观从 PAK_UI 解完整图集，当前 HUD 视觉已够用

## weapon

- **G001** `wp07a` — 无网格/MI 资产（units: girl002b, girl020a）  
  后续：在原版 PAK 中定位 Character/Hero/<girl> 或 weapon_wp07a 网格（可参考 umodel/UE4 解包 D:\cbjq\_umodel_probe_paks 或 AnitAmend Model 目录），按 wp04a 流程 gLTF 导入并绑 WeaponMesh
- **G002** `wp10a` — 无网格/MI 资产（units: girl001b）  
  后续：在原版 PAK 中定位 Character/Hero/<girl> 或 weapon_wp10a 网格（可参考 umodel/UE4 解包 D:\cbjq\_umodel_probe_paks 或 AnitAmend Model 目录），按 wp04a 流程 gLTF 导入并绑 WeaponMesh
- **G076** `weapon source mesh` — 除 wp04a（asset_pilot_recon/weapon_wp04a_001a）外，未在 recon 发现 wp01a/wp10a/wp07a 网格；base girl002/007 武器资产 SM_girl002_007_Weapon 存在（来源 README 记录）  
  后续：核对 base SM_girl002/007_Weapon 来源是否可复用；新武器从原版 PAK Characters/Girl/<girl>/Weapon 解包
