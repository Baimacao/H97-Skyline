# H97-PRO GAMER 2503 BIOS Deep Dive

对 ASUS H97-PRO GAMER UEFI 固件的离线逆向笔记、只读工具和优化原型记录。2026-12-28 整理。

> **研究仓库，不含固件。** 本目录没有完整/部分 BIOS 镜像、机器备份、NVRAM、厂商字库、提取的图片或刷写器。请勿在 Issues 上传个人或厂商固件。这里的候选编号、哈希只用于让私有构建可审计，不构成下载或刷机建议；没有实机/虚拟 UEFI 运行时验证的改动都不是可刷成品。与华硕官方无隶属或背书关系，商标和第三方作品归各自权利人。

## 从固件里实际读到的结构

研究基线是实验性的自定义 V20（raw 8 MiB，SHA-256 `a3ad575d28688cf984f7d37aaf2ea87a4467b6f579b6c1f49c24cdd3bbda4886`），不是可直接分发的 ASUS 文件。

- 镜像有七个顶层 FV：四个较小引导卷，一个主 DXE 卷 `0x220000..0x600000`，再加两份独立 1 MiB 启动/微码卷 `0x600000..0x700000`、`0x700000..0x800000`。两份卷各 65 个 FFS，SEC/复位载体固定在每卷 `0xff1a0..0x100000`，末尾 16 B 是复位入口。改微码/布局不能让这块载体漂移。
- 主卷有 251 个 FFS（含 3 个 PAD）。主题 FFS 在 `0x4b6238`、324,408 B；AMITSE 在 `0x3ca230`、589,564 B；Setup 在 `0x53a548`、241,717 B；后面是 2,578 B 的 ReBarDxe 和空闲尾。V20 的 custom theme 是 233 PNG + 2 JPEG + 1 RAW，共 236 条资源。
- Setup FFS 解压后是 x64 PE32（251,940 B 含 section 头）加一块 HII（1,239,387 B 含头）。HII payload 可解析出 **17 个包：9 个语言字符串包（各 4,100 槽位）＋8 个 IFR 表单包**。
- IFR 192,045 B，8 个 FORM_SET、87 个 FORM、15,726 条带 opcode 的 IFR 记录；原始 walk 无坏记录。原有 92 条 `EFI_IFR_VARSTORE (0x24)` 都是缓冲型，没有 `EFI_IFR_VARSTORE_EFI (0x26)`。
- 高级菜单 form 1030 通过 REF/SID 3766 指向 form 1039「PCI 系统设置」。ReBarDxe 只有 PE32 与 UI_NAME 两段，没有 HII，配置来自独立的 `ReBarState` EFI 变量；因此它原本不会在 Setup 出现下拉菜单。
- V20 的 AMITSE PE 色表中旧红/暖色令牌计数为 0，已由蓝色系替换；选条早就不是红的。主题里残留的红/黄小资源属状态/警告类，不能据此判断主选中条颜色。

完整细节、取舍和风险见 [架构报告](docs/architecture.md) 与 [rev1 原型说明](docs/rev1-prototype.md)。

## 离线优化原型：把 ReBAR 大小放进 Setup（未实机）

Rev1 是一个真正改 HII 数据的实验，不是示意 UI：

- 在 form 1039 末尾加一个 `EFI_IFR_ONE_OF`：`ReBAR 最大 BAR 大小`，七档关闭 / 512 MB / 1 GB / 2 GB / 4 GB / 8 GB / 不限（最大支持），默认关闭。
- 声明一个 `EFI_IFR_VARSTORE_EFI`：VarStoreId 28，GUID `A3C5B77A-C88F-4A93-BF1C-4A92A32C65CE`，Name `ReBarState`，属性 NV|BS|RT，大小 1 字节；7 个选项值为 `0,9,10,11,12,13,32`，直接对接现有 ReBarUEFI 驱动的变量语义。
- 只重打包 Setup 的 HII 表和语言包，PE32 代码段没动；候选私有构建 SHA-256 `b9811de1754894fdae258d3feec1770fdfe194e2fc97db0a826896a7fd0823ff`。其余 250 个主卷 FFS 载荷逐字节相同，仅后移，启动卷/主题/AMITSE/驱动不变。
- 已有静态检查：LZMA/FV identity 重打包校准；反向剔除新增记录逐字节还原原 IFR；9 语言新增文本回读；新增中文 51 个不同字符对原厂 TTF cmap 缺字 0；独立静态启动体检为绿灯。**都没验证旧 AMI TSE 会不会显示自定义 EFI varstore、保存是否持久化、ReBAR 是否真正分配。** 文件名带 `DO-NOT-FLASH`，不可当作可刷固件。

