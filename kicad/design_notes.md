# toycar_carrier 载板设计说明（rev 2.0 / 6 层版）

工程文件：`toycar_carrier.kicad_pro` / `.kicad_sch` / `.kicad_pcb`（KiCad 10.0.9）

- **载板 `toycar_carrier` rev 2.0（6 层版）**：110 × 80 mm，**6 层 1.6 mm FR-4，外层 2 oz、内层 1 oz**；叠层 **L1 F.Cu / L2 In1.Cu GND 整面 / L3 In2.Cu 信号 / L4 In3.Cu 信号 / L5 In4.Cu GND 整面 / L6 B.Cu**；底盘 M3 安装孔 (±51, ±36)（孔径 3.2 mm）。**已全部布通，`kicad-cli pcb drc --severity-all` 结果：0 violations、0 unconnected（见 §6）。**
- **核心板 `bm1684x_compute` rev 0.2-draft（选型落盘）**：70 × 50 mm，8–10 层 HDI，BM1684X + 2×LPDDR4X 8 GB x32（Micron MT53E2G32D4DE-046 WT:C，共 16 GB / 64-bit）+ eMMC 64 GB（MTFC64GAZAQHD-AAT）+ SPI NOR 16 MB（W25Q128JVSIQ）+ 5 路 Buck（TPS548D22RVFT / 2×TPS54824RNVT / 2×TPS62933）+ STM32G030F6P6 时序 MCU + 2×220 µF/25 V 电解（EEE-FK1E221P）+ 40 mm 风扇 + 单颗 2×30 1.27 mm `J_CORE`（焊在核心板上的公座 **Samtec TFM-130-02-L-D**，配 6.3 mm 铜柱）；M3 孔 (±31, ±21)。**BM1684X 封装外形/ball map 公开资料不可得，待官方 datasheet 冻结**，不可按本包布 DDR/BGA；详见 `bm1684x_compute/design_notes.md` 与 `bm1684x_compute/BOM.csv`。
- **连接器/机械最终方案**：载板侧母座 **Samtec SFM-130-02-L-D-A**（SMT，带定位柱）+ 核心板侧公座 **Samtec TFM-130-02-L-D**（SMT），2×30 1.27 mm，配对板间距/高度 **6.30 mm**，**core_standoff 6.3 mm**（整体叠层较早期版本 +0.3 mm）；连接器 3.2 A/pin，6 pin 电源 5 A@20 °C / 4.5 A@40 °C，−55~+125 °C。两侧暂用 KiCad 通用封装 `Connector_PinHeader_1.27mm:PinHeader_2x30_P1.27mm_Vertical_SMD`（焊盘列 ±1.95 mm、2.4×0.74 mm，pad 跨度 ±3.15 x 与 ±18.785 y）；**投板前按 Samtec 官方 land pattern 复核**。
- **J_CORE 平面定位**：载板本地 **(21.95, 0)** = FreeCAD 世界 **(31.95, 0)**；焊盘世界 x 18.80..25.10、y ±18.79，完全落在核心板投影（x ≤35 / y ±25）内。
- 旧版（树莓派 5 + 2S + 2 层载板 rev1.1）完整备份在 `_backup_pi5_rev1.1/`（未改动）。

生成脚本（单一真源，位于 `scripts/`，可重跑）：
- `project.py`：元件/封装/网络/值/分组/手焊注意点定义（载板 178 个元件，G1–G11）；
- `custom_lib.py`：本地符号 `custom:ES8311`（20 pin + EP）、`custom:NS4150`（8 pin）、`custom:AO4406A`（8 pin）；
- `gen_sch.py`：生成 A0 原理图 `toycar_carrier.kicad_sch`（188 个符号，含标题块 rev 2.0）；
- `placement.py`：178 个带封装器件的本地布局坐标；
- `gen_pcb.py`：生成 182 个封装（含 4 个 M3 孔）、6 层层数、板框、丝印/隐藏封装文字、In1/In4 GND 平面 zone、铺铜，输出 `scripts/pads.json`；
- `route_fr.py`：netclass 写入 `.kicad_pro`、导出 Specctra DSN（In1/In4 设为 power plane）、调用 freerouting 1.9.0、导入 SES、添加 F/B GND 铺铜 + 6.5 mm 网格缝合过孔、孤岛补 via；
- `route_manual.py`：4 层 0.1 mm 网格 A* 补线器（12V_IN、BB_VCC、AMP_INP_M、BB_BIAS）、U5 GND 引脚接 EP、C_SPK1.2 GND via-in-pad、隐藏封装丝印文字、F.Cu GND 孤岛缝合（0.6→0.4 via 三档扫描）；
- `routes.py`：早期 2 层 A*（已弃用，保留作参考）；
- 工具：`tools/freerouting-1.9.0.jar`（Java 17）；中间文件 `toycar_carrier.dsn`、`toycar_carrier.ses`、`freerouting.log`。

---

## 1. 方案变更总览（rev1.1 → rev2.0 / 6 层）

