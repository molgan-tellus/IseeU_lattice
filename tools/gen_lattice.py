#!/usr/bin/env python3
"""Generate the Lattice KiCad project: schematic (draft, global-label style),
custom footprint for the ESP32-P4 module placeholder, and PCB with placed
footprints + nets (no routing)."""
import json, re, uuid, os, subprocess, sys

SCR = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.dirname(SCR)  # repo-roten (mappen ovanför tools/)
NS = uuid.UUID("12345678-1234-5678-1234-567812345678")
ROOT = str(uuid.uuid5(NS, "root-sheet"))

def uid(*parts):
    return str(uuid.uuid5(NS, "|".join(map(str, parts))))

db = json.load(open(f"{SCR}/symbols.json"))

def _extract_raw(path, name):
    text = open(path).read()
    i = text.index(f'(symbol "{name}"'); depth = 0
    for j in range(i, len(text)):
        if text[j] == '(': depth += 1
        elif text[j] == ')':
            depth -= 1
            if depth == 0: return text[i:j+1]

def _pins_of(raw, base):
    out = []
    for m in re.finditer(r'\(symbol "' + re.escape(base) + r'_(\d+)_(\d+)"', raw):
        depth = 0
        for j in range(m.start(), len(raw)):
            if raw[j] == '(': depth += 1
            elif raw[j] == ')':
                depth -= 1
                if depth == 0: break
        for pm in re.finditer(r'\(pin (\S+) \S+ \(at ([\d.-]+) ([\d.-]+) (\d+)\) \(length ([\d.]+)\)\s*\(name "([^"]+)"[^\n]*\n\s*\(number "([^"]+)"', raw[m.start():j+1]):
            out.append(dict(unit=int(m.group(1)), etype=pm.group(1), x=float(pm.group(2)),
                            y=float(pm.group(3)), rot=int(pm.group(4)), name=pm.group(6), num=pm.group(7)))
    return out

# FerriteBead was not in the first extraction batch
_fb = _extract_raw("/usr/share/kicad/symbols/Device.kicad_sym", "FerriteBead")
db["Device:FerriteBead"] = dict(lib="Device", name="FerriteBead", raw=_fb, parent_raw=None,
                                parent=None, pins=_pins_of(_fb, "FerriteBead"), footprint="")
for _lib, _base in [("Connector_Generic", "Conn_01x08"), ("Mechanical", "MountingHole")]:
    _raw = _extract_raw(f"/usr/share/kicad/symbols/{_lib}.kicad_sym", _base)
    db[f"{_lib}:{_base}"] = dict(lib=_lib, name=_base, raw=_raw, parent_raw=None,
                                 parent=None, pins=_pins_of(_raw, _base), footprint="")

def snap(v):
    return round(round(v / 2.54) * 2.54, 2)

# ---------------------------------------------------------------- symbols ---
def extract_units(raw, base):
    """return list of (unitname, block) for base symbol"""
    out = []
    for m in re.finditer(r'\(symbol "' + re.escape(base) + r'_(\d+)_(\d+)"', raw):
        depth = 0
        for j in range(m.start(), len(raw)):
            if raw[j] == '(': depth += 1
            elif raw[j] == ')':
                depth -= 1
                if depth == 0: break
        out.append((m.group(0), raw[m.start():j+1], m.group(1), m.group(2)))
    return out

def flatten(key):
    """Return embeddable lib_symbols entry text for db[key] (flattening extends)."""
    e = db[key]
    name, lib = e["name"], e["lib"]
    if not e["parent"]:
        raw = e["raw"]
        return raw.replace(f'(symbol "{name}"', f'(symbol "{lib}:{name}"', 1)
    # flatten: child properties + parent unit blocks renamed
    child, parent_raw, parent = e["raw"], e["parent_raw"], e["parent"]
    units = extract_units(parent_raw, parent)
    unit_txt = "\n".join(blk.replace(f'"{parent}_{u}_{s}"', f'"{name}_{u}_{s}"', 1)
                         for _, blk, u, s in units)
    # child header: everything up to first ")" -- safer: rebuild from properties
    props = re.findall(r'\(property "[^"]+" "[^"]*"[\s\S]*?\n\s*\)', child)
    hdr_extra = ""
    for kwm in re.finditer(r'\((pin_names|pin_numbers)[^)]*\)+', parent_raw[:parent_raw.index('(symbol "'+parent+'_')]):
        hdr_extra += "\n    " + kwm.group(0)
    props_txt = "\n    ".join(props)
    return (f'(symbol "{lib}:{name}"{hdr_extra}\n'
            f'    (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f'    {props_txt}\n{unit_txt}\n  )')

