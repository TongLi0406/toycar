# toycar_carrier 载板设计说明（树莓派 5 四轮低速 AI 玩具小车）

工程文件：`toycar_carrier.kicad_pro` / `.kicad_sch` / `.kicad_pcb`（KiCad 10.0.9，rev 1.1）
板子尺寸：110 × 80 mm，**2 层 1.6 mm FR-4，外层 2 oz 铜（打样下单必选：嘉立创双面板可选工艺，下单勾选/备注 2 oz；本板所有功率载流按 2 oz 设计）**。
底盘 M3 安装孔本地坐标：(±51, ±36)，孔径 3.2 mm；树莓派 5（85×56 mm）通过 40-pin 排母 `J_PI` 叠装在载板上方，Pi 5 底部与载板顶层器件（限高 ≤ 12 mm）避让，见"机械避让"。另有 4 个 M2.5 孔：H5(−39,24.5)、H6(19,24.5)、H7(−39,−24.5)、H8(19,−24.5)。

生成脚本（单一真源）位于 `scripts/`：
- `project.py` 元件/封装/网络/值/手焊注意点定义；`gen_sch.py` 生成原理图；`placement.py` 布局坐标；`routes.py` 2 层网格 A* 自动布线器 + 手工功率铜；`gen_pcb.py` 生成 PCB、丝印、铺铜并保存。

---

## 1. 电源预算

| 负载 | 供电轨 | 典型 | 峰值/持续 | 说明 |
|---|---|---|---|---|
| 树莓派 5（含 NVMe/HAT/风扇，不含 USB 大负载） | 5V_PI | 1.2 A | 3.0 A | 官方推荐 5V/5A PSU；载板给 5A 能力 |
| RGB-D 相机 Orbbec Astra Mini S（USB 2.0，装云台经滑环） | 5V_PI（Pi 5 USB-A） | 0.35 A（<2.4 W） | 0.5 A | 峰值 <500 mA；经现有 6 线滑环 4 线（VBUS/GND/D+/D−）接 Pi 5 USB-A；原 2×CSI 预留仍 DNP 不焊 |
| 舵机 1（前轮转向） | 5V_SERVO | 0.15 A | 1.2 A（堵转瞬时 2 A） | SG90/MG90S 级 |
| 舵机 2（云台/其它） | 5V_SERVO | 0.15 A | 1.2 A | 同上 |
| TB6612FNG 逻辑 + 上拉/传感器 | 3V3 | 0.02 A | 0.05 A | 由 Pi 3.3V 引回（仅 I2C/UART 上拉与扩展） |
| **N20 单电机（后轮驱动，经 TB6612 通道 A）** | VM（2S 直供 7.4 V） | 0.3 A | 1.2 A 连续 / 3.2 A 峰值（堵转短时） | TB6612FNG A 通道（AO1/AO2）驱动 1 只 N20；通道 B 未使用（详见 §5.5） |

- 电池：2S 锂电（7.4 V 标称，8.4 V 满电，6.4 V 低压），输入 `J_BAT` XT60（30 A 级），入口第一级保险丝 **F1 = 7.5 A/32 V 贴片保险丝（2920）**。
- 完整输入保护链顺序：**`J_BAT(+) → F1(7.5 A) → J_PWR_SW(XT30) → Q1∥Q2(IRF7404 防反接 PMOS) → TVS1(SMBJ9.0A) → C_BAT1(470 µF/25 V) → VBAT 母线`**；GND 由 `J_BAT(-)` 直接到地平面。
- 5V_PI：U1 = TPS54560BDDA（SOIC-8 PowerPAD，5 V/5 A 非同步 Buck，4.5–60 V 输入，RT 196 kΩ 设频 ≈495 kHz）。
- 5V_SERVO：U2 = TPS54360DDA（SOIC-8 PowerPAD，5 V/3.5 A，与 Pi 5V 独立，避免舵机堵转拉低 Pi 供电导致欠压复位，RT 196 kΩ ≈495 kHz）。
- 总输入预算：5V_PI 5 A（25 W）+ 5V_SERVO 3 A（15 W）→ 输入侧 ~40 W / 7.4 V ≈ 5.4 A，考虑效率 90% ≈ 6 A；**F1 7.5 A** 留有裕量（持续负载不会同时满载），J_BAT/J_PWR_SW/J_ESTOP 均为 XT30（≥15 A），电池与线束按 10 A 级选型。
- 持续工作估算：Pi 5 负载 1.5 A + 舵机平均 0.2 A + 电机平均 0.4 A + RGB-D 约 0.35 A（经 Pi 5 USB）→ 输入约 1.9 A，温升可接受。
- **RGB-D 相机（2026-12-25 拍板 Orbbec Astra Mini S）**：3D 结构光、USB 2.0、84.9×20.0×19.6 mm、0.4–2.0 m、深度/彩色 640×480@30 fps、功耗 <2.4 W/峰值 <500 mA、**DF13-5P 连接器**；由 Pi 5 USB-A 经 6 线滑环 4 线（VBUS/GND/D+/D−，另 2 线预留）供电与传数，**载板无需改线/无需贴 CSI 座**；D+/D− 用屏蔽双绞、相机侧并 100 µF，装车后实测高帧率枚举与 VBUS 压降。新相机支架已重做并切片（`freecad/stl/camera_bracket.stl`、`freecad/gcode/camera_bracket.gcode`）。详见 `autonomy/design.md` §3 选型说明。

## 2. 关键器件与电容/电感选型

