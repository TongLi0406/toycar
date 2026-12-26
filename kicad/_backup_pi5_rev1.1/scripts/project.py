# -*- coding: utf-8 -*-
"""Single source of truth for the toycar_carrier KiCad project.

Coordinates
-----------
PCB placement is given in carrier-local millimetres:
    +x right, +y up (screen), origin at carrier centre (110 x 80 mm board).
The PCB generator maps local -> KiCad page:  X = 150 + x,  Y = 100 - y.
"""
PROJECT = "toycar_carrier"
PAGE_CX, PAGE_CY = 150.0, 100.0     # KiCad page position of carrier centre (mm)

# ---------------------------------------------------------------- footprints
FP = {
    "R0805": "Resistor_SMD:R_0805_2012Metric",
    "C0805": "Capacitor_SMD:C_0805_2012Metric",
    "C1206": "Capacitor_SMD:C_1206_3216Metric",
    "C1210": "Capacitor_SMD:C_1210_3225Metric",
    "CELEC": "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm",
    "SMB": "Diode_SMD:D_SMB",
    "SMC": "Diode_SMD:D_SMC",
    "SMA": "Diode_SMD:D_SMA",
    "SOD123": "Diode_SMD:D_SOD-123",
    "SOIC8": "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
    "TEXAS8": "Package_SO:Texas_R-PDSO-G8_EP2.95x4.9mm_Mask2.4x3.1mm_ThermalVias",
    "PWRPAD8": "Package_SO:TI_SO-PowerPAD-8_ThermalVias",
    "SSOP24": "Package_SO:SSOP-24_5.3x8.2mm_P0.65mm",
    "L10": "Inductor_SMD:L_10.4x10.4_H4.8",
    "L73": "Inductor_SMD:L_7.3x7.3_H4.5",
    "FUSE2920": "Fuse:Fuse_2920_7451Metric_Pad2.10x5.45mm_HandSolder",
    "XT60": "Connector_AMASS:AMASS_XT60-F_1x02_P7.20mm_Vertical",
    "XT30": "Connector_AMASS:AMASS_XT30U-F_1x02_P5.0mm_Vertical",
    "TP": "TestPoint:TestPoint_Pad_D1.5mm",
    "PINSOCK2x20": "Connector_PinSocket_2.54mm:PinSocket_2x20_P2.54mm_Vertical",
    "PINHDR2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    "PINHDR3": "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
    "JSTPH4": "Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical",
    "FPC22": "Connector_FFC-FPC:Hirose_FH12-22S-0.5SH_1x22-1MP_P0.50mm_Horizontal",
    "HOLE_M3": "MountingHole:MountingHole_3.2mm_M3",
    "HOLE_M25": "MountingHole:MountingHole_2.7mm_M2.5",
}

SYM = {
    "R": "Device:R",
    "C": "Device:C",
    "CP": "Device:C_Polarized",
    "L": "Device:L",
    "FUSE": "Device:Fuse",
    "DSCH": "Device:D_Schottky",
    "DTVS": "Device:D_TVS",
    "DZ": "Device:D_Zener",
    "FET": "Transistor_FET:IRF7404",
    "TB": "Driver_Motor:TB6612FNG",
    "TPS5A": "Regulator_Switching:TPS54560BDDA",
    "TPS3A": "Regulator_Switching:TPS54360DDA",
    "CON2": "Connector_Generic:Conn_01x02",
    "CON3": "Connector_Generic:Conn_01x03",
    "CON4": "Connector_Generic:Conn_01x04",
    "CON22": "Connector_Generic:Conn_01x22",
    "CON40": "Connector_Generic:Conn_02x20_Odd_Even",
    "TP": "Connector:TestPoint",
    "PWR": "power:PWR_FLAG",
}

# ------------------------------------------------------------------ groups
GROUPS = [
    ("G1", "G1  电源输入 / 防反接 / 急停供电", 1),
    ("G2", "G2  Buck1  TPS54560B  5V_PI (5V/5A)  -> 树莓派5", 1),
    ("G3", "G3  Buck2  TPS54360  5V_SERVO (5V/3.5A)  -> 舵机", 1),
    ("G4", "G4  电机驱动 TB6612FNG + 急停 + 电机接口", 1),
    ("G5", "G5  树莓派5 40-pin 排母 + 3V3 分配", 1),
    ("G6", "G6  舵机接口 (3.3V PWM, 5V_SERVO 供电)", 1),
    ("G7", "G7  I2C(MPU6050) / UART(测距) / 扩展接口", 1),
    ("G8", "G8  CSI 预留直通 FPC 22-pin (FH12-22S, DNP 预留)", 1),
    ("G9", "G9  电源标志 PWR_FLAG", 0),
]