# custom ESP32-P4 module symbol -----------------------------------------------
P4_PINS = [  # (num, name, ytop_index, side, etype)
    (1,"5V","power_in"),(2,"3V3","power_in"),(3,"EN","input"),(4,"BOOT","input"),
    (5,"GND","power_in"),(6,"U0TXD","output"),(7,"U0RXD","input"),
    (8,"USB_D+","bidirectional"),(9,"USB_D-","bidirectional"),(10,"SD_CLK","output"),
    (11,"SD_CMD","bidirectional"),(12,"SD_D0","bidirectional"),(13,"SD_D1","bidirectional"),
    (14,"SD_D2","bidirectional"),(15,"SD_D3","bidirectional"),
    (16,"GND","power_in"),(17,"SPI_SCK","output"),(18,"SPI_MOSI","output"),
    (19,"SPI_MISO","input"),(20,"SPI_CS","output"),(21,"FPGA_CRESET","output"),
    (22,"FPGA_CDONE","input"),(23,"WAKE_IN","input"),(24,"I2C_SCL","bidirectional"),
    (25,"I2C_SDA","bidirectional"),(26,"CAM_PWDN","output"),(27,"LED","output"),
    (28,"USER_BTN","input"),(29,"GND","power_in"),(30,"GND","power_in")]

def p4_pin_geom(num):
    if num <= 15:
        return (-17.78, 17.78 - (num-1)*2.54, 0)
    return (17.78, -17.78 + (num-16)*2.54, 180)

def p4_symbol(symname="Lattice_Custom:ESP32-P4-MODULE"):
    pins = ""
    for num, nm, et in P4_PINS:
        x, y, rot = p4_pin_geom(num)
        pins += (f'      (pin {et} line (at {x} {y} {rot}) (length 2.54)\n'
                 f'        (name "{nm}" (effects (font (size 1.27 1.27))))\n'
                 f'        (number "{num}" (effects (font (size 1.27 1.27))))\n      )\n')
    return f'''(symbol "{symname}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
    (property "Reference" "U" (at 0 21.59 0) (effects (font (size 1.27 1.27))))
    (property "Value" "ESP32-P4-MODULE" (at 0 -22.86 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "Lattice:ESP32-P4-Module_DIP30" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (symbol "ESP32-P4-MODULE_0_1"
      (rectangle (start -15.24 20.32) (end 15.24 -20.32)
        (stroke (width 0.254) (type default)) (fill (type background)))
{pins}    )
  )'''

# register custom symbol pins in db-like structure for label placement
db["Lattice_Custom:ESP32-P4-MODULE"] = dict(
    lib="Lattice_Custom", name="ESP32-P4-MODULE",
    pins=[dict(unit=0, etype=et, x=p4_pin_geom(n)[0], y=p4_pin_geom(n)[1],
               rot=p4_pin_geom(n)[2], name=nm, num=str(n)) for n, nm, et in P4_PINS],
    footprint="Lattice:ESP32-P4-Module_DIP30", parent=None)