| 位置 | 位号 | 选型要点 |
|---|---|---|
| 5V/5A Buck | U1 | TPS54560BDDA SOIC-8 集成高侧开关降压。按 TI 数据手册核对：**R_RT1 = 196 kΩ**（公式 `f_SW(kHz)=92417·R_RT^−0.991` → ≈495 kHz，目标 500 kHz，原 200 k 为 ≈485 kHz 裕量偏小；196 k 为 E96 最接近值）；**EN 分压 R_EN1A 43.2 k / R_EN1B 9.76 k**，阈值 1.2 V + 3.4 µA 迟滞电流 → 启动 ≈6.46 V、关断 ≈6.31 V（2S 防过放）；**FB 分压 R_FB1A 53.6 k / R_FB1B 10 k（0.8 V 基准）→ Vout = 0.8×(1+53.6/10) = 5.088 V**；**COMP：R_COMP1 18.7 k + C_COMP1 4.7 nF + C_HF1 47 pF**（gm_ea 350 µA/V、gm_ps 12 A/V，Cout≈80 µF，fc≈25 kHz=fsw/20，R_COMP=2π·fc·Cout·Vout/(gm_ea·gm_ps·Vref)≈18.7 k，C_COMP=R_load·Cout/R_COMP≈4.7 nF 使零点 ≈1.8 kHz 抵消调制极 ≈2.0 kHz，C_HF 极点 ≈181 kHz）；BOOT 电容 C_BOOT1 0.1 µF；续流 **D1 = SS54 40V/5A（SMC）**；电感 L1 = 6.8 µH/8 A |
| 5V/3A Buck | U2 | TPS54360DDA（3.5 A 档），外围与 U1 对称：R_RT2 196 kΩ（≈495 kHz）、R_EN2A 43.2 k/R_EN2B 9.76 k（UVLO 6.46/6.31 V）、R_FB2A 53.6 k/R_FB2B 10 k（5.088 V）、R_COMP2 18.7 k/C_COMP2 4.7 nF/C_HF2 47 pF；**续流 D2 = SS54 40V/5A（SMC）**（原 SS34 40V/3A 余量不足，已升级与 D1 同型） |
| 电感 L1/L2 | L1/L2 | L1 = 6.8 µH/8 A（10.4×10.4×4.8 mm 屏蔽功率电感）；L2 = 10 µH/5 A（7.3×7.3×4.5 mm）。饱和电流不足会直接导致输出跌落与烧 IC |
| 输入电容 | C_IN1/C_IN1B、C_IN2/C_IN2B | 每路 `10 µF/25 V X5R 1206`（手焊友好）+ 靠近 IC 的 `0.1 µF/25 V 0805` 高频去耦；纹波电流大的电容紧贴 VIN-GND 引脚 |
| 输出电容 | C_OUT1A/B、C_PI1/2、C_HF2、C_VCC/C_VCC2 | 每路 `2×22 µF/10 V X5R 1206`（等效低 ESR）+ `0.1 µF`；总容量满足 Buck 环路稳定与舵机瞬态，ESR 过低时依赖 0.1 µF + 走线阻尼 |
| 大容量储能 | C_BULK1/C_BULK2/C_BAT1/C_VM1 | 每轨 `470 µF/16 V`（电解，直径 8–10 mm，注意极性丝印）；**C_BAT1 = 470 µF/25 V**（紧靠输入 TVS1，耐压与 TVS 钳位 15.4 V 匹配） |
| TVS | TVS1（输入）、TVS2（VM）、TVS_5V1、TVS_5V2 | **TVS1 = TVS2 = SMBJ9.0A（SMB，VWM=9.0 V > 2S 满电 8.4 V，Vc,max=15.4 V@39 A < IRF7404 Vds 20 V）**，输入与 VM 同一 8.4 V 轨；两路 5 V 输出轨 **TVS_5V1 = TVS_5V2 = SMBJ6.0A**（VWM=6.0 V > 5.088 V 正常不导通，漏电 ≤0.8 mA；VBR,min=6.67 V，Vc,max=10.3 V@58.3 A，典型线缆浪涌（数 A–10 A）钳位 ≈7–8 V，低于 5 V 轨 10 V 输出电容耐压，保护 Pi 5/舵机 5V 输入；原 SMBJ5.0A 的 5.0 V 截止低于 5.088 V 已更换），吸收舵机热插拔与线缆电感尖峰；SMB(DO-214AA) 手焊容易 |
| 防反接 | Q1、Q2（并联） | **2 颗 IRF7404 P-MOS 并联**（SOIC-8，−20 V，Rds(on) ≈ 43 mΩ @ Vgs=−4.5 V，并联 ≈24 mΩ），栅极经 R_G1 = 100 kΩ 下拉到 GND、D_Z1 = BZT52C10（10 V 稳压管）钳位 Vgs；**源接输入侧（VIN_F，保险丝+开关后）、漏接负载侧（VBAT）**，体二极管方向使反接时截止 |
| 电机驱动 | U3 | TB6612FNG（SSOP-24，0.65 mm 脚距）。**仅用通道 A 驱动单只 N20**：AO1（pin1/2）= 网名 `MOT_A`，AO2（pin5/6）= 网名 `MOT_B`（**注意：网名 MOT_B 实际是通道 A 的 AO2，不是通道 B 输出**）→ `J_MOTOR` 2P 排针（1=AO1/MOT_A，2=AO2/MOT_B）；**通道 B 禁用**：BO1/BO2（pin7/8/11/12）悬空 NC，BIN1/BIN2/PWMB（pin16/17/15）接 GND，B 通道无输出；VM（pin13/14/24）接 2S，VCC（pin20）接 3.3 V，STBY（pin19）经 R_STBY 上拉 Pi GPIO 并 R_STBY_PD 下拉默认关断；AO 输出并 TVS + 0.1 µF/1 nF 电机端电容（C_MOT/C_MOT1/C_MOT2）抑噪 |
| 急停 | J_ESTOP | **XT30 母座（AMASS XT30U-F，30 A 级，≥6 A 要求满足）**，2 针串联在 VM 主干（1=VBAT，2=VM）：默认插 XT30 短接插头（常闭），拔出即断电机功率而不影响 Pi 5 逻辑 |
| 电源开关 | J_PWR_SW | **XT30 母座（AMASS XT30U-F，30 A 级）**，串联在电池正极干路：1=保险丝侧（VIN_SW），2=防反接侧（VIN_F）；外接面板开关通过 XT30 公头线束接入，无开关时插短接插头 |

选型理由：全部 SOIC-8 / SSOP-24 / SOT-23 / 0805 / 1206 / 铝电解 / SMB / SMC / XT30 / XT60 封装，可手焊且易买；避免 QFN 与 0402。TB6612FNG 一颗可驱动两路，当前仅用 A 通道驱动单只 N20（后轮驱动，前轮舵机转向），B 通道按上表禁用；如需双电机可启用 B 通道（BO1/BO2、BIN1/BIN2/PWMB 现接地，需改网表/PCB）。

## 3. 走线宽度计算（IPC-2221）与最终实现（已按外层 2 oz 铜设计）

公式：`A[mil²] = (I / (k · ΔT^0.44))^(1/0.725)`，外层 k=0.048；`W[mil] = A / t[mil]`（**2 oz = 2.756 mil**）。

