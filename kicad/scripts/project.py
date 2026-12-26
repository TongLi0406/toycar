# -*- coding: utf-8 -*-
"""Single source of truth for toycar_carrier rev2.0 (BM1684X core board carrier)."""
PROJECT = "toycar_carrier"
PAGE_CX, PAGE_CY = 150.0, 100.0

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
    "HTSSOP28": "Package_SO:HTSSOP-28-1EP_4.4x9.7mm_P0.65mm_EP3.4x9.5mm_ThermalVias",
    "QFN20": "Package_DFN_QFN:QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm",
    "SOT236": "Package_TO_SOT_SMD:SOT-23-6",
    "L10": "Inductor_SMD:L_10.4x10.4_H4.8",
    "L73": "Inductor_SMD:L_7.3x7.3_H4.5",
    "R2512": "Resistor_SMD:R_2512_6332Metric",
    "FUSE2920": "Fuse:Fuse_2920_7451Metric_Pad2.10x5.45mm_HandSolder",
    "XT60": "Connector_AMASS:AMASS_XT60-F_1x02_P7.20mm_Vertical",
    "XT30": "Connector_AMASS:AMASS_XT30U-F_1x02_P5.0mm_Vertical",
    "TP": "TestPoint:TestPoint_Pad_D1.5mm",
    "PINHDR2": "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
    "PINHDR3": "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical",
    "PINHDR4": "Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",
    "JSTPH2": "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical",
    "JSTPH4": "Connector_JST:JST_PH_B4B-PH-K_1x04_P2.00mm_Vertical",
    "HDR2x30": "Connector_PinHeader_1.27mm:PinHeader_2x30_P1.27mm_Vertical_SMD",
    "HOLE_M3": "MountingHole:MountingHole_3.2mm_M3",
}

SYM = {
    "R": "Device:R", "C": "Device:C", "CP": "Device:C_Polarized", "L": "Device:L",
    "FUSE": "Device:Fuse", "DSCH": "Device:D_Schottky", "DTVS": "Device:D_TVS",
    "DZ": "Device:D_Zener", "FET": "Transistor_FET:IRF7404", "TB": "Driver_Motor:TB6612FNG",
    "TPS5A": "Regulator_Switching:TPS54560BDDA", "TPS3A": "Regulator_Switching:TPS54360DDA",
    "LM5176": "Regulator_Switching:LM5176PWP", "USBLC6": "Power_Protection:USBLC6-2SC6",
    "ES8311": "custom:ES8311", "NS4150": "custom:NS4150", "AO4406A": "custom:AO4406A",
    "CON2": "Connector_Generic:Conn_01x02", "CON3": "Connector_Generic:Conn_01x03",
    "CON4": "Connector_Generic:Conn_01x04", "CON60": "Connector_Generic:Conn_02x30_Odd_Even",
    "TP": "Connector:TestPoint", "PWR": "power:PWR_FLAG",
}

GROUPS = [
    ("G1", "G1  电源输入 / 3S 防反接 / 急停供电", 1),
    ("G2", "G2  Buck1  TPS54560B  5V_AUX (5V/5A) -> 核心板/相机/音频", 1),
    ("G3", "G3  Buck2  TPS54360  5V_SERVO (5V/3.5A) -> 舵机", 1),
    ("G4", "G4  电机驱动 TB6612FNG (12V N20 单电机) + 急停 + 电机接口", 1),
    ("G5", "G5  J_CORE 2x30 1.27mm 板对板连接器 + 局部去耦", 1),
    ("G6", "G6  舵机接口 (3.3V PWM, 5V_SERVO 供电)", 1),
    ("G7", "G7  I2C(MPU6050) / UART(测距/调试) / 扩展接口", 1),
    ("G8", "G8  12V/5A 升降压 (LM5176 + 4x AO4406A) -> J_CORE/风扇", 1),
    ("G9", "G9  电源标志 PWR_FLAG", 0),
    ("G10", "G10 音频 ES8311 I2S codec + NS4150A 3W 功放 + J_MIC/J_SPK", 1),
    ("G11", "G11 相机 USB ESD / 风扇 J_FAN / 电池采样 BAT_SENSE", 1),
]

COMPS = []


def C(ref, value, sym, fp, nets, pcb, grp, note="", dnp=False, desc=""):
    if sym in SYM:
        sym = SYM[sym]
    COMPS.append(dict(ref=ref, value=value, sym=sym, fp=fp, nets={str(k): v for k, v in nets.items()},
                      pcb=pcb, grp=grp, note=note, dnp=dnp, desc=desc))


T60 = "手焊: XT60 大焊盘; 注意 +/- 丝印"
T30 = "手焊: XT30 大焊盘; 注意极性丝印"
TFUSE = "手焊: 2920 大焊盘 350C 补锡"
TIC = "手焊: 拖焊+助焊剂"
T0805 = "手焊: 0805 常规"
T1206 = "手焊: 1206 常规"
T1210 = "手焊: 1210 常规"
TELEC = "手焊: 电解注意极性/高度"
TJST = "手焊: JST-PH 2.0mm, 注意 1 脚方向"
THDR = "手焊: 2.54mm 排针/母, 注意 1 脚"