# ------------------------------------------------------------------ design ---
F = {  # ref -> (lib_id, value, footprint, sch positions {unit:(x,y)})
 "U1": ("Lattice_Custom:ESP32-P4-MODULE","ESP32-P4-modul (TBD)","Lattice:ESP32-P4-Module_DIP30",{1:(70,190)}),
 "U2": ("Regulator_Linear:AMS1117-3.3","AMS1117-3.3","Package_TO_SOT_SMD:SOT-223-3_TabPin2",{1:(150,50)}),
 "U3": ("FPGA_Lattice:ICE40UP5K-SG48ITR","ICE40UP5K-SG48I","Package_DFN_QFN:QFN-48-1EP_7x7mm_P0.5mm_EP5.6x5.6mm",
        {1:(300,95),2:(300,175),3:(300,255),4:(390,70)}),
 "U4": ("Memory_RAM:ESP-PSRAM32","APS6404L-3SQR","Package_SO:SOIC-8_5.23x5.23mm_P1.27mm",{1:(480,200)}),
 "U5": ("Power_Protection:USBLC6-2SC6","USBLC6-2SC6","Package_TO_SOT_SMD:SOT-23-6",{1:(90,55)}),
 "U6": ("Regulator_Linear:AP2112K-1.2","AP2112K-1.2","Package_TO_SOT_SMD:SOT-23-5",{1:(200,50)}),
 "U7": ("Regulator_Linear:AP2112K-2.5","AP2112K-2.5","Package_TO_SOT_SMD:SOT-23-5",{1:(250,50)}),
 "J1": ("Connector:USB_C_Receptacle_USB2.0_14P","USB-C","Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12",{1:(40,60)}),
 "J2": ("Connector_Generic:Conn_02x09_Odd_Even","OV7670-modul","Connector_PinSocket_2.54mm:PinSocket_2x09_P2.54mm_Vertical",{1:(480,90)}),
 "J4": ("Connector:Micro_SD_Card_Det_Hirose_DM3AT","microSD","Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5",{1:(480,250)}),
 "J5": ("Connector_Generic:Conn_01x04","DEBUG-UART","Connector_PinHeader_2.54mm:PinHeader_1x04_P2.54mm_Vertical",{1:(140,255)}),
 "J6": ("Connector_Generic:Conn_02x06_Odd_Even","PMOD","Connector_PinSocket_2.54mm:PinSocket_2x06_P2.54mm_Vertical",{1:(480,350)}),
 "X1": ("Oscillator:ASE-xxxMHz","ASE-12.000MHz","Oscillator:Oscillator_SMD_Abracon_ASE-4Pin_3.2x2.5mm",{1:(390,110)}),
 "SW1":("Switch:SW_Push","EN","Button_Switch_SMD:SW_SPST_PTS645",{1:(40,265)}),
 "SW2":("Switch:SW_Push","BOOT","Button_Switch_SMD:SW_SPST_PTS645",{1:(65,265)}),
 "SW3":("Switch:SW_Push","USER","Button_Switch_SMD:SW_SPST_PTS645",{1:(90,265)}),
 "J7": ("Connector_Generic:Conn_01x08","FPGA-PROG","Connector_PinHeader_2.54mm:PinHeader_1x08_P2.54mm_Vertical",{1:(180,255)}),
}
for _i, _hp in enumerate([(530,45),(545,45),(560,45),(575,45)]):
    F[f"H{_i+1}"] = ("Mechanical:MountingHole","M3","MountingHole:MountingHole_3.2mm_M3",{1:_hp})
for ref, val, pos in [("R1","5k1",(55,100)),("R2","5k1",(75,100)),("R3","4k7",(440,150)),
    ("R4","4k7",(455,150)),("R5","10k",(470,150)),("R6","10k",(485,150)),("R7","10k",(40,240)),
    ("R8","470R",(150,125)),("R9","470R",(150,140)),("R10","470R",(405,140)),("R11","470R",(405,160)),
    ("R12","10k",(440,310)),("R13","10k",(455,310)),("R14","10k",(470,310)),("R15","10k",(485,310)),
    ("R16","10k",(500,310)),("R17","10k",(515,150))]:
    F[ref] = ("Device:R", val, "Resistor_SMD:R_0603_1608Metric", {1: pos})
F["FB1"] = ("Device:FerriteBead", "600R@100MHz", "Resistor_SMD:R_0603_1608Metric", {1: (390, 95)})
CAPS = {"C1":"10u","C2":"10u","C3":"22u","C4":"1u","C5":"1u","C6":"1u","C7":"100n","C8":"100n",
 "C9":"100n","C10":"100n","C11":"100n","C12":"10u","C13":"10u","C14":"100n","C15":"100n",
 "C16":"22u","C17":"100n","C18":"10u","C19":"100n","C20":"10u","C21":"100n","C22":"1u"}
cap_pos = {}
for i, ref in enumerate(["C1","C2","C3","C4","C5","C6"]): cap_pos[ref] = (140+15*i, 95)
for i, ref in enumerate(["C7","C8","C9","C10","C11","C12","C13","C14","C15","C16","C17","C18","C19","C20","C21"]):
    cap_pos[ref] = (60+18*i, 385)
cap_pos["C22"] = (65,240)
for ref, val in CAPS.items():
    big = val in ("10u","22u")
    fp = "Capacitor_SMD:C_0805_2012Metric" if big else "Capacitor_SMD:C_0603_1608Metric"
    F[ref] = ("Device:C", val, fp, {1: cap_pos[ref]})