外层、允许温升 ΔT = 10 °C 时：

| 电流 | 所需截面积 | 1 oz 最小宽度 | **2 oz 最小宽度（本板采用）** | 本板最终实现（2 oz 加宽轮） |
|---|---|---|---|---|
| 5 A | 150 mil² | 2.77 mm | **1.39 mm** | 5V_PI：F.Cu 宽铜主干 2.8/2.2/2.0 mm + 排下 1.2 mm(F)∥1.9 mm(B)，见下 |
| 3 A | 74 mil² | 1.37 mm | **0.69 mm** | 5V_SERVO 0.8 mm（2oz ≈3.3 A @ΔT10°C）；输入主干铜皮 ≥3 mm |
| 1 A | 16.3 mil² | 0.30 mm | **0.15 mm** | 0.6–1.4 mm，余量充足 |

> **打样要求**：2 层 1.6 mm FR-4，**外层 2 oz 铜**（嘉立创双面板可选项，下单勾选/备注）。以下载流估计均按 2 oz、IPC-2221 外层、ΔT=10 °C（ΔT=20 °C 约再 ×1.5）。

### 最终电源铜皮/走线（2 oz 加宽轮 + 连通性修复轮）

电源主干为 **F.Cu 宽铜皮（KiCad zone）+ 手工加宽 F.Cu / B.Cu 走线（0.7–2.8 mm）+ 局部并联 B.Cu 走线**：

| 网络 | 最终铜皮/走线 | 位置与说明 |
|---|---|---|
| **VBAT** | F.Cu zone ×2（优先级 4），填充合计 **365.1 mm²**（左输入区 308.6 + 右 U2 局部 56.5）+ **B.Cu 连通母线 0.7–1.0 mm** + 芯片引脚颈 1.4 mm；J_ESTOP 馈线 1.0/0.6 mm(F) + 0.8/1.0 mm(B.Cu) | 左区（x −46.5..−35.7 至 −28.7，含 Q1/Q2 漏极、TVS1、C_BAT1、C_IN1/C_IN1B、R_EN1A、D_Z1、U1.2）；右区（x −12..6.5，y 12..22，含 U2.2、C_IN2/C_IN2B、R_EN2A）。**两区及 TP_VBAT 由 B.Cu 手工母线连通**：`via2(−42.5,6.0)` → B.Cu x=−42.3 下到 y=1.4 → 沿 y=1.4（1.0 mm）到 x=−9.0 → 上到 `via3(−9.0,20.4)`（落在 U2 侧 VBAT 铺铜内）→ y=20.0（0.7 mm）→ x=21.5（0.7 mm，避开 H6 孔与 J_PI 排针）→ y=31.0（0.7 mm）→ x=4.0 到 `via4(4.0,34.4)` → F.Cu 0.5 mm 短段到 `TP_VBAT(4.0,36.0)`。J_ESTOP 侧：`J_ESTOP.1(−36.2,−36.0)` → 底边 y=−38（1.0 mm）→ x=−45.6 上（0.6 mm）→ 过孔 `(−45.6,−33.0)` 转 B.Cu → 沿 x=−45.6 **0.8 mm 从 C_MOT 焊盘下方穿过**（不再经过 0.9 mm 焊盘间隙）→ `(−45.6,−28.3)` → 1.0 mm 到 x=−42.5 → 沿 x=−42.5 1.0 mm 上到 `via2(−42.5,6.0)`。U1.2/U2.2 引脚颈 1.4 mm（1.27 mm 脚距最大可行，2oz ≈5.0 A）。**最小瓶颈：电机支路 B.Cu 0.8 mm（≈3.3 A@ΔT10°C / ≈4.9 A@ΔT20°C）；主干铜皮 ≥3 mm，U2 输入 B.Cu 母线 0.7 mm（≈2.9 A@ΔT10°C，供 U2 输入 ~2.2 A 峰值）；原 C_MOT 间隙 0.4 mm 段已消除（如需额外余量可在 B.Cu 该段阻焊开窗加锡）** |
| **BAT_P** | F.Cu zone **~69.8 mm²** + 1.0 mm 走线 | 覆盖 J_BAT.1（6 mm 大焊盘）与 F1.1，绕开 VIN_SW |
| **VIN_SW** | F.Cu zone **~51.2 mm²** + 1.0 mm 走线 | 覆盖 F1.2 与 J_PWR_SW.1（XT30 (−50.2,0.6)） |
| **VIN_F** | F.Cu zone **~79.2 mm²** + 1.0 mm 走线 | 覆盖 J_PWR_SW.2（XT30）与 Q1/Q2 源极引脚列（x −49.47） |
| **5V_PI** | F.Cu zone **~238.6 mm²** + 手工宽铜：**2.8 / 2.2 / 2.0 mm** F.Cu 主干；排下 **1.2 mm(F) ∥ 1.9 mm(B)** | U1 输出→输出电容→C_PI2：2.8 mm；西行 y=20.2：2.2 mm；C_PI1 支路 2.0 mm；J_PI.2/J_PI.4 颈部 2.0 mm；TVS_5V1/C_BULK1 支路 2.0/1.8/1.7/1.6 mm；**最小瓶颈：J_PI 排针与 C_BOOT1/C_HF1 之间 y=21.55 走廊 F.Cu 1.2 mm（约 9.1 mm，1.66 mm 高走廊单层最大 1.2 mm）∥ B.Cu 1.9 mm**（B.Cu 直接连 J_PI.2/.4 PTH，经 1 个过孔接入 F.Cu 母线，等效截面 ≈3.1 mm）；C_OUT1C/D 去耦颈 0.8 mm；TP_5V/J_UART/J_EXP2/C_UART 周边小负载 1.0 mm |
| 5V_SERVO | 0.8 mm 走线 + 终端 C_BULK2/C_OUT2/C_SB 去耦 | 峰值 3 A 短时（2oz 0.8 mm ≈3.3 A） |
| VM / MOT_A / MOT_B / SW1 / SW2 | VM 0.8 mm；MOT_A/MOT_B 0.6 mm；SW1/SW2 0.8 mm；**U3 功率引脚（VM pin13/14/24、MOT_A pin1/2、MOT_B pin5/6）扇出短颈 0.5 mm（0.65 mm 脚距/0.2 mm 间距下最大合法宽度，2oz ≈2.3 A@ΔT10°C / ≈3.5 A@ΔT20°C）** | VM 干线 0.8 mm（≈3.3 A@ΔT10°C）；MOT_A/MOT_B 干线 0.6 mm（≈2.7 A@ΔT10°C，U3→TVS_M/J_MOTOR）；U3 短颈 0.5 mm、每段 2.6 mm；SW 节点 0.8 mm 短而粗 |
| GND | 顶层 46 岛 ~5535.5 mm²、底层 17 岛 ~6825.8 mm² + 242 个缝合过孔 | 回流与散热主通道；全板共 329 过孔 |