# ------------------------------ G1 power input 3S --------------------------
C("J_BAT", "XT60 3S 11.1V 电池输入 (9.9-12.6V)", "CON2", FP["XT60"], {1: "BAT_P", 2: "GND"}, (-49.5, -15.0, 270), "G1", T60, desc="XT60 3S 电池输入 1=+ 2=-")
C("J_PWR_SW", "电源开关 XT30 母座 (>=15A, 短接插头)", "CON2", FP["XT30"], {1: "VIN_SW", 2: "VIN_F"}, (-50.2, 0.6, 0), "G1", T30, desc="总开关接口 1=保险丝侧 2=防反接侧")
C("F1", "10A/32V 贴片保险丝 2920", "FUSE", FP["FUSE2920"], {1: "BAT_P", 2: "VIN_SW"}, (-49.5, -7.0, 0), "G1", TFUSE, desc="主保险丝 10A/32V 2920")
C("Q1", "AO4407A P沟道 -30V (防反接)", "FET", FP["SOIC8"], {1: "VBAT", 2: "VBAT", 3: "VBAT", 4: "QG", 5: "VIN_F", 6: "VIN_F", 7: "VIN_F", 8: "VIN_F"}, (-47.0, 8.5, 180), "G1", TIC + "; 与Q2并联", desc="PMOS 防反接 -30V")
C("Q2", "AO4407A P沟道 -30V (防反接)", "FET", FP["SOIC8"], {1: "VBAT", 2: "VBAT", 3: "VBAT", 4: "QG", 5: "VIN_F", 6: "VIN_F", 7: "VIN_F", 8: "VIN_F"}, (-47.0, 14.5, 180), "G1", TIC + "; 与Q1并联", desc="PMOS 防反接 -30V")
C("R_G1", "100k", "R", FP["R0805"], {1: "QG", 2: "GND"}, (-47.5, 21.0, 0), "G1", T0805)
C("D_Z1", "BZT52C10 10V", "DZ", FP["SOD123"], {1: "VBAT", 2: "QG"}, (-47.5, 25.0, 90), "G1", "SOD-123; Vgs 钳位 10V")
C("TVS1", "SMBJ15A", "DTVS", FP["SMB"], {1: "VBAT", 2: "GND"}, (-32.0, 34.0, 0), "G1", "SMB; VWM 15V > 12.6V, 配合 AO4407A 30V")
C("C_BAT1", "470uF/35V", "CP", FP["CELEC"], {1: "VBAT", 2: "GND"}, (-42.0, 34.0, 0), "G1", TELEC + "; 35V")
C("TP_VBAT", "TP_VBAT", "TP", FP["TP"], {1: "VBAT"}, (4.0, 36.0, 0), "G1", "")

# ------------------------------ G2 5V_AUX -----------------------------------
C("U1", "TPS54560BDDA 5V/5A", "TPS5A", FP["TEXAS8"], {1: "BOOT1", 2: "VBAT", 3: "EN1", 4: "RT1", 5: "FB1", 6: "COMP1", 7: "GND", 8: "SW1", 9: "GND"}, (-31.5, 12.0, 0), "G2", "HSOP-8 带散热焊盘", desc="5V/5A Buck 5V_AUX")
C("R_EN1A", "100k", "R", FP["R0805"], {1: "EN1", 2: "VBAT"}, (-37.3, 17.5, 90), "G2", T0805 + " 3S UVLO 上分压")
C("R_EN1B", "14.0k", "R", FP["R0805"], {1: "GND", 2: "EN1"}, (-37.3, 13.3, 90), "G2", T0805 + " 3S UVLO 下分压 (~9.9V)")
C("R_RT1", "196k", "R", FP["R0805"], {1: "RT1", 2: "GND"}, (-37.0, 5.0, 90), "G2", T0805 + " fsw~495kHz")
C("C_BOOT1", "0.1uF 16V", "C", FP["C0805"], {1: "BOOT1", 2: "SW1"}, (-28.0, 20.0, 0), "G2", T0805)
C("C_IN1", "10uF/50V", "C", FP["C1206"], {1: "VBAT", 2: "GND"}, (-40.3, 11.5, 270), "G2", T1206 + " 50V")
C("C_IN1B", "0.1uF/50V", "C", FP["C0805"], {1: "VBAT", 2: "GND"}, (-43.6, 22.5, 0), "G2", T0805 + " 50V")
C("D1", "SS54 40V/5A", "DSCH", FP["SMC"], {1: "SW1", 2: "GND"}, (-19.5, 15.5, 0), "G2", "SMC; 1脚=阴极接 SW1")
C("L1", "6.8uH/8A", "L", FP["L10"], {1: "SW1", 2: "5V_AUX"}, (-21.0, 6.5, 0), "G2", "10x10 屏蔽电感")
C("C_OUT1A", "47uF/10V", "C", FP["C1210"], {1: "5V_AUX", 2: "GND"}, (-12.5, 4.0, 270), "G2", T1210)
C("C_OUT1B", "47uF/10V", "C", FP["C1210"], {1: "5V_AUX", 2: "GND"}, (-7.5, 4.0, 270), "G2", T1210)
C("C_OUT1C", "10uF/10V", "C", FP["C0805"], {1: "5V_AUX", 2: "GND"}, (-12.5, 9.5, 0), "G2", T0805)
C("C_OUT1D", "0.1uF/16V", "C", FP["C0805"], {1: "5V_AUX", 2: "GND"}, (-7.5, 9.5, 0), "G2", T0805)
C("R_FB1A", "53.6k", "R", FP["R0805"], {1: "5V_AUX", 2: "FB1"}, (-34.5, 7.0, 270), "G2", T0805 + " Vout=5.088V")
C("R_FB1B", "10k", "R", FP["R0805"], {1: "FB1", 2: "GND"}, (-34.5, 3.0, 270), "G2", T0805)
C("R_COMP1", "18.7k", "R", FP["R0805"], {1: "COMP1", 2: "COMP1_M"}, (-31.5, 17.3, 0), "G2", T0805)
C("C_COMP1", "4.7nF", "C", FP["C0805"], {1: "COMP1_M", 2: "GND"}, (-27.0, 17.3, 0), "G2", T0805)
C("C_HF1", "47pF", "C", FP["C0805"], {1: "COMP1", 2: "GND"}, (-31.5, 19.9, 0), "G2", T0805)
C("C_AUX1", "10uF/16V", "C", FP["C1206"], {1: "5V_AUX", 2: "GND"}, (-13.0, 19.0, 90), "G2", T1206)
C("C_AUX2", "0.1uF", "C", FP["C0805"], {1: "5V_AUX", 2: "GND"}, (-13.0, 14.6, 90), "G2", T0805)
C("TVS_5V1", "SMBJ6.0A", "DTVS", FP["SMB"], {1: "5V_AUX", 2: "GND"}, (-24.0, 34.0, 0), "G2", "SMB; 阴极接 5V_AUX")
C("C_BULK1", "470uF/16V", "CP", FP["CELEC"], {1: "5V_AUX", 2: "GND"}, (-15.5, 34.0, 0), "G2", TELEC)
C("TP_5V", "TP_5V_AUX", "TP", FP["TP"], {1: "5V_AUX"}, (39.5, -31.5, 0), "G2", "")