# ------------------------------------------------------------- components
# nets: {pin: netname}; pins not listed -> no-connect flag in schematic
COMPS = []


def C(ref, value, sym, fp, nets, pcb, grp, note="", dnp=False, desc=""):
    if sym in SYM:
        sym = SYM[sym]
    nets = {str(k): v for k, v in nets.items()}
    COMPS.append(dict(ref=ref, value=value, sym=sym, fp=fp, nets=nets, pcb=pcb,
                      grp=grp, note=note, dnp=dnp, desc=desc))


TXT60 = "手焊: 大焊盘，先固定一脚再补焊; 注意 + / - 丝印; 采购: XT60-F 立式母座 (AMASS XT60-F 或等效) + 配套 XT60 公头线束"
TXT_FUSE = "手焊: 2920 大焊盘，烙铁 350C 补锡"
TXT_IC = "手焊: 先拖焊/加助焊剂，再清洗"
TXT_0805 = "手焊: 0805 常规"
TXT_1206 = "手焊: 1206 常规"
TXT_1210 = "手焊: 1210 常规"
TXT_ELEC = "手焊: 电解电容注意极性/高度(12mm, 不在Pi下方)"
TXT_JST = "手焊: JST-PH 2.0mm, 注意 1 脚方向"
TXT_HDR = "手焊: 2.54mm 排针/排母，注意 1 脚标记"
TXT_XT30 = "手焊: XT30 大焊盘(3.8/4.0mm, 30A级)，先固定一脚再补焊; 注意极性丝印"

# ---- G1 power input -------------------------------------------------------
C("J_BAT", "XT60 2S 7.4V 电池输入", "CON2", FP["XT60"], {1: "BAT_P", 2: "GND"},
  (-49.5, -15.0, 270), "G1", TXT60, desc="XT60 电池输入: 1=+ 2=-")
C("J_PWR_SW", "电源开关 XT30 母座 (≥15A, 外接面板开关/短接插头)", "CON2", FP["XT30"], {1: "VIN_SW", 2: "VIN_F"},
  (-51.0, 0.6, 0), "G1", TXT_XT30 + "; 1=保险丝侧 2=防反接侧; 外接开关接 XT30 公头线束，无开关时插短接插头; 采购: XT30U-F 立式母座 (AMASS XT30U-F 或等效)", desc="总电源开关接口 (J_BAT->F1->开关->防反接)")
C("F1", "7.5A/32V 贴片保险丝 2920", "FUSE", FP["FUSE2920"], {1: "BAT_P", 2: "VIN_SW"},
  (-49.5, -7.0, 0), "G1", TXT_FUSE, desc="主保险丝 7.5A (电源入口后第一级: J_BAT->F1->开关->Q1/Q2->TVS1->VBAT)")
C("Q1", "IRF7404 P沟道 -20V (防反接)", "FET", FP["SOIC8"],
  {1: "VBAT", 2: "VBAT", 3: "VBAT", 4: "QG", 5: "VIN_F", 6: "VIN_F", 7: "VIN_F", 8: "VIN_F"},
  (-47.0, 15.0, 180), "G1", TXT_IC + "; 与Q2并联 Rds~24mOhm", desc="PMOS 防反接")
C("Q2", "IRF7404 P沟道 -20V (防反接)", "FET", FP["SOIC8"],
  {1: "VBAT", 2: "VBAT", 3: "VBAT", 4: "QG", 5: "VIN_F", 6: "VIN_F", 7: "VIN_F", 8: "VIN_F"},
  (-47.0, 21.0, 180), "G1", TXT_IC + "; 与Q1并联 Rds~24mOhm", desc="PMOS 防反接")
