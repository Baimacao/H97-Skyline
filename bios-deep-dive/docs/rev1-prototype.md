# H97 Skyline V20 · OPT-ReBAR-menu-rev1（离线实验原型，未实机，不是可刷成品）

> 目标：把原来只能在 Windows 里用 `ReBarState.exe` 改的 ReBAR 大小，做成 BIOS Setup 里可见、可用方向键选择的**真正 HII 设置项**，位置在「高级 → PCI 系统设置」。它改的是 Setup 表单及变量定义，不是示意图或只改字。
>
> **只验证到静态/结构层。没有刷写、没有重启、没有 UEFI 运行时。** 原厂 Setup 从未出现自定义 `EFI_IFR_VARSTORE_EFI`；AMI TSE 浏览器是否显示这一项、ConfigRouting 是否保存它、现有 NvramSmi 白名单是否放行、ReBAR 是否实际分配，全部要实机才能确认。文件名带 `DO-NOT-FLASH`；不要把它当成比 V20 更安全，也不要先拿它试机。

## 1. 产物与基线

- 候选：`H97-PRO-GAMER-2503-Skyline-V20-OPT-ReBAR-menu-rev1_PRIVATE-EXPERIMENTAL-DO-NOT-FLASH.bin`
- 大小：8,388,608 B。
- SHA-256：`b9811de1754894fdae258d3feec1770fdfe194e2fc97db0a826896a7fd0823ff`（私有构建清单中的 SHA-256）。
- 只读基线 V20：SHA-256 `a3ad575d28688cf984f7d37aaf2ea87a4467b6f579b6c1f49c24cdd3bbda4886`，未改。
- V19、V3、Feature rev28、MC-A/MC-B 和 BA 主题资产均未改。rev1 以 V20 为基线，**没有混入 rev28 微码**，两份启动卷仍与 V20 逐字节相同。
- 生成器：私有研究仓库中的`build_rebar_ui_rev1.py`、`verify_rev1.py`、`rev1-info.json`与独立回读日志；本公开仓库仅收录整理后的说明和研究工具，不含候选二进制。

## 2. 目标效果与真实变量

在原有 `Setup` 表单 **1039「PCI 系统设置」**末尾（原「PCIe 设置」子页之后）新增一项 `ReBAR 最大 BAR 大小`，中文帮助说明开启条件。七档下拉值直接写入现有 ReBarDxe 已经读取的变量：

| 菜单文字 | 写入的 1 字节 `ReBarState` | 现有驱动语义（下次启动 PCI 枚举时） |
|---|---:|---|
| 关闭（默认档） | `0` | 不挂钩，保持原厂行为；变量不存在时驱动也按0处理 |
| 512 MB | `9` | 最多取到硬件允许的 `2^9 MB`，按显卡支持列表向下选 |
| 1 GB | `10` | 上限 `2^10 MB`，实际取支持值 |
| 2 GB | `11` | 上限 `2^11 MB`，实际取支持值 |
| 4 GB | `12` | 上限 `2^12 MB`，实际取支持值 |
| 8 GB | `13` | 上限 `2^13 MB`，实际取支持值 |
| 不限（最大支持） | `32` | README 的 unlimited 档；驱动取显卡支持的最大值 |

变量：Name `ReBarState`，GUID `A3C5B77A-C88F-4A93-BF1C-4A92A32C65CE`，属性 `NV|BOOTSERVICE_ACCESS|RUNTIME_ACCESS=7`，大小1字节。上游 `ReBarState.exe` 使用同一变量/GUID；本原型只是把设置入口搬进 Setup。

**没有改 ReBarDxe 一个字节**：候选中它在主卷 `0x589d68`，长2,578 B，与 V20 原 `0x589c40` 的驱动逐字节相同。驱动只提供 PE32 + UI_NAME，不含 HII；新增的可见入口来自 Setup。它仍要求成功启动含该驱动的固件，并满足 Above 4G 开启、CSM 关闭等条件。选择后是“保存并重启”生效，不是运行时热改。是否显示/保存未实机确认。

## 3. 实际改了什么

只改主 FV 的 **Setup FFS**（GUID `D7079489-FE99-43D8-9A21-79EC328CAC21`，raw 起始仍 `0x53a548`）。Setup 的 PE32 代码段逐字节不动；只重建其 HII 表里的表单/字符串并重新 LZMA 压缩。

| 对象 | V20 | rev1 | 说明 |
|---|---:|---:|---|
| Setup FFS | 241,717 B | 242,011 B | LZMA/FFS 头体校验和已重算，解压回读一致；PE32 段相同 |
| Setup HII 表（type `0x18` payload） | 1,239,383 B | 1,243,999 B | 仍17个包：9个语言字符串包 + 8个表单包 |
| IFR（8个 type2 表单包串接） | 192,045 B | 192,218 B | +173 B=37 B VARSTORE_EFI +136 B（ONE_OF 38 + 7×14 options） |
| IFR 包3（原 `0x163d1`，长85,467） | 85,467 B | 85,640 B | 含高级/PCI 表单；包长字段更新；其余7个表单包逐字节同旧 |
| 九个语言包 | 各4,100槽位 | 各4,109槽位 | 原字符串逐条不变，只在末尾加 SID 4100..4108；中文仅 `chs` 用中文，其余用英文 |

新增 IFR 记录（偏移相对解压后的 IFR 串接缓冲，不是 SPI raw偏移）：

