#!/usr/bin/env python3
"""Build Lattice.kicad_pcb: footprints placed, nets assigned, no routing."""
import os, sys, importlib.util
import pcbnew

SCR = os.path.dirname(os.path.abspath(__file__))
PRJ = os.path.dirname(SCR)  # repo-roten (mappen ovanför tools/)
spec = importlib.util.spec_from_file_location("gen", SCR + "/gen_lattice.py")
gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)

PLACE = {  # ref: (bbox-center x, bbox-center y, rot)
 "U1": (128.2,115.2,90),
 "J1": (103.5,136.8,90), "U5": (110.5,131.8,0),
 "U2": (117.5,134,0), "U6": (124,134,0), "U7": (174,122,0),
 "C1": (110.6,138.6,0), "C2": (113.8,138.6,0), "C3": (117,138.6,0),
 "C4": (120.2,138.6,0), "C5": (123.4,138.6,0), "C6": (174,125.5,0),
 "R12": (110.6,141,0), "R13": (113.8,141,0), "R14": (117,141,0),
 "R15": (120.2,141,0), "R16": (123.4,141,0),
 "R7": (110,142.8,0), "C22": (113,142.8,0), "R1": (116,142.8,0), "R2": (119,142.8,0),
 "D1": (174,128.5,0), "R8": (174,131,0),
 "SW1": (113.5,147.5,0), "SW2": (151.5,138.5,0), "SW3": (150,146.5,0),
 "J4": (135,141.5,180),
 "C19": (144.7,136,90), "C20": (144.7,139,90),
 "J5": (177.5,136.5,0), "J6": (164.5,146,90),
 "J2": (161,105,90),
 "J7": (103.3,119,0),
 "H1": (103.7,103.7,0), "H2": (176.5,103.7,0), "H3": (103.7,146.3,0), "H4": (176.5,146.3,0),
 "X1": (152,111,0), "C21": (156,111,0), "R3": (159,111,0), "R4": (162,111,0),
 "R5": (165,111,0), "R6": (168,111,0), "R17": (171,111,0), "C17": (174,111,0), "C18": (177,111,0),
 "U3": (158,119,0),
 "C15": (150,117,90), "C16": (150,121,90),
 "D3": (174,115,0), "R10": (177,115,0), "D4": (174,118,0), "R11": (177,118,0),
 "C7": (151,126,0), "C8": (154,126,0), "C9": (157,126,0), "C10": (160,126,0),
 "C11": (163,126,0), "FB1": (166,126,0),
 "C12": (151,129,0), "C13": (154.2,129,0), "C14": (161.5,132,0), "U4": (167.5,132,0),
 "D2": (145,132,0), "R9": (148,132,0),
}

FPLIB = "/usr/share/kicad/footprints/%s.pretty"
try:
    board = pcbnew.CreateEmptyBoard()
except AttributeError:
    board = pcbnew.BOARD()

# nets
netnames = set()
allnets = dict(gen.NETS)
for ref, pads in gen.PCB_EXTRA.items():
    for p, n in pads.items(): netnames.add(n)
allnets.setdefault("U3", {})
for ref, pads in gen.NETS.items():
    for p, n in pads.items(): netnames.add(n)
nets = {}
for name in sorted(netnames):
    ni = pcbnew.NETINFO_ITEM(board, name)
    board.Add(ni)
    nets[name] = ni

hidden_extra = {"U3": {"30": "+1V2"}}

missing = []
for ref, (lib_id, val, fp_id, units) in gen.F.items():
    libname, fpname = fp_id.split(":")
    libdir = f"{PRJ}/Lattice.pretty" if libname == "Lattice" else FPLIB % libname
    fp = pcbnew.FootprintLoad(libdir, fpname)
    if fp is None:
        missing.append(fp_id); continue
    fp.SetReference(ref); fp.SetValue(val)
    x, y, rot = PLACE.get(ref, (188, 105 + 5*len(missing), 0))
    if ref not in PLACE: missing.append("no-place:" + ref)
    fp.SetPosition(pcbnew.VECTOR2I_MM(float(x), float(y)))
    fp.SetOrientationDegrees(rot)
    bb = fp.GetBoundingBox(False)
    cur = bb.GetCenter()
    fp.Move(pcbnew.VECTOR2I(pcbnew.FromMM(float(x)) - cur.x, pcbnew.FromMM(float(y)) - cur.y))
    padmap = {str(k): v for k, v in gen.NETS.get(ref, {}).items()}
    padmap.update(gen.PCB_EXTRA.get(ref, {}))
    padmap.update(hidden_extra.get(ref, {}))
    for pad in fp.Pads():
        n = pad.GetNumber()
        if n in padmap:
            pad.SetNet(nets[padmap[n]])
    board.Add(fp)

# board outline 70 x 50 mm
s = pcbnew.PCB_SHAPE(board)
s.SetShape(pcbnew.SHAPE_T_RECT)
s.SetStart(pcbnew.VECTOR2I_MM(100.0, 100.0))
s.SetEnd(pcbnew.VECTOR2I_MM(180.0, 150.0))
s.SetLayer(pcbnew.Edge_Cuts)
s.SetWidth(pcbnew.FromMM(0.1))
board.Add(s)

t = pcbnew.PCB_TEXT(board)
t.SetText("LATTICE rev A (utkast - ej routad)")
t.SetPosition(pcbnew.VECTOR2I_MM(106.5, 119.0))
t.SetTextAngleDegrees(90)
t.SetLayer(pcbnew.F_SilkS)
t.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(1.2), pcbnew.FromMM(1.2)))
board.Add(t)

pcbnew.SaveBoard(PRJ + "/Lattice.kicad_pcb", board)
print("board saved. footprints:", len(list(board.GetFootprints())), "nets:", len(nets))
if missing: print("MISSING:", missing)