for ref, val, pos in [("D1","LED PWR grn",(135,125)),("D2","LED MCU grn",(135,140)),
                      ("D3","LED FPGA röd",(390,140)),("D4","LED FPGA grn",(390,160))]:
    F[ref] = ("Device:LED", val, "LED_SMD:LED_0603_1608Metric", {1: pos})

NETS = {
 "U1": {1:"+5V",2:"+3V3",3:"MCU_EN",4:"MCU_BOOT",5:"GND",6:"U0TXD",7:"U0RXD",8:"USB_DP",
        9:"USB_DN",10:"SD_CLK",11:"SD_CMD",12:"SD_D0",13:"SD_D1",14:"SD_D2",15:"SD_D3",
        16:"GND",17:"SPI_SCK",18:"SPI_MOSI",19:"SPI_MISO",20:"SPI_CS",21:"FPGA_CRESET",
        22:"FPGA_CDONE",23:"WAKE",24:"I2C_SCL",25:"I2C_SDA",26:"CAM_PWDN",27:"MCU_LED",
        28:"USER_BTN",29:"GND",30:"GND"},
 "U2": {1:"GND",2:"+3V3",3:"+5V"},
 "U3": {23:"CAM_D0",25:"CAM_D1",26:"CAM_D2",27:"CAM_D3",28:"CAM_D4",31:"CAM_D5",32:"CAM_D6",
        34:"CAM_D7",35:"CAM_PCLK",36:"CAM_HREF",37:"CAM_VSYNC",38:"CAM_XCLK",39:"FPGA_LED0",
        40:"FPGA_LED1",44:"PSRAM_CE",45:"PSRAM_SCLK",46:"PSRAM_SIO0",47:"PSRAM_SIO1",
        48:"PSRAM_SIO2",2:"PSRAM_SIO3",3:"WAKE",14:"SPI_MISO",15:"SPI_SCK",16:"SPI_CS",
        17:"SPI_MOSI",7:"FPGA_CDONE",8:"FPGA_CRESET",20:"CLK_12M",9:"PMOD_IO1",10:"PMOD_IO2",
        11:"PMOD_IO3",12:"PMOD_IO4",13:"PMOD_IO5",18:"PMOD_IO6",19:"PMOD_IO7",21:"PMOD_IO8",
        5:"+1V2",29:"+1V2_PLL",24:"+2V5",33:"+3V3",22:"+3V3",1:"+3V3",49:"GND"},
 "U4": {1:"PSRAM_CE",2:"PSRAM_SIO1",3:"PSRAM_SIO2",4:"GND",5:"PSRAM_SIO0",6:"PSRAM_SCLK",
        7:"PSRAM_SIO3",8:"+3V3"},
 "U5": {1:"CONN_DP",6:"USB_DP",3:"CONN_DN",4:"USB_DN",2:"GND",5:"+5V"},
 "U6": {1:"+3V3",2:"GND",3:"+3V3",5:"+1V2"},
 "U7": {1:"+3V3",2:"GND",3:"+3V3",5:"+2V5"},
 "J1": {"A1":"GND","A4":"+5V","A5":"CC1","A6":"CONN_DP","A7":"CONN_DN","B5":"CC2",
        "B6":"CONN_DP","B7":"CONN_DN","S1":"GND"},
 "J2": {1:"+3V3",2:"GND",3:"I2C_SCL",4:"I2C_SDA",5:"CAM_VSYNC",6:"CAM_HREF",7:"CAM_D7",
        8:"CAM_D6",9:"CAM_D5",10:"CAM_D4",11:"CAM_D3",12:"CAM_D2",13:"CAM_D1",14:"CAM_D0",
        15:"CAM_RESET",16:"CAM_PWDN",17:"CAM_XCLK",18:"CAM_PCLK"},
 "J4": {1:"SD_D2",2:"SD_D3",3:"SD_CMD",4:"+3V3",5:"SD_CLK",6:"GND",7:"SD_D0",8:"SD_D1",
        9:"GND",10:"GND",11:"GND"},
 "J5": {1:"GND",2:"U0TXD",3:"U0RXD",4:"+3V3"},
 "J6": {1:"PMOD_IO1",2:"PMOD_IO2",3:"PMOD_IO3",4:"PMOD_IO4",5:"GND",6:"+3V3",7:"PMOD_IO5",
        8:"PMOD_IO6",9:"PMOD_IO7",10:"PMOD_IO8",11:"GND",12:"+3V3"},
 "R1": {1:"CC1",2:"GND"},"R2":{1:"CC2",2:"GND"},"R3":{1:"I2C_SCL",2:"+3V3"},
 "R4": {1:"I2C_SDA",2:"+3V3"},"R5":{1:"CAM_RESET",2:"+3V3"},"R6":{1:"CAM_PWDN",2:"GND"},
 "R7": {1:"MCU_EN",2:"+3V3"},"R8":{1:"LED1_K",2:"GND"},"R9":{1:"LED2_K",2:"GND"},
 "R10":{1:"+3V3",2:"LED3_A"},"R11":{1:"+3V3",2:"LED4_A"},"R12":{1:"SD_CMD",2:"+3V3"},
 "R13":{1:"SD_D0",2:"+3V3"},"R14":{1:"SD_D1",2:"+3V3"},"R15":{1:"SD_D2",2:"+3V3"},
 "R16":{1:"SD_D3",2:"+3V3"},"R17":{1:"FPGA_CDONE",2:"+3V3"},
 "FB1":{1:"+1V2",2:"+1V2_PLL"},
 "D1": {2:"+3V3",1:"LED1_K"},"D2":{2:"MCU_LED",1:"LED2_K"},
 "D3": {2:"LED3_A",1:"FPGA_LED0"},"D4":{2:"LED4_A",1:"FPGA_LED1"},
 "SW1":{1:"MCU_EN",2:"GND"},"SW2":{1:"MCU_BOOT",2:"GND"},"SW3":{1:"USER_BTN",2:"GND"},
 "X1": {1:"+3V3",2:"GND",3:"CLK_12M",4:"+3V3"},
 "J7": {1:"+3V3",2:"GND",3:"FPGA_CRESET",4:"FPGA_CDONE",5:"SPI_SCK",6:"SPI_CS",
        7:"SPI_MOSI",8:"SPI_MISO"},
}
for ref in CAPS:
    NETS.setdefault(ref, {1: {"C1":"+5V","C2":"+5V","C3":"+3V3","C4":"+3V3","C5":"+1V2",
        "C6":"+2V5","C7":"+1V2","C8":"+1V2_PLL","C9":"+2V5","C10":"+3V3","C11":"+3V3",
        "C12":"+1V2","C13":"+3V3","C14":"+3V3","C15":"+3V3","C16":"+5V","C17":"+3V3",
        "C18":"+3V3","C19":"+3V3","C20":"+3V3","C21":"+3V3","C22":"MCU_EN"}[ref], 2:"GND"})
