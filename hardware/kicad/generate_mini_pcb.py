#!/usr/bin/env python3
"""Generate the Chalkin Sense PCB (.kicad_pcb) programmatically.

Reads the netlist exported from the schematic (kicad-cli sch export netlist),
places every footprint on a 90x60mm board, assigns nets to the pads, draws
the board outline and fills GND copper zones on both layers.

Board plan (90 x 60 mm, origin bottom-left, USB-C protrudes off the left edge):
  - Left column   : J1 USB-C (plug faces outward), VBUS/CC passives, TP4056
                    charger with charge/standby LEDs.
  - Middle        : J2 battery + C6, U3 AP2112 LDO + C8 (+3.3V rail).
  - Lower-middle  : X1 load cell + analog filter (R6/R7, C1/C2/C3) -> U4 ADC.
  - Right         : U1 ESP32-C3-DevKitM-1 socket + R9/R10 strapping.
"""
import glob
import os
import re
import subprocess
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).parent
BOARD_PATH = HERE / "chalkin_sense" / "chalkin_sense.kicad_pcb"
SCH_PATH = HERE / "chalkin_sense" / "chalkin_sense.kicad_sch"
NETLIST_PATH = Path("/tmp/opencode/chalkin/netlist.net")

# board dimensions (mm)
BW, BH = 90.0, 60.0

KICAD_FP = Path("/usr/share/kicad/footprints")
LOADCELL_PRETTY = HERE / "chalkin_sense" / "LoadCell.pretty"

# --------------------------------------------------------------------------
# Netlist parsing (legacy KiCad .net format)
# --------------------------------------------------------------------------
def parse_netlist():
    """Return (comps{ref:(value,fp)}, pinmap{(ref,pin):net}, netnodes{net:[(ref,pin)]})."""
    data = NETLIST_PATH.read_text()
    comps = {}
    for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)', data):
        comps[m.group(1)] = (m.group(2), m.group(3))
    idx = data.index("(nets")
    netsec = data[idx:]
    end = netsec.rindex(")))")
    netsec = netsec[:end]
    pinmap, netnodes = {}, {}
    for nm in re.finditer(r'\(net \(code "(\d+)"\) \(name "([^"]+)"\)', netsec):
        name = nm.group(2)
        depth, i = 0, nm.start()
        while i < len(netsec):
            if netsec[i] == "(":
                depth += 1
            elif netsec[i] == ")":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        body = netsec[nm.start():i + 1]
        nodes = re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', body)
        netnodes.setdefault(name, []).extend(nodes)
        for r, p in nodes:
            pinmap[(r, p)] = name
    return comps, pinmap, netnodes


# --------------------------------------------------------------------------
# Footprint loading
# --------------------------------------------------------------------------
def find_lib_dir(name):
    cands = [KICAD_FP / name, KICAD_FP / f"{name}.pretty"]
    for c in cands:
        if c.is_dir():
            return str(c)
    for d in glob.glob(str(KICAD_FP / "*.pretty")):
        if Path(d).name == f"{name}.pretty":
            return d
    return None


FP_LIB_OF = {
    'R': 'Resistor_SMD', 'C': 'Capacitor_SMD', 'LED': 'LED_SMD',
    'J1': 'Connector_USB', 'J2': 'Connector_JST',
    'U1': 'RF_Module', 'U2': 'Package_SO', 'U3': 'Package_TO_SOT_SMD',
    'U4': 'Package_SO', 'X1': 'LoadCell',
}


def load_footprint(fp_id):
    """Load a fresh footprint instance each call.

    pcbnew's FootprintLoad builds a new footprint, so reusing a cached
    instance across placements would overwrite the reference/pads of every
    previously placed component that shares the same footprint library entry.
    """
    if ":" in fp_id:
        lib, name = fp_id.split(":", 1)
    else:
        lib, name = fp_id, fp_id
    if lib == "LoadCell":
        d = str(LOADCELL_PRETTY)
    elif lib == "LOGO_Chalkin":
        d = str(BOARD_PATH.parent)
    else:
        d = find_lib_dir(lib)
        if not d:
            raise SystemExit(f"library not found: {lib}")
    fp = pcbnew.FootprintLoad(d, name)
    if fp is None:
        raise SystemExit(f"footprint not found: {fp_id} ({d})")
    return fp