| 项 | rev1.1（树莓派 5 载板） | **rev2.0（BM1684X 自研双板载板，6 层）** |
|---|---|---|
| 主控 | 树莓派 5 通过 40-pin 排母 `J_PI` 叠装 | 自研核心板 `bm1684x_compute`，经 **`J_CORE` 2×30 1.27 mm 板对板**（60 pin）对插；删除 `J_PI`、Pi 5 轮廓/限高避让、`5V_PI` 网络、2×CSI 座/CSI 排线、Pi 5 风扇 4P |
| PCB 叠层 | 2 层 | **6 层**：L1 F.Cu / L2 In1 GND / L3 In2 信号 / L4 In3 信号 / L5 In4 GND / L6 B.Cu；1.6 mm FR-4，外层 2 oz、内层 1 oz |
| 电池 | 2S 7.4 V | **3S 11.1 V（9.9–12.6 V）**，XT60 输入，`F1 = 10 A/32 V`（2920），TVS1 = SMBJ15A，防反接 Q1/Q2 AO4407A（-30V，源/漏按高边 PMOS 接法），电池/线束 15 A 级 |
| 12 V 轨 | 无（仅 VM=2S 直供） | **新增 LM5176 四开关升降压（U4，HTSSOP-28）+ 4×AO4406A（Q_BB1–4，SO-8）+ L_BB 10 µH/8 A** → `12V_IN` 5 A，供核心板 `J_CORE` 1–6（12V_IN，散热风扇不接 12V） |
| 5V 轨 | 5V_PI（U1 TPS54560B，5 V/5 A，给 Pi 5）+ 5V_SERVO（U2 TPS54360，5 V/3.5 A） | **`5V_AUX`**（U1 TPS54560B 保留，网名改为 5V_AUX，给核心板 5V 外设/相机 USB/音频/麦克风/风扇 `J_FAN`） + **`5V_SERVO`**（U2 保留，舵机独立） |
| 3.3 V 逻辑 | 由 Pi 5 3.3 V 引回 | **`3V3_IO` 由核心板反送**（J_CORE 23–26，预算 ≤0.5 A），载板不再设 3.3 V 稳压器 |
| 电机 | 2S VM → TB6612FNG 通道 A → 2S N20 | 3S `VBAT` → `J_ESTOP`（XT30，仅切 VM）→ TB6612FNG U3 → **12 V N20 单电机**（`J_MOTOR` 2P）；TVS_M1/M2 = SMAJ15A，VM=12.6 V（TB6612 VM 绝对最大 15 V，余量仅 2.4 V，见风险 4） |
| 急停 | 切 VM（2S） | `J_ESTOP` 仍**只切 VM**（1=VBAT，2=VM），不影响核心板/5V_AUX/USB/舵机逻辑 |
| 相机 | Pi 5 USB-A 经滑环接 Orbbec Astra Mini S（EXT_CAM_RGBD） | **`J_CAM_USB` JST-PH 4P**（1=5V_AUX，2=GND，3=USB_DP_CAM，4=USB_DM_CAM）直连核心板 USB2.0（J_CORE 27/28），经 `U7 USBLC6-2SC6` ESD 保护；保留 `EXT_CAM_RGBD` 相机 |
| 音频 | 无（Pi 5 HDMI/USB） | **新增 ES8311 I2S codec（U5，QFN-20 + EP）+ 模拟差分 MEMS 麦克风接口 `J_MIC`（JST-PH 4P：MIC_VDD/GND/P/N）+ NS4150A 3 W 功放（U6，SOIC-8）+ `J_SPK`（JST-PH 2P）**，经 I2S/I2C1/AMP_CTRL 接 J_CORE 31/32/43–48 |
| 风扇 | Pi 5 4P 风扇（接 J_PI） | **`J_FAN` 1×04**（1=5V_AUX，2=GND，3=FAN_TACH，4=FAN_PWM_C），R_FAN_PWM 100 Ω / R_FAN_PU 10 k / C_FAN1 10 µF（接 5V_AUX）；**40×40×10 5 V 风扇**接核心板本地 `J_FAN_CORE`（5V）或载板 `J_FAN`，两处均为 5 V，**禁止接 12 V** |
| 电池采样 | 无 | **`BAT_SENSE`**：R_BAT1 100 k 1% / R_BAT2 8.2 k 1% / C_BAT_S 100 nF（12.6 V→0.953 V）→ J_CORE 49 |
| 舵机/扩展 | J_SERVO1/2、J_I2C、J_EXP1/2、J_UART | 保留，全部改用 `3V3_IO` / `5V_AUX` 网络名 |

## 2. 电源预算（3S 11.1 V 系统）

