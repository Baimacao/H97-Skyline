# E3-1275 v3 全核 Turbo 与降压：H97-PRO GAMER 可设置目标研究

日期：2026-12-28。仅离线解析与资料核查，未改当前机器频率、电压、功耗设置，未刷写。

1080p 方向按用户决定停止。本报告只追一条线：把已发现的 Xeon 全核加速与降压案例，落到这块 H97-PRO GAMER 的 V20 Setup 里，查清哪些是真选项、哪些只是字符串、哪些被隐藏，以及回家按什么顺序试。

## 0. 结论

1. **最值得先试、且不用改固件的东西是 `CPU Ratio Tuner` 和 `CPU Core Ratio → Sync All Cores`。** 同一篇 Hardwareluxx 帖里，ASUS H97 PRO + E3-1231 v3 的用户找不到所谓 `Maximum Turbo`；另一位用户给出 Ai Tweaker → Core Ratio → Sync All Cores → 1st Core 填 38，他回帖确认生效。这是可实际操作的菜单路径，而不是一句模糊的“解锁”。
2. **V20 Setup 里没有字面上的 `Maximum Turbo`。** `Turbo Mode` 只有 Disabled/Enabled，默认 Enabled；我另外下载核对了 ASUS H97-PRO 官方 2001、2202、2510、2906 四版，Setup 英文串里同样没有 `Maximum Turbo`/`Max Turbo`，Turbo Mode 也只有 Disabled/Enabled。此前报告把 `Turbo Mode → Maximum Turbo` 当作确定菜单项，需要降级为“单帖用户自述，具体 BIOS/菜单名不明”。
3. **`ASUS MultiCore Enhancement` 在本固件里是死项。** 字符串和题都在，选项只有 Auto/Disabled，且整道题被 `SUPPRESS_IF TRUE` 无条件隐藏。不能把它当现成的一键全核加速。
4. **降压的菜单条件也已看清。** CPU Core Voltage 与 CPU Cache Voltage 各有两套互斥的 IFR 变体：一套是 Auto/Manual Mode/Offset Mode，另一套只有 Auto/Manual Mode。按条件推断，锁定/未解锁的 Xeon 走三分支版本；Offset Mode 减号可做降压，手动范围 0.001–0.999V，Manual Override 范围 0.001–1.920V。**实机是否显示、显示哪一套仍要以 BIOS 画面为准。**
5. **收益上限要说实话。** 这颗 E3-1275 v3 标称单核最大 Turbo 3.9GHz；默认全核能跑多少没有可靠统一定论。若默认全核低于 3.9，最多也是把全核抬到规格内最高档（大概个位数百分比），外加大幅降压带来的温度、功耗、噪音收益；不是 4.5GHz 那种超频。若默认全核已是 3.9，则只有降压收益。必须先测默认基线。

## 1. V20 Setup 实读：哪些旋钮是真的

数据源为冻结的 V20 候选（SHA-256 `a3ad575d28688cf984f7d37aaf2ea87a4467b6f579b6c1f49c24cdd3bbda4886`）的 Setup HII/IFR。只读解析脚本：`probe_oc_settings.py`、`decode_oc_fields.py`，原始输出 `probe_q1029.txt`、`probe_q1368.txt`、`decode_oc_1029.txt`、`decode_oc_1368.txt`、`decode_oc_1367.txt`。以下偏移均为 Setup varstore 内偏移；**静态读出不代表运行时在菜单里一定可见**。