# --------------------------------------------------------------------------
# Placement plan (ref -> (x_mm, y_mm, rot_deg))
#
# Functional grouping (90 x 60 mm, USB-C protrudes off the left edge):
#   - Left   : J1 USB-C + VBUS/CC passives, TP4056 charger (U2) + LEDs.
#   - Center : J2 battery, U3 AP2112 LDO + C8 output decoupling.
#   - Lower  : X1 load cell + R6/R7 series + C1/C2/C3 filter -> U4 ADS1220,
#              C4 AVDD decoupling right next to U4 AVDD pins.
#   - Right  : U1 ESP32-C3-DevKitM-1 socket + R9/R10 strapping.
#
# Decoupling placement:
#   C5 (VBUS) right at J1 VBUS pins (x=10.04).
#   C6 (VBAT) right at U2 pin5 (VBAT) and near J2.
#   C8 (+3.3V) right at U3 pin5 (VOUT).
#   C4 (AVDD) right at U4 pins 9/12/13 (AVDD, right side).
#   C1/C2/C3 filter right at U4 AIN0/AIN1 and near X1.
# --------------------------------------------------------------------------
def placement_plan():
    return {
        # --- USB / charging input (left edge) ---
        "J1": (6.0, 30.0, 270),      # USB-C, plug faces -X (outside)
        "C1": (14.0, 28.0, 0),       # VBUS decoupling (was C5), right of J1 VBUS
        "R1": (14.0, 25.0, 90),      # CC1 pulldown (was R4) near J1 CC1
        "R2": (14.0, 35.0, 90),      # CC2 pulldown (was R5) near J1 CC2
        "U1": (28.0, 30.0, 0),       # TP4056 charger (was U2)
        "R7": (23.0, 34.0, 90),      # PROG set (was R3, 2k -> 500mA)
        "C5": (34.0, 31.0, 90),      # VBAT bulk (was C6) near U1 pin5
        "R3": (29.0, 23.5, 90),      # CHRG LED current limit (moved to left edge)
        "D1": (32.5, 6.0, 90),       # CHRG LED (moved to bottom-left edge)
        "R4": (24.0, 23.5, 90),      # STDBY LED current limit (moved to left edge)
        "D2": (27.5, 6.0, -90),      # STDBY LED (moved to bottom-left edge)
        # --- battery + LDO ---
        "J2": (40.5, 8.0, 0),       # JST-PH battery (bottom edge, horizontal)
        "U3": (44.0, 30.0, 0),       # AP2112 LDO
        "C6": (49.0, 31.0, 0),       # +3.3V decoupling (was C8) right at U3 pin5
        # --- load cell + analog filter + ADC ---
        "X1": (24.0, 53.0, 0),       # S-Beam borna 4P, esquina inf-izq
        "R5": (14.0, 48.0, 90),      # SIG+ series (was R6), X1 pin2 -> U2 AIN0
        "R6": (14.0, 53.0, 90),      # SIG- series (was R7), X1 pin4 -> U2 AIN1
        "C3": (14.0, 43.0, 90),      # differential (was C1) across AIN0/AIN1
        "C2": (12.0, 42.0, 0),       # CM AIN0 (was C2) -> GND
        "C4": (16.0, 42.0, 0),       # CM AIN1 (was C3) -> GND
        "U2": (36.0, 39.0, 0),       # ADS1220 (was U4)
        "C7": (42.5, 41.0, 0),       # +3.3V bulk (new 10uF) near U2 AVDD
        # --- MCU socket ---
        # x=53 keeps U4's courtyard (right edge pos.x+24.3=77.3) clear of the
        # H2 mounting hole at (86,4) and clear of C6/U3 (left, x<51).
        "U4": (53.0, 8.0, 0),        # ESP32-C3-DevKitM-1 socket (was U1)
        "R8": (84.0, 20.0, 0),       # GPIO8 strapping pull-up (was R9) near U4 pin25
        "R9": (84.0, 15.0, 0),       # GPIO9 strapping pull-down (was R10) near U4 pin26
    }