| 负载 | 供电轨 | 典型 | 峰值/持续 | 说明 |
|---|---|---|---|---|
| 核心板 BM1684X + 2×LPDDR4X + eMMC（经 `12V_IN`） | 12V_IN（J_CORE 1–6） | 12 W（1.0 A） | 36 W（3 A）持续 / 60 W（5 A）短时， Firefly 参考最大 2.8 A | 12 V 输入预算按 5 A 设计（LM5176 12 V/5 A）；仅核心板用 12 V；J_CORE 6 pin 电源（3.2 A/pin 连接器）满足 5 A |
| 核心板 5V 外设 / 40 mm 5V 风扇（经 `5V_AUX`） | 5V_AUX | 0.5 A | 2.0 A | 载板 U1 5 V/5 A 总能力 5 A，余量给相机/音频 |
| RGB-D 相机 Orbbec Astra Mini S（`J_CAM_USB`） | 5V_AUX | 0.35 A | 0.5 A | <2.4 W，USB 2.0 DP/DM |
| 音频 ES8311 + NS4150A 3 W 喇叭 + MEMS 麦克风 | 5V_AUX / 3V3_IO | 0.05 A（静态） | 0.8 A（3W 满功率 + 效率） | 3 W/8 Ω 峰值约 0.6 A@5V，稳态语音 <0.2 A |
| 舵机 1/2（前轮转向/云台） | 5V_SERVO | 0.3 A | 1.2 A/路（堵转瞬时 2 A） | SG90/MG90S 级，独立于 5V_AUX |
| TB6612FNG 逻辑 + 上拉/传感器/扩展 | 3V3_IO | 0.05 A | 0.2 A | 由核心板反送 |
| 12V N20 电机（后轮，经 TB6612 通道 A） | VM（=VBAT 经急停，9.9–12.6 V） | 0.3 A | 0.5 A 连续 / 1.5 A 峰值（堵转短时） | 12 V N20；通道 B 禁用（BIN1/BIN2/PWMB 接地，BO1/BO2 NC） |

- 电池：3S 锂电 11.1 V（9.9–12.6 V），输入 `J_BAT` XT60（30 A 级），入口 **F1 = 10 A/32 V 2920 贴片保险丝**，线束 15 A 级。
- 输入保护链：`J_BAT(+) → F1(10A) → J_PWR_SW(XT30) → Q1∥Q2(AO4407A 防反接) → VIN_F → VBAT 母线`；TVS1 SMBJ15A（VWM 15 V > 12.6 V，钳位 < AO4407A Vds 30 V）+ C_BAT1/C_VM1 470 µF/35 V。
- 5V_AUX：U1 TPS54560BDDA（4.5–60 V 输入，5 V/5 A 非同步 Buck），R_EN1A 100 k/R_EN1B 14.0 k（UVLO ≈11.35 V 启动/≈10.85 V 关断，适配 3S 防过放），C_IN1 10 µF/50 V，D1 SS54，L1 6.8 µH/8 A，TVS_5V1 SMBJ6.0A，C_BULK1 470 µF/16 V。
- 5V_SERVO：U2 TPS54360DDA（5 V/3.5 A），R_EN2A 100 k/R_EN2B 14.0 k，C_IN2/C_IN2B 50 V，TVS_5V2 SMBJ6.0A（位置 (46.5, 16.5)），储备 C_OUT2A/B 47 µF + C_BULK2 470 µF（C_OUT2A–D 位置见 §5）。
- 12V_IN（LM5176 四开关升降压，3S 9–12.6 V → 12 V/5 A）：
  - U4 LM5176PWP（HTSSOP-28，EP 接地）：引脚按公共资料规划 1 EN、2/3 VIN、4 MODE、5 GND、6 RT、7 SLOPE、8 SS、9 COMP、10 GND、11 FB、12/13 输入采样（12V_IN）、14 输出采样/偏置（BB_12V）、15 GND、16 CS、17 NC、18 SW2、19 HDRV2、20 BOOT2、21 LDRV2、22 GND、23 VCC、24 BIAS、25 LDRV1、26 BOOT1、27 HDRV1、28 SW1、29 EP GND。
  - 功率级：Q_BB1/Q_BB2（高侧，VBAT→BB_SW1），Q_BB3/Q_BB4（低侧/同步，BB_SW2→GND），L_BB 10 µH/8 A 跨接 BB_SW1–BB_SW2，输入采样 R_ISNS 10 mΩ 2512，电流检测 R_CS_BB 5 mΩ 2512，C_BB_IN1–3（10 µF/50 V ×3 + 0.1 µF），C_BB_OUT1–4（47 µF/25 V ×2 + 10 µF + 0.1 µF），C_BOOT_BB1/2 0.1 µF。
  - 控制参数（**除 FB 分压外，其余阻容仍按 LM5176 公开典型应用估算，投板前必须用 TI WEBENCH/数据手册核对**）：R_UV1 100 k/R_UV2 15.4 k（UVLO）、R_RT_BB、R_MODE_BB 93.1 k（MODE）、C_SLOPE、C_SS、R_COMP_BB/C_COMP_BB/C_HF_BB（补偿）、**R_FB_BB1 140 k/R_FB_BB2 10 k**（LM5176 数据手册 VREF = 0.800 V（0.788/0.800/0.812 V）：Vout = 0.8 × (1 + 140/10) = **12.0 V**，已按官方基准核对，无需改为 110 k）、C_FB_BB、C_VCC_BB、C_BIAS_BB。
  - 输入/输出功率预算：3S 放电到 9.9 V 时 12 V/5 A = 60 W → 输入约 6.7 A@9.9 V（含效率 ~90%），已接近 F1 10 A/线束连续能力，持续运行建议限制核心板功耗 ≤25–30 W 或提高输入侧限流；12 V/5 A 为峰值能力。
- 12V N20 电机：3S 直供 VM（经急停），TB6612FNG 通道 A（AO1=网名 MOT_A，AO2=网名 MOT_B——**注意 MOT_B 实为通道 A 的 AO2**），J_MOTOR 2P；电机端 C_MOT 0.1 µF、C_MOT1/2 1 nF，TVS_M1/M2 SMAJ15A。