C("R_G1", "100k", "R", FP["R0805"], {1: "QG", 2: "GND"}, (-41.5, 11.0, 90), "G1", TXT_0805)
C("D_Z1", "BZT52C10 10V", "DZ", FP["SOD123"], {1: "VBAT", 2: "QG"}, (-43.3, 12.5, 180), "G1", "手焊: SOD-123; Vgs 钳位 10V")
C("TVS1", "SMBJ9.0A", "DTVS", FP["SMB"], {1: "VBAT", 2: "GND"}, (-34.0, 31.5, 0), "G1", "手焊: SMB; 1脚=阴极(色带)接 VBAT; VWM=9.0V>8.4V满电, 钳位<15.4V<PMOS Vds 20V")
C("C_BAT1", "470uF/25V", "CP", FP["CELEC"], {1: "VBAT", 2: "GND"}, (-42.0, 34.0, 0), "G1", TXT_ELEC + "; 25V 以配合 TVS 钳位")
C("TP_VBAT", "TP_VBAT", "TP", FP["TP"], {1: "VBAT"}, (-4.0, 36.5, 0), "G1", "")

# ---- G2 Buck1 5V_PI ------------------------------------------------------
C("U1", "TPS54560BDDA 5V/5A", "TPS5A", FP["TEXAS8"],
  {1: "BOOT1", 2: "VBAT", 3: "EN1", 4: "RT1", 5: "FB1", 6: "COMP1", 7: "GND", 8: "SW1", 9: "GND"},
  (-30.0, 18.0, 0), "G2", "手焊: HSOP-8 带散热焊盘; 底部过孔+热风回流/加锡", desc="5V/5A Buck (Pi 5)")
C("R_EN1A", "43.2k", "R", FP["R0805"], {1: "EN1", 2: "VBAT"}, (-35.0, 14.5, 90), "G2", TXT_0805 + " UVLO 上分压: 6.46V开/6.31V关")
C("R_EN1B", "9.76k", "R", FP["R0805"], {1: "GND", 2: "EN1"}, (-35.0, 12.0, 90), "G2", TXT_0805 + " UVLO 下分压")
C("R_RT1", "196k", "R", FP["R0805"], {1: "RT1", 2: "GND"}, (-30.5, 13.2, 90), "G2", TXT_0805 + " (fsw≈495kHz, 数据手册 f=92417*RT^-0.991)")
C("C_BOOT1", "0.1uF 16V", "C", FP["C0805"], {1: "BOOT1", 2: "SW1"}, (-30.0, 22.5, 0), "G2", TXT_0805)
C("C_IN1", "10uF/25V", "C", FP["C1206"], {1: "VBAT", 2: "GND"}, (-37.5, 20.5, 270), "G2", TXT_1206)
C("C_IN1B", "0.1uF/25V", "C", FP["C0805"], {1: "VBAT", 2: "GND"}, (-35.6, 20.0, 0), "G2", TXT_0805)
C("D1", "SS54 40V/5A", "DSCH", FP["SMC"], {1: "SW1", 2: "GND"}, (-22.0, 26.3, 0), "G2", "手焊: SMC; 1脚=阴极(色带)接 SW")
C("L1", "6.8uH/8A", "L", FP["L10"], {1: "SW1", 2: "5V_PI"}, (-21.5, 18.0, 0), "G2", "手焊: 10x10 屏蔽电感")
C("C_OUT1A", "47uF/10V", "C", FP["C1210"], {1: "5V_PI", 2: "GND"}, (-12.0, 21.0, 270), "G2", TXT_1210)
C("C_OUT1B", "47uF/10V", "C", FP["C1210"], {1: "5V_PI", 2: "GND"}, (-8.5, 21.0, 270), "G2", TXT_1210)
C("C_OUT1C", "10uF/10V", "C", FP["C0805"], {1: "5V_PI", 2: "GND"}, (-13.5, 16.5, 0), "G2", TXT_0805)
C("C_OUT1D", "0.1uF/16V", "C", FP["C0805"], {1: "5V_PI", 2: "GND"}, (-10.5, 16.5, 0), "G2", TXT_0805)
C("R_FB1A", "53.6k", "R", FP["R0805"], {1: "5V_PI", 2: "FB1"}, (-25.5, 13.0, 270), "G2", TXT_0805 + " Vout=0.8*(1+5.36)=5.088V")
C("R_FB1B", "10k", "R", FP["R0805"], {1: "FB1", 2: "GND"}, (-25.5, 10.8, 270), "G2", TXT_0805)
C("R_COMP1", "18.7k", "R", FP["R0805"], {1: "COMP1", 2: "COMP1_M"}, (-23.5, 16.5, 0), "G2", TXT_0805 + " 补偿: fc≈25kHz, fz≈1.8kHz")
C("C_COMP1", "4.7nF", "C", FP["C0805"], {1: "COMP1_M", 2: "GND"}, (-20.5, 16.5, 0), "G2", TXT_0805 + " 补偿零点")
C("C_HF1", "47pF", "C", FP["C0805"], {1: "COMP1", 2: "GND"}, (-24.5, 15.0, 0), "G2", TXT_0805)
C("TVS_5V1", "SMBJ6.0A", "DTVS", FP["SMB"], {1: "5V_PI", 2: "GND"}, (-11.0, 25.5, 0), "G2", "手焊: SMB; 1脚=阴极接 5V_PI; 采购: SMBJ6.0A (VWM 6.0V > 5.088V 正常不导通, 钳位保护后级)")
C("C_BULK1", "470uF/16V", "CP", FP["CELEC"], {1: "5V_PI", 2: "GND"}, (-11.0, 34.0, 0), "G2", TXT_ELEC)
C("TP_5V", "TP_5V", "TP", FP["TP"], {1: "5V_PI"}, (42.0, -35.5, 0), "G2", "")