# --------------------------------------------------------------------------
# Board construction
# --------------------------------------------------------------------------
def mm(v):
    return int(round(v * 1e6))


def add_board_outline(board):
    """90x60mm outline with corners rounded concentrically with the mounting holes.

    Each corner arc is centred on its mounting hole (4,4)/(86,4)/(4,56)/(86,56)
    with radius 4 (the hole's distance to the nearest board edge), so the copper
    material around every hole is a uniform 4 - 1.6 = 2.4mm ring.
    """
    HX = 4.0  # hole x offset from left/right edges
    HY = 4.0  # hole y offset from bottom edge
    R = 4.0   # radius = distance from hole centre to nearest board edge

    def line(x1, y1, x2, y2):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        seg.SetWidth(mm(0.1))
        board.Add(seg)

    def arc(cx, cy, sx, sy, ex, ey):
        a = pcbnew.PCB_SHAPE(board)
        a.SetShape(pcbnew.SHAPE_T_ARC)
        a.SetLayer(pcbnew.Edge_Cuts)
        a.SetCenter(pcbnew.VECTOR2I(mm(cx), mm(cy)))
        a.SetStart(pcbnew.VECTOR2I(mm(sx), mm(sy)))
        a.SetEnd(pcbnew.VECTOR2I(mm(ex), mm(ey)))
        a.SetWidth(mm(0.1))
        board.Add(a)

    # straight edges between the corner arcs
    line(R, 0, BW - R, 0)            # bottom: (4,0)->(86,0)
    line(BW, R, BW, BH - R)          # right:  (90,4)->(90,56)
    line(BW - R, BH, R, BH)          # top:    (86,60)->(4,60)
    line(0, BH - R, 0, R)            # left:   (0,56)->(0,4)

    # corner arcs, concentric with the mounting holes
    arc(HX, HY, 0, HY, HX, 0)                         # bottom-left  c(4,4)  (0,4)->(4,0)
    arc(BW - HX, HY, BW - HX, 0, BW, HY)              # bottom-right c(86,4) (86,0)->(90,4)
    arc(BW - HX, BH - HY, BW, BH - HY, BW - HX, BH)   # top-right    c(86,56)(90,56)->(86,60)
    arc(HX, BH - HY, HX, BH, 0, BH - HY)              # top-left     c(4,56) (4,60)->(0,56)


def add_mounting_holes(board):
    # Corner mounting holes (3.2mm, M3) at the 4 corners of the 90x60 board.
    # U1 is placed at x=48 so its courtyard clears H2 at (86,4).
    for i, (x, y) in enumerate([(4, 4), (BW - 4, 4), (4, BH - 4), (BW - 4, BH - 4)], 1):
        fp = load_footprint("MountingHole:MountingHole_3.2mm_M3")
        fp.SetReference(f"H{i}")
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)
        fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        board.Add(fp)


def create_nets(board, netnodes):
    """Register every net on the board, return net-name -> NETINFO_ITEM."""
    created = {}
    for name in netnodes:
        net = pcbnew.NETINFO_ITEM(board, name)
        board.Add(net)
        created[name] = net
    return created


def place_component(board, ref, value, fp_id, x, y, rot):
    fp = load_footprint(fp_id)
    fp.SetReference(ref)
    fp.SetValue(value)
    fp.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
    fp.SetOrientationDegrees(rot)
    # hide reference text where it would overlap copper in dense areas
    if ref in ("C1", "R1", "R2", "C5", "R4", "U2", "U4", "C2", "C3", "C4"):
        fp.Reference().SetVisible(False)
    board.Add(fp)
    return fp