## 3. 关键新增器件与电路

| 位置 | 位号 | 说明 |
|---|---|---|
| J_CORE | `J_CORE` 2×30 1.27 mm 板对板连接器（符号 `Conn_02x30_Odd_Even`，封装暂用通用 `PinHeader_2x30_P1.27mm_Vertical_SMD`，载板本地 **(21.95, 0)** → 世界 **(31.95, 0)**） | **已选型：载板侧 Samtec SFM-130-02-L-D-A（母座 2×30，SMT，带定位柱），核心板侧 Samtec TFM-130-02-L-D（公座 2×30，SMT），配对板间距/高度 6.30 mm，3.2 A/pin，6 pin 电源 5 A@20 °C / 4.5 A@40 °C，−55~+125 °C**；60 pin 定义见 §4；已通过垂直/载流/平面定位检验（见 §7 风险 10），封装投板前按 Samtec 官方 land pattern 复核 |
| 音频 codec | U5 ES8311（`custom:ES8311`，QFN-20 + EP=GND，本地 (37.6, −21.5)） | I2S（MCLK/BCLK/LRCK/DIN/DOUT）+ I2C1（SDA/SCL，4.7 k 上拉 R_I2C3/4）+ `AMP_CTRL` 使能 NS4150A；ADC 差分输入经 R_INP/R_INN 10 k + C_INP/C_INN 0.1 µF 从 MIC_P_C/MIC_N_C；DAC 输出 CODEC_OUTP/N 经 C_BYP/C_INP 等耦合到功放；C_VREF1/2、C_VMID、C_PVDD/C_DVDD/C_AVDD1/2 去耦；GND 引脚 5/10/20 用 0.1 mm F.Cu 短线接到 EP 焊盘 21；**ES8311 引脚定义/封装按公开资料绘制，投板前需按 Everest 官方 datasheet 核对；RESET 引脚未接（待确认高有效/低有效与上拉）** |
| 麦克风接口 | `J_MIC` JST-PH 4P（本地 (45.0, −7.5)，1=MIC_VDD，2=GND，3=MIC_P_J，4=MIC_N_J） | 接**模拟差分 MEMS 麦克风模块**（外购，`MIC_VDD` 由 ES8311 MICBIAS/AVDD 经 R_MIC_B 100 Ω + C_MIC_B 1 µF 滤波提供）；C_MIC1–4 为 0.1 µF/100 pF 差分滤波/ESD 级；选型与 MICBIAS 电压/灵敏度待确认 |
| 功放 | U6 NS4150A（`custom:NS4150`，SOIC-8，本地 (13.4, −11.5)） | 3 W 单声道 BTL 功放，`AMP_CTRL` 经 R_AMP_PD 100 k 下拉（默认关断）→ 使能；输入 AMP_INP/INN 经 R_INP/R_INN 10 k 与 C_INP/C_INN 0.1 µF 耦合；输出 SPK_P/SPK_N 经 C_SPK1/2 1 nF 到 `J_SPK`（本地 (44.5, 10.0)，JST-PH 2P），C_AMP1 10 µF/16 V 去耦；**NS4150A 引脚/封装按公开资料，需按纳芯微 datasheet 核对** |
| 相机 USB | `J_CAM_USB` JST-PH 4P（本地 (51.5, −22.2)，1=5V_AUX，2=GND，3=USB_DP_CAM，4=USB_DM_CAM），C_CAM1 47 µF/10 V，U7 USBLC6-2SC6（SOT-23-6，本地 (28.5, −20.5)） | USB2.0 走线 DP/DM 到核心板 J_CORE 27/28；ESD 保护；外壳/相机线束用屏蔽双绞 |
| 风扇 | `J_FAN` 1×04 2.54 mm（本地 (46.2, −24.8)，1=5V_AUX，2=GND，3=FAN_TACH，4=FAN_PWM_C），R_FAN_PWM 100 Ω，R_FAN_PU 10 k，C_FAN1 10 µF（接 5V_AUX） | **5 V 风扇**（4 线 40 mm，建议 ≤0.3 A）；FAN_TACH 经 10 k 上拉到 3V3_IO（风扇 TACH 须开集输出），FAN_PWM_C 来自 J_CORE 51（经 R_FAN_PWM）；载板 J_FAN 与核心板 J_FAN_CORE 同为 5 V，二选一接 SoC 散热风扇 |
| 电池采样 | R_BAT1 100 k 1%（VBAT→BAT_SENSE）、R_BAT2 8.2 k 1%（BAT_SENSE→GND）、C_BAT_S 100 nF（本地 (14, −22.3)/(17.5, −22.3)/(21, −22.3)） | 12.6 V → 0.953 V，接 J_CORE 49（核心板 ADC 量程需确认 ≤1.8 V） |
| 防反接 | Q1/Q2 AO4407A（P-MOS -30 V，SO-8，并联），R_G1 100 k，D_Z1 BZT52C10 10 V 钳位 | 源接 VIN_F、漏接 VBAT，体二极管方向反接截止；栅极钳位保护 |
| 12V 储能 | 载板 **无 C_BULK12**（本版因布局与 H2 安装孔冲突移除，见风险） | 12 V 输出由 C_BB_OUT1/2 47 µF×2 + 核心板输入 2×220 µF/25 V 电解（Panasonic EEE-FK1E221P，已选型）承担；若核心板左带布局放不下，二版把 1–2 颗 220 µF 移到载板 J_CORE 旁（同时补回 C_BULK12） |
| 其它 | TVS1 SMBJ15A、TVS2 SMBJ13A、TVS_M1/M2 SMAJ15A、R_EN1B/R_EN2B 14.0 k、C_BAT1/C_VM1 470 µF/35 V、C_IN1 10 µF/50 V、C_IN2/C_IN2B 50 V、删旧 C_PI1/2→C_AUX1/2、删 C_AMP2/C_CAM2/C_FAN2/TP_DBG_RX | 详见 `BOM.csv` |