NC = {"U3": ["4","6","41","42","43"]}
# extra PCB-only pad nets (USB-C duplicated power pads)
PCB_EXTRA = {"J1": {"A9":"+5V","B4":"+5V","B9":"+5V","A12":"GND","B1":"GND","B12":"GND"}}

TEXTS = [
 (30,25,"LATTICE  -  logiknats-klassificerare (utkast rev A)   kamera -> iCE40UP5K (logiknat) -> handelse vacker ESP32-P4 -> microSD"),
 (38,225,"OBS: U1 ar placeholder - mappa pinnar mot vald ESP32-P4-modul/devkort"),
 (430,60,"OV7670-modul pa stiftlist. Pinnordning varierar mellan moduler - verifiera!"),
 (240,150,"MCU laddar FPGA-bitstrom via SPI (CRAM) vid kallstart. Samma SPI-buss laser sedan handelse-FIFO. WAKE nivastyd tills FIFO tomd."),
 (430,290,"SD karddetekt anvands ej (DET -> GND)"),
 (250,35,"VPP_2V5 fran egen LDO (U7). VCCPLL matas fran +1V2, filtrera vid layout."),
 (150,235,"J7: FPGA-prog/bring-up-header - extern SPI-programmerare laddar CRAM (hall U1 i reset)"),
 (505,60,"4x M3 monteringshal i kortets horn"),
]

LABEL_ANGLE = {0: 180, 90: 270, 180: 0, 270: 90}