def assign_nets(board, pinmap, nets):
    for (ref, pin), net in pinmap.items():
        fp = board.FindFootprintByReference(ref)
        if fp is None:
            continue
        pad = fp.FindPadByNumber(pin)
        if pad is None:
            continue
        pad.SetNet(nets[net])
    # FreeRouting sometimes splits a net into "X_1" for one pad of a multi-pad
    # net (e.g. ESP32 5V pins 13/14). Force the trailing pads back onto the
    # base net so no short/no-connect is introduced.
    for f in board.GetFootprints():
        ref = f.GetReference()
        for p in f.Pads():
            n = p.GetNetname()
            if n.endswith("_1") and n[:-2] in nets:
                p.SetNet(nets[n[:-2]])


def add_gnd_zones(board, netnodes, net):
    """Fill GND on both copper layers, keeping out of the routing channels."""
    gnd = netnodes["GND"]
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(net)
        zone.SetLocalClearance(int(0.3 * 1e6))
        zone.SetMinThickness(int(0.25 * 1e6))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
        # board outline polygon (slightly inset so the zone hugs the edge)
        outline = [ (0.5, 0.5), (BW-0.5, 0.5), (BW-0.5, BH-0.5), (0.5, BH-0.5) ]
        lc = pcbnew.SHAPE_LINE_CHAIN()
        for px, py in outline:
            lc.Append(pcbnew.VECTOR2I(int(px * 1e6), int(py * 1e6)))
        lc.SetClosed(True)
        zone.AddPolygon(lc)
        board.Add(zone)


def configure_design_rules(board):
    """Set sane design rules so FreeRouting/DRC respect real clearances."""
    ds = board.GetDesignSettings()
    ds.m_MinClearance = int(0.2 * 1e6)
    ds.m_TrackMinWidth = int(0.25 * 1e6)
    ds.m_CopperEdgeClearance = int(0.5 * 1e6)
    ds.m_HoleClearance = int(0.25 * 1e6)
    ds.m_SolderMaskToCopperClearance = int(0.05 * 1e6)
    ds.m_SolderMaskMinWidth = int(0.1 * 1e6)
    # track width presets: 0.25 mm signal, 0.5 mm power
    ds.m_TrackWidthList.clear()
    ds.m_TrackWidthList.push_back(int(0.25 * 1e6))
    ds.m_TrackWidthList.push_back(int(0.5 * 1e6))
    # via sizes (0.6 mm / 0.3 mm drill)
    ds.m_ViasDimensionsList.clear()
    vd = pcbnew.VIA_DIMENSION()
    vd.m_Diameter = int(0.6 * 1e6)
    vd.m_Drill = int(0.3 * 1e6)
    ds.m_ViasDimensionsList.push_back(vd)
    # default netclass clearance/track width
    nc = board.GetAllNetClasses().get("Default")
    if nc is not None:
        nc.SetClearance(int(0.2 * 1e6))
        nc.SetTrackWidth(int(0.25 * 1e6))


def add_board_text(board):
    """Model + version silkscreen text (between X1 and the logo)."""
    texts = [
        ("CHALKIN SENSE", 58.5, 57.0, 1.6),
        ("www.chalkin.es", 54.5, 54.5, 0.9),
        ("REV 0.2", 53.0, 52.5, 1.3),
    ]
    for label, x, y, h in texts:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(label)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(int(h * 1e6), int(h * 1e6)))
        t.SetTextThickness(int(0.25 * 1e6))
        board.Add(t)


def add_pin_labels(board):
    """Silkscreen pin labels on X1 (load cell borna) and J2 (battery) so wiring
    is clear. X1 pins are at y=53 (pitch 5.08mm), labels sit below at y~49.
    J2 pins are at y=8 (pitch 2mm), labels sit above at y~12."""
    x1_labels = [
        ("+3.3V", 24.0, 46.5, 0.8),
        ("/SIG+", 29.08, 46.5, 0.8),
        ("GND", 34.16, 46.5, 0.8),
        ("/SIG-", 39.24, 46.5, 0.8),
    ]
    for label, x, y, h in x1_labels:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(label)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(int(h * 1e6), int(h * 1e6)))
        t.SetTextThickness(int(0.2 * 1e6))
        board.Add(t)
    j2_labels = [
        ("VBAT", 40.0, 4.5, 0.8, 0),
        ("GND", 43.5, 4.5, 0.8, 0),
    ]
    for label, x, y, h, rot in j2_labels:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(label)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(int(h * 1e6), int(h * 1e6)))
        t.SetTextThickness(int(0.2 * 1e6))
        t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
        board.Add(t)


