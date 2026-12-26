# ToyCar — BM1684X 自研双板四轮 AI 小车（硬件设计包）

BM1684X 裸芯片自研双板方案：**8–10 层 HDI 核心板 `bm1684x_compute`** + **6 层车控载板 `toycar_carrier`（rev 2.0）**；3S 锂电 11.1 V；Orbbec Astra Mini S RGB-D 云台；前轮舵机转向 + 后轮 12 V N20 驱动；ES8311 I2S 音频 + NS4150A 3 W 功放。

## 当前状态（2026-12-26）

- **载板 `toycar_carrier` rev 2.0（6 层）已完成布局布线**：6 层 1.6 mm FR-4（外层 2 oz / 内层 1 oz），L1 F.Cu / L2 In1 GND 整面 / L3 In2 信号 / L4 In3 信号 / L5 In4 GND 整面 / L6 B.Cu，110×80 mm。
- **DRC：0 violations / 0 unconnected**（`kicad-cli pcb drc --severity-all`，见 `kicad/scripts/drc.json`）。
- **ERC：0 error / 9 warning**（符号库/单端标签类提示，无电气错误；见 `kicad/scripts/erc.json`）。
- 板对板连接器：**Samtec SFM-130-02-L-D-A（载板母座）+ TFM-130-02-L-D（核心板公座）**，2×30 1.27 mm，配对板间距 **6.30 mm**，配 **6.3 mm 铜柱**；`J_CORE` 载板本地 **(21.95, 0)** = 世界 **(31.95, 0)**。
- 核心板 `bm1684x_compute`：关键器件已选型落盘（2×LPDDR4X 16 GB、eMMC 64 GB、NOR 16 MB、5 路 TI Buck、STM32G030 时序 MCU、散热片+风扇等）；**BM1684X 封装/ball map 未公开，待官方 datasheet/EVB 冻结，不可直接按当前设计包投板**（见 `kicad/bm1684x_compute/design_notes.md`）。

## 目录与主要交付物

| 路径 | 内容 |
|---|---|
| `kicad/toycar_carrier.kicad_pro` / `.kicad_sch` / `.kicad_pcb` | 6 层载板原理图与 PCB（已铺铜/缝合） |
| `kicad/design_notes.md` | 载板设计说明：方案变更、电源预算、pin 定义、6 层叠层与布线流程、最终 DRC、风险清单、交付物 |
| `kicad/scripts/` | 单一真源生成/布线脚本：`project.py`、`custom_lib.py`、`gen_sch.py`、`placement.py`、`gen_pcb.py`、`route_fr.py`、`route_manual.py`；报告 `drc.json`、`erc.json`、`netlist.net`、`pads.json` |
| `kicad/preview/` | 重导预览：`schematic.pdf`、`toycar_carrier.svg`、`pcb.pdf`、`pcb.svg`、`pcb_F_Cu_only.pdf` |
| `kicad/gerber/` 与 `kicad/toycar_carrier_gerber.zip` | 6 层 Gerber（F/In1/In2/In3/In4/B Cu + Mask/Silk/Fab/Courtyard/Edge/User）、PTH/NPTH 钻孔、坐标文件 |
| `kicad/BOM.csv` | 载板 + 核心板 + 外购模块 + 旧方案 DNP BOM |
| `kicad/bm1684x_compute/` | 核心板第一版设计包（`design_notes.md`、`BOM.csv`） |
| `freecad/` | FreeCAD 机械件脚本、STL/G-code、`print_notes.md`（机械/叠层单一真源） |
| `blender/` 与 `renders/concept_*.png` | 3D 概念模型与渲染图（按 6.3 mm 铜柱、31.95 连接器位置重渲） |
| `autonomy/design.md` | 自主行驶总体设计（BM1684X 平台、传感器、软件分层） |
| `sim/` | MuJoCo 仿真模型与结果 |

## 复现流程（载板）

```powershell
cd d:\models\toycar\kicad
D:\KiCad\bin\python.exe scripts\gen_sch.py
D:\KiCad\bin\python.exe scripts\gen_pcb.py
D:\KiCad\bin\python.exe scripts\route_fr.py dsn
java -jar ..\tools\freerouting-1.9.0.jar -de toycar_carrier.dsn -do toycar_carrier.ses -mp 20 -mt 1 -l en
D:\KiCad\bin\python.exe scripts\route_fr.py finish
D:\KiCad\bin\python.exe scripts\route_manual.py
D:\KiCad\bin\kicad-cli.exe pcb drc --format json --severity-all --output scripts\drc.json toycar_carrier.kicad_pcb
```

> 说明：`route_fr.py finish` 导入 freerouting SES 并添加 F/B GND 铺铜与网格缝合；`route_manual.py` 用 4 层 0.1 mm A* 补齐 12V_IN、BB_VCC、AMP_INP_M、BB_BIAS，把 U5 GND 引脚 5/10/20 接到 EP 焊盘 21，处理 C_SPK1.2 等 GND 孤岛；最后 fill/save 两次。

## 投板前待核对（设计文档已记录）

1. 按 Samtec 官方 land pattern 复核 `J_CORE` 通用封装（两侧暂用 KiCad `PinHeader_2x30_P1.27mm_Vertical_SMD`）。
2. 向板厂确认 6 层 1.6 mm（外层 2 oz / 内层 1 oz）、0.10 mm 线宽（仅 U5 GND 三根短线）与 0.4/0.2 mm via-in-pad（U4/U5/C_SPK1.2 等）能力，必要时升级工艺；via-in-pad 建议树脂塞孔/盖帽。
3. 核心板 `bm1684x_compute` 的 BM1684X 封装/ball map/官方 PMIC 时序未公开，须取得官方 datasheet/HDG/EVB 参考后再冻结高速布线，当前设计包不可直接投板。