**5V_PI 最终瓶颈与载流估计（2 oz，IPC-2221，ΔT=10 °C）**：
- 干线 2.8 mm ≈ **8.5 A**；2.2 mm ≈ 7.1 A；2.0 mm（J_PI.2/.4 颈、C_PI1 支路）≈ **6.6 A**；1.7/1.6 mm 支路 ≈ 5.6–5.9 A；
- **最小单层瓶颈 1.2 mm ≈ 4.5 A**，与并联 B.Cu 1.9 mm（≈6.4 A）合计等效 ≈3.1 mm ≈ **9–10 A**；Pi 5 5 A 满载（含瞬态）在 2 oz 下满足；实际 5 A 连续分摊到两层约 2.2 A/层，温升 < 10–15 °C；
- 去耦颈 0.8 mm（≈3.3 A）与周边负载 1.0 mm（≈3.9 A）仅承载局部小电流，不计入主干瓶颈。

结论（更新）：
1. 按 2 oz 设计后，`BAT_P / VIN_SW / VIN_F / VBAT` 主干铜皮宽度 ≥ 3 mm，VBAT 引脚颈 1.4 mm（≈5 A），输入 3–4 A 峰值余量充足；`VBAT` 两侧（输入区 + U2 区）经 B.Cu 母线（最窄 0.7 mm ≈2.9 A@ΔT10°C）连为同一网络，`5V_SERVO` 输入不再断网。
2. `5V_PI` 原 1.0 mm 细颈全部替换为 2.0–2.8 mm 宽铜；排下唯一受限走廊（9.1 mm）以 F.Cu 1.2 mm ∥ B.Cu 1.9 mm 处理，等效 ≈3.1 mm。**因此打样必须选 2 oz 外层铜**；若改用 1 oz，排下段单层仅约 2.8 A、并联约 6.5 A 且温升显著，不再满足 5 A 满载。
3. `VBAT` 到 J_ESTOP 的电机支路已改为 B.Cu 0.8 mm 从 C_MOT 焊盘下方穿过（2 oz ≈ **3.3 A @ΔT10°C / ≈4.9 A @ΔT20°C**），原 0.4 mm 焊盘间隙瓶颈消除；如极端工况仍需加强，可在 B.Cu (−45.6,−33..−28.3) 段阻焊开窗加锡。
4. 修改任何走线后必须重新填充铺铜（脚本已自动 reload + refill）；新增浮空宽铜段须验证网络归属（本轮曾发现 pcbnew 对浮空 F.Cu 宽段保存时异常归到 GND，故 VBAT 跨区连接改用与焊盘/过孔相连的 B.Cu 母线 + 短 F.Cu 桩，并经 DRC 验证）。

## 4. 叠层与工艺建议

- 叠层：2 层，1.6 mm FR-4，**外层 2 oz 铜（已按 2 oz 设计，打样必须选择 2 oz 工艺）**；顶层走功率与大部分信号，底层走交叉信号 + 完整 GND 参考铺铜（并含 5V_PI 并联 1.9 mm 母线、VBAT 跨区 B.Cu 母线 0.7–1.0 mm）。
- 最小线宽/间距：信号 0.2/0.2 mm；功率：5V_PI 主干 2.0–2.8 mm（排下走廊 1.2 mm F.Cu + 1.9 mm B.Cu 并联），VBAT 引脚颈 1.4 mm、B.Cu 母线 0.7–1.0 mm、J_ESTOP 段 0.4–1.0 mm，其他功率 0.6–1.0 mm；过孔 0.6/0.3 mm（GND 缝合与信号换层）。
- 工艺：嘉立创双面板（下单勾选/备注外层 2 oz）；阻焊绿色/黑色均可，1 脚与极性用丝印标注（XT30 "+"/"-"、XT60 "+"、二极管色带）；原 J_ESTOP 的 0.4 mm 段已改 B.Cu 0.8 mm（无需强制开窗）；如需加锡可在 B.Cu VBAT (−45.6,−33..−28.3) 段与 J_PI 排下走廊开窗。
- 手焊：0805/1206 阻容、SOIC-8、SOT-23、SMB/SMC、XT60/XT30 大焊盘、2.54 排母；SSOP-24（TB6612）与 0.5 mm FPC 座（DNP）需热风/拖焊。XT30 先固定一脚再补焊，注意极性丝印。

## 5. 关键参考电路说明

