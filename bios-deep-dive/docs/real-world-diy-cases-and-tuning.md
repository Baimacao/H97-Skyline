# 真实 DIY 案例核查：Xeon 全核加速/降压、同代魔改与高分辨率 UI

日期：2026-12-28。只做资料检索与只读固件检查，未改当前机器频率/电压或刷写。用户指出“肯定有神人干过的，去找案例”，并澄清：不是把现代 BIOS 新逻辑硬换进来；很多功能名称相同，但旧实现仍有优化空间。以下区分实测案例、社区路线与不适用项。

## 1. 最有价值的实测：ASUS H97 + Xeon E3 v3 全核跑满单核最大 Turbo，还能降压

来源：[Hardwareluxx 论坛原帖“xeon e3-1231 v3 auf Maximaltakt laufen lassen”（2014-12）](https://www.hardwareluxx.de/community/threads/xeon-e3-1231-v3-auf-maximaltakt-laufen-lassen.1050399/)，已读取正文：

- 发帖人 Ironcurtain86：Xeon E3-1231 v3 + ASUS Fatal1ty H97 Performance，Prime95全核只跑3.6GHz（36x），单核标称最高3.8GHz，核心80°C、约1.10V。
- 回帖者 gemm 指出：不是拉倍频，是让所有核心都运行在规格最高Turbo；靠BIOS的MCE/全核Turbo选项，Intel后来让厂商移除，部分较老/ beta BIOS仍有。
- **真实成功案例**：Ravenholm 使用 **ASUS H97 PRO（注意是H97 PRO，不是PRO GAMER）** + 同款 Xeon E3-1231 v3；之前全核只有3.6，CPU-Z能见倍频8–38。修正BIOS设置为 **`Turbo Mode -> Maximum Turbo`**（#21自述）后，#16 实测 **Prime95 8线程 + Cinebench全核3.8GHz、无mod BIOS**，Prime small FFTs约96W@1.08V；解决了早先只跑3.6的问题。
- **降压实测**：audianer 同E3-1231 v3（ASRock Fatal1ty H97 Performance）通过CPU与Cache电压Override在 **1.03V、全核3.8GHz Prime稳定，65–70°C、75–80W**；默认约100–105W、82–90°C（#8/#17）。这是同期同芯片组不同板的个体数据，不是每颗CPU最低电压保证。
- **意义**：[证据强，同代同品牌邻型号] 这纠正了“Xeon E3非K完全没法榨”的过度简化。它不能把倍频拉到规格3.9GHz以上（无K大超），但能让全核Turbo从3.6/3.7提升到单核最高档，并靠降压改善温度/功耗/持续性能。对E3-1231v3是3.6→3.8约+5.6%；我们的是E3-1275v3，标称base3.5、单核max turbo3.9，全核默认档与可提升幅度必须实机确认，不可直接套别颗CPU。
- **对H97-PRO GAMER的证据缺口**：上述成功是ASUS H97 PRO，非本板；本板是否同样有`Maximum Turbo`名称/效果未实测。只读V20 Setup语言表：`Turbo Mode`出现在SID3046/310等，`Turbo Mode Parameters`SID3047，`CPU Ratio Tuner`SID2850，`CPU Core Ratio`SID2452；`Maximum Turbo`/`Max Turbo`字面计数0（可能选项叫法不同/被隐藏/只存在旧版）。V20 IFR中form1368有Turbo Mode SID3046、form1029有Ratio Tuner/倍率控制。**不能把“字面搜不到”当功能一定没有；也不能凭邻居案例保证本板。** 回家先只读看固件/Setup是否有Turbo Mode增强、CPU Ratio Tuner、全核倍频/功耗限制，再小步实测。

## 2. 同代 H97 社区确实在“优化同功能旧实现”

- **ASRock H97/H97M Pro4社区魔改**：[Win-RAID “ASRock H97 and H97M Pro4 BIOS Mods (with ReBar Support)”](https://winraid.level1techs.com/t/offer-asrock-h97-and-h97m-pro4-bios-mods-with-rebar-support/96289)，页面可达；搜索索引摘要列更新：Intel ME `9.1.41.3024→9.1.45.3000`、EFI/OROM Intel RST `13.0.0.2075→13.5.0.2164`、EFI GOP HSW-BDW `5.5.1032→5.5.1034*`、加入ReBAR。具体模块版本来自索引摘要，未把整帖逐项下载核实；意义是H97同代确有社区将厂商底层固件组件替换为新版/加功能。**不是ASUS专用补丁**，不同板ME/PCH配置、OROM硬件绑定、布局不同，不能直接搬。
- **SnowMod-X99BIOS**：[GitHub snow930/SnowMod-X99BIOS](https://github.com/snow930/SnowMod-X99BIOS)，API实读130 stars/最近更新2026-12-28/README_EN，已实测正文。它比H97新、CPU是Haswell-EP Xeon E5 v3，属于LGA2011-3，不是同一固件树，但社区做得最系统、最有参考价值：
  - README列“Dynamic All-Core Turbo & IA/CLR/SA 3-Rail Undervolt、Hidden Menus、Native ReBAR、双语菜单”。自定义模块`A134C001`在BIOS内直接设置Xeon E5 v3全核最大Turbo/倍频和IA/ring/SA独立负压、PL1/PL2/Tau、C状态；甜点默认开全核Turbo、轻度降压（Core -30mV、CLR -20mV、SA 0）、PL1/PL2=1.2x/1.4x TDP、Tau56s、C0/C1。`_DEF`版恢复原厂保守默认，保留功能。
  - 它明确说大量**锁倍频E5 v3仍可全核Turbo/降压**，只有解锁倍频的型号才能真正拉倍率。对“同功能优化”的启发：同是Xeon/同是Turbo/电压/功耗菜单，原厂保守调度可以经固件优化释放；不是虚名功能。
  - 也给出重要反向证据：更激进删/绕过微码不一定更好，社区报告内存延迟约71–71.9ns升到83ns（+11–12ns）、读写下降；并非所有新逻辑都适合照搬。改Windows mcupdate绕过还可能导致Win10/11修复环境BSOD，该repo自己警告不要手删System32的mcupdate_GenuineIntel.dll。这类做法不能直接用于本机。
  - 功耗/电压菜单不是拉满越多越好：README警告弱VRM/无VRM气流时保持保守PL/Tau/SVID；高电压/高温/断电有损坏风险。它写的是X99平台经验与自测，不是对H97-PRO GAMER或我们E3的保证；专有代码/固件不在本仓库，本研究不复制任何二进制。
- **对本板的借鉴边界**：E5 v3是Haswell-EP，CPU型号/芯片组/ME/电源管理模块均与H97 E3不同，不能把`A134C001`或X99魔改补丁搬来。更可行是先利用H97-Pro Gamer已有Turbo/Ratio Tuner/电压Override等官方工具复现邻居简单案例；若要自研类似动态全核Turbo，必须证明本板固件P-state/OC Mailbox路径，不是改几个AMITSE字就成。最稳健的“同功能优化”仍是散热/降压+保证全核规格最大Turbo；激进自研留高风险阶段。

## 3. 1080p原生UI案例结果：有高分辨率制作，但没找到可直接套到H97旧TSE的已证实原生界面

- 检索AMI Aptio IV 1080p、AMITSE 1080、ASUS旧9系高清UI等，没有找到可信的H97时代TSE原生1920×1080实测帖。
- 找到的现代实例是Win-RAID “JGINYUE B850i SNOW DREAM BIOS Mods”搜索摘要：目标1920×1080 Setup UI，移植的是新平台 B660i 的AMI ESA Engine及plain-BootOrder AMITSE。它是Intel 800系/新Aptio代际的引擎移植，不证明旧Aptio IV TSE可这样换。
- SnowMod-X99 README主要做16px宋体双语字体、高分辨率**Logo**（某个1920×1080 8bpp灰Logo）和菜单/功能解锁；不是把老X99整个TSE变成现代2K原生UI的证据。
- 社区广泛存在启动Logo替换、高分辨率开机图、双语字体、ROM换肤；这些不等同原生1080p交互界面。因此“肯定有人做过1080”的更精确回答：高分辨率Logo/主题/新平台UI都有人做；但H97-Pro Gamer这一代TSE要原生1080仍需引擎级工作，目前没找到可援引的同代实测案例。保持不伪造1080的结论；继续把精力放在有实测依据的Xeon全核Turbo/降压/后继微码/ReBAR菜单。

## 4. 结论与建议下一步

1. **纠正上轮过强结论**：当前Xeon不是“完全不能打鸡血”。不能拉倍频超过规格，但同代ASUS H97与E3 v3已实机证明：全核Maximum Turbo、逐档降压可增加持续频率/显著降功耗温度。我们至少应在回家做好现有官方工具的全核Turbo/电压调校实验准备。
2. **风险仍实**：先保留默认/恢复点，记录默认全核频率、VID、功耗、温度、WHEA；如果V20菜单有Turbo Mode自动/最大档，先试官方界面小步，不先写自定义MSR驱动；电压只做小偏置并长稳/轻载/睡眠恢复正常后采用。若遇WHEA/蓝屏/无法启动，回默认/清CMOS恢复；不拿邻居数值当目标硬套。
3. **同功能优化优先级**：全核Turbo/降压（现有工具优先，准备实机）；官方后继微码rev0x24（已做离线候选）；ReBAR可见菜单及真实分配（rev1离线）；Intel ME/RST/GOP等整包更新仅做审计，本板不混刷；X99动态驱动/微码绕过只参考不照搬。
4. 上述案例没改变当前实机原厂2503、未OC、未改压的状态。

## 补充核对与更正（2026-12-28 后续只读检查）

随后逐字核对 Hardwareluxx 原帖并下载比对 ASUS H97-PRO 官方 BIOS（2001/2202/2510/2906）与 V20 Setup IFR 后，对第 1 节“Turbo Mode → Maximum Turbo”作以下限定：

- 原帖 #21 Ravenholm 确实自述 `turbo modus-> maximaler turbo`；但同帖 #24（2015-01-23）syntanic 用同板 H97 PRO + 同 U E3-1231v3 表示**找不到该项**；#25 SkyL1nE 给出 `Ai Tweaker → Core Ratio → Sync All Cores → 在 1st Core 填 38`，#26 syntanic 确认“工作得非常好”。
- ASUS H97-PRO 官方 2001、2202、2510、2906 的 Setup en-US 字符串里 `Maximum Turbo`、`Max Turbo` 命中均为 0，`Turbo Mode` 题目均为 Disabled/Enabled；V20 同样如此。H97-PRO 2906 与 V20 的 `ASUS MultiCore Enhancement` 都被 `SUPPRESS_IF TRUE` 隐藏，选项仅 Auto/Disabled。
- 因此，公开可复现的菜单路线以 **CPU Ratio Tuner（非 K 辅助，待实机确认可见）+ CPU Core Ratio → Sync All Cores → 1st Core Ratio Limit = 最大 Turbo 倍率（E3-1231v3 为 38，E3-1275v3 先试 39）** 为准；“Maximum Turbo”只是单帖自述，不能当成本固件字面选项。详见 `docs/all-core-turbo-and-undervolt-targets.md`（本地 `全核Turbo与降压目标研究-20261228.md`）。
- 补充风险：原帖另有 Gadexl 在 #27/#32/#40 报告全核实测功耗最多约 +18%、散热不足时 100°C 降频、3DMark 仅约 +1.5%；说明全核 Turbo 的收益依负载与散热而变，不是通用大提速。