## 官方 2503 的遗留问题与现代 BIOS 对照

见 [华硕遗留问题、证据边界与现代化优化清单](docs/asus-open-issues-and-modern-bios.md)。几个容易说错的点已在里面校正：

- 原厂官方 2503 归档并非“完全没跟进任何安全更新”：其主微码容器里读到 rev0x19/25 与 Broadwell rev0x13，但两槽 legacy 仍是 rev7/rev18；与 Microsoft 后来列出的最新 0x27/0x28 比仍有代差。Windows 当前加载 0x27 只说明 OS 运行时得到更新，不等于早期启动固件同样新。
- 9 系 Above4G＋UEFI USB 断裂是上游补丁明确覆盖的问题；我们的私有 V20 已继承修正，但 ASUS 原厂最终版没有这些社区补丁。
- ReBAR/大 BAR 的固件限制、ASUS H97 家族 DSDT 资源范围的社区报告，以及 2018 年 ASUS 给部分 9 系发 beta 微码的历史，都按证据强度分开写，没有把相邻型号的问题冒充本型号已复现 bug。
- 现代 ASUS Z890 的 1080p 新 EFI、Q-Dashboard、设置搜索、Essential、AI 超频/散热等，多数是整代引擎或新硬件能力；可移植价值最高的是可见的 ReBAR 配置、启动前微码安全、实际验证过的资源分配，而不是复制外观名。

## 只读工具

`tools/h97_hii_scan.py`（Python 3.10+，标准库）读取用户自备的 raw 8 MiB 镜像，定位 Setup FFS、解压 HII、解码语言/IFR，列出表单和变量类型；若识别到 rev1 的 SID 4100 题，则报告其 VarStore/选项。它只打印摘要，不写镜像/设备，不是完整 IFR 验证器、更不是硬件兼容测试。

```powershell
python tools/h97_hii_scan.py D:\path\to\private-V20.bin
```

自测：对私有 V20 退出 0，报告 251 FFS、Setup 241,717、HII 17 包、IFR 192,045、87 表单、varstore 92（EFI 型 0）；对 rev1 私有候选退出 0，识别到 form1039 的 QID `0xe001`、VarStoreId 28、七档值和新文案。构建/回读脚本与候选二进制未在本仓库分发。

## 目录

- `docs/architecture.md` — 启动卷、主 FV、Setup/AMITSE HII、主题令牌、ReBAR 驱动与存储。
- `docs/rev1-prototype.md` — ReBAR 菜单原型的精确字节改动、静态证据、未知风险。
- `docs/asus-open-issues-and-modern-bios.md` — 官方固件实读、公开缺陷证据、现代 BIOS 对照与路线。
- `docs/successor-updates-and-overclocking.md` — 后续 ASUS 产品官方微码更新（H97M-PLUS 3602 rev0x24/0x1D）及 H97-PRO GAMER 供电、芯片组、当前 Xeon 锁频与安全超频边界。
- `docs/real-world-diy-cases-and-tuning.md` — 同代 H97/Xeon 实机案例、同功能优化线索与高风险边界；文末附后续菜单核对更正（`Maximum Turbo` 字面项未在官方 H97-PRO/GAMER Setup 串中找到；公开可复现步骤为 CPU Core Ratio → Sync All Cores）。
- `docs/all-core-turbo-and-undervolt-targets.md` — 在 V20 Setup IFR 中逐项核对 Turbo Mode、ASUS MultiCore Enhancement、CPU Ratio Tuner、CPU Core Ratio、CPU Core/Cache Voltage 的选项、默认、偏移与可见条件；给出 E3-1275 v3 回家实测目标、顺序与证据限制。
- `tools/h97_hii_scan.py`、`tools/ifr_struct.py` — 可运行的只读扫描工具；`tools/h97-baseline-snapshot.ps1` — Windows 只读基线快照（BIOS/CPU/内存频率/微码修订/近期 WHEA 与 BugCheck 事件），不改任何设置。

## 安全与使用边界

所有改动只在离线文件层研究，未实机刷写/未写 NVRAM。固件研究需要可恢复的完整 SPI 备份与编程器；静态检查绿灯、页面预览或源码对齐都不能证明某版本能开机。不要依据本仓库向实机写入未经验证的镜像。