| 项目（Ai Tweaker / 高级） | QID | VarStore:偏移 | V20 IFR 选项与默认 | 可见条件 / 备注 |
|---|---|---|---|---|
| Turbo Mode（两处） | `0x0416` | 1:`0x48` | Disabled=0、Enabled=1（默认） | 位于 Internal CPU Power Management（form 1368）和 CPU Power Management Configuration（form 1049）；同一题。只是 Turbo 开关，不能选“最大档” |
| ASUS MultiCore Enhancement | `0x04e6` | 1:`0x0457` | Auto=1（默认）、Disabled=0 | 位于 Ai Tweaker；紧前 `SUPPRESS_IF` 的子式为 `EFI_IFR_TRUE(0x46)`，**整题永远隐藏**。帮助：“Auto: ASUS optimized core ratio settings will be applied when overclocking. Disabled: Apply the default core ratio settings” |
| CPU Ratio Unlock | `0x04e7` | 1:`0x04d4` | Disabled=2（默认）、Enabled=1 | 条件式出现，涉及内部能力题 `0x9d`。K 系列倍频解锁；对锁倍频的 E3 不应当作“解锁键” |
| CPU Ratio Unlock（重复变体） | `0x0009` | 1:`0x04d5` | Disabled=0（默认）、Enabled=1 | 同样被 `SUPPRESS_IF TRUE` 无条件隐藏 |
| CPU Ratio Tuner | `0x0012` | 1:`0x04d6` | Auto=0（默认）、Enabled=1、Disabled=2 | 条件式出现，守卫涉及内部能力题 `0x9d`/`0x9b`，设计意图是非 K 专用。官方手册：启用可增强非 K 处理器的超频能力。**回家首先看它是否可见** |
| CPU Core Ratio | `0x04e8` | 1:`0x052b` | Auto=0（默认）、Sync All Cores=1、Per Core=2 | 前面有 `GRAY_OUT_IF`，内部题 `0x99==1` 时置灰。**这就是 Hardwareluxx 帖里成功的方法所在** |
| 倍率上限 / 最小最大缓存倍率 | `0x000a`–`0x000f` | 1:`0x0554`、`0x057d`、`0x05a6`、`0x05cf`、`0x0480`、`0x04a9` | 数值题，IFR 默认值 0（即 Auto） | 1–4 核倍率上限与 Min./Max. CPU Cache Ratio；题面由动态 SET 写入。原始数值范围是通用宽度（0–255），实际可调范围与隐藏条件由运行时决定，不能从 IFR 直接当作安全范围 |
| CPU Core Voltage（三分支） | `0x052d` | 7:`0x00a1` | Auto=0（默认）、Manual Mode=1、Offset Mode=2 | `SUPPRESS_IF (QID 0x04e7 == Enabled=1)`。CPU Ratio Unlock 为默认 Disabled(2) 时不触发，**按静态条件应显示这套** |
| CPU Core Voltage（两分支） | `0x052e` | 7:`0x00a1` | Auto=0（默认）、Manual Mode=1 | `SUPPRESS_IF (QID 0x04e7 == Disabled=2)`；与上一套互斥 |
| Offset Mode Sign / CPU Core Voltage Offset | `0x001f` / `0x0020` | 7:`0x00cc` / 7:`0x00f5` | Sign：+=0（默认）、-=1；数值默认 0 | 仅在 Offset Mode；帮助与手册标称偏移 0.001–0.999V、步进 0.001V |
| CPU Cache Voltage | `0x0534` / `0x0535` | 7:`0x01f5` | 三分支：Auto/Manual/Offset；两分支：Auto/Manual | 与 Core Voltage 同样的 `0x04e7` 互斥条件；Offset Sign QID `0x0024`，Offset 数值 QID `0x0025` |
| CPU Core/Cache Manual Override | 同上 Manual Mode | — | 帮助标称 0.001–1.920V、步进 0.001V | 固定电压，不是日常降压首选；先不碰 |
| Extreme Over-voltage | `0x052a` | 7:`0x0076` | Disabled（默认）、Enabled | **保持 Disabled** |
| Long/Short Duration Package Power Limit、Package Power Time Window、CPU Integrated VR Current Limit | `0x0082`、`0x0084`、`0x0083`、`0x0088` | 1:`0x05f8`、`0x064c`、`0x0622`、`0x06f1` | 数值题，默认值 0（Auto） | 位于 Internal CPU Power Management / Turbo Mode Parameters；帮助称 PL1 默认 TDP、PL2 默认 1.25×PL1。Turbo Mode 关闭或能力不满足时会隐藏。**先留 Auto，用数据判断是否真的撞功耗墙** |

DIGI+ VRM（form 1367）也逐项核过，免得把它漏成“没选项”：

- CPU Load-line Calibration：Auto（默认）、Level 1–9。
- CPU VRM Switching Frequency：Auto（默认）、Manual；Manual 后 Fix…（KHz）数值题 min 300、max 500、step 50、默认 300。
- VRM Spread Spectrum：Disabled（默认）/Enabled；Active Frequency Mode：Disabled（默认）/Enabled。
- CPU Power Phase Control：Auto（默认）/Standard/Optimized/Extreme；Power Phase Response：Ultra Fast/Fast（默认）/Medium/Regular。
- CPU Power Duty Control：T.Probe（默认）/Extreme；CPU Current Capability：Auto（默认）/100%/110%/120%/130%/140%。iGPU 也有独立 Load-line 与 Current Capability。
- 这些都是**为超频/稳定性服务的 VRM 调节**，不是打开就自动变快。第一轮全核 Turbo 与降压测试保持默认；没有温度/功耗/负载线数据之前不要为了提高“打鸡血感”去拉 Current Capability、Extreme 或 LLC 极端档。