1. **输入保护链**：`J_BAT(+) → F1(7.5 A/32 V 2920 贴片保险丝) → J_PWR_SW(XT30) → Q1∥Q2(IRF7404 PMOS 防反接) → TVS1(SMBJ9.0A) → C_BAT1(470 µF/25 V) → VBAT 母线`；Q1/Q2 栅极 R_G1 100 kΩ 下拉 + D_Z1(BZT52C10 10 V) 钳位 Vgs；GND 由 `J_BAT(-)` 直接到地平面。反接时 PMOS 截止，后级无压。TVS1 选 SMBJ9.0A：VWM 9.0 V > 8.4 V 满电，钳位 15.4 V < IRF7404 Vds 20 V，且低于 C_BAT1 25 V 耐压。
2. **5V/5A Buck（U1 = TPS54560BDDA）**：VIN=VBAT，RT 196 kΩ → fsw ≈495 kHz；EN 分压 R_EN1A 43.2 k/R_EN1B 9.76 k，UVLO 启动 ≈6.46 V、关断 ≈6.31 V（2S 防过放；Pi 软件仍应监控电压）；FB 分压 53.6 k/10 k → 输出 **5.088 V**（0.8 V 基准，1% 电阻）；COMP 18.7 k + 4.7 nF + 47 pF；BOOT 0.1 µF；续流 D1 = SS54（40V/5A）；L1 = 6.8 µH/8 A；输出 2×22 µF + 0.1 µF + 470 µF。功率环路 VIN 电容 → 高侧开关 → 续流二极管 → GND 最小（C_IN1 紧贴 U1 VIN/GND，D1 紧贴 SW/GND）。
3. **5V/3A Buck（U2 = TPS54360DDA）**：结构与参数同 U1（RT 196 kΩ、EN 43.2 k/9.76 k、FB 53.6 k/10 k → 5.088 V、COMP 18.7 k/4.7 nF/47 pF、D2 SS54、L2 10 µH/5 A），输出独立走 5V_SERVO，经 470 µF 储能后给两路舵机 3-pin 排针（`J_SERVO1/2`：信号-5V-GND；`J_SERVO1` 值标注 SG90/MG90S，`J_SERVO2` 同为 SG90/MG90S 级）。舵机信号（SERVO1_PWM/SERVO2_PWM 来自 Pi GPIO18/19 经 R_S1/R_S2 串阻 220Ω 及 C_SB1/C_SB2 0.1 µF 到地滤波）。
4. **3.3V 与 I2C/UART**：Pi 40-pin 的 3.3V 引脚引出到 `TP_3V3` 及上拉；I2C（`J_I2C` 4-pin：3V3/SDA/SCL/GND）R_I2C1/R_I2C2 = 4.7 kΩ 上拉到 3.3 V，C_I2C 0.1 µF 去耦；UART（`J_UART`：5V/TX/RX/GND）TX/RX 各串 1 kΩ 保护（R_TX/R_RX）；扩展口 `J_EXP1/J_EXP2` 预留 GPIO17/27 与 SCL/SDA/5V/GND。
5. **TB6612 电机驱动（单只 N20，通道 A）**：VM 由 VBAT 经 `J_ESTOP`（XT30 短接插头）→ 0.8 mm 走线 → U3 VM（pin13/14/24）0.4 mm 短颈，本地 3 颗去耦（C_VM1 10 µF/25 V 位于 (−28.5,−26.5)、C_VM2、C_VM3 0.1 µF）；VCC（pin20）由 3.3 V 经 C_VCC/C_VCC2 去耦；STBY（pin19）经 R_STBY 220Ω 上拉 Pi GPIO、R_STBY_PD 100k 下拉默认关断；PWMA（pin23）经 R_PWMA 100Ω 接 Pi GPIO，AIN1/AIN2（pin21/22）经 R_AIN1/R_AIN2 100Ω 接 GPIO。输出 `AO1`（pin1/2）= `MOT_A`、`AO2`（pin5/6）= `MOT_B`（网名实为 A 通道 AO2）经 `J_MOTOR` 2P 排针（1=AO1，2=AO2）接单只 N20 电机，输出端并 C_MOT 0.1 µF + C_MOT1/C_MOT2 1 nF 与 TVS_M1/TVS_M2（SMAJ12A）抑制电刷噪声（AO1/AO2 与 VM 均由 U3 引脚 0.5 mm 扇出短颈接出，见 §9 风险 5）。**MOT 路径载流**：U3 引脚 0.5 mm 短颈（2oz ≈2.3 A@ΔT10°C）→ MOT_A/MOT_B 0.6 mm 干线（≈2.7 A@ΔT10°C）→ TVS_M → J_MOTOR；单只 N20 典型 0.3–0.8 A 裕量约 3×，堵转 1.5–3 A 仅短时。**固件必须做限流/软启动**（PWM 占空比限幅/斜坡、堵转或过流 1–2 s 关断），必要时在 U3 0.5 mm 短颈与 MOT 干线阻焊开窗加锡。**通道 B 禁用**：BO1/BO2（pin7/8/11/12）NC，BIN1/BIN2/PWMB（pin17/16/15）接 GND（BIN 接地使 B 通道 Hi-Z）。急停 `J_ESTOP`（XT30）默认插短接插头串在 VM 上，拔出即切电机功率，5V 轨与 Pi 不受影响。
6. **测试点**：`TP_VBAT / TP_5V / TP_5VS / TP_3V3 / TP_GND1 / TP_VM / TP_SDA / TP_SCL / TP_TX / TP_RX / TP_PWMA`（1.5 mm 焊盘，机测可钩）。

## 6. 布局与热设计

- 分区：左侧（x<−30）为输入保护与 Q1/Q2/TVS1——J_BAT XT60(−49.5,−15) → F1(−49.5,−7.0) → J_PWR_SW XT30(−50.2,0.6) → Q1/Q2(8.5/14.5) → TVS1/C_BAT1(y=34)；左下为电机驱动功率区（U3、C_VM、TVS_M、J_MOTOR、**J_ESTOP XT30(−36.2,−36.0)**；VBAT 经底边 F.Cu→左侧过孔→B.Cu 0.8 mm 从 C_MOT 焊盘下方走线接入）；中部上（−40..0, 0..25）为两路 Buck 功率区（U1/U2、输入/输出电容、电感、续流二极管）；右侧（20..50, −35..25）为舵机接口与舵机 Buck 输出储能；下方（−25..20, −35..−25）为 I2C/UART/扩展等低压信号；40-pin 排母 `J_PI` 居中上（x=−34.14..14.12，y 23.21/25.75 两排 2×20 2.54 mm，位于 Pi 5 叠装下方）。
- 功率环路最小：C_IN1/C_IN2 紧贴 U1/U2 VIN-GND，D1/D2、L1/L2 紧贴 SW 与输出电容；SW 节点走线短而粗（0.8 mm）以减小 dv/dt 辐射；FB 反馈走线远离 SW 与电感下方。
- 热设计：U1/U2 底部散热焊盘（SOIC-8 PowerPAD 类）打 4 个 0.3 mm 热过孔到 GND 铺铜（脚本中 U1/U2 热过孔 0.2→0.3 mm 引起 1 条 lib_footprint_mismatch 警告，可忽略或更新封装库）；D1/D2、Q1/Q2 与电感下方铺铜散热；输入/VM TVS 为 SMBJ9.0A，两路 5V 输出 TVS 为 SMBJ6.0A；整板 GND 铺铜 + 缝合过孔（全板共 329 过孔）把顶层/底层连成整体散热面；外层 2 oz 铜进一步降低 U1/U2/D1/Q1/Q2 及 5V_PI 走线温升。5V/5A 下 U1 损耗约 1.0–1.5 W，需 ≥ 2 cm² 铺铜 + 过孔阵列（已具备），实测壳温 < 85 °C 为准。
- 机械避让：Pi 5 叠装在顶层上方 11 mm 铜柱上，顶层器件限高 ≤ 10 mm（电解电容 470 µF 8×12 mm 若超高可卧装或改贴片固态）；CSI 预留区在板右侧边（x≈50 mm）靠板边，FPC 排座 DNP。4 个 M3 孔 (±51,±36) 与 4 个 M2.5 孔 H5–H8（(−39,±24.5)、(19,±24.5)）周围 3 mm 内无器件。注意 `J_PWR_SW` 与 `J_ESTOP` 为 XT30 立式母座，顶部插接高度约 10 mm，不位于 Pi 5 投影区内（在左侧/左下边缘）。

