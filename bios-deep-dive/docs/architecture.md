# H97-PRO GAMER 2503 Skyline V20：深层架构解析与离线优化报告（2026-12-28）

> 范围：只读分析冻结的 V20 基线 `a3ad575d28688cf984f7d37aaf2ea87a4467b6f579b6c1f49c24cdd3bbda4886`，在新目录 `DeepOptimize-20261228/` 留下解析脚本、报告与一个离线优化原型。未刷写实机、未写 NVRAM/注册表/固件芯片；研究过程不改动任何实机；原型不是可刷承诺。

## 1. 全盘图：它由哪些层组成

### 1.1 启动与存储边界

- 镜像完整8 MiB，七个顶层 FV：引导相关小卷位于 `0x180000/0x1a0000/0x1c0000/0x1f0000`，主 DXE 卷 `0x220000..0x600000`（3.875 MiB），以及 **两份完全独立的1 MiB启动/微码卷 `0x600000..0x700000`、`0x700000..0x800000`**。V20 修改过两份启动卷中的数据，所以二者字节并不相同，不能互相覆盖。
- 每份启动卷65个 FFS；`0x54338` 是 legacy REV7槽（原为微码 rev7/16,384 B），`0xfa588` 是 REV12槽（rev18/19,456 B），`0xff1a0..0x100000` 是压在 flash 顶端的 SEC/复位载体3,680 B，末尾16字节 `90 90 e9 41 f5 … f0 ff` 是硬件复位入口。谁改微码卷的大小，若挪动 SEC 或底部向量，就是之前 V7 卡 CPU 灯的结构性原因；后期 U 盘/在线刷写通常不负责修这种布局。V20 保留原启动布局；本轮优化候选连这两卷都不碰。
- 主 DXE 卷由引导代码按 FV/FFS 链装载。PciBus、PciHostBridge、NvramSmi、各路存储/显示/网络/UEFI 驱动、TSE 前端都在这个卷里。FV 重建时必须保留 G/U/E 引导文件类型/属性、8字节对齐、PAD 文件及头体校验；不能只按普通目录复制文件。
- 主卷中三个核心界面/功能大件：主题 FFS `0x4b6238` 324,408 B；AMITSE `0x3ca230` 589,564 B；Setup `0x53a548` 241,717 B（V20原长）。最后还有官方 ReBarDxe `0x589c40` 2,578 B；其后是空闲尾。

### 1.2 Setup：数据表、代码与 HII 三层

Setup 不是一张图，也不能靠改 AMITSE 的字就改变行为。实读 V20 Setup FFS：

- 外层为压缩 FFS；`v20.decompress` 解出约1,491,344 B canonical section stream（identity重打包可逐字节还原）。
- 第一段是 **x64 PE32（251,940 B含section头）**：Setup 驱动的可执行代码/数据；里面另有动态状态文案。功能逻辑和回调不因 HII 文案而改变。
- 第二段是 **EFI_SECTION_HII（1,239,387 B含section头，payload1,239,383 B）**：先放 HII package list 数据，后半是表单 IFR。
- HII payload 从 offset20开始可解析出 **17个包**：9个 `EFI_HII_PACKAGE_STRINGS`（语言 `en-US/fr-FR/es-ES/de-DE/ru-RU/ko-KR/ja-JP/zh-cht/chs`，每种4,100个字符串槽位）＋8个表单包。最后8个包串接后就是192,045 B IFR，恰好8个 FORM_SET、87个 FORM、15,726条带opcode记录；walker无bad/underflow。
- 每个 FORM_SET包会先声明自己的 GUID 与 **varstore**，再列本 formset的 FORM。V20 Setup 一共92条 `EFI_IFR_VARSTORE(0x24)`，全部是缓冲型变量存储（由驱动维护变量内容）；**没有一条 `EFI_IFR_VARSTORE_EFI(0x26)`**。这是本轮原型选择新增标准直写变量存储的原因，也是最大未知兼容性的来源。
- 关键存储：`Setup` varstore ID1，GUID `EC87D643-EBA4-4BB5-A1E5-3F3E36B20DA9`，2109字节。很多问题通过 formset 内各自的 VarStoreId + varstore偏移绑定到设置缓冲；不是字符串里写个 Enabled 就自动持久化。

### 1.3 菜单是引用图，不是线性列表

实读 Form 结构：FORM 头2字节后是 FormId(u16) 和 FormTitle(SID)。例如 FORM_SET `0x0e` 实际头部2字节，GUID在其后；早期草稿曾按4字节头解码，garbled后已修正并用官方 EDK2 `UefiInternalFormRepresentation.h`核对。当前解析（`hii_probe.py`/`ifr_inspect.py`）：

