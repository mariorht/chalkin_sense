#!/usr/bin/env python3
"""Generate the Chalkin Sense Mini PCB (.kicad_pcb) programmatically.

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
BOARD_PATH = HERE / "chalkin_sense_mini" / "chalkin_sense_mini.kicad_pcb"
SCH_PATH = HERE / "chalkin_sense_mini" / "chalkin_sense_mini.kicad_sch"
NETLIST_PATH = Path("/tmp/mini_pcb_netlist.xml")

# board dimensions (mm)
BW, BH = 52.0, 40.0

KICAD_FP = Path("/usr/share/kicad/footprints")
MINIPRETTY = HERE / "chalkin_sense_mini" / "MiniPretty.pretty"

# --------------------------------------------------------------------------
# Netlist parsing (KiCad XML format from kicad-cli sch export netlist)
# --------------------------------------------------------------------------
def parse_netlist():
    """Return (comps{ref:(value,fp)}, pinmap{(ref,pin):net}, netnodes{net:[(ref,pin)]})."""
    import xml.etree.ElementTree as ET

    t = ET.parse(str(NETLIST_PATH))
    comps = {}
    for comp in t.getroot().iter("comp"):
        ref = comp.get("ref")
        value = comp.findtext("value") or ""
        fp = comp.findtext("footprint") or ""
        if ref and not ref.startswith("#"):
            comps[ref] = (value, fp)
    pinmap, netnodes = {}, {}
    for net in t.getroot().iter("net"):
        name = net.get("name")
        if not name or name.startswith("unconnected-"):
            continue
        name = name.lstrip("/")  # kicadxml prefixes local labels with "/"
        for node in net.iter("node"):
            r, p = node.get("ref"), node.get("pin")
            if not r or r.startswith("#"):
                continue
            pinmap[(r, p)] = name
            netnodes.setdefault(name, []).append((r, p))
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
    if lib == "MiniPretty":
        d = str(MINIPRETTY)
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
# Placement plan (ref -> (x_mm, y_mm, rot_deg)), 52 x 40 mm, origin bottom-left.
#
#   - Left edge : J1 USB-C (plug faces -X), U2 TP4056 + LEDs + CC/Rs.
#   - Bottom    : X1 load cell, J2 battery, SW1 power (cables exit -Y).
#   - Center    : U4 ADS1220 + filter, U3 LDO, Q1/Q2/D1 power.
#   - Right/top : U1 MINI-1 with antenna overhanging the top edge,
#                 strapping Rs + BOOT/EN buttons + decap around it.
# --------------------------------------------------------------------------
def placement_plan():
    return {
        # --- USB / charging input (left edge) ---
        "J1": (5.0, 19.0, 270),     # USB-C HRO, plug faces -X (outside)
        "R1": (8.5, 13.0, 90),      # CC1 pulldown near J1
        "R2": (8.5, 25.0, 90),      # CC2 pulldown near J1
        "C1": (9.5, 19.0, 0),       # VBUS decoupling at J1
        "U2": (13.5, 19.0, 0),      # TP4056 charger
        "R7": (13.5, 12.5, 0),      # PROG set (2k)
        "Q1": (13.0, 27.0, 0),      # power-path PMOS
        "D1": (17.0, 27.0, 0),      # power-path Schottky
        "D2": (21.0, 24.0, 0),      # CHRG LED
        "D3": (21.0, 32.0, 0),      # STDBY LED
        "R3": (17.0, 24.0, 90),     # CHRG LED current limit
        "R4": (17.0, 32.0, 90),     # STDBY LED current limit
        # --- battery + power switch + LDO (bottom) ---
        "J2": (26.0, 4.5, 0),       # JST-PH battery, cable exits -Y
        "C5": (19.0, 10.0, 0),      # VBAT bulk
        "Q2": (28.0, 8.0, 0),       # reverse-polarity PMOS
        "SW1": (38.0, 4.5, 0),      # power slide switch, bottom edge
        "U3": (36.0, 12.0, 0),      # AP2112 LDO
        "C3": (36.0, 16.0, 0),      # +3.3V bulk at VOUT
        # --- load cell + analog filter + ADC (bottom-left/center) ---
        "X1": (10.0, 4.5, 0),       # XH-4 load cell, cable exits -Y
        "R5": (12.0, 12.0, 90),     # SIG+ series
        "R6": (12.0, 16.0, 90),     # SIG- series
        "C2": (16.0, 14.0, 0),      # differential 100nF
        "C4": (14.0, 9.0, 0),       # CM 10nF AIN0
        "C3": (18.0, 9.0, 0),       # CM 10nF AIN1
        "U4": (20.0, 22.0, 0),      # ADS1220
        "C6": (26.0, 24.0, 0),      # AVDD decoupling
        "C7": (36.0, 16.0, 0),      # +3.3V bulk at LDO output
        "R8": (26.0, 28.0, 0),      # CS pull-up near U4
        # --- MCU + strapping (right/top) ---
        "U1": (39.5, 32.0, 0),      # MINI-1, antenna overhangs top edge
        "C8": (31.0, 34.0, 0),      # module 100nF at 3V3 pin
        "R9": (36.0, 18.0, 0),      # GPIO8 pull-up
        "R10": (40.0, 18.0, 0),     # BOOT pull-up
        "R11": (31.0, 30.0, 0),     # EN pull-up
        "C9": (31.0, 33.0, 0),      # EN 1uF
        "R12": (30.0, 24.0, 0),     # MISO pull-up
        "SW2": (37.0, 12.0, 0),     # BOOT button
        "SW3": (43.0, 12.0, 0),     # EN button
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
    # Corner mounting holes (2.5mm, M2.5) at the 4 corners of the 52x40 board.
    for i, (x, y) in enumerate([(4, 4), (BW - 4, 4), (4, BH - 4), (BW - 4, BH - 4)], 1):
        fp = load_footprint("MountingHole:MountingHole_2.5mm")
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
    if ref in ("U1", "U4", "J1", "J2", "X1", "SW1", "SW2", "SW3"):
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
    """Fill GND on both copper layers, keeping a notch for the antenna area
    (top edge, above U1: local antenna zone must stay copper-free)."""
    gnd = netnodes["GND"]
    # (x1,y1,x2,y2) rects; the antenna notch (32,37)-(47,39.5) is excluded
    rects = [
        (0.5, 0.5, BW - 0.5, 37.0),
        (0.5, 37.0, 32.0, BH - 0.5),
        (47.0, 37.0, BW - 0.5, BH - 0.5),
    ]
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        for x1, y1, x2, y2 in rects:
            zone = pcbnew.ZONE(board)
            zone.SetLayer(layer)
            zone.SetNet(net)
            zone.SetLocalClearance(int(0.3 * 1e6))
            zone.SetMinThickness(int(0.25 * 1e6))
            zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
            lc = pcbnew.SHAPE_LINE_CHAIN()
            for px, py in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
                lc.Append(pcbnew.VECTOR2I(int(px * 1e6), int(py * 1e6)))
            lc.SetClosed(True)
            zone.AddPolygon(lc)
            board.Add(zone)


# Antenna keepout: no tracks, vias or copper pour in the antenna overhang
# region (above U1, top edge). Pads/footprints stay allowed (module GND row
# solders normally just below this window).
ANT_KEEPOUT = (32.0, 37.0, 47.0, 39.5)


def add_antenna_keepout(board):
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetDoNotAllowTracks(True)
        zone.SetDoNotAllowVias(True)
        zone.SetDoNotAllowCopperPour(True)
        x1, y1, x2, y2 = ANT_KEEPOUT
        lc = pcbnew.SHAPE_LINE_CHAIN()
        for px, py in [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]:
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
    """Model + version silkscreen text (top-left corner, clear of parts)."""
    texts = [
        ("CHALKIN SENSE MINI", 8.0, 36.5, 1.4),
        ("REV 1.0", 8.0, 34.6, 1.0),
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
    """Silkscreen pin labels on X1 (load cell), J2 (battery) and buttons."""
    x1_labels = [
        ("+3.3V", 6.25, 10.0, 0.7),
        ("SIG+", 8.75, 10.0, 0.7),
        ("SIG-", 11.25, 10.0, 0.7),
        ("GND", 13.75, 10.0, 0.7),
    ]
    for label, x, y, h in x1_labels:
        t = pcbnew.PCB_TEXT(board)
        t.SetText(label)
        t.SetLayer(pcbnew.F_SilkS)
        t.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y)))
        t.SetTextSize(pcbnew.VECTOR2I(int(h * 1e6), int(h * 1e6)))
        t.SetTextThickness(int(0.2 * 1e6))
        t.SetTextAngle(pcbnew.EDA_ANGLE(0, pcbnew.DEGREES_T))
        board.Add(t)
    j2_labels = [
        ("VBAT", 25.0, 6.5, 0.7, 0),
        ("GND", 27.0, 6.5, 0.7, 0),
        ("BOOT", 37.0, 16.0, 0.7, 0),
        ("EN", 43.0, 16.0, 0.7, 0),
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
    """Stitching vias tying the F.Cu/B.Cu GND zones together."""
    positions = [
        (10, 32), (24, 32), (8, 24), (48, 14), (48, 24), (30, 6), (16, 32),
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
    # Collect everything first: removing zones invalidates the SWIG-backed
    # drawing/track lists, so materialize all removal lists before removing.
    kill_zones = list(board.Zones())
    kill_edge = [a for a in list(board.GetDrawings())
                 if a.GetLayer() == pcbnew.Edge_Cuts]
    kill_tracks = list(board.GetTracks())
    kill_silk = [t for t in list(board.GetDrawings())
                 if t.GetClass() == "PCB_TEXT"
                 and t.GetLayerName() in ("F.Silkscreen", "B.Silkscreen")]
    for z in kill_zones:
        board.Remove(z)
    for a in kill_edge:
        board.Remove(a)
    for tr in kill_tracks:
        board.Remove(tr)
    for t in kill_silk:
        try:
            board.Remove(t)
        except Exception:
            pass

    configure_design_rules(board)
    add_board_outline(board)
    add_mounting_holes(board)
    nets = create_nets(board, netnodes)

    for ref, (x, y, rot) in plan.items():
        value, fp_id = comps[ref]
        place_component(board, ref, value, fp_id, x, y, rot)

    assign_nets(board, pinmap, nets)
    add_gnd_zones(board, netnodes, nets["GND"])
    add_antenna_keepout(board)
    add_gnd_vias(board, nets["GND"])
    add_board_text(board)
    add_pin_labels(board)

    pcbnew.SaveBoard(str(BOARD_PATH), board)
    fix_reference_positions()
    print(f"saved {BOARD_PATH}: {len(plan)} footprints, {len(netnodes)} nets")


def fix_reference_positions():
    """Move reference silkscreen text out from under component bodies (edit
    the saved .kicad_pcb text directly). Empty for mini v1 (review renders)."""
    moves = {}
    txt = BOARD_PATH.read_text()
    for ref, (old, new) in moves.items():
        pattern = r'\(property "Reference" "' + ref + r'"[^\n]*\n\s*\(at ' + re.escape(old) + r'\)'
        n = re.subn(pattern, lambda m: m.group(0).replace(old, new), txt)
        txt = n[0]
    BOARD_PATH.write_text(txt)


if __name__ == "__main__":
    main()