# ---- G3 Buck2 5V_SERVO ---------------------------------------------------
C("U2", "TPS54360DDA 5V/3.5A", "TPS3A", FP["PWRPAD8"],
  {1: "BOOT2", 2: "VBAT", 3: "EN2", 4: "RT2", 5: "FB2", 6: "COMP2", 7: "GND", 8: "SW2", 9: "GND"},
  (-4.0, 15.0, 0), "G3", "手焊: SO-PowerPAD-8; 底部散热焊盘", desc="5V/3.5A Buck (舵机)")
C("R_EN2A", "43.2k", "R", FP["R0805"], {1: "EN2", 2: "VBAT"}, (-9.0, 11.5, 90), "G3", TXT_0805 + " UVLO 上分压: 6.46V开/6.31V关")
C("R_EN2B", "9.76k", "R", FP["R0805"], {1: "GND", 2: "EN2"}, (-9.0, 9.0, 90), "G3", TXT_0805 + " UVLO 下分压")
C("R_RT2", "196k", "R", FP["R0805"], {1: "RT2", 2: "GND"}, (-4.5, 10.2, 90), "G3", TXT_0805 + " (fsw≈495kHz, 数据手册 f=92417*RT^-0.991)")
C("C_BOOT2", "0.1uF 16V", "C", FP["C0805"], {1: "BOOT2", 2: "SW2"}, (-4.0, 19.5, 0), "G3", TXT_0805)
C("C_IN2", "10uF/25V", "C", FP["C1206"], {1: "VBAT", 2: "GND"}, (-11.5, 17.5, 270), "G3", TXT_1206)
C("C_IN2B", "0.1uF/25V", "C", FP["C0805"], {1: "VBAT", 2: "GND"}, (-9.4, 18.5, 0), "G3", TXT_0805)
C("D2", "SS54 40V/5A", "DSCH", FP["SMC"], {1: "SW2", 2: "GND"}, (4.0, 23.3, 0), "G3", "手焊: SMC; 1脚=阴极接 SW (与D1同型 SS54, 电流余量)")
C("L2", "10uH/5A", "L", FP["L73"], {1: "SW2", 2: "5V_SERVO"}, (4.5, 15.0, 0), "G3", "手焊: 7.3x7.3 屏蔽电感")
C("C_OUT2A", "47uF/10V", "C", FP["C1210"], {1: "5V_SERVO", 2: "GND"}, (14.0, 18.0, 270), "G3", TXT_1210)
C("C_OUT2B", "47uF/10V", "C", FP["C1210"], {1: "5V_SERVO", 2: "GND"}, (17.5, 18.0, 270), "G3", TXT_1210)
C("C_OUT2C", "10uF/10V", "C", FP["C0805"], {1: "5V_SERVO", 2: "GND"}, (12.5, 13.5, 0), "G3", TXT_0805)
C("C_OUT2D", "0.1uF/16V", "C", FP["C0805"], {1: "5V_SERVO", 2: "GND"}, (15.5, 13.5, 0), "G3", TXT_0805)
C("R_FB2A", "53.6k", "R", FP["R0805"], {1: "5V_SERVO", 2: "FB2"}, (0.5, 10.0, 270), "G3", TXT_0805 + " Vout=0.8*(1+5.36)=5.088V")
C("R_FB2B", "10k", "R", FP["R0805"], {1: "FB2", 2: "GND"}, (0.5, 7.8, 270), "G3", TXT_0805)
C("R_COMP2", "18.7k", "R", FP["R0805"], {1: "COMP2", 2: "COMP2_M"}, (2.5, 13.5, 0), "G3", TXT_0805 + " 补偿: fc≈25kHz, fz≈1.8kHz")
C("C_COMP2", "4.7nF", "C", FP["C0805"], {1: "COMP2_M", 2: "GND"}, (5.5, 13.5, 0), "G3", TXT_0805 + " 补偿零点")
C("C_HF2", "47pF", "C", FP["C0805"], {1: "COMP2", 2: "GND"}, (1.5, 12.0, 0), "G3", TXT_0805)
C("TVS_5V2", "SMBJ6.0A", "DTVS", FP["SMB"], {1: "5V_SERVO", 2: "GND"}, (13.0, 22.5, 0), "G3", "手焊: SMB; 1脚=阴极接 5V_SERVO; 采购: SMBJ6.0A (VWM 6.0V > 5.088V 正常不导通)")
C("C_BULK2", "470uF/16V", "CP", FP["CELEC"], {1: "5V_SERVO", 2: "GND"}, (24.0, 34.0, 0), "G3", TXT_ELEC)
C("TP_5VS", "TP_5V_SERVO", "TP", FP["TP"], {1: "5V_SERVO"}, (39.0, -35.5, 0), "G3", "")