# snap all schematic positions to the 2.54 mm grid so pin ends land on-grid
for _ref, (_l, _v, _fp, _units) in list(F.items()):
    F[_ref] = (_l, _v, _fp, {u: (snap(x), snap(y)) for u, (x, y) in _units.items()})

def pin_map(key):
    return {p["num"]: p for p in db[key]["pins"]}

# --------------------------------------------------------- schematic build ---
def build_sch():
    parts, labels, ncs = [], [], []
    embedded, seen = [], set()
    for ref, (lib_id, val, fp, units) in F.items():
        key = lib_id
        if key not in seen:
            seen.add(key)
            if key == "Lattice_Custom:ESP32-P4-MODULE":
                embedded.append(p4_symbol())
            else:
                embedded.append(flatten(key))
        pm = db[key]["pins"]
        for unit, (ix, iy) in units.items():
            iuid = uid("sym", ref, unit)
            topy = max((p["y"] for p in pm if p["unit"] in (0, unit)), default=0)
            parts.append(f'''  (symbol (lib_id "{lib_id}") (at {ix} {iy} 0) (unit {unit})
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)
    (uuid "{iuid}")
    (property "Reference" "{ref}" (at {ix} {iy - topy - 5.08} 0) (effects (font (size 1.27 1.27))))
    (property "Value" "{val}" (at {ix} {iy - topy - 2.54} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "{fp}" (at {ix} {iy} 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "" (at {ix} {iy} 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (instances (project "Lattice" (path "/{ROOT}" (reference "{ref}") (unit {unit}))))
  )''')
        # labels on every mapped pin
        netmap = NETS.get(ref, {})
        norm = {str(k): v for k, v in netmap.items()}
        nclist = set(NC.get(ref, []))
        for p in pm:
            u = p["unit"]
            target_units = units if u == 0 else ({u: units[u]} if u in units else {})
            for unit, (ix, iy) in target_units.items():
                px, py = ix + p["x"], iy - p["y"]
                if p["num"] in norm:
                    ang = LABEL_ANGLE[p["rot"]]
                    labels.append(f'  (global_label "{norm[p["num"]]}" (shape passive) (at {round(px,2)} {round(py,2)} {ang}) (fields_autoplaced yes) (effects (font (size 1.27 1.27))) (uuid "{uid("lbl",ref,unit,p["num"])}"))')
                elif p["num"] in nclist:
                    ncs.append(f'  (no_connect (at {round(px,2)} {round(py,2)}) (uuid "{uid("nc",ref,p["num"])}"))')
    # PWR_FLAG on +5V and GND
    if "power:PWR_FLAG" not in seen:
        embedded.append(flatten("power:PWR_FLAG"))
    pfpin = db["power:PWR_FLAG"]["pins"][0]
    for i, net in enumerate(["+5V", "GND"]):
        ix, iy = snap(40 + 30*i), snap(360)
        px, py = ix + pfpin["x"], iy - pfpin["y"]
        parts.append(f'''  (symbol (lib_id "power:PWR_FLAG") (at {ix} {iy} 0) (unit 1)
    (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no)
    (uuid "{uid("pf",net)}")
    (property "Reference" "#FLG{i+1:02d}" (at {ix} {iy-5} 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Value" "PWR_FLAG" (at {ix} {iy-3} 0) (effects (font (size 1.27 1.27))))
    (property "Footprint" "" (at {ix} {iy} 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (property "Datasheet" "" (at {ix} {iy} 0) (effects (font (size 1.27 1.27)) (hide yes)))
    (instances (project "Lattice" (path "/{ROOT}" (reference "#FLG{i+1:02d}") (unit 1))))
  )''')
        labels.append(f'  (global_label "{net}" (shape passive) (at {round(px,2)} {round(py,2)} {LABEL_ANGLE[pfpin["rot"]]}) (effects (font (size 1.27 1.27))) (uuid "{uid("pflbl",net)}"))')
    texts = [f'  (text "{t}" (exclude_from_sim no) (at {x} {y} 0) (effects (font (size 2 2)) (justify left bottom)) (uuid "{uid("txt",i)}"))'
             for i, (x, y, t) in enumerate(TEXTS)]
    lib_sym_txt = "\n  ".join(embedded)
    body = "\n".join(texts + ncs + labels + parts)
    return f'''(kicad_sch
  (version 20250114)
  (generator "eeschema")
  (generator_version "9.0")
  (uuid "{ROOT}")
  (paper "A2")
  (title_block
    (title "Lattice - logiknats-klassificerare (manniska/bil/djur)")
    (date "2026-08-04")
    (rev "A-utkast")
    (comment 1 "iCE40UP5K + APS6404 PSRAM + OV7670 + ESP32-P4-modul + microSD")
    (comment 2 "UTKAST: for granskning - routing ej paborjad, U1/J2 pinnkartor ar placeholders")
  )
  (lib_symbols
  {lib_sym_txt}
  )
{body}
  (sheet_instances (path "/" (page "1")))
  (embedded_fonts no)
)
'''