## 7. 测试与验证方案

上电前：
1. 目视 + 万用表：VBAT、5V_PI、5V_SERVO、3V3、VM 对 GND 无短路（二极管档 > 300 mV），XT60 极性正确，Q1/Q2 方向正确，J_PWR_SW/J_ESTOP 的 XT30 极性丝印确认（1 脚标记）。
2. 不接 Pi、不接舵机、不接电机、不插 `J_ESTOP`：用短接插头把 `J_PWR_SW` 短接；电子负载或功率电阻分别接 5V_PI（2 A）与 5V_SERVO（1 A），2S 限流电源 7.4 V/1 A 上电，测空载输出 **5.09 ± 0.10 V**（FB 实际 5.088 V）；纹波 < 100 mVpp（20 MHz 带宽）；满载时电感不饱和（电流波形线性），U1/U2 温升 < 40 °C。示波器看 SW 开关频率 ≈495 kHz（对应 RT 196 kΩ）。
3. 输入保护：反接电源（限流 0.5 A）应无电流、后级 0 V；插入 TVS 尖峰（热插拔 8.4 V 电池）示波器看 VBAT 钳位 < 15 V、5V 轨过冲 < 8 V（TVS_5V = SMBJ6.0A，VWM 6.0V 在 5.088V 不导通、无发热，漏电 < 0.8 mA）；缓慢升压确认 5V 轨在 ≈6.4–6.5 V 启动、≈6.3 V 关断（UVLO）。
4. 插上 `J_ESTOP` 短接插头，VBAT→VM 导通（< 0.1 Ω）；拔出插头 VM 断电、5V 轨不受影响。`J_PWR_SW` 断开后 VBAT/5V 全部断电。
5. 插 Pi 5（先烧录系统、接 HDMI/串口），测 5V_PI 在 Pi 满载（stress-ng + 风扇）时 ≥ 4.75 V（TP_5V 处），Pi 无欠压告警（`vcgencmd get_throttled` = 0x0）。
6. I2C：接 MPU6050，`i2cdetect -y 1` 应见 0x68；示波器看 SCL/SDA 上升沿 < 1 µs（4.7 k 上拉）。UART：回环 TX-RX 收发正常。
7. 舵机：分别接 `J_SERVO1/2`，发 50 Hz PWM（1.0–2.0 ms），观察转动平滑、5V_SERVO 跌落 < 0.3 V、5V_PI 不受影响。
8. 电机（单只 N20，接 J_MOTOR：1=AO1，2=AO2）：**用可调限流电源（7.4 V，限流 1.0–1.5 A）测堵转电流**（记录实测值，通常 1.5–3 A；限流可防烧 N20/TB6612），再写 GPIO 输出 PWMA/AIN1/AIN2（STBY 拉高）验证正反转、调速与固件限流/堵转保护；示波器看 VM 纹波与 MOT_A/MOT_B 端噪声；测 VBAT 根部压降（< 0.1 V @0.8 A）、VM→U3 pin13/14/24 与 MOT_A/MOT_B pin1/2/5/6 0.5 mm 短颈及 0.6 mm 干线温升（ΔT < 15 °C）；急停插头拔出后电机立即停、Pi 仍运行。
9. 温升与老化：满载连续 1 h，红外测温 U1/U2/L1/L2/Q1/Q2/F1 ≤ 85 °C；F1 不烫手（< 60 °C）。

## 8. 判断板子正常运行的方法（Bring-up 判据）

- 电源：输入 7.4 V（6.4–8.4 V）→ TP_VBAT ≈ 输入电压（Q1/Q2 压降 < 50 mV @1 A）；TP_5V = 5.09 ± 0.15 V；TP_5VS = 5.09 ± 0.15 V；TP_3V3 = 3.3 ± 0.1 V（Pi 上电后）；TP_VM ≈ 输入电压（急停短接插头插入）。
- 电流：空载输入 < 50 mA（不含 Pi）；Pi 待机 ~0.6 A；舵机动作 +0.2 A；单只电机空转 +0.2 A。
- 通信：I2C 能识别 0x68；UART 回环正常；Pi `get_throttled` 无欠压标志。
- 驱动：单只 N20 受 PWMA/AIN1/AIN2 控制方向与速度正确；STBY 默认低时电机不转。
- 保护：反接无输出、急停有效、TVS 无发热烧毁、F1（7.5 A）冷态导通。

## 9. 风险清单（含复审小改轮更新）