# ---- G4 motor driver -----------------------------------------------------
C("J_ESTOP", "急停 XT30 母座 (≥15A, 默认短接插头)", "CON2", FP["XT30"], {1: "VBAT", 2: "VM"},
  (-36.2, -36.0, 0), "G4", TXT_XT30 + "; 1=VBAT 2=VM; 默认插短接插头(常闭), 拔插头即断电; 额定 ≥6A; 采购: XT30U-F 立式母座 + XT30 公头短接插头")
C("TVS2", "SMBJ9.0A", "DTVS", FP["SMB"], {1: "VM", 2: "GND"}, (-32.0, -24.0, 0), "G4", "手焊: SMB; 1脚=阴极接 VM; 与 TVS1 同型, 钳位低于 15V")
C("U3", "TB6612FNG (A通道单N20; B通道禁用)", "TB", FP["SSOP24"],
  {1: "MOT_A", 2: "MOT_A", 3: "GND", 4: "GND", 5: "MOT_B", 6: "MOT_B", 7: "NC", 8: "NC",
   9: "GND", 10: "GND", 11: "NC", 12: "NC", 13: "VM", 14: "VM", 15: "GND", 16: "GND",
   17: "GND", 18: "GND", 19: "STBY_D", 20: "3V3", 21: "AIN1_D", 22: "AIN2_D", 23: "PWMA_D", 24: "VM"},
  (-33.0, -14.0, 0), "G4", "手焊: SSOP-24 0.65mm; 拖焊+助焊剂; AO1=pin1/2(MOT_A), AO2=pin5/6(MOT_B) 为A通道输出; B通道输入 pin15/16/17(PWMB/BIN2/BIN1)接地禁用, BO1/BO2(pin7/8/11/12)悬空", desc="单电机H桥: A通道驱动单N20 (1.2A连续/3.2A峰值), B通道禁用")
