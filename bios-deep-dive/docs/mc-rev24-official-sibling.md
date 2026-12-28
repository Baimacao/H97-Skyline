# MC-rev24-OFFICIAL：用后继 ASUS H97M-PLUS3602 官方 rev0x24 的离线“微码更新”实验

> **不是可刷固件，未实机 POST/稳定性验证。** 文件名 `DO-NOT-FLASH`。它是 DIY 实验候选：让 2016 年的 H97-PRO GAMER 试用华硕后续 2019 产品官方包中的 Intel Haswell 微码 rev0x24。CPU 是否接受、能否过 POST、是否实际加载 rev0x24 都未知；不要把它当 ASUS 给本板的正式更新。

## 产物与基线

- 候选：`H97-PRO-GAMER-2503-Skyline-V20-FEAT-mc-rev24-official-sibling_PRIVATE-EXPERIMENTAL-DO-NOT-FLASH.bin`
- 大小 8,388,608 B；SHA-256 **`ce348fee135eb5b32f0d4fa6ef1dab90323f6db9aa1bf9d516cb58694808fa54`**。
- V20基线 `a3ad575d…`、旧 rev28 Feature `03836d16…` 均未改；旧候选保留作对照。
- 原型由私有研究脚本构建并独立回读；本公开仓库只发布说明与只读工具，**不含候选二进制、ASUS归档或Intel微码文件**。

## 为什么叫“后继官方更新”

- 官方 H97-PRO GAMER 2503（2016-03-31）主容器是 `306C3 rev0x19=25`、`40671 rev0x13=19`；旧 rev28 Feature 是从自定义 MAIN 中取出的更激进实验，不是 ASUS stock 自带。
- 华硕后继产品 **H97M-PLUS 官方 BIOS 3602（2019-02-27，“Improve system security and stability”）**，本地 ASUS 归档 `H97M-PLUS-ASUS-3602.zip` SHA `3543deed…`，raw 8 MiB body SHA `fe9773ba…`。实读到 Haswell `306C3 rev0x24=36` 和新版 Broadwell `40671 rev0x1D=29`，证明后继官方产品确实带较新安全维护载荷。
- 本候选只取 **Haswell rev0x24**：raw donor CAP body偏移 `0x6429e0`，Intel微码 total23,552/data23,504 B、flags0x32、sum32=0，载荷 SHA-256 `6ca9826e091817c477a77fe4a68525ae461f52504fccd9943cec2aeb7adaef5f`。Broadwell rev0x1D未塞入。Intel载荷来自官方产品归档；处理器微码权利属Intel，ASUS归档只作来源证据，不在公开仓分发任何二进制。
- `rev0x24=36` 比旧 stock rev25、Mid old rev28=40 的数值关系不是单调“越大越好”：rev0x24介于两者之间，保留ASUS后继官方来源优势；仍低于 Microsoft KB4494452 最终表列的 0x27/0x28。若目标是最终安全版，应继续找适用SKU的官方0x27/0x28并实机验证，不能把本候选当终版。

## 精确改动与静态验证

- 仅两份启动卷 `0x600000..0x7fffff` 改变。每卷65 FFS；仅索引5 legacy REV7 FFS（rel `0x54338`）header校验/长度 `16,408→23,576 B`，payload换为rev0x24；紧邻全FF PAD rel `0x58350→0x59f50`，`13,360→6,192 B`吸收增长；下一FFS仍 `0x5b780`。GUID、type1/attr08、REV12、压卷尾SEC/reset16、V20更新的ASUSHeaderPEI等索引33/60保持同字节同偏移。
- `0x000000..0x5fffff`（整个主FV，含BA主题 `98f6c39e…`、Setup、AMITSE、ReBarDxe和V20元数据）与V20逐字节相同；PAD以外只有两卷微码槽变化。字节差异46,176个，范围 `0x654348..0x759f67`，全在启动卷。
- 独立回读退出0：核对官方zip SHA、raw body SHA、donor字段/hash、新候选hash；两卷identity/build布局检查；每卷仅[5,6]改变；其余FFS/复位尾/SEC/REV12未动；theme同SHA。`BiosBootSim`报告 `OPT-mc-rev24-official.txt/.json`：exit0，黄灯，**24通过13信息1注意0失败**；两卷MC-01都读到 `306C3 rev0x12,rev0x24` 和 `40671 rev0x22`；唯一注意项MC-03实验微码。
- 以上都是静态。V7旧路线在实机卡CPU灯，历史MC-A/B及旧rev28均未硬件验证。rev0x24是否CPU接受、A/B卷均正确加载完全未知。上机须有完整可写回SPI备份+编程器恢复；当前机器未刷，仍原厂2503。

## 建议测试层级（回家且恢复就绪后）

先把原版V20或原厂基线确认稳定，再单独测本候选；不要与rev1 ReBAR UI、旧rev28混在同一次首刷。若黄灯/不POST卡CPU灯，断电恢复原厂/已验证V20，不重复赌。若开机，记录BIOS发布日期/CPU微码可观测读数、WHEA/蓝屏/温度稳定；Windows当前0x27可能由OS自行加载，不能单靠其读数认定固件rev0x24加载。该候选是微码更新/安全维护实验，不是飙性能的超频模式。
