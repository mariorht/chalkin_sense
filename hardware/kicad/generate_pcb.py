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
    lib, name = fp_id.split(":", 1)
    if lib == "LoadCell":
        d = str(LOADCELL_PRETTY)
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
# --------------------------------------------------------------------------
def placement_plan():
    return {
        # --- USB / charging input (left edge) ---
        "J1": (6.0, 30.0, 270),      # USB-C, plug faces -X (outside)
        "C5": (16.0, 30.0, 90),      # VBUS decoupling
        "R4": (16.0, 22.0, 90),      # CC1 pulldown
        "R5": (16.0, 38.0, 90),      # CC2 pulldown
        "U2": (28.0, 30.0, 0),       # TP4056 charger
        "R3": (28.0, 18.0, 0),       # PROG set (2k -> 500mA)
        "R1": (18.0, 47.0, 90),      # CHRG LED current limit
        "D1": (24.0, 47.0, 0),       # CHRG LED
        "R2": (18.0, 53.0, 90),      # STDBY LED current limit
        "D2": (24.0, 53.0, 0),       # STDBY LED
        # --- battery + LDO ---
        "J2": (42.0, 8.0, 180),      # JST-PH battery
        "C6": (44.0, 20.0, 0),       # VBAT bulk
        "U3": (44.0, 33.0, 0),       # AP2112 LDO
        "C8": (52.0, 33.0, 90),      # +3.3V decoupling
        # --- load cell + analog filter + ADC ---
        "X1": (54.0, 53.0, 0),       # S-Beam connector, wires exit bottom
        "R6": (44.0, 44.0, 90),      # SIG+ series
        "R7": (44.0, 50.0, 90),      # SIG- series
        "C1": (40.0, 40.0, 90),      # differential 100nF
        "C2": (36.0, 44.0, 0),       # CM AIN0
        "C3": (36.0, 50.0, 0),       # CM AIN1
        "U4": (48.0, 27.0, 0),       # ADS1220
        "C4": (42.0, 18.0, 0),       # AVDD decoupling
        # --- MCU socket ---
        # x=57.5 keeps U1's courtyard clear of the H2 mounting hole at (86,4):
        # courtyard right edge = pos.x + 24.3 = 81.8 < 82.5 (H2 left edge)
        "U1": (57.5, 8.0, 0),        # ESP32-C3-DevKitM-1 socket
        "R9": (80.0, 52.0, 0),       # GPIO8 strapping pull-up
        "R10": (80.0, 57.0, 0),      # GPIO9 strapping pull-down
    }


# --------------------------------------------------------------------------
# Board construction
# --------------------------------------------------------------------------
def mm(v):
    return int(round(v * 1e6))


def add_board_outline(board):
    shape = pcbnew.PCB_SHAPE(board)
    shape.SetShape(pcbnew.SHAPE_T_RECT)
    shape.SetLayer(pcbnew.Edge_Cuts)
    shape.SetPosition(pcbnew.VECTOR2I(mm(0), mm(0)))
    shape.SetEnd(pcbnew.VECTOR2I(mm(BW), mm(BH)))
    board.Add(shape)


def add_mounting_holes(board):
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


def add_gnd_zones(board, netnodes, net):
    """Fill GND on both copper layers, keeping out of the routing channels."""
    gnd = netnodes["GND"]
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        zone = pcbnew.ZONE(board)
        zone.SetLayer(layer)
        zone.SetNet(net)
        zone.SetLocalClearance(int(0.3 * 1e6))
        zone.SetMinThickness(int(0.25 * 1e6))
        zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
        # board outline polygon (slightly inset so the zone hugs the edge)
        outline = [ (0.5, 0.5), (BW-0.5, 0.5), (BW-0.5, BH-0.5), (0.5, BH-0.5) ]
        lc = pcbnew.SHAPE_LINE_CHAIN()
        for px, py in outline:
            lc.Append(pcbnew.VECTOR2I(int(px * 1e6), int(py * 1e6)))
        lc.SetClosed(True)
        zone.AddPolygon(lc)
        board.Add(zone)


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

    add_board_outline(board)
    add_mounting_holes(board)
    nets = create_nets(board, netnodes)

    for ref, (x, y, rot) in plan.items():
        value, fp_id = comps[ref]
        place_component(board, ref, value, fp_id, x, y, rot)

    assign_nets(board, pinmap, nets)
    add_gnd_zones(board, netnodes, nets["GND"])

    pcbnew.SaveBoard(str(BOARD_PATH), board)
    print(f"saved {BOARD_PATH}: {len(plan)} footprints, {len(netnodes)} nets")


if __name__ == "__main__":
    main()