- 表单1030「高级」属于第3个 formset包（IFR原偏移 `0x163d1`，85,467 B）；它的直接子 REF 用 Prompt SID3766指向 **表单1039「PCI 系统设置」**。表单1039在IFR `0x169e6`，实际子项：标题、条件提示、PCI延迟计时器、VGA调色板检查、PERR#生成、SERR#生成，以及一个 GRAY_OUT_IF(条件ID0x039d值) 包裹的 REF→表单1040「PCIe 设置」（Prompt SID3768/帮助3769区域描述）。
- 其他相邻高阶页：表单1063「PCI Express设置」、根端口模板1064..1071、表单1108「北桥 PCI-E设置」、表单1113「PCIe Gen3 RxCTLEp设置」、表单1496 APM、1497内置设备、1500串口、1504网络堆栈、1505 Intel初始化组件版本等；其中部分受固件/硬件条件抑制，并非都存在可点入口。
- **`Above 4G Decoding`（SID3792，中文“4 GB以上地址解码”）在IFR只出现两处**：表单1028（标题SID2为空/模板态）偏移 `0x4b6` 的 ONE_OF，绑定 varstore1偏移1，选项值0/1；另一处在表单1034「启动」树内偏移 `0x2da45`。`Launch CSM/CSM兼容性支持模块` SID3527在表单1028两处、1430 CSM表单两处。定义存在、父条件/硬件决定最终是否显示；没有实机画面时不能把它们宣称为已目视。
- SID3792的帮助在V20简中为“允许支持64位寻址的PCI设备使用4GB以上的地址空间。此项不等于ReBAR。”后半句是既有客制化翻译加的提醒，英文原版没有“不等于ReBAR”那句。**Above4G是地址空间前置条件，不是ReBAR开关。**

### 1.4 AMITSE、主题与颜色

- AMITSE（FFS raw `0x3ca230`，589,564 B）解压1,856,968 B，四个section：PE32 1,496,964 B（含section头）、两个HII包列表、UI名`AMITSE`。PE含硬件/主题渲染与样式表；不是简单的图片仓库。它经HII/自身模板呈现菜单，Setup提供设置问题与存储定义。
- V20主题FFS来自V4的客制化线路，V10把余下暖色令牌改蓝，V13–V19只重画360×19的两条标题，V20只把标题改为V20+日期并刷新元数据。主题236条资源：233 PNG+2 JPEG+1非图像RAW；背景/宽条/面板/小图标大量使用灰、白、蓝状态。冻结SHA仍`98f6c39e…`，任何功能原型必须让它逐字节相同。
- **直接解V20 AMITSE PE色表**（24字节记录，ARGB）：旧红 `0xFFFF0037`、`0x80FF0037`、`0xCCCC0C2D` 都是0；蓝 `0xFF00AAFF` 142处、`0x8000AAFF`1处、`0xCC0C8CF2`18处。旧暖色 `0xFFF2B700/0x80F2B700/0xFFF08040/0xFFD06515` 均0；V10替换的 `0xFF35D6FF`76、`0x8035D6FF`2、`0xFF5CC8FF`21、`0xFF2BA8FF`1仍在。故选中色系早已统一为蓝，早期预览误用的暗红`#a02e3a`来自V4旧示意，并非V20色表。预览已改用实际蓝背景令牌混合；固件色表不需改。

### 1.5 ReBAR：驱动、补丁、配置三件事分开

- **引导能力补丁**（V9继承）：官方 ReBarUEFI 对 PciBus/PciHostBridge/NvramSmi/NBPEI 的9处补丁根在V20里，用于解除BAR上限、保持64位BAR、修正Above4G后资源范围/USB3等。它们不是UI。
- **驱动**：ReBarDxe 2,578 B，仅两个section：PE32(type0x10,2,532 B含头)和UI_NAME(type0x15,22 B,内容`ReBarDxe`)。**没有HII包、没有表单项**，所以不会在Setup自动出现一个可调项。主卷末尾注入state字节0xF8。源码（本地`ReBarUEFI/ReBarDxe/ReBar.c`）显示：入口`rebarInit`用`gRT->GetVariable(L"ReBarState",&GUID…)`读1字节；变量不存在置0；非0时（并检查系统年份>=2023）钩住`EFI_PCI_HOST_BRIDGE_RESOURCE_ALLOCATION_PROTOCOL.PreprocessController`。钩子对每个PCI设备找扩展能力`PCI_EXT_CAP_ID_REBAR`，在支持的尺寸位图中从`min(highestSupportedBit,reBarState)`向下找到匹配项写BAR size控制。
- **配置面**：变量GUID `A3C5B77A-C88F-4A93-BF1C-4A92A32C65CE`，Name `ReBarState`，1字节。`NvramSmi`补丁让OS工具`ReBarTools/ReBarState.exe`可用`SetFirmwareEnvironmentVariableEx`写它；0关闭、通常32不限、数值也可为上限指数。它不是Setup的varstore，也不在AMITSE字符串里；所以V20没有可点的独立ReBAR菜单。研究机器未刷V20/未运行工具/未写变量。
- **真正的优化空间**：将配置入口做成固件本身的功能。与其再造一个闭源驱动HII或默认强制开启（风险与默认行为改变），本原型复用现有驱动和标准HII能力：新增一个直写EFI变量的ONE_OF题，让保存后下一步启动由原驱动读取。