## 4. J_CORE 60 pin 定义（与 `scripts/project.py` G5 完全一致）

1–6 `12V_IN`；7–16 `GND`；17–22 `5V_AUX`；23–26 `3V3_IO`（**核心板→载板反送**）；27 `USB_DP`；28 `USB_DM`；29 `I2C0_SDA`；30 `I2C0_SCL`；31 `I2C1_SDA`；32 `I2C1_SCL`；33 `UART_TX`；34 `UART_RX`；35 `DBG_TX`；36 `DBG_RX`；37 `SERVO1_PWM`；38 `SERVO2_PWM`；39 `MOT_AIN1`；40 `MOT_AIN2`；41 `MOT_PWMA`；42 `MOT_STBY`；43 `I2S_MCLK`；44 `I2S_BCLK`；45 `I2S_LRCK`；46 `I2S_DIN`；47 `I2S_DOUT`；48 `AMP_CTRL`；49 `BAT_SENSE`；50 `FAN_TACH`；51 `FAN_PWM`；52 `GPIO17`；53 `GPIO27`；54–60 `GND`。
（与 `bm1684x_compute/design_notes.md` §2 的方向说明配套；3V3_IO 由核心板输出、载板不设 3.3 V 稳压器。）

## 5. 布局、叠层与布线

- 分区（`placement.py`，原点板中心，+x 右 +y 上）：
  - 左侧 Z1/Z4：`J_BAT`(XT60，−49.5, −15)、`F1`(−49.5, −7)、`J_PWR_SW`(−50.2, 0.6)、Q1/Q2(−47, 8.5/14.5)、TVS1、C_BAT1、U1（5V_AUX，−31.5, 12）、U2（5V_SERVO）、J_MOTOR/J_ESTOP/J_SERVO1/2（底边）；C_VM1 (−37.5, −26.5)、C_MOT1/2 (−26.0, −24.0)/(−22.0, −24.0)；
  - 顶带 Z2：12 V 升降压 LM5176 U4（32.4, 29.5）+ Q_BB1/2（39.0, 35.6/27.9，rot90）+ Q_BB3/4（51.5/45.8, 24.2）+ R_CS_BB（35.8, 21.3）+ R_ISNS（34.9, 1.0）+ 小阻容 3 排；**L_BB 10 µH 在左中 (21.5, 29.2)**；
  - 右侧：`J_CORE`(21.95, 0)，核心板投影正下方；J_CAM_USB(51.5, −22.2)、J_FAN(46.2, −24.8)、C_OUT2A–D (43.5/−2.0, 48.5/−2.0, 43.5/2.5, 47.5/2.5)、TVS_5V2 (46.5, 16.5)、C_FAN1 (40.0, −28.0)、R_FAN_PWM (37.3, −25.5)、R_FAN_PU (41.3, −25.5)；
  - 音频区：J_MIC(45.0, −7.5)、J_SPK(44.5, 10.0)、U6(13.4, −11.5)、U5(37.6, −21.5)、U7(28.5, −20.5)，无源阵列（Z5 行 x 3.0–20.1）、C_MIC3/4 y=−25.2；
  - M3 孔仅 H1–H4 (±51, ±36)。
- 叠层与回流：**6 层 1.6 mm FR-4，外层 2 oz / 内层 1 oz**；In1 / In4 为整面 GND 平面（DSN 中设为 power plane，freerouting 不在其上走线，实测 0 track）；信号走线仅在 F.Cu / In2.Cu / In3.Cu / B.Cu 四层；F.Cu / B.Cu 另加 GND 铺铜 + 6.5 mm 网格缝合过孔（0.6/0.3）+ 每个孤立 F.Cu GND 岛补 via（0.6/0.3 或 0.4/0.2）。
- 布线流程（全部可重跑）：
  1. `python scripts/gen_sch.py` → 原理图 + `erc.json`；
  2. `python scripts/gen_pcb.py` → 6 层板、布局、In1/In4 GND zone、铺铜、`pads.json`；随后单独进程 `python scripts/route_fr.py dsn`（同进程导出 DSN 不加载新 netclass）；
  3. `java -jar tools/freerouting-1.9.0.jar -de toycar_carrier.dsn -do toycar_carrier.ses -mp 20 -mt 1 -l en`（约 4.5 分钟；必须 `-mt 1`）；
  4. `python scripts/route_fr.py finish`（导入 SES → F/B GND 铺铜 + 网格缝合 → 孤岛 via）；
  5. `python scripts/route_manual.py`（4 层 0.1 mm A* 补线 + U5 GND 接 EP + C_SPK1.2 via-in-pad + 隐藏封装丝印文字 + F.Cu GND 孤岛三档缝合；最后 fill/save 两次）；
  6. `kicad-cli pcb drc --format json --severity-all --output scripts/drc.json toycar_carrier.kicad_pcb`。