# ------------------------------ G3 5V_SERVO ---------------------------------
C("U2", "TPS54360DDA 5V/3.5A", "TPS3A", FP["PWRPAD8"], {1: "BOOT2", 2: "VBAT", 3: "EN2", 4: "RT2", 5: "FB2", 6: "COMP2", 7: "GND", 8: "SW2", 9: "GND"}, (-1.5, 14.5, 0), "G3", "SO-PowerPAD-8", desc="5V/3.5A Buck 舵机")
C("R_EN2A", "100k", "R", FP["R0805"], {1: "EN2", 2: "VBAT"}, (-7.3, 19.5, 90), "G3", T0805 + " 3S UVLO 上分压")
C("R_EN2B", "14.0k", "R", FP["R0805"], {1: "GND", 2: "EN2"}, (-7.3, 15.8, 90), "G3", T0805 + " 3S UVLO 下分压")
C("R_RT2", "196k", "R", FP["R0805"], {1: "RT2", 2: "GND"}, (2.0, 9.5, 90), "G3", T0805 + " fsw~495kHz")
C("C_BOOT2", "0.1uF 16V", "C", FP["C0805"], {1: "BOOT2", 2: "SW2"}, (-3.7, 18.5, 0), "G3", T0805)
C("C_IN2", "10uF/50V", "C", FP["C1206"], {1: "VBAT", 2: "GND"}, (-10.8, 14.0, 270), "G3", T1206 + " 50V")
C("C_IN2B", "0.1uF/50V", "C", FP["C0805"], {1: "VBAT", 2: "GND"}, (-10.5, 19.0, 90), "G3", T0805 + " 50V")
C("D2", "SS54 40V/5A", "DSCH", FP["SMC"], {1: "SW2", 2: "GND"}, (12.6, 16.8, 0), "G3", "SMC; 1脚=阴极接 SW2")
C("L2", "10uH/5A", "L", FP["L73"], {1: "SW2", 2: "5V_SERVO"}, (9.0, 9.0, 0), "G3", "7.3x7.3 屏蔽电感")
C("C_OUT2A", "47uF/10V", "C", FP["C1210"], {1: "5V_SERVO", 2: "GND"}, (17.5, 6.5, 270), "G3", T1210)
C("C_OUT2B", "47uF/10V", "C", FP["C1210"], {1: "5V_SERVO", 2: "GND"}, (22.5, 6.5, 270), "G3", T1210)
C("C_OUT2C", "10uF/10V", "C", FP["C0805"], {1: "5V_SERVO", 2: "GND"}, (18.5, 11.0, 0), "G3", T0805)
C("C_OUT2D", "0.1uF/16V", "C", FP["C0805"], {1: "5V_SERVO", 2: "GND"}, (23.5, 11.0, 0), "G3", T0805)
C("R_FB2A", "53.6k", "R", FP["R0805"], {1: "5V_SERVO", 2: "FB2"}, (-4.5, 9.5, 270), "G3", T0805 + " Vout=5.088V")
C("R_FB2B", "10k", "R", FP["R0805"], {1: "FB2", 2: "GND"}, (-4.5, 5.5, 270), "G3", T0805)
C("R_COMP2", "18.7k", "R", FP["R0805"], {1: "COMP2", 2: "COMP2_M"}, (2.25, 19.8, 0), "G3", T0805)
C("C_COMP2", "4.7nF", "C", FP["C0805"], {1: "COMP2_M", 2: "GND"}, (5.85, 19.8, 0), "G3", T0805)
C("C_HF2", "47pF", "C", FP["C0805"], {1: "COMP2", 2: "GND"}, (-0.6, 19.6, 90), "G3", T0805)
C("TVS_5V2", "SMBJ6.0A", "DTVS", FP["SMB"], {1: "5V_SERVO", 2: "GND"}, (26.0, 16.0, 0), "G3", "SMB; 阴极接 5V_SERVO")
C("C_BULK2", "470uF/16V", "CP", FP["CELEC"], {1: "5V_SERVO", 2: "GND"}, (-5.0, 34.0, 0), "G3", TELEC)
C("TP_5VS", "TP_5V_SERVO", "TP", FP["TP"], {1: "5V_SERVO"}, (36.5, -31.5, 0), "G3", "")