## 2. 优化取舍：为什么先做这一个

| 候选方向 | 使用收益 | 改动面/风险 | 本轮决定 |
|---|---|---|---|
| BIOS可见ReBAR档位 | 不用Windows工具；默认关闭仍保底；和现有驱动/变量对接 | 改Setup HII表+重打包，运行兼容未知 | **做成rev1离线原型并独立回读** |
| 重编ReBarDxe加HII或改默认值 | 可自定义交互/自动开 | 本机有MSVC cl/link但无本地edk2树；驱动运行时新HII发现更不确定；自动开改默认行为 | 不先做；未写/未编译驱动 |
| 把某个现有PCI选项改作ReBAR | 表面上少改HII | 会丢失/混淆原功能，且原生存储偏移并非ReBarState | 否决 |
| 清掉剩余警告红/黄资源 | 无功能收益 | 可能误伤错误/告警状态；客制化主题保持不变 | 不做 |
| 改AMITSE色表或重画图标 | V20选中条本已蓝；纯外观 | 破坏冻结、无实际性能收益 | 不做 |
| 再调CPU/内存性能参数 | 也许跑分 | 硬件依赖、稳定性风险大、无普适最优点 | 不碰 |
| rev28微码、TPM2 | 安全/平台能力 | rev7→rev28已单独高风险实验；TPM策略强绑定尚未实机 | 不混进rev1 |

## 3. rev1原型实现摘要

- 基线V20 SHA `a3ad…`，候选独立文件 `REBAR-UI-rev1/H97-…OPT-ReBAR-menu-rev1…DO-NOT-FLASH.bin`，SHA `b9811de1754894fdae258d3feec1770fdfe194e2fc97db0a826896a7fd0823ff`。
- 在包含高级/Pci表单的第3个IFR包偏移 `0x16825` 前插37 B `EFI_IFR_VARSTORE_EFI(0x26)`：vid28未占用；GUID=A3C5…；attributes=7；size=1；ASCII Name `ReBarState`。这向HII声明变量形状，驱动未改。
- 在表单1039末原END前插 `ONE_OF` u8 +七选项：`0,9,10,11,12,13,32`→关闭、512MB、1GB、2GB、4GB、8GB、不限（最大支持）。QID0xE001且原全局无冲突；SID4100标题、4101帮助、4102..4108选项；Question flags0x10 RESET_REQUIRED；默认档关闭。语义来自驱动代码 `min(fls(supportedBitmap),state)`和上游工具约定，不是任意编造。
- 9个语言字符串包各追加9槽位；中文文案51个不同汉字/标点逐一对照实际OEM TTF cmap 1886字符，初版分号`；`缺字，已换标点，最终缺0。所有原字符串保留。
- Setup FFS 241,717→242,011 B；HII payload1,239,383→1,243,999 B；IFR192,045→192,218 B(+173)。PE32代码段逐字节不变。LZMA identity校准和重打包回读通过。主FV仅Setup载荷变；250个其他FFS载荷逐字节相同，24个仅后移，3 PAD同字节。ReBarDxe新位置`0x589d68`；theme仍`0x4b6238`且SHA `98f6c39e…`；AMITSE仍`0x3ca230`同字节；两份启动卷未动。
- 独立回读的完整清单在 `REBAR-UI-rev1/独立回读-rev1.txt`，BiosBootSim在项目 `BiosBootSim/reports/OPT-ReBAR-menu-rev1.*`：绿灯25通过/13信息/0注意/0失败。

## 4. 尚未知道什么，下一步怎样算成功

- 结构正确≠HII运行时正确≠ReBAR生效。**关键盲区**：标准EFI varstore在旧AMI TSE里是否渲染/保存，NvramSmi白名单对新HII路由的行为，CMOS/NVRAM默认值，所选档位对GPU实际BAR的影响。BootSim绿灯不覆盖任何一项。只有一种静态回读/逆向，没有真实屏幕或虚拟UEFI运行。
- 实机测试时也不能把这版当“更稳的V20”。它应排在V20、Feature rev28之外的独立实验；首刷仍是已验证恢复手段下的V20元数据版。先验证原版V20能开机，再考虑rev1；最好先将来的UEFI模拟/实机小步只读观察菜单是否出现、保存是否持久，失败回原厂SPI。
- 若rev1在新实机能显示但保存不生效，下一轮可研究改成既有`Setup`缓冲里的空闲字段+驱动改读，或重编带HII的驱动；若显示本身有问题，回退仅在Setup，不要动启动卷。任何下一步都仍从可回退备份出发。