- 网表/线宽规则（`toycar_carrier.kicad_pro`）：Default clearance 0.2 / track 0.15 / via 0.6-0.3；`PWR1A` 1.0 mm（BAT_P, VIN_F, VIN_SW, 12V_IN）；`PWR06` 0.6 mm（5V_AUX, 5V_SERVO, SW1, SW2）；`PWR04` 0.4 mm（VBAT, BB_12V, BB_SW1, BB_SW2, BB_CS, VM, MOT_A, MOT_B, QG, BB_VCC, BB_BIAS, BB_VOSNS, BB_ISNSP, BB_ISNSN）；板级最小线宽 0.10 mm（仅 U5 GND 进 EP 的 0.1 mm 短线）、最小过孔 0.4/0.2 mm（用于 U4 引脚/U5 EP/孤岛等受限处的 via-in-pad，其余过孔 0.6/0.3）、最小环宽 0.08 mm、孔边距 0.25 mm。
- 补线细节：12V_IN（C_FB_BB.1↔R_FB_BB1.1）常规 A* F.Cu 走通；BB_VCC（U4.23↔C_VCC_BB.1）与 BB_BIAS（U4.24↔C_BIAS_BB.1，经 (36.3,30.5) 0.4/0.2 via）用 0.4/0.2 via-in-pad + In2/In3/B 内层 A* 走通；AMP_INP_M（R_INP.1↔C_INP.2）用 via-in-pad + 内层 A* 走通；U5 GND 5/10/20 用 0.1 mm 线分别接到 EP 焊盘 21；C_SPK1.2 的孤立 GND 岛用 via-in-pad (11.3,30.6) 接平面；U6.7 GND 岛用 0.4/0.2 via (15.68,−10.31) 缝合。
- 热：载板功率器件 U1/U2/U4/L_BB/Q_BB/防反接 MOS 经 F.Cu 铺铜 + In1/In4 整面 GND + 缝合过孔散热；外层 2 oz 铜；L_BB 与 Q_BB 之间距离较大，需实测温升；核心板 SoC 散热见 `bm1684x_compute/design_notes.md`（40×40 散热片 + 风扇 + M3 ±31/±21 固定）。

## 6. 实测结果（脚本生成 / kicad-cli 10.0.9）

- **原理图**：`scripts/gen_sch.py` → `toycar_carrier.kicad_sch` 188 symbols，A0 纸；`kicad-cli sch erc --format json --severity-all --output scripts/erc.json toycar_carrier.kicad_sch` → **0 error，9 warning**（6 lib_symbol_issues + 2 lib_symbol_mismatch + 1 isolated_pin_label `DBG_RX`；均为符号库/单端标签类提示，无电气规则错误）。
- **PCB 生成**：`scripts/gen_pcb.py` → `toycar_carrier.kicad_pcb`（182 footprints，含 4 个 M3 安装孔；6 层叠层；In1/In4 GND zone；F/B GND 铺铜 + 缝合过孔；`scripts/pads.json`）。
- **布线结果**：freerouting 1.9.0（20 passes，`-mt 1`）在 F/In2/In3/B 四层完成全部可自动布线网络；剩余 4 个长信号网 + 5 个 GND 局部（U5.5/10/20、U6.7、C_SPK1.2）由 `route_manual.py` 补齐；最终 **0 飞线 / 0 未连接**。
- **DRC**（`kicad-cli pcb drc --format json --severity-all --output scripts/drc.json toycar_carrier.kicad_pcb`）：**0 violations，0 unconnected**（含 silk_overlap / clearance / track_width / hole / courtyard 全部为 0）。silk 处理：隐藏全部 Reference/Value，并把封装自带丝印文字（如 J_ESTOP 的 “−”/“+”）移到 Fab 层。
- **ERC 9 warning 明细**：lib_symbol_issues ×6（自建 `custom:` 符号与 KiCad 库检查项）、lib_symbol_mismatch ×2（`LM5176PWP`/自定义符号）、isolated_pin_label `DBG_RX` ×1（单端测试点）。
- **导出**：`scripts/netlist.net`、`preview/`（schematic.pdf、toycar_carrier.svg、pcb.pdf、pcb.svg、pcb_F_Cu_only.pdf，均为本次 6 层板重导；旧 2 层位图 pcb_top/bottom.png 已删除）、`gerber/`（F.Cu/In1.Cu/In2.Cu/In3.Cu/In4.Cu/B.Cu 六层铜 + Mask/Silk/Fab/Courtyard/Edge/User + PTH/NPTH 钻孔 + 坐标文件，打包 `toycar_carrier_gerber.zip`）由 `kicad-cli` 基于当前 PCB/原理图重新导出。
- **机械/概念图**：`freecad/build_parts.py` 已重跑（core_standoff 6.3 mm，z 链见 §7 风险 11）；`blender/build_concept.py` + `render_details.py` 已按世界 (31.95,0) 的 Samtec 连接器与 6.3 mm 铜柱重渲全部 `renders/concept_*.png`。