C("R_AIN1", "100R", "R", FP["R0805"], {1: "AIN1_D", 2: "MOT_AIN1"}, (-24.0, -11.2, 0), "G4", TXT_0805)
C("R_AIN2", "100R", "R", FP["R0805"], {1: "AIN2_D", 2: "MOT_AIN2"}, (-24.0, -9.6, 0), "G4", TXT_0805)
C("R_PWMA", "100R", "R", FP["R0805"], {1: "PWMA_D", 2: "MOT_PWMA"}, (-24.0, -8.0, 0), "G4", TXT_0805)
C("R_STBY", "100R", "R", FP["R0805"], {1: "STBY_D", 2: "MOT_STBY"}, (-24.0, -12.8, 0), "G4", TXT_0805)
C("R_STBY_PD", "100k", "R", FP["R0805"], {1: "STBY_D", 2: "GND"}, (-21.3, -12.8, 0), "G4", TXT_0805 + " 默认下拉")
C("C_VCC", "0.1uF", "C", FP["C0805"], {1: "3V3", 2: "GND"}, (-26.0, -20.0, 0), "G4", TXT_0805)
C("C_VCC2", "1uF", "C", FP["C0805"], {1: "3V3", 2: "GND"}, (-26.0, -21.6, 0), "G4", TXT_0805)
C("C_VM1", "470uF/16V", "CP", FP["CELEC"], {1: "VM", 2: "GND"}, (-28.5, -26.5, 0), "G4", TXT_ELEC)
C("C_VM2", "10uF/25V", "C", FP["C1210"], {1: "VM", 2: "GND"}, (-24.5, -22.5, 0), "G4", TXT_1210)
C("C_VM3", "0.1uF", "C", FP["C0805"], {1: "VM", 2: "GND"}, (-21.0, -23.5, 0), "G4", TXT_0805)
C("J_MOTOR", "N20 单电机 2P (TB6612 通道A: AO1/AO2)", "CON2", FP["PINHDR2"], {1: "MOT_A", 2: "MOT_B"}, (-44.0, -35.0, 90), "G4",
  TXT_HDR + "; 1=AO1(MOT_A) 2=AO2(MOT_B); 网名 MOT_B 实为通道A的 AO2, 非通道B")
C("C_MOT", "0.1uF/50V", "C", FP["C0805"], {1: "MOT_A", 2: "MOT_B"}, (-42.5, -30.5, 0), "G4", TXT_0805 + " 跨接电机端")
C("C_MOT1", "1nF/50V", "C", FP["C0805"], {1: "MOT_A", 2: "GND"}, (-39.5, -30.5, 0), "G4", TXT_0805)
C("C_MOT2", "1nF/50V", "C", FP["C0805"], {1: "MOT_B", 2: "GND"}, (-36.5, -30.5, 0), "G4", TXT_0805)
C("TVS_M1", "SMAJ12A", "DTVS", FP["SMA"], {1: "MOT_A", 2: "GND"}, (-45.5, -27.0, 270), "G4", "手焊: SMA; 1脚=阴极")
C("TVS_M2", "SMAJ12A", "DTVS", FP["SMA"], {1: "MOT_B", 2: "GND"}, (-38.5, -27.0, 270), "G4", "手焊: SMA; 1脚=阴极")
C("TP_VM", "TP_VM", "TP", FP["TP"], {1: "VM"}, (-1.0, 36.5, 0), "G4", "")

# ---- G5 Raspberry Pi header ---------------------------------------------
_pi = {}
for _n, _net in [
    (1, "3V3"), (2, "5V_PI"), (3, "SDA"), (4, "5V_PI"), (5, "SCL"), (6, "GND"), (8, "UART_TX"),
    (10, "UART_RX"), (11, "GPIO17"), (12, "SERVO1_PWM"), (13, "GPIO27"), (14, "GND"),
    (16, "MOT_AIN1"), (17, "3V3"), (18, "MOT_AIN2"), (20, "GND"), (22, "MOT_STBY"),
    (25, "GND"), (30, "GND"), (32, "MOT_PWMA"), (34, "GND"), (35, "SERVO2_PWM"),
    (39, "GND"), (6, "GND"), (9, "GND"),
]:
    _pi[_n] = _net
C("J_PI", "Pi 5 40-pin 排母 (2x20 2.54)", "CON40", FP["PINSOCK2x20"], _pi,
  (-34.14, 25.75, 90), "G5", "手焊: 2x20 排母; 1脚在左上(靠近Pi SD卡侧)", desc="Raspberry Pi 5 40-pin header socket")