### 1.1 对“Maximum Turbo”的核对

- Hardwareluxx 帖 #16/#21：Ravenholm 说设置里一项 `turbo modus -> maximaler turbo` 设错，改后 ASUS H97 PRO + E3-1231 v3 在 Prime 8 线程和 Cinebench 全核 3.8GHz，无 mod BIOS；Prime small FFTs 时封装功耗约 96W、电压 1.08V。
- 但同帖 #24（2015-01-23）syntanic 说同一块 H97 PRO、同一颗 E3-1231 v3，**找不到** `turbo modus -> maximaler turbo`，而且他的 CPU 在 Prime 下只有 4×3400MHz。#25 SkyL1nE 给的步骤是：BIOS →（ASUS）Ai Tweaker → Core Ratio → Sync All Cores → 在 1st Core 填 38 → 保存重启。#26 syntanic 回复“Hey Super，非常感谢！工作得非常好”。
- 我实际下载的 ASUS H97-PRO 官方 BIOS：`2001` raw SHA `75ed078cb5bfaf959a1723b9f637a9ccb3efaa0b23250d22ffc49dc4061d5cae`、`2202` raw SHA `265c2dcf5f3771e8ce1ebbe07d586cd4af7560d28d9f22bb5c5f133a9d94e5f8`、`2510` raw SHA `abf25f80dd816b288bc8d949488b26022ed99f91d420eed7ace4ff0740178c9a`、`2906` raw SHA `e7286294bf834774c26f5c591798b691d7697bb9d6b3eadd18362b1eb5ce9be6`（16MiB CAP 主体，Setup FFS 由 GUID 定位、LZMA 解压后解码 3810–4111 条 en-US 字符串）。四版 `Maximum Turbo`、`Max Turbo` 命中数均为 **0**；`Turbo Mode` 题目均为 Disabled/Enabled 两项。`2906` 的 ASUS MultiCore Enhancement 同样被 `SUPPRESS_IF TRUE` 隐藏，选项只有 Auto/Disabled。
- 判断：`Maximum Turbo` 很可能是 Ravenholm 对某个版本的俗称/记错，或者来自官方列表之外的 beta/修改版；**不能把它当作 GAMER 2503/V20 里可点到的选项名**。能落到实处的公开复现步骤是 #25/#26 的 Sync All Cores 填 38。另注意 OP Ironcurtain86（ASRock Fatal1ty H97 Performance + E3-1231 v3）#15 试过在 beta BIOS 把 All Cores 倍率设 38：CPU-Z 轻载显示 3799MHz(38)，一开 Prime 全核仍掉回 3599MHz(36)。所以“菜单里填了”不等于“全核负载下守得住”，必须带负载验证。

## 2. 降压与全核加速的真实案例能借多少