# ------------------------------ G4 motor driver -----------------------------
C("J_ESTOP", "急停 XT30 母座 (只切 VM 电机动力)", "CON2", FP["XT30"], {1: "VBAT", 2: "VM"}, (-36.2, -36.0, 0), "G4", T30 + "; 1=VBAT 2=VM 默认短接", desc="急停接口 只切 VM")
C("TVS2", "SMBJ13A", "DTVS", FP["SMB"], {1: "VM", 2: "GND"}, (-12.0, -16.0, 0), "G4", "SMB; 阴极接 VM")
C("U3", "TB6612FNG (A通道单12V N20; B禁用)", "TB", FP["SSOP24"], {1: "MOT_A", 2: "MOT_A", 3: "GND", 4: "GND", 5: "MOT_B", 6: "MOT_B", 7: "NC", 8: "NC", 9: "GND", 10: "GND", 11: "NC", 12: "NC", 13: "VM", 14: "VM", 15: "GND", 16: "GND", 17: "GND", 18: "GND", 19: "STBY_D", 20: "3V3_IO", 21: "AIN1_D", 22: "AIN2_D", 23: "PWMA_D", 24: "VM"}, (-33.0, -13.0, 0), "G4", "SSOP-24 0.65mm; B通道禁用", desc="单电机 H桥 12V N20")
C("R_AIN1", "100R", "R", FP["R0805"], {1: "AIN1_D", 2: "MOT_AIN1"}, (-23.0, -10.5, 0), "G4", T0805)
C("R_AIN2", "100R", "R", FP["R0805"], {1: "AIN2_D", 2: "MOT_AIN2"}, (-23.0, -13.5, 0), "G4", T0805)
C("R_PWMA", "100R", "R", FP["R0805"], {1: "PWMA_D", 2: "MOT_PWMA"}, (-23.0, -7.5, 0), "G4", T0805)
C("R_STBY", "100R", "R", FP["R0805"], {1: "STBY_D", 2: "MOT_STBY"}, (-23.0, -16.5, 0), "G4", T0805)
C("R_STBY_PD", "100k", "R", FP["R0805"], {1: "STBY_D", 2: "GND"}, (-19.0, -16.5, 0), "G4", T0805 + " 默认下拉")
C("C_VCC", "0.1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (-25.5, -19.5, 0), "G4", T0805)
C("C_VCC2", "1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (-21.5, -19.5, 0), "G4", T0805)
C("C_VM1", "470uF/35V", "CP", FP["CELEC"], {1: "VM", 2: "GND"}, (-28.5, -26.5, 0), "G4", TELEC + "; 35V")
C("C_VM2", "10uF/50V", "C", FP["C1210"], {1: "VM", 2: "GND"}, (-17.0, -21.5, 0), "G4", T1210 + " 50V")
C("C_VM3", "0.1uF/50V", "C", FP["C0805"], {1: "VM", 2: "GND"}, (-12.5, -21.5, 0), "G4", T0805 + " 50V")
C("J_MOTOR", "N20 12V 单电机 2P (TB6612 通道A: AO1/AO2)", "CON2", FP["PINHDR2"], {1: "MOT_A", 2: "MOT_B"}, (-44.0, -35.0, 90), "G4", THDR + "; 1=AO1 2=AO2")
C("C_MOT", "0.1uF/50V", "C", FP["C0805"], {1: "MOT_A", 2: "MOT_B"}, (-44.5, -30.5, 0), "G4", T0805)
C("C_MOT1", "1nF/50V", "C", FP["C0805"], {1: "MOT_A", 2: "GND"}, (-40.5, -30.5, 0), "G4", T0805)
C("C_MOT2", "1nF/50V", "C", FP["C0805"], {1: "MOT_B", 2: "GND"}, (-36.5, -30.5, 0), "G4", T0805)
C("TVS_M1", "SMAJ15A", "DTVS", FP["SMA"], {1: "MOT_A", 2: "GND"}, (-40.0, -19.5, 0), "G4", "SMA; 阴极接 MOT_A")
C("TVS_M2", "SMAJ15A", "DTVS", FP["SMA"], {1: "MOT_B", 2: "GND"}, (-32.5, -20.0, 0), "G4", "SMA; 阴极接 MOT_B")
C("TP_VM", "TP_VM", "TP", FP["TP"], {1: "VM"}, (6.8, 36.0, 0), "G4", "")

# ------------------------------ G5 J_CORE 2x30 1.27mm ------------------------
J_CORE_NETS = {}
_jc = [
    (1, "12V_IN"), (2, "12V_IN"), (3, "12V_IN"), (4, "12V_IN"), (5, "12V_IN"), (6, "12V_IN"),
    (7, "GND"), (8, "GND"), (9, "GND"), (10, "GND"), (11, "GND"), (12, "GND"), (13, "GND"), (14, "GND"), (15, "GND"), (16, "GND"),
    (17, "5V_AUX"), (18, "5V_AUX"), (19, "5V_AUX"), (20, "5V_AUX"), (21, "5V_AUX"), (22, "5V_AUX"),
    (23, "3V3_IO"), (24, "3V3_IO"), (25, "3V3_IO"), (26, "3V3_IO"),
    (27, "USB_DP"), (28, "USB_DM"), (29, "I2C0_SDA"), (30, "I2C0_SCL"), (31, "I2C1_SDA"), (32, "I2C1_SCL"),
    (33, "UART_TX"), (34, "UART_RX"), (35, "DBG_TX"), (36, "DBG_RX"), (37, "SERVO1_PWM"), (38, "SERVO2_PWM"),
    (39, "MOT_AIN1"), (40, "MOT_AIN2"), (41, "MOT_PWMA"), (42, "MOT_STBY"),
    (43, "I2S_MCLK"), (44, "I2S_BCLK"), (45, "I2S_LRCK"), (46, "I2S_DIN"), (47, "I2S_DOUT"), (48, "AMP_CTRL"),
    (49, "BAT_SENSE"), (50, "FAN_TACH"), (51, "FAN_PWM"), (52, "GPIO17"), (53, "GPIO27"),
    (54, "GND"), (55, "GND"), (56, "GND"), (57, "GND"), (58, "GND"), (59, "GND"), (60, "GND"),
]
for _p, _n in _jc:
    J_CORE_NETS[_p] = _n
C("J_CORE", "Samtec SFM-130-02-L-D-A 2x30 1.27mm (BM1684X core)", "CON60", FP["HDR2x30"], J_CORE_NETS, (21.95, 0.0, 0), "G5",
  "Carrier side Samtec SFM-130-02-L-D-A (SMT, 3.2A/pin) mates with core TFM-130-02-L-D, mated height 6.30mm vs 6.3mm standoff; footprint generic 1.27mm 2x30 SMT (pads +-1.95, 2.4x0.74) pending Samtec drawing check; 12V_IN 6 pin / 5V_AUX 6 pin / 3V3_IO 4 pin; see design_notes.md", desc="J_CORE 60-pin 板对板连接器（载板母座 Samtec SFM-130-02-L-D-A）")
C("C_12V1", "10uF/25V", "C", FP["C1206"], {1: "12V_IN", 2: "GND"}, (36.5, 17.8, 0), "G5", T1206)
C("C_12V2", "0.1uF/50V", "C", FP["C0805"], {1: "12V_IN", 2: "GND"}, (36.5, 14.9, 0), "G5", T0805)
C("C_AUX3", "10uF/16V", "C", FP["C1206"], {1: "5V_AUX", 2: "GND"}, (36.5, 12.4, 0), "G5", T1206)
C("C_AUX4", "0.1uF/16V", "C", FP["C0805"], {1: "5V_AUX", 2: "GND"}, (36.5, 9.6, 0), "G5", T0805)
C("C_3V3", "4.7uF/10V", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (36.5, 6.8, 0), "G5", T0805)
C("C_3V3B", "0.1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (36.5, 4.0, 0), "G5", T0805)
C("TP_3V3", "TP_3V3_IO", "TP", FP["TP"], {1: "3V3_IO"}, (42.5, -31.5, 0), "G5", "")
C("TP_GND1", "TP_GND", "TP", FP["TP"], {1: "GND"}, (23.6, 36.0, 0), "G5", "")

# ------------------------------ G6 servo headers -----------------------------
C("J_SERVO1", "舵机1 转向 SG90/MG90S (PWM=SERVO1_PWM)", "CON3", FP["PINHDR3"], {1: "GND", 2: "5V_SERVO", 3: "SERVO1_S"}, (26.0, -35.0, 90), "G6", THDR + "; 1=GND 2=5V 3=PWM")
C("J_SERVO2", "舵机2 云台 SG90/MG90S (PWM=SERVO2_PWM)", "CON3", FP["PINHDR3"], {1: "GND", 2: "5V_SERVO", 3: "SERVO2_S"}, (35.0, -35.0, 90), "G6", THDR + "; 1=GND 2=5V 3=PWM")
C("R_S1", "220R", "R", FP["R0805"], {1: "SERVO1_PWM", 2: "SERVO1_S"}, (20.0, -29.0, 0), "G6", T0805)
C("R_S2", "220R", "R", FP["R0805"], {1: "SERVO2_PWM", 2: "SERVO2_S"}, (30.0, -29.0, 0), "G6", T0805)
C("C_SB1", "10uF/16V", "C", FP["C1206"], {1: "5V_SERVO", 2: "GND"}, (25.0, -25.5, 0), "G6", T1206)
C("C_SB2", "0.1uF", "C", FP["C0805"], {1: "5V_SERVO", 2: "GND"}, (31.0, -25.5, 0), "G6", T0805)

# ------------------------------ G7 I2C / UART / expansion --------------------
C("J_I2C", "MPU6050 I2C (3V3_IO/GND/SDA/SCL)", "CON4", FP["JSTPH4"], {1: "3V3_IO", 2: "GND", 3: "I2C0_SDA", 4: "I2C0_SCL"}, (-19.0, -33.5, 0), "G7", TJST + " 1脚=3V3_IO")
C("R_I2C1", "4.7k", "R", FP["R0805"], {1: "3V3_IO", 2: "I2C0_SDA"}, (-20.0, -27.5, 0), "G7", T0805)
C("R_I2C2", "4.7k", "R", FP["R0805"], {1: "3V3_IO", 2: "I2C0_SCL"}, (-16.0, -27.5, 0), "G7", T0805)
C("C_I2C", "0.1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (-12.0, -27.5, 0), "G7", T0805)
C("TP_SDA", "TP_I2C0_SDA", "TP", FP["TP"], {1: "I2C0_SDA"}, (9.6, 36.0, 0), "G7", "")
C("TP_SCL", "TP_I2C0_SCL", "TP", FP["TP"], {1: "I2C0_SCL"}, (12.4, 36.0, 0), "G7", "")
C("J_UART", "TF-Luna 测距 UART (5V_AUX/GND/TX/RX)", "CON4", FP["JSTPH4"], {1: "5V_AUX", 2: "GND", 3: "UART_TX_C", 4: "UART_RX_C"}, (-7.5, -33.5, 0), "G7", TJST + "; 1=5V 2=GND 3=TX 4=RX")
C("R_TX", "100R", "R", FP["R0805"], {1: "UART_TX", 2: "UART_TX_C"}, (-8.0, -27.5, 0), "G7", T0805)
C("R_RX", "100R", "R", FP["R0805"], {1: "UART_RX", 2: "UART_RX_C"}, (-4.0, -27.5, 0), "G7", T0805)
C("C_UART", "1uF", "C", FP["C0805"], {1: "5V_AUX", 2: "GND"}, (0.0, -27.5, 0), "G7", T0805)
C("TP_TX", "TP_UART_TX", "TP", FP["TP"], {1: "UART_TX"}, (15.2, 36.0, 0), "G7", "")
C("TP_RX", "TP_UART_RX", "TP", FP["TP"], {1: "UART_RX"}, (18.0, 36.0, 0), "G7", "")
C("TP_DBG_TX", "TP_DBG_TX", "TP", FP["TP"], {1: "DBG_TX"}, (25.8, 36.0, 0), "G7", "")
C("J_EXP1", "扩展1 / 测距2 I2C (3V3_IO/GND/SDA/SCL)", "CON4", FP["JSTPH4"], {1: "3V3_IO", 2: "GND", 3: "I2C0_SDA", 4: "I2C0_SCL"}, (4.0, -33.5, 0), "G7", TJST)
C("C_EXP1", "0.1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (12.0, -27.5, 0), "G7", T0805)
C("J_EXP2", "扩展2 / 测距2 UART (5V_AUX/GND/GPIO17/GPIO27)", "CON4", FP["JSTPH4"], {1: "5V_AUX", 2: "GND", 3: "GPIO17_C", 4: "GPIO27_C"}, (15.5, -33.5, 0), "G7", TJST)
C("R_GP17", "1k", "R", FP["R0805"], {1: "GPIO17", 2: "GPIO17_C"}, (4.0, -27.5, 0), "G7", T0805)
C("R_GP27", "1k", "R", FP["R0805"], {1: "GPIO27", 2: "GPIO27_C"}, (8.0, -27.5, 0), "G7", T0805)
C("TP_PWMA", "TP_MOT_PWMA", "TP", FP["TP"], {1: "MOT_PWMA"}, (20.8, 36.0, 0), "G7", "")

# ------------------------------ G8 12V/5A buck-boost -------------------------
C("U4", "LM5176PWP 4-switch buck-boost 12V/5A", "LM5176", FP["HTSSOP28"],
  {1: "BB_EN", 2: "VBAT", 3: "VBAT", 4: "BB_MODE", 5: "GND", 6: "BB_RT", 7: "BB_SLOPE", 8: "BB_SS",
   9: "BB_COMP", 10: "GND", 11: "BB_FB", 12: "12V_IN", 13: "12V_IN", 14: "BB_12V", 15: "GND", 16: "BB_CS",
   17: "NC", 18: "BB_SW2", 19: "BB_HDRV2", 20: "BB_BOOT2", 21: "BB_LDRV2", 22: "GND", 23: "BB_VCC", 24: "BB_BIAS",
   25: "BB_LDRV1", 26: "BB_BOOT1", 27: "BB_HDRV1", 28: "BB_SW1", 29: "GND"},
  (31.0, 29.5, 0), "G8", "HTSSOP-28 0.65mm + EP; 外围参数为参考值, 打样前按 TI LM5176 datasheet 核对", desc="12V/5A 升降压 LM5176")
C("Q_BB1", "AO4406A N-MOS 30V (buck HS)", "AO4406A", FP["SOIC8"], {1: "BB_SW1", 2: "BB_SW1", 3: "BB_SW1", 4: "BB_HDRV1", 5: "VBAT", 6: "VBAT", 7: "VBAT", 8: "VBAT"}, (39.0, 35.6, 90), "G8", TIC, desc="buck 高边 Q1")
C("Q_BB2", "AO4406A N-MOS 30V (buck LS)", "AO4406A", FP["SOIC8"], {1: "BB_CS", 2: "BB_CS", 3: "BB_CS", 4: "BB_LDRV1", 5: "BB_SW1", 6: "BB_SW1", 7: "BB_SW1", 8: "BB_SW1"}, (39.0, 27.9, 90), "G8", TIC, desc="buck 低边 Q2")
C("Q_BB3", "AO4406A N-MOS 30V (boost LS)", "AO4406A", FP["SOIC8"], {1: "BB_CS", 2: "BB_CS", 3: "BB_CS", 4: "BB_LDRV2", 5: "BB_SW2", 6: "BB_SW2", 7: "BB_SW2", 8: "BB_SW2"}, (51.5, 24.2, 90), "G8", TIC, desc="boost 低边 Q3")
C("Q_BB4", "AO4406A N-MOS 30V (boost HS)", "AO4406A", FP["SOIC8"], {1: "BB_SW2", 2: "BB_SW2", 3: "BB_SW2", 4: "BB_HDRV2", 5: "BB_12V", 6: "BB_12V", 7: "BB_12V", 8: "BB_12V"}, (45.8, 24.2, 90), "G8", TIC, desc="boost 高边 Q4")
C("L_BB", "10uH/8A 屏蔽电感 10.4x10.4", "L", FP["L10"], {1: "BB_SW1", 2: "BB_SW2"}, (48.5, 33.8, 0), "G8", "10x10 屏蔽电感; 饱和电流 >=8A")
C("C_BOOT_BB1", "0.1uF 25V", "C", FP["C0805"], {1: "BB_BOOT1", 2: "BB_SW1"}, (29.0, 17.5, 0), "G8", T0805)
C("C_BOOT_BB2", "0.1uF 25V", "C", FP["C0805"], {1: "BB_BOOT2", 2: "BB_SW2"}, (31.0, 17.5, 0), "G8", T0805)
C("C_BB_IN1", "10uF/50V", "C", FP["C1206"], {1: "VBAT", 2: "GND"}, (33.0, 17.8, 0), "G8", T1206)
C("C_BB_IN2", "10uF/50V", "C", FP["C1206"], {1: "VBAT", 2: "GND"}, (37.5, 17.8, 0), "G8", T1206)
C("C_BB_IN3", "0.1uF/50V", "C", FP["C0805"], {1: "VBAT", 2: "GND"}, (33.5, 14.5, 0), "G8", T0805)
C("C_BB_OUT1", "47uF/25V", "C", FP["C1210"], {1: "BB_12V", 2: "GND"}, (32.7, -16.0, 0), "G8", T1210)
C("C_BB_OUT2", "47uF/25V", "C", FP["C1210"], {1: "BB_12V", 2: "GND"}, (37.45, -16.0, 0), "G8", T1210)
C("C_BB_OUT3", "10uF/25V", "C", FP["C1206"], {1: "BB_12V", 2: "GND"}, (33.5, -5.0, 0), "G8", T1206)
C("C_BB_OUT4", "0.1uF/50V", "C", FP["C0805"], {1: "BB_12V", 2: "GND"}, (37.0, -2.6, 0), "G8", T0805)
C("R_CS_BB", "5mOhm 2W 2512 (CS)", "R", FP["R2512"], {1: "GND", 2: "BB_CS"}, (35.8, 21.3, 0), "G8", "1% 采样电阻; 值待核对")
C("R_ISNS", "10mOhm 2W 2512 (ISNS)", "R", FP["R2512"], {1: "BB_12V", 2: "12V_IN"}, (35.5, 0.6, 0), "G8", "输出限流采样 50mV/10mOhm=5A")
C("R_UV1", "100k", "R", FP["R0805"], {1: "VBAT", 2: "BB_EN"}, (30.5, -1.5, 90), "G8", T0805 + " 参考值待核对")
C("R_UV2", "15.4k", "R", FP["R0805"], {1: "BB_EN", 2: "GND"}, (32.6, -1.5, 90), "G8", T0805 + " 参考值待核对")
C("R_RT_BB", "100k", "R", FP["R0805"], {1: "BB_RT", 2: "GND"}, (34.8, -1.5, 90), "G8", T0805 + " 频率待核对")
C("R_MODE_BB", "93.1k", "R", FP["R0805"], {1: "BB_MODE", 2: "GND"}, (37.0, -1.5, 90), "G8", T0805 + " CCM+hiccup")
C("C_SLOPE", "100pF", "C", FP["C0805"], {1: "BB_SLOPE", 2: "GND"}, (30.5, -4.5, 0), "G8", T0805 + " 参考值待核对")
C("C_SS", "0.1uF", "C", FP["C0805"], {1: "BB_SS", 2: "GND"}, (34.8, -4.5, 0), "G8", T0805)
C("R_COMP_BB", "20k", "R", FP["R0805"], {1: "BB_COMP", 2: "BB_COMP_M"}, (37.1, -4.5, 0), "G8", T0805 + " 参考值待核对")
C("C_COMP_BB", "10nF", "C", FP["C0805"], {1: "BB_COMP_M", 2: "GND"}, (30.5, -7.0, 0), "G8", T0805 + " 参考值待核对")
C("C_HF_BB", "100pF", "C", FP["C0805"], {1: "BB_COMP", 2: "GND"}, (34.8, -7.0, 0), "G8", T0805)
C("R_FB_BB1", "140k", "R", FP["R0805"], {1: "12V_IN", 2: "BB_FB"}, (37.1, -7.0, 0), "G8", T0805 + " 0.8V*(1+140/10)=12.0V (LM5176 VREF=0.80V)")
C("R_FB_BB2", "10k", "R", FP["R0805"], {1: "BB_FB", 2: "GND"}, (30.5, -9.5, 0), "G8", T0805)
C("C_FB_BB", "47pF", "C", FP["C0805"], {1: "12V_IN", 2: "BB_FB"}, (34.8, -9.5, 0), "G8", T0805)
C("C_VCC_BB", "1uF", "C", FP["C0805"], {1: "BB_VCC", 2: "GND"}, (37.1, -9.5, 0), "G8", T0805)
C("C_BIAS_BB", "1uF", "C", FP["C0805"], {1: "BB_BIAS", 2: "GND"}, (30.5, -12.0, 0), "G8", T0805)
C("TP_12V", "TP_12V_IN", "TP", FP["TP"], {1: "12V_IN"}, (41.5, 21.6, 0), "G8", "")

# ------------------------------ G9 power flags -------------------------------
for _i, _net in enumerate(["GND", "VBAT", "VM", "5V_AUX", "5V_SERVO", "3V3_IO", "BB_VCC", "BB_BIAS", "BB_12V", "BB_CS"], 1):
    C("#FLG%d" % _i, "PWR_FLAG", "PWR", "", {1: _net}, None, "G9", "")

# ------------------------------ G10 audio ------------------------------------
C("U5", "ES8311 I2S audio codec (QFN-20)", "ES8311", FP["QFN20"],
  {1: "I2C1_SCL", 2: "I2S_MCLK", 3: "3V3_IO", 4: "3V3_IO", 5: "GND", 6: "I2S_BCLK", 7: "I2S_DOUT", 8: "I2S_LRCK",
   9: "I2S_DIN", 10: "GND", 11: "3V3_IO", 12: "CODEC_OUTP", 13: "CODEC_OUTN", 14: "DACVREF", 15: "ADCVREF", 16: "VMID",
   17: "MIC_N_C", 18: "MIC_P_C", 19: "I2C1_SDA", 20: "GND", 21: "GND"},
  (37.6, -21.5, 0), "G10", "QFN-20 0.4mm 需热风; 1脚方向见丝印; 符号/引脚按公开 datasheet, 打样前核对", desc="I2S 音频 codec ES8311")
C("U6", "NS4150A 3W mono Class-D amp (SOP-8)", "NS4150", FP["SOIC8"],
  {1: "AMP_CTRL", 2: "AMP_BYP", 3: "AMP_INP", 4: "AMP_INN", 5: "SPK_N", 6: "5V_AUX", 7: "GND", 8: "SPK_P"},
  (40.5, -27.0, 0), "G10", "SOP-8", desc="3W 功放 NS4150")
C("J_MIC", "模拟差分 MEMS 麦克风 4P (3V3_IO/GND/MIC_P/MIC_N)", "CON4", FP["JSTPH4"],
  {1: "MIC_VDD", 2: "GND", 3: "MIC_P_J", 4: "MIC_N_J"}, (48.0, -38.0, 180), "G10",
  TJST + "; 选型: 模拟差分输出 MEMS 麦克风模块 (如 ICS-40180/SPH0645 模拟版类, 3.3V 供电由载板经 R_MIC_B 滤波)", desc="MEMS 麦克风接口 模拟差分")
C("J_SPK", "喇叭 2P (3W 4Ohm/8Ohm)", "CON2", FP["JSTPH2"], {1: "SPK_P", 2: "SPK_N"}, (51.5, -29.5, 270), "G10", TJST + "; 喇叭 3W 4/8 Ohm")
C("C_VREF1", "1uF", "C", FP["C0805"], {1: "DACVREF", 2: "GND"}, (6.5, 20.5, 0), "G10", T0805)
C("C_VREF2", "1uF", "C", FP["C0805"], {1: "ADCVREF", 2: "GND"}, (10.0, 20.5, 0), "G10", T0805)
C("C_VMID", "1uF", "C", FP["C0805"], {1: "VMID", 2: "GND"}, (13.5, 20.5, 0), "G10", T0805)
C("C_PVDD", "1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (17.0, 20.5, 0), "G10", T0805)
C("C_DVDD", "1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (20.5, 20.5, 0), "G10", T0805)
C("C_AVDD1", "1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (6.5, 25.9, 0), "G10", T0805)
C("C_AVDD2", "0.1uF", "C", FP["C0805"], {1: "3V3_IO", 2: "GND"}, (10.0, 25.9, 0), "G10", T0805)
C("R_I2C3", "4.7k", "R", FP["R0805"], {1: "3V3_IO", 2: "I2C1_SDA"}, (13.5, 25.9, 0), "G10", T0805)
C("R_I2C4", "4.7k", "R", FP["R0805"], {1: "3V3_IO", 2: "I2C1_SCL"}, (17.0, 25.9, 0), "G10", T0805)
C("R_AMP_PD", "100k", "R", FP["R0805"], {1: "AMP_CTRL", 2: "GND"}, (6.5, 28.2, 0), "G10", T0805 + " 默认关断")
C("C_BYP", "1uF", "C", FP["C0805"], {1: "AMP_BYP", 2: "GND"}, (10.0, 28.2, 0), "G10", T0805)
C("C_INP", "0.1uF", "C", FP["C0805"], {1: "CODEC_OUTP", 2: "AMP_INP_M"}, (13.5, 28.2, 0), "G10", T0805)
C("C_INN", "0.1uF", "C", FP["C0805"], {1: "CODEC_OUTN", 2: "AMP_INN_M"}, (17.0, 28.2, 0), "G10", T0805)
C("R_INP", "10k", "R", FP["R0805"], {1: "AMP_INP_M", 2: "AMP_INP"}, (6.5, 30.5, 0), "G10", T0805)
C("R_INN", "10k", "R", FP["R0805"], {1: "AMP_INN_M", 2: "AMP_INN"}, (10.0, 30.5, 0), "G10", T0805)
C("C_SPK1", "1nF/50V", "C", FP["C0805"], {1: "SPK_P", 2: "GND"}, (13.5, 30.5, 0), "G10", T0805)
C("C_SPK2", "1nF/50V", "C", FP["C0805"], {1: "SPK_N", 2: "GND"}, (17.0, 30.5, 0), "G10", T0805)
C("R_MIC_B", "100R", "R", FP["R0805"], {1: "3V3_IO", 2: "MIC_VDD"}, (6.5, 32.8, 0), "G10", T0805)
C("C_MIC_B", "1uF", "C", FP["C0805"], {1: "MIC_VDD", 2: "GND"}, (10.0, 32.8, 0), "G10", T0805)
C("C_MIC1", "0.1uF", "C", FP["C0805"], {1: "MIC_P_J", 2: "MIC_P_C"}, (13.5, 32.8, 0), "G10", T0805)
C("C_MIC2", "0.1uF", "C", FP["C0805"], {1: "MIC_N_J", 2: "MIC_N_C"}, (17.0, 32.8, 0), "G10", T0805)
C("C_MIC3", "100pF", "C", FP["C0805"], {1: "MIC_P_C", 2: "GND"}, (6.5, 28.2, 0), "G10", T0805)
C("C_MIC4", "100pF", "C", FP["C0805"], {1: "MIC_N_C", 2: "GND"}, (10.0, 28.2, 0), "G10", T0805)
C("C_AMP1", "10uF/16V", "C", FP["C1206"], {1: "5V_AUX", 2: "GND"}, (8.0, 23.0, 0), "G10", T1206 + "; 兼作功放 5V 去耦")

# ------------------------------ G11 camera USB / fan / battery sense --------
C("J_CAM_USB", "Orbbec Astra Mini S USB2.0 4P (5V/GND/D+/D-)", "CON4", FP["JSTPH4"],
  {1: "5V_AUX", 2: "GND", 3: "USB_DP_CAM", 4: "USB_DM_CAM"}, (51.5, -22.2, 270), "G11", TJST + "; 1=5V_AUX 2=GND 3=D+ 4=D-; 经滑环接相机")
C("C_CAM1", "47uF/10V", "C", FP["C1210"], {1: "5V_AUX", 2: "GND"}, (13.0, 23.0, 0), "G11", T1210)
C("U7", "USBLC6-2SC6 USB ESD", "USBLC6", FP["SOT236"],
  {1: "USB_DP_CAM", 2: "GND", 3: "USB_DM_CAM", 4: "USB_DM", 5: "5V_AUX", 6: "USB_DP"}, (25.0, -20.0, 0), "G11", "SOT-23-6")
C("J_FAN", "5V 风扇 4P (5V_AUX/GND/TACH/PWM)", "CON4", FP["PINHDR4"],
  {1: "5V_AUX", 2: "GND", 3: "FAN_TACH", 4: "FAN_PWM_C"}, (46.2, -25.5, 0), "G11", THDR + "; 1=5V_AUX 2=GND 3=TACH 4=PWM")
C("R_FAN_PWM", "100R", "R", FP["R0805"], {1: "FAN_PWM", 2: "FAN_PWM_C"}, (30.5, -22.5, 0), "G11", T0805)
C("R_FAN_PU", "10k", "R", FP["R0805"], {1: "FAN_TACH", 2: "3V3_IO"}, (34.0, -22.5, 0), "G11", T0805)
C("C_FAN1", "10uF/25V", "C", FP["C1206"], {1: "5V_AUX", 2: "GND"}, (18.0, 23.0, 0), "G11", T1206)
C("R_BAT1", "100k 1%", "R", FP["R0805"], {1: "VBAT", 2: "BAT_SENSE"}, (30.5, -20.0, 0), "G11", T0805 + " 3S 12.6V->0.955V")
C("R_BAT2", "8.2k 1%", "R", FP["R0805"], {1: "BAT_SENSE", 2: "GND"}, (34.0, -20.0, 0), "G11", T0805)
C("C_BAT_S", "100nF", "C", FP["C0805"], {1: "BAT_SENSE", 2: "GND"}, (23.0, -22.7, 0), "G11", T0805)

HOLES = [
    ("H1", -51.0, 36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔"),
    ("H2", 51.0, 36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔"),
    ("H3", -51.0, -36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔"),
    ("H4", 51.0, -36.0, FP["HOLE_M3"], "M3 底盘铜柱", "底盘安装孔"),
]
NO_CONNECT_NETS = {"NC"}


def comp_by_ref(ref):
    for c in COMPS:
        if c["ref"] == ref:
            return c
    raise KeyError(ref)