def add_logo(board):
    """Re-place the user's logo footprint (added via KiCad GUI Place > Image).
    The footprint was exported from the board to LOGO_user.kicad_mod so it
    survives board regeneration."""
    fp_path = HERE / "chalkin_sense" / "LOGO_user.kicad_mod"
    if not fp_path.exists():
        return
    fp = pcbnew.FootprintLoad(str(HERE / "chalkin_sense" / "ChalkinLogo.pretty"), "LOGO")
    if fp is None:
        return
    fp.SetReference("LOGO1")
    fp.SetValue("")
    board.Add(fp)



def add_gnd_vias(board, gnd_net):
    """Stitching vias tying the F.Cu/B.Cu GND zones together around the board."""
    positions = [
        (20, 20), (40, 20), (60, 20),
        (20, 40), (50, 12),
        (12, 16), (12, 45), (46, 10), (30, 50), (78, 10), (74, 26),
    ]
    for x, y in positions:
        via = pcbnew.PCB_VIA(board)
        via.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        via.SetDrill(int(0.3 * 1e6))
        via.SetWidth(int(0.6 * 1e6))
        via.SetNet(gnd_net)
        via.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        board.Add(via)


def main():
    comps, pinmap, netnodes = parse_netlist()
    plan = placement_plan()

    board = pcbnew.LoadBoard(str(BOARD_PATH))
    board.DeleteAllFootprints()
    for z in list(board.Zones()):
        board.Remove(z)
    for a in list(board.GetDrawings()):
        if a.GetLayer() == pcbnew.Edge_Cuts:
            board.Remove(a)
    for tr in list(board.GetTracks()):
        board.Remove(tr)
    for t in list(board.GetDrawings()):
        if t.GetClass() == "PCB_TEXT" and t.GetLayerName() in ("F.Silkscreen", "B.Silkscreen"):
            board.Remove(t)

    configure_design_rules(board)
    add_board_outline(board)
    add_mounting_holes(board)
    nets = create_nets(board, netnodes)

    for ref, (x, y, rot) in plan.items():
        value, fp_id = comps[ref]
        place_component(board, ref, value, fp_id, x, y, rot)

    assign_nets(board, pinmap, nets)
    add_gnd_zones(board, netnodes, nets["GND"])
    add_gnd_vias(board, nets["GND"])
    add_board_text(board)
    add_pin_labels(board)
    add_logo(board)

    pcbnew.SaveBoard(str(BOARD_PATH), board)
    fix_reference_positions()
    print(f"saved {BOARD_PATH}: {len(plan)} footprints, {len(netnodes)} nets")


def fix_reference_positions():
    """Move reference silkscreen text out from under the component body so it
    stays readable after soldering. The PCB_FIELD API is unreliable for moving
    fields, so we edit the saved .kicad_pcb text directly."""
    moves = {
        # ref: (old_at, new_at) - (at X Y ROT) of the Reference property
        # user-moved reference text positions (moved in the KiCad GUI)
        "D2": ("0 -1.65 0", "2.5 0 0"),
        "J2": ("1 -2.9 0", "-3.5 0.5 0"),
        "X1": ("7.62 -6.32 0", "19 -0.5 0"),
    }
    txt = BOARD_PATH.read_text()
    for ref, (old, new) in moves.items():
        pattern = r'\(property "Reference" "' + ref + r'"[^\n]*\n\s*\(at ' + re.escape(old) + r'\)'
        n = re.subn(pattern, lambda m: m.group(0).replace(old, new), txt)
        txt = n[0]
    BOARD_PATH.write_text(txt)


if __name__ == "__main__":
    main()