## 7. 待核对 / 风险清单（投板前必须关闭）

1. **BM1684X 核心板高速/电源设计待官方 datasheet 冻结**：关键器件已选型落盘（见 `bm1684x_compute/design_notes.md` §0.1 与 BOM：2×LPDDR4X MT53E2G32D4DE-046 WT:C、eMMC MTFC64GAZAQHD-AAT、NOR W25Q128JVSIQ、5×TI Buck + STM32G030 时序 MCU、2×EEE-FK1E221P、Samtec SFM/TFM 连接器），但 **BM1684X 封装外形/ball map 未公开**、BGA 球号、LPDDR4X 通道/引脚、官方 PMIC/时序、eMMC/NOR 启动配置仍未冻结；`bm1684x_compute/` 当前仅为规格/接口/BOM 设计包，**禁止按本包布线/投板**。公开资料仅有 12 nm/32 TOPS/typ 17 W/最大 33.6 W（Firefly 参考）等，须向算能索取 NDA datasheet+HDG+参考原理图。
2. **载板 6 层工艺能力确认（原自动布线未完成问题已关闭）**：载板 rev2.0 已全部布通且 DRC 0 violations / 0 unconnected。投板前需向板厂确认：① 6 层 1.6 mm、外层 2 oz / 内层 1 oz 叠层；② 0.10 mm 线宽（仅 U5 GND 三根短线）与 0.4/0.2 mm 过孔（U4/U5/C_SPK1.2 等 via-in-pad）能力，必要时升级为 0.15 mm 线宽/0.5 mm 过孔或按板厂规则微调；③ via-in-pad 建议做树脂塞孔/盖帽（至少 U4.23/24、R_INP、C_SPK1.2 焊盘内过孔）避免焊接少锡；④ 按最终 Gerber 做一次板厂 DFM 复核。
3. **LM5176 12 V 升降压控制参数**：FB 分压 R_FB_BB1 140 k/R_FB_BB2 10 k 已按 TI 数据手册 VREF = 0.800 V（0.788/0.800/0.812 V）核对：0.8 × (1 + 140/10) = **12.0 V**。UVLO、RT、MODE、SLOPE、SS、COMP、CS/ISNS 阻容仍为公开典型值估算，投板前必须用 TI 数据手册/WEBENCH 复核；`C_BULK12` 本版移除，12 V 输出储能偏小。
4. **TB6612FNG VM 耐压（未关闭）**：3S 满电 12.6 V，TB6612 VM 绝对最大 15 V，余量仅 2.4 V；且电机端 TVS_M1/M2 = SMAJ15A（VWM 15 V，钳位约 24 V）高于 TB6612 的 15 V 绝对最大值，无法在过压下保护 U3。建议二版改用 VM 耐压 ≥20 V 的驱动（DRV8871/DRV8833 等）或增加 VM 有源钳位/软启动与 ≤15 V 钳位保护；本版仅用于低速空载调试，禁止堵转/热插拔电机。
5. **ES8311 / NS4150A 引脚与封装**：按公开资料绘制 `custom:` 符号/封装，需按 Everest/纳芯微官方 datasheet 核对引脚定义、EP、RESET 处理与 MICBIAS；`J_MIC` 选“模拟差分 MEMS 麦克风模块”，其供电（MIC_VDD≈2.0–2.5 V）与灵敏度需确认。
6. **风扇电压（已统一为 5 V）**：`J_FAN` 接 **5V_AUX**（C_FAN1 同步 5V_AUX），核心板本地 `J_FAN_CORE` 同为 5 V；全车散热风扇统一采购 **40×40×10 mm 5 V 风扇**（≤0.3 A，TACH 须开集输出），**禁止接 12 V**。`J_FAN`（载板）与 `J_FAN_CORE`（核心板）二选一连接 SoC 散热风扇，勿同时给同一只风扇供两种电源。
7. **L_BB 布局**：为避开 H2 安装孔，L_BB 在 (21.5, 29.2)，SW1/SW2 大电流回路跨越大半个顶带（约 15–18 mm），寄生电感/EMI 较差；二版应重排顶带释放 H2 净空后移回 Q_BB 附近。
8. **载板布局改动连带**：J_MIC 在内部 (45.0,−7.5)，外接麦克风线束需从板内引出；J_SPK 在 (44.5,10.0)；J_CAM_USB 在右边缘供相机线束；C_OUT2A–D/TVS_5V2/C_FAN1/R_FAN_* 均移到右带，安装孔 H2/H4 附近不可放高件。
9. **BOM**：核心板 BOM 已落盘推荐料号（封装/引脚兼容性待官方 datasheet/HDG 复核）；载板 BOM 由 `scripts/project.py` 生成（178 个位号），`C_BULK12` 已删（二版建议补回 1–2×220 µF EEE-FK1E221P 于 J_CORE 旁）；旧 Pi5/40pin/CSI/2S 件在 BOM.csv 末尾“旧方案淘汰/DNP”分区，不再采购。
10. **`J_CORE` 连接器选型与检验（2026-12-26 最终）**：选型 **载板侧 Samtec SFM-130-02-L-D-A（母座，2×30，1.27 mm，SMT，带定位柱）+ 核心板侧 Samtec TFM-130-02-L-D（公座，2×30，1.27 mm，SMT）**，配对板间距/高度 **6.30 mm**，3.2 A/pin，6 pin 电源 5 A@20 °C / 4.5 A@40 °C，−55~+125 °C。检验结果：
    - **垂直：通过**。配对高度 6.30 mm = core_standoff 6.3 mm，零间隙；核心板及以上叠层相对早期方案整体 +0.3 mm，风扇顶 z=77.1 mm（见风险 11）。
    - **载流：通过**。3.2 A/pin（6 pin 并联 5 A@20 °C / 4.5 A@40 °C）；12V_IN 6 pin（峰值 5 A）、5V_AUX 6 pin（典型 ≤2 A）、3V3_IO 4 pin（≤0.5 A）均满足；GND 17 pin 满足回流。
    - **平面定位：通过**。载板 `J_CORE` 本地 (21.95, 0) → 世界 (31.95, 0)，焊盘世界 x 18.80..25.10、y ±18.79，全部落在核心板投影（x ≤35 / y ±25）内；核心板侧 TFM-130-02-L-D 对应放在核心板本地 x≈21.95（世界 31.95），避开背面 eMMC/NOR/MCU 与正面右带 LPDDR4X 的投影区（异面不干涉）。
    - **封装：待投板前复核**。两侧暂用 KiCad 通用 `PinHeader_2x30_P1.27mm_Vertical_SMD`（焊盘列 ±1.95 mm、2.4×0.74 mm）；投板前按 Samtec 官方 SFM-130-02-L-D-A / TFM-130-02-L-D land pattern 复核焊盘尺寸/定位柱孔/丝印与装配。