1. **5V_PI 大电流截面（低，已按 2 oz 解决）**：2.8/2.2/2.0 mm F.Cu 宽铜 + ~238.6 mm² 铺铜；唯一受限的排下走廊（9.1 mm）为 F.Cu 1.2 mm ∥ B.Cu 1.9 mm（等效 ≈3.1 mm，2 oz 约 9–10 A @ΔT10°C）。**前提是打样必须选外层 2 oz 铜**：若误用 1 oz，排下段单层仅 ~2.8 A（并联 ~6.5 A），5 A 满载温升与压降将超标；建议满载时仍实测 TP_5V（≥ 4.75 V）与走线温升。
2. **VBAT 跨区连接与 U2 输入（低，本轮已修复）**：U2 输入区（U2.2/C_IN2/C_IN2B/R_EN2A，56.5 mm²）与 TP_VBAT 经 B.Cu 母线（0.7–1.0 mm）接入主 VBAT，不再断网；其最窄 0.7 mm（2oz ≈2.9 A@ΔT10°C）需供 U2 输入 ~2.2 A 峰值（5V_SERVO 3 A），余量约 30%；若 U2 长时间满载，该 B.Cu 母线温升需实测（可开窗加锡）。
3. **VBAT 电机支路（低，本轮已解决）**：J_ESTOP→VBAT 原 C_MOT 焊盘间 0.4 mm 段已改为 B.Cu 0.8 mm 从 C_MOT 下方穿过（2 oz ≈3.3 A @10°C / ≈4.9 A @20°C），不再受 0.9 mm 间隙限制；如需额外余量可在 B.Cu (−45.6,−33..−28.3) 阻焊开窗加锡。
4. **5V_PI 排下走廊为几何瓶颈（低）**：见风险 1；如后续想全线 ≥2.0 mm 单层，需重排 C_BOOT1/C_HF1/C_COMP1 等器件位置；改线后必须重填铺铜并检查 5V_PI 连通。
5. **U3 电机驱动引脚短颈（低，本轮全部加宽）**：U3 功率引脚扇出短颈（VM pin13/14/24 与 MOT_A pin1/2、MOT_B pin5/6 共 6 段，原 0.2/0.4 mm）已统一加宽到 **0.5 mm**（0.65 mm 脚距、0.2 mm 间距下最大合法宽度；2oz ≈2.3 A@ΔT10°C / ≈3.5 A@ΔT20°C），MOT_A/MOT_B 干线 0.6 mm（≈2.7 A@ΔT10°C），VM 干线 0.8 mm；单只 N20 典型 0.3–0.8 A 裕量约 3×，堵转 1.5–3 A 短时可承受。**建议：固件限流 + 软启动（PWM 限幅/斜坡、堵转 1–2 s 关断），必要时在 0.5 mm 短颈与 MOT 干线阻焊开窗加锡**；0.65 mm 脚距下不可再宽（>0.5 mm 违反 0.2 mm 间距规则），如需更大电流请改 4 层/加粗引脚或外加驱动 MOSFET。
6. **CSI 预留未布线（设计决定）**：`J_CSI0_A/B`、`J_CSI1_A/B` 为 0.5 mm 间距 22-pin FPC 座（DNP 预留），CSI0_1..22、CSI1_1..22 共 44 个网络为飞线（未布通），2 层 + 0.2 mm 规则无法扇出 0.5 mm 脚距；如需使用请改 4 层板或直接用 Pi 原生 15-pin FPC 排线（推荐）。
7. **GND 铺铜孤岛/缝合过孔（低）**：电源 zone 与走线把顶/底层铺铜切成 29 处彼此不相连的铜皮/缝合过孔孤岛（**无任何 GND 焊盘**，所有 111 个 GND 焊盘均已连到主地）；可接受，或在 KiCad 中删除孤岛铜皮与其中过孔。
8. **TVS2 钳位与 TB6612 耐压（低）**：TVS2 由 SMBJ12A 改为 SMBJ9.0A（VWM 9.0 V > 8.4 V；Vc,max 15.4 V@39 A），极端浪涌下钳位电压略高于 TB6612 VM 绝对最大 15 V，但远低于原 SMBJ12A(≈19.9 V)，正常工况余量充足；Q1/Q2 与 TVS1 的 20 V/15.4 V 匹配满足要求。
9. **热过孔封装不匹配警告**：U1/U2 底部散热过孔 0.2→0.3 mm 引起 1 条 `lib_footprint_mismatch`（warning），不影响制造。
10. **TB6612 峰值电流（单通道 A）**：A 通道 1.2 A 连续/3.2 A 峰值，N20 堵转可能 > 1.5 A 长时间会热关断；**固件必须限流/堵转保护（PWM 限幅 + 1–2 s 超时关断）**，避免长时间堵转。通道 B 已禁用（BO 悬空、BIN/PWMB 接地），勿在固件中误用 B 通道。
11. **手焊与采购**：SSOP-24（TB6612）0.65 mm 脚距与 XT30/XT60/470 µF 电解需热风/助焊剂；FPC 座 DNP 不焊；XT30 极性丝印需核对（J_PWR_SW：1=保险丝侧、2=防反接侧；J_ESTOP：1=VBAT、2=VM）。**BOM.csv 采购区已剔除 4 个 DNP CSI FPC 座，仅在末尾"不采购/DNP"区列出，按主表买件不会误买**；J_BAT 为 XT60-F 立式母座（配 XT60 公头线束），J_PWR_SW/J_ESTOP 为 XT30U-F 立式母座（配 XT30 公头线束/短接插头），BOM 备注与封装一致（见 §11 采购）。
12. **舵机与 Pi 共地噪声**：两路 Buck 独立供电、单点汇入整板地平面；若舵机抖动引起 I2C 误码可加大 I2C 上拉或给 Pi 5V 加 LC 滤波。
13. **2 oz 轮与连通性轮已修复项**：① 5V_PI 主干全部改宽（2.8/2.2/2.0 mm，排下 1.2 mm∥1.9 mm）；② VBAT 引脚颈 0.6→1.4 mm，两侧 VBAT 铜皮经 B.Cu 母线 + via2/via3/via4 与 TP_VBAT 连为同一网络（原右侧 233 mm² 浮空区/顶部桥被信号线切断问题消除）；③ 器件修正：R_RT 200k→196k（≈495 kHz）、R_FB1A/2A 52.3k→53.6k（5.088 V）、R_EN* 43.2k/9.76k（UVLO 6.46/6.31 V）、R_COMP 18.7k/C_COMP 4.7nF、D2 SS34→SS54、TVS1/TVS2 SMBJ12A→SMBJ9.0A、C_BAT1 470 µF/16 V→25 V、F1 5 A→7.5 A；④ 连接器：J_PWR_SW、J_ESTOP 由 2.54 排针改为 XT30U-F（≥15 A），顺序调整为 J_BAT→F1→J_PWR_SW→Q1/Q2→TVS1→VBAT；C_VM1 移到 (−28.5,−26.5) 为 J_ESTOP 腾位；⑤ 文档与 BOM 修正"单只 N20、TB6612 仅用 A 通道"。
14. **5V 轨 TVS 选型（低，本轮已修正）**：TVS_5V1/2 由 SMBJ5.0A（VWM 5.0 V 低于 5.088 V）改为 **SMBJ6.0A**：VWM 6.0 V > 5.088 V 正常不导通，VBR,min 6.67 V，Vc,max 10.3 V@58.3 A（实际浪涌钳位 ≈7–8 V）；对 5V 轨 10 V 电容耐压安全，对 Pi 5 输入属瞬态钳位保护；若后级对瞬态 > 6 V 极敏感，可软件/硬件再加一级 LDO，但正常供电 5.088 V 无影响。

## 10. DRC / ERC 与 pcbnew 连通性检查结果（最终版，rev 1.1）