sch = build_sch()
open(f"{PRJ}/Lattice.kicad_sch", "w").write(sch)
print("schematic written:", len(sch), "bytes")

# ------------------------------------------------------------ project files ---
open(f"{PRJ}/Lattice.kicad_pro", "w").write(json.dumps({
  "board": {"design_settings": {}}, "boards": [], "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []},
  "meta": {"filename": "Lattice.kicad_pro", "version": 3},
  "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.2,
    "via_diameter": 0.6, "via_drill": 0.3, "bus_width": 12, "wire_width": 6,
    "diff_pair_gap": 0.25, "diff_pair_via_gap": 0.25, "diff_pair_width": 0.2,
    "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
    "pcb_color": "rgba(0, 0, 0, 0.000)", "schematic_color": "rgba(0, 0, 0, 0.000)"}]},
  "schematic": {"legacy_lib_dir": "", "legacy_lib_list": []},
  "sheets": [[ROOT, "Rootsheet"]], "text_variables": {}}, indent=2))
os.makedirs(f"{PRJ}/Lattice.pretty", exist_ok=True)
open(f"{PRJ}/fp-lib-table", "w").write(
 '(fp_lib_table\n  (version 7)\n  (lib (name "Lattice")(type "KiCad")(uri "${KIPRJMOD}/Lattice.pretty")(options "")(descr "projektlokala footprints"))\n)\n')
open(f"{PRJ}/sym-lib-table", "w").write(
 '(sym_lib_table\n  (version 7)\n  (lib (name "Lattice_Custom")(type "KiCad")(uri "${KIPRJMOD}/Lattice_Custom.kicad_sym")(options "")(descr "projektlokala symboler"))\n)\n')
open(f"{PRJ}/Lattice_Custom.kicad_sym", "w").write(
 '(kicad_symbol_lib (version 20241209) (generator "gen_lattice") (generator_version "9.0")\n  '
 + p4_symbol("ESP32-P4-MODULE") + "\n)\n")

# custom footprint: DIP-30 placeholder for P4 module -------------------------
pads = []
for n in range(1, 31):
    if n <= 15: x, y = -11.43, -17.78 + (n-1)*2.54
    else:       x, y = 11.43, 17.78 - (n-16)*2.54
    shape = "rect" if n == 1 else "circle"
    pads.append(f'  (pad "{n}" thru_hole {shape} (at {x} {y}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
pads_txt = "\n".join(pads)
open(f"{PRJ}/Lattice.pretty/ESP32-P4-Module_DIP30.kicad_mod", "w").write(f'''(footprint "ESP32-P4-Module_DIP30" (version 20221018) (generator "gen_lattice")
  (layer "F.Cu")
  (descr "Placeholder: ESP32-P4-modul/devkort pa tva 1x15-stiftlister, 2.54 mm, radavstand 22.86 mm. Byt mot vald moduls riktiga footprint.")
  (attr through_hole)
  (fp_text reference "REF**" (at 0 -21.6) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))
  (fp_text value "ESP32-P4-Module_DIP30" (at 0 21.6) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
  (fp_line (start -14 -20.3) (end 14 -20.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 14 -20.3) (end 14 20.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start 14 20.3) (end -14 20.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_line (start -14 20.3) (end -14 -20.3) (stroke (width 0.12) (type solid)) (layer "F.SilkS"))
  (fp_circle (center -13.2 -19.5) (end -12.7 -19.5) (stroke (width 0.2) (type solid)) (fill none) (layer "F.SilkS"))
  (fp_rect (start -14.25 -20.55) (end 14.25 20.55) (stroke (width 0.05) (type solid)) (fill none) (layer "F.CrtYd"))
{pads_txt}
)
''')
print("project files + custom footprint written")