C("C_PI1", "10uF/16V", "C", FP["C1206"], {1: "5V_PI", 2: "GND"}, (-38.5, 25.5, 0), "G5", TXT_1206)
C("C_PI2", "0.1uF", "C", FP["C0805"], {1: "5V_PI", 2: "GND"}, (-37.6, 23.0, 0), "G5", TXT_0805)
C("C_3V3", "4.7uF/10V", "C", FP["C0805"], {1: "3V3", 2: "GND"}, (-41.0, 19.5, 0), "G5", TXT_0805)
C("C_3V3B", "0.1uF", "C", FP["C0805"], {1: "3V3", 2: "GND"}, (-41.0, 17.8, 0), "G5", TXT_0805)
C("TP_3V3", "TP_3V3", "TP", FP["TP"], {1: "3V3"}, (45.0, -35.5, 0), "G5", "")
C("TP_GND1", "TP_GND", "TP", FP["TP"], {1: "GND"}, (17.0, 36.5, 0), "G5", "")

# ---- G6 servo headers ----------------------------------------------------
C("J_SERVO1", "舵机1 转向 SG90/MG90S (PWM=GPIO18)", "CON3", FP["PINHDR3"],
  {1: "GND", 2: "5V_SERVO", 3: "SERVO1_S"}, (21.0, -35.0, 90), "G6",
  TXT_HDR + "; 1=GND(棕) 2=5V(红) 3=PWM(橙)")
C("J_SERVO2", "舵机2 云台 (PWM=GPIO19)", "CON3", FP["PINHDR3"],
  {1: "GND", 2: "5V_SERVO", 3: "SERVO2_S"}, (30.0, -35.0, 90), "G6",
  TXT_HDR + "; 1=GND(棕) 2=5V(红) 3=PWM(橙)")
C("R_S1", "220R", "R", FP["R0805"], {1: "SERVO1_PWM", 2: "SERVO1_S"}, (19.5, -26.5, 0), "G6", TXT_0805 + " 3.3V 串联")
C("R_S2", "220R", "R", FP["R0805"], {1: "SERVO2_PWM", 2: "SERVO2_S"}, (28.5, -26.5, 0), "G6", TXT_0805 + " 3.3V 串联")
C("C_SB1", "10uF/16V", "C", FP["C1206"], {1: "5V_SERVO", 2: "GND"}, (24.0, -24.0, 270), "G6", TXT_1206)
C("C_SB2", "0.1uF", "C", FP["C0805"], {1: "5V_SERVO", 2: "GND"}, (27.5, -24.0, 0), "G6", TXT_0805)

# ---- G7 I2C / UART / expansion ------------------------------------------
C("J_I2C", "MPU6050 I2C (3V3/GND/SDA/SCL)", "CON4", FP["JSTPH4"],
  {1: "3V3", 2: "GND", 3: "SDA", 4: "SCL"}, (-25.0, -33.5, 0), "G7", TXT_JST + " 1脚=3V3")
C("R_I2C1", "4.7k", "R", FP["R0805"], {1: "3V3", 2: "SDA"}, (-24.0, -26.5, 0), "G7", TXT_0805)
C("R_I2C2", "4.7k", "R", FP["R0805"], {1: "3V3", 2: "SCL"}, (-20.5, -26.5, 0), "G7", TXT_0805)
C("C_I2C", "0.1uF", "C", FP["C0805"], {1: "3V3", 2: "GND"}, (-17.0, -26.5, 0), "G7", TXT_0805)
C("TP_SDA", "TP_SDA", "TP", FP["TP"], {1: "SDA"}, (2.0, 36.5, 0), "G7", "")
C("TP_SCL", "TP_SCL", "TP", FP["TP"], {1: "SCL"}, (5.0, 36.5, 0), "G7", "")
C("J_UART", "TF-Luna 测距 UART (5V/GND/TX/RX)", "CON4", FP["JSTPH4"],
  {1: "5V_PI", 2: "GND", 3: "UART_TX_C", 4: "UART_RX_C"}, (-13.5, -33.5, 0), "G7",
  TXT_JST + "; 3=Pi TX->传感器RX, 4=Pi RX<-传感器TX")
C("R_TX", "100R", "R", FP["R0805"], {1: "UART_TX", 2: "UART_TX_C"}, (-14.0, -27.0, 0), "G7", TXT_0805 + " 串联保护")
C("R_RX", "100R", "R", FP["R0805"], {1: "UART_RX", 2: "UART_RX_C"}, (-10.5, -27.0, 0), "G7", TXT_0805 + " 串联保护")
C("C_UART", "1uF", "C", FP["C0805"], {1: "5V_PI", 2: "GND"}, (-7.0, -27.0, 0), "G7", TXT_0805)
C("TP_TX", "TP_TX", "TP", FP["TP"], {1: "UART_TX"}, (8.0, 36.5, 0), "G7", "")
C("TP_RX", "TP_RX", "TP", FP["TP"], {1: "UART_RX"}, (11.0, 36.5, 0), "G7", "")
C("J_EXP1", "扩展1 / 测距2 I2C (3V3/GND/SDA/SCL)", "CON4", FP["JSTPH4"],
  {1: "3V3", 2: "GND", 3: "SDA", 4: "SCL"}, (-2.0, -33.5, 0), "G7", TXT_JST)