| 来源 | 实机事实 | 对当前机器的意义与限制 |
|---|---|---|
| Hardwareluxx #16/#21/#24–#26 | ASUS H97 PRO + E3-1231 v3：Sync All Cores 设 38，另一位同板同 U 用户确认生效；另一位通过 Turbo Mode 表述达到全核 3.8GHz；Prime 8 线程/Cinebench 全核 3.8GHz | **最强同代同品牌邻型号依据**。但它是 H97 PRO 非 GAMER、E3-1231 v3 非 1275 v3、BIOS 时代 2014–2015；本机必须实机验证 |
| Hardwareluxx #8/#17/#18（audianer） | 另一位 E3-1231 v3 用户：默认全核 3.8GHz Prime 约 90°C；降压到 Vcore 1.03V 后 Prime 稳定，65–70°C；封装功耗从约 100–105W 降到 75–80W | 说明 Haswell Xeon 降压的温耗收益可以很大。但 1.03V 是那颗 U 在该板的个体结果，不能直接填到 E3-1275 v3；J Z 另称需 CPU+Cache 电压 Override，频率/电压需联调 |
| Hardwareluxx #15 | Ironcurtain86 的 ASRock H97：All Cores 38 轻载 3.8GHz，Prime 全核掉到 3.6GHz | 反例：只改倍率可能只影响轻载；必须看全核负载下的有效频率 |
| Hardwareluxx #27/#32/#40（Gadexl，第二页） | 他试了全核 3.8GHz：某些项目最多提升约 9–11%，但功耗最多约 +18%，CPU/系统温度上升；他的散热在 Prime+3DMark 时冲到 100°C 触发降频；3DMark 分数仅约 +1.5%，与 Prime 同时跑还下降 | 冷却不够会吃掉收益；游戏/3DMark 未必像 Cinebench/Arma 那样吃满 4 核；全核 Turbo 不是通用加速倍率 |
| Hardwareluxx #28（eponra，第二页） | E3-1231 v3 跑到 4×4066MHz（他说 4100MHz 也会掉）；Cinebench R15 718→817 cb，Arma3 平均 34→40fps；配 R9 390 | 这是更高幅度的线索，但帖内未给出他的板型/BIOS/具体手段；可能是 BCLK/旧固件玩法，**不能算 ASUS H97-PRO GAMER 可复现方案** |
| [Whr《提升Intel 4代处理器性能锁定全核倍频》2021-09-20，更新 2024-11-28](https://hurui.wang/2021/09/20/enhance_haswell/) | 社区博客：B/H 系列若 BIOS 有 CPU 倍频 all core 选项也可锁全核；称需 2015 年 3 月左右/官方超频 BIOS 并替换旧微码、用 UBU 的“解锁 Haswell 限制”；以 E3-1231 v3 填 38 为例。若 Windows 把微码更新到 0x28 可能失效；作者用改名/删除 `mcupdate_GenuineIntel.dll` 或 ThrottleStop FIVR Turbo Ratio Limits 绕过 | 说明社区确实有旧微码路线；但步骤涉及改微码/绕过系统安全更新，属高风险自述。**不要照做删除 Windows 微码文件**；SnowMod 等也提示绕过微码可能拉高内存延迟 |
| [Reddit r/overclocking 非 K i7-4770 讨论](https://www.reddit.com/r/overclocking/comments/n6bm88/overclocking_non_k_variant_intel_4770/)、[r/overclocking E3-1231v3 讨论](https://www.reddit.com/r/overclocking/comments/179pk5g/overclocked_xeon_e31231v3) | 仅看到搜索索引摘要（页面抓取失败）：前者称 ASUS Z87 叫 CPU Ratio Tuner，BIOS 微码比 rev7 新时需要它，可把全核 Turbo 倍率设为单核 Turbo 39x；后者称 V7 微码可锁 E3-1231v3 全核 3.8GHz | 第三方线索，未读全帖。它们把 **CPU Ratio Tuner 与微码版本** 联系起来，和 V20 IFR 里 Ratio Tuner 的存在对上了，值得回家先试官方菜单 |
| [Overclock.net：Asus Z87-A Enhanced Turbo For Non K CPUs](https://www.overclock.net/threads/asus-z87-a-enhanced-turbo-for-non-k-cpus.1590077/) | 仅搜索索引摘要：发帖人说打开 MCE 后 CPU 仍拒绝全核最大 Turbo，仍在 Intel 默认倍率 | 说明 MCE 对非 K 不保证有效；全帖抓取未成功，不作结论依据 |

### 2.1 E3-1275 v3 自己的证据到哪

- 标称规格（Intel ARK 搜索索引/官方手册级别）：E3-1275 v3，4 核 8 线程，3.5GHz 基础，最大 Turbo 3.9GHz。第三方数据库对“默认全核 Turbo”说法冲突：cpu-benchmark 等把 3.9GHz 同时写成单核与全核最大，dmcpu 只说单核 3.9GHz；而 E3-1231v3 的实机帖明确显示标称 3.8GHz 单核最大，默认全核只有 3.6GHz。**因此不能预先断定这颗 E3-1275 v3 默认全核是 3.7、3.8 还是 3.9GHz；若出厂已全核 3.9，则全核倍率没有提升空间。**
- CPU-Z Validator 搜索索引有 E3-1275 v3 全核显示 3897.69MHz（39 × 99.94MHz，核心 00–03 均 3897.7MHz）的记录；页面本身超时未取回，且单张瞬时截图不能证明持续全核负载或具体设置。只作存在性线索。
- 支持 4.0+GHz 的证据目前只到“Overclock.net 有用户标题问 4GHz 24/7、CPU-Z 索引 4014.96MHz”这一层，具体板/BIOS/手段未取到；不能当本板目标。
- 真正 4.0+GHz 在这块 H97 上要动 BCLK/strap、旧微码或换 K 系，超出本轮“现有设置可落地”的范围。

## 3. 回家实测的目标与顺序

原则：一次只动一项；每项都有默认基线对照；负载下看有效全核频率、温度、封装功耗、Vcore、WHEA/重启；不好就恢复。**这些是给实机操作的准备，AI 当前不执行。**

### 第 0 步：先在原厂 2503 上取基线（还没刷 V20 时）

1. 记录默认 BIOS 设置下：Cinebench R23 多核或同类全线程负载时四个核心的有效频率、CPU 封装功耗、CPU/VRM 温度、Vcore/VID、Windows 事件里的 WHEA/BugCheck。系统侧快照可用只读脚本 `全核Turbo降压-只读采集.ps1`（不加参数只打印；`-OutFile 某路径.txt` 可留档），它会记录 BIOS 版本、CPU、Windows 报告的微码修订、内存频率和 System 日志中的 WHEA/BugCheck/异常关机事件；它读不到逐核有效频率、封装功耗与温度，这些请在跑负载时从 HWiNFO64、CPU-Z 或主板监控页面抄进同一份记录。**窗口里 WHEA 为 0 不能单独证明稳定；日志里已存在历史蓝屏/异常关机时，更要按测试时间戳区分新旧记录。**
2. 进 BIOS 人工核对画面（不保存改动）：
   - Ai Tweaker 有没有 `CPU Ratio Tuner`，选项是否可改？
   - `CPU Core Voltage` / `CPU Cache Voltage` 是三选项（Auto/Manual/Offset）还是只有两选项？是否可点进 Offset Mode？
   - `CPU Core Ratio` 是否置灰？
   - 进 Internal CPU Power Management 看 Turbo Mode 当前 Enabled/Disabled，PL1/PL2 是 Auto 还是具体数值。
3. 这一步很重要：V20 的 MAIN 带此前自定义血统的 rev28 微码，而当前实测系统是原厂 2503。若旧微码/新微码会影响非 K 倍率行为，**基线必须在原厂 2503 和后续候选上分别测得**，不要拿 V20 上的结果直接推断原厂。

### 第 1 步：全核最高 Turbo（现有菜单路线）

1. 尽量在已保留默认开机/散热正常的基线后，进入 Ai Tweaker。
2. 若 `CPU Ratio Tuner` 可见：先记下默认 Auto，然后试 `Enabled`，保存重启；其他都不动。随后若 `CPU Core Ratio` 可编辑，设 `Sync All Cores`。按 Hardwareluxx 的步骤把 1st Core Ratio Limit 设为 CPU 的最大单核 Turbo，即 E3-1275 v3 先试 **39**；若 BIOS 拒绝或实机不稳，退一档试 38、再退 37，并记录实际生效值。
3. 立即做全核负载（Cinebench 多核/渲染/Prime95 8 线程）：确认四个核心是否真的持续在目标倍率，是否仍在 3.5/3.6/3.7 档，有没有掉频；同时看封装功耗有没有撞功耗上限。**如果全核有效频率没变，说明该路线在这块板/这版 BIOS/这颗 CPU 上不生效，别去改微码硬上。**
4. 若无变化：试一下 `CPU Ratio Tuner = Disabled` 与 `Auto` 做对照，确认是不是自己改错了；若都无效，回到默认。不要同时去改 ASUS MultiCore Enhancement（本固件看不到）或写 NVRAM。

### 第 2 步：降压（在目标频率确定且稳定后）

1. 首先只动 `CPU Core Voltage → Offset Mode`，`Offset Mode Sign → -`，`CPU Core Voltage Offset` 从最小的一步或 -0.010V 开始，别直接抄 audianer 的 1.03V Override。每调一次保存重启，跑短负载确认，再跑长负载。
2. 通过标准：全核仍守住目标频率；无 WHEA/蓝屏/重启；负载温度稳定且留余量（他把 90°C 降到 65–70°C；你的散热与上代机箱环境不同）。出现任何不稳定就加回一点或恢复 Auto。长稳建议至少 30–60 分钟重负载，再加一次真实渲染/游戏与一次冷启动复验；只看开机进桌面不算稳定。
3. 核心 Offset 稳定后，再单独动 `CPU Cache Voltage` 的 Offset（内存控制器/缓存电压对稳定性敏感，不要一开始和核心一起大幅降压）。CPU Core Voltage 的 Manual Override 只适合做一次定点对照（例如记录“全核默认、固定 1.03V 是否可用”），不建议日常长期用固定电压。Extreme Over-voltage 保持 Disabled。
4. 如果 Offset Mode 在实机被隐藏/置灰：不要尝试改 NVRAM 或盲刷改版 Setup 去强开。回到 Auto，把这一条记为“本板官方路径不可用”。

### 第 3 步：功耗墙与 DIGI+（只有数据要求才动）

1. 先看第 0–2 步的封装功耗是否在目标倍率下被卡在 PL1（TDP 默认约 84W）附近、且温度有充足余量。只有确认是功耗限制导致掉频，才考虑把 `Long Duration Package Power Limit` 与 `Short Duration Package Power Limit` 分步提高一到两档；一次动一个，发热和电流会随频率/功耗非线上升。功耗墙的 Auto 数值由 CPU/BIOS 决定，先记录再改，别把 IFR 原始范围当建议值。
2. VRM 相关保持默认：Load-line Auto、Phase Control Auto、Duty T.Probe、Current Capability Auto、VRM Switching Auto。除非你已经在追极限频率，且配了强散热并且会读 VRM 温度；本板 DIGI+ 的选项是给 K 系超频/稳定性准备的。**第一轮不要碰 Load-line 1–9、140% 电流、Extreme 相位这些。**
3. 若想先保证散热：把 CPU 风扇曲线调积极、必要时换散热/硅脂，比盲加电压更划算；Gadexl 的 100°C 卡频就是反例。

### 回退与安全底线

- 频率/电压改动不能开机：断电后按主板手册清 CMOS（CLRTC 跳线/针脚）恢复默认；这是软件设置修改的回退手段。任何固件刷写实验仍按此前计划：先有可恢复的 SPI 全片备份与编程器/读回校验，绝不把 rev0x24、rev1 UI 和这些 volatile 设置混在同一轮验证里。
- 不删除/改名 Windows 的 `mcupdate_GenuineIntel.dll`；不刷来路不明的旧微码 BIOS；不用 ThrottleStop 之类工具在未知固件上盲写 FIVR/MSR。旧微码/“解锁 Haswell 限制”的社区自述只作为背景资料保留。
- 目标上限：规格内全核最高 Turbo（3.9GHz 档）+ 稳定范围内尽量低的电压/温度；不是 4.5GHz。若默认全核已跑 3.9GHz，倍率路线收益为 0，报告只把降压与温耗噪音收益记为正。

## 4. 下一步可做的离线工作（按价值）

1. 将 V20 的 Setup PE32 回调与关键 HII 问题关联（特别是 QID `0x99`/`0x9b`/`0x9d` 和 CPU Ratio Tuner 的实际作用）；静态 IFR 只能证明题目和条件字节存在，不能证明 E3-1275 v3 运行时的最终可见性。
2. 若实机证明 CPU Ratio Tuner + Sync All Cores 无效、且官方 2503/V20 都不可用，再评估是否有必要做微码版本影响实验；那需要 SPI 全片备份和独立候选，不进入当前主线。
3. 本报告不改动任何既有候选：V20 `a3ad…`、rev1 ReBAR UI `b981…`、官方后继 rev0x24 微码 `ce34…` 仍原样保留，均为静态离线材料。

## 5. 主要来源与本地证据

- Hardwareluxx 原帖（德文）：https://www.hardwareluxx.de/community/threads/xeon-e3-1231-v3-auf-maximaltakt-laufen-lassen.1050399/ （本机私有副本 `references/hardwareluxx_e3_1231_thread/page1.html` 与解析结果 `hwl_posts_page1_full.txt`；第二页经只读抓取核对，帖子编号 #16/#21/#24–#26/#8/#17/#18/#15/#27–#28/#32/#40）。
- ASUS H97-PRO 支持页：https://www.asus.com/supportonly/h97-pro/helpdesk_bios/ （列出 2001、2202、2510、2906 等版本）；本地私有参考 `references/donor_h97pro/` 只读比对用，不用于刷本机。
- ASUS H97-PRO GAMER 手册本地抽取文本 `参考资料/h97_manual_extracted.txt`（Turbo Mode、CPU Ratio Tuner、电压、DIGI+ 段）；本地 V20 Setup HII/IFR（上一节列出的脚本与日志）。
- 第三方社区自述：Whr 博客、Reddit r/overclocking 两帖、Overclock.net Z87-A 帖（均非实机验证）。