1. 在包3 varstores 末尾、首个 FORM 之前原偏移 `0x16825` 插入 **`EFI_IFR_VARSTORE_EFI`**（opcode `0x26`，37 B）：VarStoreId **28**（该 formset 原有1..27，无冲突），GUID、属性、size、Name 如上。
2. 在表单1039（`Advanced` form1030 通过 REF/prompt SID3766 指向它）的末尾、原 END 之前插入 **`EFI_IFR_ONE_OF`**（opcode `0x05`，38 B；新 IFR 偏移 `0x16c09`）及7条 `EFI_IFR_ONE_OF_OPTION`（opcode `0x09`，各14 B），总136 B：
   - QuestionId `0xE001`，检查过与原有问题 ID 不冲突；VarStoreId28、VarOffset0；类型 u8，显示十进制；Question/OneOf flags `0x10/0x10`（`RESET_REQUIRED` + UINT_DEC u8，沿用模板格式）。
   - Prompt SID4100，Help SID4101；选项 SID4102..4108；Option值分别是 `0,9,10,11,12,13,32`，默认档为「关闭」(`flags=0x30` 标准/制造默认)。所有新值均放得进1字节。
3. 原有87个表单、15,726条带opcode的IFR记录（含问题/选项/条件/varstore）全部保留；新增后为15,735条（+9：1 VARSTORE_EFI、1 ONE_OF、7 OPTION）。把新增字节按偏移剔除并恢复包3长度字段，可逐字节还原 V20 的 IFR。

主卷布局：仍251个 FFS，只有 Setup 载荷改变；3个 PAD 逐字节不变；因 Setup 增长，其后 **24个主卷 FFS 整体后移**，但本身逐字节相同，加载器按 FV 文件表定位。ReBarDxe `0x589c40→0x589d68`；AMITSE 仍在 `0x3ca230`，589,564 B逐字节相同；BA 主题 FFS 仍在 `0x4b6238`，324,408 B，SHA-256 `98f6c39e2a6b50f0ca2a25ecc547f5c4d237efe251b3b97ff6d9931956e84417`。主卷剩余空闲约481,414 B。主 FV 之外（含两份启动微码卷）一个字节都没变。

## 4. 已经验证到哪一层

- **构建器**：Setup 的 LZMA identity 重打包校准先逐字节还原原件；主 FV 空替换 identity 也还原原件；生成器退出0，重复运行要求候选逐字节一致。只写 `REBAR-UI-rev1/` 下候选、JSON、校验和；不改 V20。
- **独立回读**（私有验证脚本，不导入构建器，退出0）：8,388,608 B、SHA一致；251 FFS、只有 Setup 变、其余250载荷字节相同、24个仅位移；启动卷相同；ReBarDxe/AMITSE/theme字节相同；17 HII包与8 IFR包长度闭合；9种语言各4109槽位且新文本逐条一致；walker 无 bad/underflow；新 VarStore/Question/7 Options 的 GUID、vid、qid、flags、类型、值、默认档逐字段符合；反向剔除后还原 V20 IFR；原有表单/问题/选项/条件/varstore 多重集不变；Setup FFS头体校验、解压回读、PE32段不变。
- **字库**：从 V20 提取实际 OEM TTF（font FFS raw `0x514cf0`，TTF 599,360 B，cmap 1,886字符）；新中文文案共51个不同字符，缺失 **0**。首版曾用字库没有的全角分号 `；`，独立检查抓到后已改逗号/句号重编；现哈希/results均为修正版。
- **BiosBootSim v1.0.0**（独立静态启动路径/布局体检）：绿灯，通过25、信息13、注意0、失败0，退出码0；报告 `BiosBootSim/reports/OPT-ReBAR-menu-rev1.txt/.json` 及同名 HTML。它检查的是启动封装/布局等，**不验证 HII 菜单显示/变量写入或 PCI 分配**。

## 5. 未验证的风险（必须当真）

1. **HII 运行时兼容性未知**。原厂 Setup 的 varstore 都是 `EFI_IFR_VARSTORE` 缓冲型；新增的是标准 `EFI_IFR_VARSTORE_EFI` 直写变量。AMI TSE 的前端/ConfigRouting 是否发现、显示、允许编辑并持久化此组合，没有固件实跑或虚拟平台证据。可能表现为不显示、显示但保存无效、保存后恢复关闭、或进入 Setup 异常；不能保证只影响新项。
2. **现有驱动的 NvramSmi 白名单只证明对 `ReBarState.exe` 路径有补丁**，不证明由 HII 路由写入同样成功，也不证明新变量在 CMOS/NVRAM 默认值中如何初始化。没有写 NVRAM、没运行 `ReBarState.exe`。
3. 即使 API/显示正常，**ReBAR 真正分配成功**还受显卡 VBIOS、Above4G/CSM、内存映射、重置行为等影响。选大于显卡支持的值理论上驱动会向下取，但那是源码阅读，不是实机结果。`不限`推荐值32沿用上游工具约定；本候选不自动开启，默认关闭。
4. 本候选只改 Setup；没改 rev28、没修 TPM2、没做 CPU/内存性能调参；不要与 Feature rev28 一起首刷。静态绿灯不是可刷保证。实机必须有可写回的完整8MiB SPI备份和编程器；当前机器仍是原厂2503，未刷写/未重启。

## 6. 后续若实机验证，先看什么

先保留原版 V20 或原厂稳定基线，不直接把 rev1 当第一测试。若将来在具备恢复条件的实机上验证：确认能进 BIOS/Setup 与 Windows；到高级→PCI系统设置看新项是否显示、滚轮/方向键切七档、帮助文字无缺字；改档保存重启后再进 Setup 看值是否保持；在含驱动的固件下确认 `ReBarState` 是否变为1字节预期值（只读查询）；最后才看 GPU-Z/HWiNFO 的 Resizable BAR/Large Memory 与稳定性。任何不能开机/进Setup 异常/保存恢复默认/Hang，停止并回退原厂完整 SPI。现阶段的结论仅：**协议字段、资源、逆变换和静态启动布局过关；运行时未验。**