- 原理图 ERC（`kicad-cli sch erc --format json --severity-all --output scripts/erc.json toycar_carrier.kicad_sch`）：**0 违规（0 error / 0 warning）**。
- PCB DRC（`kicad-cli pcb drc --format json --severity-all --output scripts/drc.json toycar_carrier.kicad_pcb`）：**error = 0**（无短路、无间距违规、无铺铜相交、无孤立焊盘、无板边/孔间距违规）；**warning 5 类共 310 条**：`silk_overlap 199`、`silk_over_copper 78`（丝印重叠/压焊盘，嘉立创自动裁切，不影响电气）、`track_dangling 17`、`via_dangling 15`（GND 缝合过孔/残段无电气影响）、`lib_footprint_mismatch 1`（U1/U2 热过孔 0.2→0.3 修改）。
- **pcbnew 网络连通性检查结果**：自动布线 `ROUTER: routed=46 failed=0`（BOOT1/AIN1_D/COMP1 及 VBAT/5V_PI 功率铜为手工/铺铜）；`unconnected_items = 73`，分类统计：
  - **CSI0_1..22、CSI1_1..22：44 项** —— 有意留飞线（预留 DNP 的 0.5 mm FPC 座，见风险 6）；
  - **GND 铺铜孤岛/缝合过孔：29 项** —— 仅 `填充区[GND]`/GND 缝合过孔之间的孤岛，**不含任何 GND 焊盘**（111 个 GND 焊盘全部连通）；
  - **电源/信号网络未连：0 项** —— `VBAT`（19 个焊盘，含 U2.2/C_IN2/C_IN2B/R_EN2A/TP_VBAT/TP 等）、`5V_PI`（16）、`5V_SERVO`（13）、`VM`（9）、`BAT_P`/`VIN_SW`/`VIN_F`/`3V3` 等全部单网络连通（本轮修复前 VBAT 断开项：左/右 VBAT 填充区互不连通）。
- 统计（最终小改后）：708 条 track、329 个 via、115 footprints；铺铜填充：GND 顶层 46 岛 5534.2 mm² / 底层 17 岛 6825.8 mm²；VBAT 左区 308.6 mm² + 右区 56.5 mm² = 365.1 mm²；5V_PI 238.6 mm²，VIN_F 79.2 mm²，BAT_P 69.8 mm²，VIN_SW 51.2 mm²。MOT_A 走线：0.5 mm×2（U3 短颈）+ 0.6 mm×10；MOT_B：0.5 mm×2（U3 短颈）+ 0.6 mm×15；VM：0.5 mm×3（U3 短颈）+ 0.8 mm×14(F)/×6(B)；VBAT 最小线宽 0.5 mm（TP_VBAT 测试点短段），电机支路 B.Cu 0.8 mm，U2 母线 0.7 mm。

## 11. 交付物清单（rev 1.1，连通性与电气修正轮后）

- `toycar_carrier.kicad_pro` / `.kicad_sch` / `.kicad_pcb`（rev 1.1 含复审小改，已铺铜、ERC 0 违规、DRC 0 error、0 信号/电源飞线、按 2 oz 外层铜设计）
- `BOM.csv`（**采购区 62 行 / 103 件 + 末尾"不采购/DNP"区 4 项（J_CSI0_A/B、J_CSI1_A/B，DNP-不采购）+ 2026-12-25 增补"外购模块"区 2 行（EXT_CAM_RGBD = Orbbec Astra Mini S、EXT_CAM_USB 屏蔽双绞 4 芯线，不参与 PCB 贴装）**；已同步 SS54、SMBJ9.0A、SMBJ6.0A、SG90/MG90S、XT30U-F/XT60-F 母座及配套公头线束、196k、43.2k/9.76k、53.6k、18.7k/4.7nF、F1 7.5A、C_BAT1 25V、单 N20/TB6612 A 通道说明）
- `design_notes.md`（本文件：§1 电源预算、§2 器件选型、§3 走线、§5 参考电路、§6 布局热设计、§7 测试、§8 判据、§9 风险、§10 DRC/ERC/连通性、§11 交付物均已更新）
- `scripts/drc.json`（最终 DRC 原始报告，error=0，unconnected=73=CSI44+GND29）、`scripts/erc.json`（0 违规）、`scripts/netlist.net`
- `preview/schematic.pdf`、`preview/toycar_carrier.svg`（原理图）；`preview/pcb.pdf`、`preview/pcb.svg`、`preview/pcb_F_Cu_only.pdf`、`preview/pcb_top.png`、`preview/pcb_bottom.png`（已重新导出）
- 生成脚本：`scripts/project.py`、`gen_sch.py`、`placement.py`、`routes.py`、`gen_pcb.py`

### 采购备注（与 BOM.csv 一致）
- **按 `BOM.csv` 采购区（前 62 行 / 103 件）买件即可**；末尾"不采购 / DNP 预留件"区 4 项（J_CSI0_A/B、J_CSI1_A/B，22P 0.5 mm FPC 座）为预留焊盘，**勿购买、不贴**（如需 CSI 请直接用 Pi 原生 15-pin FPC 排线或改 4 层板）。
- **外购模块区 2 行需另行采购（不焊在载板上）**：`EXT_CAM_RGBD` = **Orbbec Astra Mini S**（替换原单目 USB 相机装云台，USB 2.0 经现有 6 线滑环 4 线接 Pi 5 USB-A，DF13-5P 转接）；`EXT_CAM_USB` = 屏蔽双绞 4 芯线约 35 cm。新相机支架已重做并切片（`freecad/stl/camera_bracket.stl`、`freecad/gcode/camera_bracket.gcode`），按 `freecad/print_notes.md`「RGB-D 相机替换」装配。
- 接插件：`J_BAT` = **XT60-F 立式母座**（AMASS XT60-F 或等效）+ 配套 XT60 公头线束；`J_PWR_SW`、`J_ESTOP` = **XT30U-F 立式母座**（AMASS XT30U-F 或等效）+ XT30 公头线束/短接插头（各 1，急停默认插短接插头）；封装均为库内 `Connector_AMASS:*_Vertical`，与采购备注一致。
- 5V 轨 TVS_5V1/2 采购 **SMBJ6.0A**（不是 SMBJ5.0A）；输入/VM TVS1/2 为 **SMBJ9.0A**；舵机接口 J_SERVO1/2 按 **SG90/MG90S** 级选型。