11. **机械叠层以 FreeCAD `print_notes.md` 为单一真源（2026-12-26 更新）**：carrier top 35.6 / core standoff O6×6.3 z 35.6..41.9 / core PCB z 41.9..43.5 / heatsink 46.1..61.1 / fan_bracket 61.1..67.1 / fan 67.1..77.1；核心板顶→风扇顶 33.6 mm 不变；转盘底 139.5 距风扇顶 62.4、相机架底 154.2 距 77.1。`core_standoff` 体积 142.1 mm³，heatsink bracket 6318.7 mm³。散热片压板为环形+四耳（外沿 48.8×48.8 + 四角耳到 ±31/±21 M3 孔），**环带及耳投影区内核心板正面禁止放高于 0.3 mm 器件**。按新选型：右带（世界 x 34.4..45，宽 10.6 mm）放 **2× LPDDR4X 10.0×14.5 mm**（仅 0.6 mm 带宽余量，偏紧）；左带（世界 x −25..−14.4）放 2×220 µF 电解 + 5 路 Buck + 5 颗电感（约占 80%，偏紧，缓解方案见 `bm1684x_compute/design_notes.md` §4）；eMMC/NOR/时序 MCU 放核心板背面（远离 J_CORE 投影区）；M3×30 螺钉/铜柱按 6.3 mm 更新。

## 8. 交付物清单

| 路径 | 内容 |
|---|---|
| `toycar_carrier.kicad_sch` / `.kicad_pcb` / `.kicad_pro` | 载板 rev2.0 原理图（A0，188 符号）与 6 层 PCB（182 封装，已铺铜/缝合；DRC 0 violations / 0 unconnected） |
| `scripts/project.py`、`custom_lib.py`、`gen_sch.py`、`placement.py`、`gen_pcb.py`、`route_fr.py`、`route_manual.py`、`routes.py` | 单一真源生成/布线脚本（可重跑）；`scripts/erc.json`、`scripts/drc.json`、`scripts/netlist.net`、`scripts/pads.json` |
| `toycar_carrier.dsn` / `.ses`、`tools/freerouting-1.9.0.jar`、`freerouting.log` | Specctra DSN/SES 与 freerouting 1.9.0 布线中间文件 |
| `preview/` | `schematic.pdf`、`toycar_carrier.svg`、`pcb.pdf`、`pcb.svg`、`pcb_F_Cu_only.pdf`（本次重导） |
| `gerber/` + `toycar_carrier_gerber.zip` | 载板 6 层 Gerber（F/In1/In2/In3/In4/B Cu + Mask/Silk/Fab/Courtyard/Edge/User）、PTH/NPTH 钻孔、坐标文件；已做 DRC 0 检查，投板前按 §7 风险 2/10 做板厂 DFM 与 Samtec land pattern 复核 |
| `BOM.csv` | 全量 BOM：核心板焊接件 / 载板焊接件（178 位号）/ 外购模块 / 旧方案淘汰-DNP |
| `bm1684x_compute/design_notes.md`、`bm1684x_compute/BOM.csv` | BM1684X 自研核心板第一版设计包（70×50 mm、8–10 层 HDI、J_CORE 定义、叠层/热/风险/待冻结清单） |
| `_backup_pi5_rev1.1/` | 旧版树莓派 5 载板 rev1.1 完整备份（保留，未改） |