C("C_EXP1", "0.1uF", "C", FP["C0805"], {1: "3V3", 2: "GND"}, (4.0, -27.0, 0), "G7", TXT_0805)
C("J_EXP2", "扩展2 / 测距2 UART (5V/GND/GPIO17/GPIO27)", "CON4", FP["JSTPH4"],
  {1: "5V_PI", 2: "GND", 3: "GPIO17_C", 4: "GPIO27_C"}, (9.5, -33.5, 0), "G7", TXT_JST)
C("R_GP17", "1k", "R", FP["R0805"], {1: "GPIO17", 2: "GPIO17_C"}, (-3.0, -27.0, 0), "G7", TXT_0805 + " GPIO 串联保护")
C("R_GP27", "1k", "R", FP["R0805"], {1: "GPIO27", 2: "GPIO27_C"}, (0.5, -27.0, 0), "G7", TXT_0805 + " GPIO 串联保护")
C("TP_PWMA", "TP_MOT_PWMA", "TP", FP["TP"], {1: "MOT_PWMA"}, (14.0, 36.5, 0), "G7", "")

# ---- G8 CSI FPC pass-through --------------------------------------------
for _ch, _yA, _yB in [(0, -8.0, -24.0), (1, 24.0, 8.0)]:
    _nets = {"%d" % k: "CSI%d_%d" % (_ch, k) for k in range(1, 23)}
    C("J_CSI%d_A" % _ch, "22P FPC 至Pi CSI%d (预留)" % _ch, "CON22", FP["FPC22"], dict(_nets),
      (50.0, _yA, 90), "G8", "手焊: 0.5mm FPC 拖焊; 默认不贴(DNP)", dnp=True,
      desc="FFC/FPC 22-pin 0.5mm, 直通预留")
    C("J_CSI%d_B" % _ch, "22P FPC 至摄像头 CSI%d (预留)" % _ch, "CON22", FP["FPC22"], dict(_nets),
      (50.0, _yB, 90), "G8", "手焊: 0.5mm FPC 拖焊; 默认不贴(DNP)", dnp=True,
      desc="FFC/FPC 22-pin 0.5mm, 直通预留")

# ---- G9 power flags ------------------------------------------------------
for _i, _net in enumerate(["GND", "VBAT", "VM", "5V_PI", "5V_SERVO", "3V3"], 1):
    C("#FLG%d" % _i, "PWR_FLAG", "PWR", "", {1: _net}, None, "G9", "", dnp=False)

# ------------------------------------------------------------ mounting
HOLES = [  # (ref, x, y, footprint, value, note)
    ("H1", -51.0, 36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔(与底盘铜柱对应)"),
    ("H2", 51.0, 36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔(与底盘铜柱对应)"),
    ("H3", -51.0, -36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔(与底盘铜柱对应)"),
    ("H4", 51.0, -36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔(与底盘铜柱对应)"),
    ("H5", -39.0, 24.5, FP["HOLE_M25"], "M2.5 Pi铜柱", "Pi 5 安装孔(3.5,52.5)"),
    ("H6", 19.0, 24.5, FP["HOLE_M25"], "M2.5 Pi铜柱", "Pi 5 安装孔(61.5,52.5)"),
    ("H7", -39.0, -24.5, FP["HOLE_M25"], "M2.5 Pi铜柱", "Pi 5 安装孔(3.5,3.5)"),
    ("H8", 19.0, -24.5, FP["HOLE_M25"], "M2.5 Pi铜柱", "Pi 5 安装孔(61.5,3.5)"),
]

# ------------------------------------------------ pads intentionally left
# 'NC' pseudo-net means no-connect
NO_CONNECT_NETS = {"NC"}


def comp_by_ref(ref):
    for c in COMPS:
        if c["ref"] == ref:
            return c
    raise KeyError(ref)
