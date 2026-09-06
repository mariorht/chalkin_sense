#!/usr/bin/env python3
"""Generate the Chalkin Sense Mini schematic (.kicad_sch) programmatically.

Mini variant: ESP32-C3-MINI-1 soldered (no devkit), HRO USB-C, JST-PH
battery (horizontal), JST-XH load cell, BOOT/EN buttons, JLC assembled.
Reuses the placement/wiring machinery of generate_schematic.py.
"""
import re
import sys
import uuid
from importlib import util

SPEC = util.spec_from_file_location("exs", "extract_syms.py")
exs = util.module_from_spec(SPEC)
SPEC.loader.exec_module(exs)

MINIPARTS = "/home/mario/proyectos/chalkin_sense/hardware/kicad/chalkin_sense_mini/MiniParts.kicad_sym"

GRID = 1.27


def uid() -> str:
    return str(uuid.uuid4())


def snap(v: float) -> float:
    """Round a coordinate to the nearest KiCad connection grid (1.27mm)."""
    return round(round(v / GRID) * GRID, 4)


def load_custom(name: str) -> str:
    raise RuntimeError("no Custom lib in mini project; use load_miniparts")


def load_miniparts(name: str) -> str:
    """Extract a symbol block from MiniParts.kicad_sym by symbol name."""
    content = open(MINIPARTS).read()
    idx = content.find(f'  (symbol "{name}"')
    if idx < 0:
        raise KeyError(f"symbol {name} not in MiniParts")
    depth = 0
    i = idx
    while i < len(content):
        if content[i] == "(":
            depth += 1
        elif content[i] == ")":
            depth -= 1
            if depth == 0:
                return content[idx : i + 1].lstrip()
        i += 1
    raise KeyError(f"unterminated symbol {name}")


def make_hro_symbol() -> str:
    """Custom USB-C symbol for HRO TYPE-C-31-M-12: 16 signal pins (numbers
    match the footprint pads A1..B12) + S1 shield. Left: GND/VBUS, right:
    signals. Pin geometry on 2.54 grid, box 12.7 wide."""
    left = [("A1", "GND"), ("B1", "GND"), ("A12", "GND"), ("B12", "GND"),
            ("A4", "VBUS"), ("A9", "VBUS"), ("B4", "VBUS"), ("B9", "VBUS")]
    right = [("A5", "CC1"), ("B5", "CC2"), ("A6", "D+"), ("B6", "D+"),
             ("A7", "D-"), ("B7", "D-"), ("A8", "SBU1"), ("B8", "SBU2"),
             ("S1", "SHIELD")]
    top = 11.43
    lines = ['(symbol "USB_C_16P_HRO" (pin_names (offset 1.016)) (in_bom yes) (on_board yes)']
    for prop, val, y in [("Reference", "J", 16.51), ("Value", "USB_C_16P_HRO", -16.51),
                         ("Footprint", "", 0), ("Datasheet", "", 0),
                         ("Description", "USB-C 16P HRO TYPE-C-31-M-12", 0)]:
        hide = " (hide yes)" if prop in ("Footprint", "Datasheet", "Description") else ""
        lines.append(f'  (property "{prop}" "{val}" (at 0 {y} 0) (effects (font (size 1.27 1.27)){hide}))')
    lines.append('  (symbol "USB_C_16P_HRO_0_1"')
    lines.append('    (rectangle (start -6.35 13.97) (end 6.35 -13.97)'
                 ' (stroke (width 0.254) (type default)) (fill (type background)))')
    for idx, (num, name) in enumerate(left):
        y = top - idx * 2.54
        typ = "passive"
        lines.append(f'    (pin {typ} line (at -8.89 {y:.2f} 0) (length 2.54)'
                     f' (name "{name}" (effects (font (size 1.27 1.27))))'
                     f' (number "{num}" (effects (font (size 1.27 1.27)))))')
    for idx, (num, name) in enumerate(right):
        y = top - idx * 2.54
        typ = "passive" if name in ("SHIELD",) else ("passive" if name in ("GND", "VBUS") else "bidirectional")
        lines.append(f'    (pin {typ} line (at 8.89 {y:.2f} 180) (length 2.54)'
                     f' (name "{name}" (effects (font (size 1.27 1.27))))'
                     f' (number "{num}" (effects (font (size 1.27 1.27)))))')
    lines.append('  )')
    lines.append(')')
    return "\n".join(lines)


# --------------------------------------------------------------------------
# Library -> schematic lib_symbols format conversion
# --------------------------------------------------------------------------
PROP_ORDER = [
    "Reference", "Value", "Footprint", "Datasheet", "Description",
    "ki_keywords", "ki_description", "ki_fp_filters", "ki_locked",
]


def convert_lib_to_sch(block: str) -> str:
    """Convert a library-format symbol block into the format KiCad embeds in
    a .kicad_sch lib_symbols section.

    Differences:
      - header attributes moved inline: (symbol "Lib:Sym" (pin_names ...) ...)
      - (exclude_from_sim no) dropped (default)
      - properties get sequential (id N) and effects are flattened.
    """
    # --- split block into header attrs, properties, sub-symbols ---
    def find_block(content, start):
        depth = 0
        i = start
        while i < len(content):
            if content[i] == "(":
                depth += 1
            elif content[i] == ")":
                depth -= 1
                if depth == 0:
                    return i + 1
            i += 1
        return -1

    # header line: (symbol "name"
    m = re.match(r'\(symbol "([^"]+)"', block)
    name = m.group(1)
    rest = block[m.end():]
    # extract top-level items one by one until we hit a sub-symbol
    header_items = []   # (pin_names/pin_numbers/in_bom/on_board/exclude_from_sim)
    properties = []     # raw property blocks
    subsymbols = []     # raw sub-symbol blocks
    i = 0
    while i < len(rest):
        while i < len(rest) and rest[i] in " \n\t":
            i += 1
        if i >= len(rest):
            break
        if rest[i] != "(":
            i += 1
            continue
        end = find_block(rest, i)
        item = rest[i:end]
        i = end
        if item.startswith('(property "'):
            properties.append(item)
        elif item.startswith('(symbol "'):
            subsymbols.append(item)
        elif item.startswith("(exclude_from_sim"):
            # drop: default in schematic is "no"
            continue
        else:
            header_items.append(item)

    # order header items as KiCad does
    header_str = ""
    order = ["pin_numbers", "pin_names", "exclude_from_sim", "power", "in_bom", "on_board"]
    for o in order:
        for it in header_items:
            if it.startswith("(" + o):
                header_str += " " + it.replace("\n\t\t", " ").replace("\n", " ").strip()
    # collapse inner whitespace in header item text
    header_str = re.sub(r"\s+", " ", header_str)

    lines = [f'(symbol "{name}"{header_str}']
    # properties in canonical order with ids
    props = {}
    order2 = []
    for p in properties:
        pm = re.match(r'\(property "([^"]+)" "([^"]*)"', p)
        if not pm:
            continue
        pname = pm.group(1)
        props[pname] = p
        order2.append(pname)
    emitted = set()
    for idx, pname in enumerate(PROP_ORDER):
        if pname in props:
            lines.append(render_property_sch(props[pname], idx))
            emitted.add(pname)
    idx = len(PROP_ORDER)
    for pname in order2:
        if pname in emitted:
            continue
        lines.append(render_property_sch(props[pname], idx))
        idx += 1
    # sub-symbols
    for sub in subsymbols:
        for sl in sub.split("\n"):
            if sl.strip():
                lines.append(sl.replace("\t", "  ") if not sl.startswith("  ") else "  " + sl.strip())
    lines.append(")")
    return "\n".join(lines)


def render_property_sch(raw: str, idx: int) -> str:
    """Convert a library property block to schematic style with (id N)."""
    m = re.match(r'\(property "([^"]+)" "([^"]*)"\s*\(at ([\d.\-]+) ([\d.\-]+) (\d+)\)', raw)
    if not m:
        return raw
    pname, pval, px, py, prot = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
    hid = "(hide yes)" if "hide" in raw else ""
    return (f'  (property "{pname}" "{pval}" (id {idx}) (at {px} {py} {prot})\n'
            f"    (effects (font (size 1.27 1.27)) {hid.strip()})\n"
            f"  )")


# --------------------------------------------------------------------------
# Pin geometry helpers
# --------------------------------------------------------------------------
class Sym:
    """Parsed symbol: pin name AND number -> pin geometry."""

    def __init__(self, block: str):
        self.block = block
        self.name = re.search(r'\(symbol "([^"]+)"', block).group(1)
        self.pins = {}       # by name
        self.pin_by_num = {} # by number
        # scan complete (pin ...) blocks, robust to indentation and 1-line style
        i = 0
        while True:
            start = block.find("(pin ", i)
            if start < 0:
                break
            # skip the "(pin <type> <shape>" then find matching close paren
            depth = 0
            j = start
            while j < len(block):
                c = block[j]
                if c == "(":
                    depth += 1
                elif c == ")":
                    depth -= 1
                    if depth == 0:
                        break
                j += 1
            pblock = block[start : j + 1]
            i = j + 1
            typ = re.search(r'\(pin (\w+) (\w+)', pblock)
            at = re.search(r'\(at ([\d.\-]+) ([\d.\-]+) (\d+)\)', pblock)
            ln = re.search(r'\(length ([\d.\-]+)\)', pblock)
            nm = re.search(r'\(name "([^"]+)"', pblock)
            num = re.search(r'\(number "([^"]+)"', pblock)
            if not (typ and at and ln and nm):
                continue
            info = {
                "type": typ.group(1),
                "shape": typ.group(2),
                "x": float(at.group(1)),
                "y": float(at.group(2)),
                "rot": int(at.group(3)),
                "len": float(ln.group(1)),
                "num": num.group(1) if num else None,
                "name": nm.group(1),
            }
            self.pins[nm.group(1)] = info
            if info["num"]:
                self.pin_by_num[info["num"]] = info

    def pin(self, key: str):
        """Get pin info by name or by number."""
        if key in self.pins:
            return self.pins[key]
        if key in self.pin_by_num:
            return self.pin_by_num[key]
        return None


class Instance:
    def __init__(self, lib_id, sym: Sym, ref, value, x, y, rot=0, footprint="", extra_props=None):
        self.lib_id = lib_id
        self.sym = sym
        self.ref = ref
        self.value = value
        self.x = snap(x)
        self.y = snap(y)
        self.rot = rot  # 0/90/180/270
        self.footprint = footprint
        self.extra_props = extra_props or {}
        self.pin_uuids = {}
        self.ref_dy = self.extra_props.pop("REF_DY", 5.08)
        self.val_dy = self.extra_props.pop("VAL_DY", -5.08)
        self.ref_dx = self.extra_props.pop("REF_DX", 0)
        self.val_dx = self.extra_props.pop("VAL_DX", 0)
        self.stub_len = self.extra_props.pop("STUB", 2.54)

    def pin_abs(self, name: str):
        p = self.sym.pin(name)
        if p is None:
            return None
        # KiCad places lib_symbol pins with a Y flip relative to the raw
        # coordinates stored in the file (schematic Y points down).
        # Empirically verified placement matrix (inst rot r, local pin (lx,ly)):
        #   r=0:   (x+lx,  y-ly)      r=180: (x-lx,  y+ly)
        #   r=90:  (x-ly,  y-lx)      r=270: (x+ly,  y+lx)
        r = self.rot
        if r == 0:
            ax, ay = p["x"], -p["y"]
            arot = p["rot"]
        elif r == 90:
            ax, ay = -p["y"], -p["x"]
            arot = (p["rot"] + 90) % 360
        elif r == 180:
            ax, ay = -p["x"], p["y"]
            arot = (p["rot"] + 180) % 360
        elif r == 270:
            ax, ay = p["y"], p["x"]
            arot = (p["rot"] + 270) % 360
        return (self.x + ax, self.y + ay, arot, p["type"], p["len"])

    def pin_abs_num(self, num: str):
        p = self.sym.pin_by_num.get(num)
        if p is None:
            return None
        r = self.rot
        if r == 0:
            ax, ay = p["x"], -p["y"]
            arot = p["rot"]
        elif r == 90:
            ax, ay = -p["y"], -p["x"]
            arot = (p["rot"] + 90) % 360
        elif r == 180:
            ax, ay = -p["x"], p["y"]
            arot = (p["rot"] + 180) % 360
        elif r == 270:
            ax, ay = p["y"], p["x"]
            arot = (p["rot"] + 270) % 360
        return (self.x + ax, self.y + ay, arot, p["type"], p["len"])


# --------------------------------------------------------------------------
# Symbol registry
# --------------------------------------------------------------------------
SYM_DEFS = {
    "ADS1220": ("Analog_ADC:ADS1220xPW", "Analog_ADC:ADS1220xPW"),
    "TP4056": ("Battery_Management:TP4056-42-ESOP8", "Battery_Management:TP4056-42-ESOP8"),
    "AP2112": ("Regulator_Linear:AP2112K-3.3", "Regulator_Linear:AP2112K-3.3"),
    "Q_PMOS": ("Transistor_FET:Q_PMOS_GSD", "Transistor_FET:Q_PMOS_GSD"),
    "D_SCHOTTKY": ("Device:D_Schottky", "Device:D_Schottky"),
    "USB_HRO": ("MiniParts:USB_C_16P_HRO", "MiniParts:USB_C_16P_HRO"),
    "MINI1": ("MiniParts:ESP32-C3-MINI-1-N4", "MiniParts:ESP32-C3-MINI-1-N4"),
    "JST_PH": ("MiniParts:WAFER-PH2.0-2PWB", "MiniParts:WAFER-PH2.0-2PWB"),
    "JST_XH": ("MiniParts:BX-XH2.54-4PWT", "MiniParts:BX-XH2.54-4PWT"),
    "TACT": ("MiniParts:TS-1187A-B-A-B", "MiniParts:TS-1187A-B-A-B"),
    "SW_MSK": ("MiniParts:MSK12C02", "MiniParts:MSK12C02"),
    "R": ("Device:R", "Device:R"),
    "C": ("Device:C", "Device:C"),
    "LED": ("Device:LED", "Device:LED"),
    "PWR_5V": ("power:+5V", "power:+5V"),
    "PWR_3V3": ("power:+3.3V", "power:+3.3V"),
    "PWR_GND": ("power:GND", "power:GND"),
    "PWR_FLAG": ("power:PWR_FLAG", "power:PWR_FLAG"),
}


def build_registry():
    reg = {}
    blocks = {}
    for key, (lib_id, _) in SYM_DEFS.items():
        lib, symname = lib_id.split(":", 1)
        if lib == "MiniParts":
            if symname == "USB_C_16P_HRO":
                block = make_hro_symbol()
            else:
                block = load_miniparts(symname)
        else:
            block = exs.get(f"{lib}:{symname}")
        # lib_symbols top-level name must carry the library prefix
        block = re.sub(r'\(symbol "([^"]+)"', f'(symbol "{lib_id}"', block, count=1)
        blocks[key] = block
        reg[key] = Sym(block)
    return reg, blocks


# --------------------------------------------------------------------------
# Schematic writer
# --------------------------------------------------------------------------
class Schematic:
    def __init__(self):
        self.instances = []
        self.labels = []
        self.wires = []
        self.no_connects = []
        self.texts = []
        self.rects = []
        self.lib_symbol_blocks = []
        self.route_labels = set()

    def rect(self, x1, y1, x2, y2, r, g, b):
        """Section frame (drawn behind everything)."""
        self.rects.append((x1, y1, x2, y2, r, g, b, uid()))

    def add_instance(self, inst: Instance):
        self.instances.append(inst)

    def label(self, text, x, y, rot=0, size=1.27):
        self.labels.append((text, snap(x), snap(y), rot, size, uid()))

    def wire(self, x1, y1, x2, y2):
        if (snap(x1), snap(y1)) == (snap(x2), snap(y2)):
            return
        import math
        if math.hypot(snap(x1) - snap(x2), snap(y1) - snap(y2)) < 0.05:
            return
        self.wires.append((snap(x1), snap(y1), snap(x2), snap(y2), uid()))

    def noconnect(self, x, y):
        self.no_connects.append((snap(x), snap(y), uid()))

    def text(self, txt, x, y, size=1.27):
        self.texts.append((txt, snap(x), snap(y), size, uid()))

    # -- connection helpers ------------------------------------------------
    def connect_all(self, inst: Instance, pin_name: str, net: str):
        """Connect every pin of `inst` whose name is `pin_name` to `net`."""
        for pnum, p in inst.sym.pin_by_num.items():
            if p.get("name") == pin_name:
                self.connect_by_num(inst, pnum, net)

    def connect_by_num(self, inst: Instance, pin_num: str, net: str):
        """Draw a stub wire from the pin given by its number."""
        p = inst.sym.pin_by_num.get(pin_num)
        if p is None:
            return
        pa = inst.pin_abs_num(pin_num)
        if pa is None:
            return
        x, y, rot, ptype, plen = pa
        L = inst.stub_len
        if rot == 0:
            dx, dy, lrot = -L, 0.0, 0
        elif rot == 180:
            dx, dy, lrot = L, 0.0, 0
        elif rot == 90:
            dx, dy, lrot = 0.0, L, 90
        elif rot == 270:
            dx, dy, lrot = 0.0, -L, 90
        else:
            dx, dy, lrot = 0.0, 0.0, 0
        self.wire(x, y, x + dx, y + dy)
        self.label(net, x + dx, y + dy, lrot)

    def connect(self, inst: Instance, pin_name: str, net: str):
        """Draw a stub wire from the pin and place a netlabel at its end."""
        pa = inst.pin_abs(pin_name)
        if pa is None:
            return
        x, y, rot, ptype, plen = pa
        # stub direction: outward from pin, based on pin rotation
        L = inst.stub_len
        if rot == 0:
            dx, dy, lrot = -L, 0.0, 0
        elif rot == 180:
            dx, dy, lrot = L, 0.0, 0
        elif rot == 90:
            dx, dy, lrot = 0.0, L, 90
        elif rot == 270:
            dx, dy, lrot = 0.0, -L, 90
        else:
            dx, dy, lrot = 0.0, 0.0, 0
        self.wire(x, y, x + dx, y + dy)
        self.label(net, x + dx, y + dy, lrot)

    def power(self, inst: Instance, pin_name: str, pwr_key: str):
        """Place a power symbol directly on a power pin (connects by name)."""
        pa = inst.pin_abs(pin_name)
        if pa is None:
            return
        x, y, rot, ptype, plen = pa
        # power symbol rotated to match pin orientation (body points inward)
        prow = {0: 180, 180: 0, 90: 270, 270: 90}.get(rot, 0)
        self._place_power(pwr_key, x, y, prow)

    def _place_power(self, pwr_key: str, x, y, rot):
        lib_id = SYM_DEFS[pwr_key][0]
        symname = lib_id.split(":", 1)[1]
        inst = Instance(
            lib_id,
            None,
            f"#PWR{len(self.instances)+1:02d}",
            symname,
            x, y, rot,
        )
        inst.sym = reg[pwr_key]
        self.instances.append(inst)

    def power_at(self, pwr_key: str, net: str):
        """Place a power flag at the anchor of an existing netlabel of `net`.

        The flag pin sits exactly on the wire endpoint that already carries
        the netlabel, so the flag joins the net physically.
        """
        for text, x, y, rot, size, luuid in self.labels:
            if text == net and (snap(x), snap(y)) not in self.route_labels:
                self._place_power(pwr_key, x, y, 0)
                return
        x = snap(250.0)
        y = snap(280.0)
        self.wire(x, y, x, snap(y - 2.54))
        self._place_power(pwr_key, x, y, 0)

    def power_flag(self, net: str, x, y):
        """Drive `net` with a PWR_FLAG (power output) so ERC sees a source.

        The flag sits at the dedicated (x, y) corner with its own stub wire
        and netlabel, so it joins the net by name without ever overlapping a
        routed wire or another power symbol.
        """
        x, y = snap(x), snap(y)
        self.wire(x, y, x, snap(y - 2.54))
        self.label(net, x, snap(y - 2.54), 0)
        self._place_power("PWR_FLAG", x, y, 0)

    # -- rendering ---------------------------------------------------------
    def route(self, inst_a, pin_a, inst_b, pin_b, net=None):
        """Connect two pins with real wires.

        Draws a dogleg stub A -> horizontal -> vertical -> stub B.  The long
        horizontal leg runs at A's pin row and the vertical leg drops on B's
        stub column, so the routing never threads through the dense pin
        columns of A's own symbol.  KiCad 9 only treats a wire as a valid net
        when it carries a junction (a netlabel, a pin or another wire); a
        bare pin-to-pin wire is ignored by the connectivity engine, so a
        netlabel is placed on the dogleg when `net` is given.  The label sits
        at the midpoint of the horizontal segment, in open space between the
        two symbols.
        """
        x1, y1, r1, _, _ = inst_a.pin_abs(pin_a)
        x2, y2, r2, _, _ = inst_b.pin_abs(pin_b)
        d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}
        dx1, dy1 = d.get(r1, (-1, 0))
        dx2, dy2 = d.get(r2, (1, 0))
        ex1, ey1 = snap(x1 + dx1 * 2.54), snap(y1 + dy1 * 2.54)
        ex2, ey2 = snap(x2 + dx2 * 2.54), snap(y2 + dy2 * 2.54)
        self.wire(x1, y1, ex1, ey1)
        if (ex1, ey1) != (ex2, ey1):
            self.wire(ex1, ey1, ex2, ey1)
        if (ex2, ey1) != (ex2, y2):
            # vertical drop ends on B's pin row so a stub that points back
            # towards A never overlaps the drop (no double-drawn line)
            self.wire(ex2, ey1, ex2, y2)
        if (ex2, y2) != (x2, y2):
            self.wire(ex2, y2, x2, y2)
        if net:
            # label at the middle of the horizontal leg -> valid net + docs
            self.label(net, snap((ex1 + ex2) / 2), ey1, 0)
            self.route_labels.add((snap((ex1 + ex2) / 2), ey1))

    def tee(self, inst_a, pin_a, inst_b, pin_b, inst_c, pin_c):
        """Join three pins of the same net with wires (T junction)."""
        self.route(inst_a, pin_a, inst_b, pin_b)
        xa, ya, ra, _, _ = inst_a.pin_abs(pin_a)
        xb, yb, rb, _, _ = inst_b.pin_abs(pin_b)
        d = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}
        # route C to the midpoint of the A<->B wire
        mx, my = snap((xa + xb) / 2), snap((ya + yb) / 2)
        xc, yc, rc, _, _ = inst_c.pin_abs(pin_c)
        dcx, dcy = d.get(rc, (1, 0))
        exc, eyc = snap(xc + dcx * 2.54), snap(yc + dcy * 2.54)
        self.wire(xc, yc, exc, eyc)
        self.wire(exc, eyc, mx, eyc)
        self.wire(mx, eyc, mx, my)

    def render_instances(self):
        lines = []
        for inst in self.instances:
            lines.append(f'  (symbol (lib_id "{inst.lib_id}") (at {inst.x} {inst.y} {inst.rot}) (unit 1)')
            lines.append("    (in_bom yes) (on_board yes)")
            lines.append(f"    (uuid {uid()})")
            ref_id = 0
            lines.append(f'    (property "Reference" "{inst.ref}" (id 0) (at {inst.x + inst.ref_dx} {inst.y + inst.ref_dy} 0)')
            lines.append("      (effects (font (size 1.27 1.27)))")
            lines.append("    )")
            lines.append(f'    (property "Value" "{inst.value}" (id 1) (at {inst.x + inst.val_dx} {inst.y + inst.val_dy} 0)')
            lines.append("      (effects (font (size 1.27 1.27)))")
            lines.append("    )")
            if inst.footprint:
                lines.append(f'    (property "Footprint" "{inst.footprint}" (id 2) (at {inst.x} {inst.y} 0)')
                lines.append("      (effects (font (size 1.27 1.27)) (hide yes))")
                lines.append("    )")
            else:
                lines.append(f'    (property "Footprint" "" (id 2) (at {inst.x} {inst.y} 0))')
            lines.append(f'    (property "Datasheet" "" (id 3) (at {inst.x} {inst.y} 0)')
            lines.append("      (effects (font (size 1.27 1.27)) (hide yes))")
            lines.append("    )")
            if "LCSC" in inst.extra_props:
                lines.append(f'    (property "LCSC" "{inst.extra_props["LCSC"]}" (id 4) (at {inst.x} {inst.y} 0)')
                lines.append("      (effects (font (size 1.27 1.27)) (hide yes))")
                lines.append("    )")
            # pin uuids (unique per pin number)
            if inst.sym is not None:
                for pnum in sorted(inst.sym.pin_by_num):
                    lines.append(f'    (pin "{pnum}" (uuid {uid()}))')
            lines.append("  )")
        return "\n".join(lines)

    def render(self):
        parts = []
        parts.append('(kicad_sch (version 20231120) (generator eeschema)')
        parts.append(f'  (uuid {uid()})')
        parts.append('  (paper "A3")')
        parts.append('  (title_block')
        parts.append('    (title "Chalkin Sense Mini - Dinamometro BLE")')
        parts.append('    (date "2026-09-06")')
        parts.append('    (rev "1.0")')
        parts.append('    (company "Chalkin Sense (open source)")')
        parts.append('  )')
        # lib_symbols
        parts.append('  (lib_symbols')
        for block in self.lib_symbol_blocks:
            for line in block.split("\n"):
                parts.append(f"    {line}" if not line.startswith("    ") else f"  {line}")
        parts.append('  )')
        # section frames (background)
        parts.append('')
        for x1, y1, x2, y2, r, g, b, ruuid in self.rects:
            parts.append(f'  (rectangle (start {x1} {y1}) (end {x2} {y2})')
            parts.append(f'    (stroke (width 0.3) (type default) (color {r} {g} {b} 255))')
            parts.append('    (fill (type none))')
            parts.append(f'    (uuid {ruuid})')
            parts.append('  )')
        # instances
        parts.append('')
        for line in self.render_instances().split("\n"):
            parts.append("  " + line.strip() if line else "")
        # wires
        parts.append('')
        for x1, y1, x2, y2, wuid in self.wires:
            parts.append(f'  (wire (pts (xy {x1} {y1}) (xy {x2} {y2}))')
            parts.append('    (stroke (width 0) (type solid) (color 0 0 0 0))')
            parts.append(f'    (uuid {wuid})')
            parts.append('  )')
        # labels
        parts.append('')
        for text, x, y, rot, size, luuid in self.labels:
            parts.append(f'  (label "{text}" (at {x} {y} {rot})')
            parts.append(f'    (effects (font (size {size} {size})) (justify left bottom))')
            parts.append(f'    (uuid {luuid})')
            parts.append('  )')
        # no_connect
        parts.append('')
        for x, y, nuuid in self.no_connects:
            parts.append(f'  (no_connect (at {x} {y}) (uuid {nuuid}))')
        # text
        parts.append('')
        for txt, x, y, size, tuuid in self.texts:
            parts.append(f'  (text "{txt}" (at {x} {y} 0)')
            parts.append(f'    (effects (font (size {size} {size})))')
            parts.append(f'    (uuid {tuuid})')
            parts.append('  )')
        parts.append('')
        parts.append(')')
        return "\n".join(parts)


# --------------------------------------------------------------------------
# Build - Chalkin Sense Mini
# --------------------------------------------------------------------------
# Layout concept (two horizontal signal-flow bands, A3):
#
#   TOP band (power, left->right):
#     J1 USB-C HRO -> C1/R1/R2 (VBUS, CC1, CC2) -> Q1/D3 power path ->
#     U2 TP4056 (charger) with D1/D2 LEDs and R3 PROG -> VBAT rail
#     (J2 battery PH + C2) -> SW1 -> VBAT_SW -> U3 AP2112 LDO -> +3.3V (C3)
#
#   BOTTOM band (analog + MCU, left->right):
#     X1 load cell (XH-4) -> R6/R7 series + C4 diff + C5/C6 CM filter ->
#     U4 ADS1220 (SPI) -> U1 ESP32-C3-MINI-1
#     (R8/R9 strapping PU, SW_BOOT/SW_EN buttons, EN RC, CS/MISO PU, decap)
#
# LCSC numbers go in the LCSC property (id 4) for the JLC assembly BOM.
# Stock = user JLC inventory, except BUY: MINI-1, HRO, PH, XH-4, tacts,
# MSK12C02, AO3401A (basic), B5819W (basic).

FP_MINI1 = "MiniPretty:WIFIM-SMD_ESP32-C3-MINI-1"
FP_HRO = "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12"
FP_PH = "MiniPretty:CONN-SMD_2P-P2.00_XUNPU_WAFER-PH2.0-2PWB"
FP_XH = "MiniPretty:CONN-SMD_4P-P2.50_BX-XH2.54-4PWT"
FP_TACT = "MiniPretty:SW-SMD_4P-L5.1-W5.1-P3.70-LS6.5-TL_H1.5"
FP_MSK = "MiniPretty:SW-SMD_MSK12C02"
FP_0805_R = "Resistor_SMD:R_0805_2012Metric"
FP_0805_C = "Capacitor_SMD:C_0805_2012Metric"
FP_01005_C = "Capacitor_SMD:C_01005_0402Metric"
FP_LED = "LED_SMD:LED_0805_2012Metric"
FP_ESOP8 = "Package_SO:HTSOP-8-1EP_3.9x4.9mm_P1.27mm_EP2.4x3.2mm"
FP_TSSOP16 = "Package_SO:TSSOP-16_4.4x5mm_P0.65mm"
FP_SOT235 = "Package_TO_SOT_SMD:SOT-23-5"
FP_SOT23 = "Package_TO_SOT_SMD:SOT-23"
FP_SOD123 = "Diode_SMD:D_SOD-123"

reg, blocks = build_registry()
sch = Schematic()
sch.lib_symbol_blocks = [convert_lib_to_sch(b) for b in blocks.values()]

# sanity: MINI-1 symbol must expose the pins we need
_m1 = reg["MINI1"]
assert _m1.pin("26") and _m1.pin("27"), "MINI-1 symbol lacks USB pins"
_gndpins = [n for n, p in _m1.pin_by_num.items() if p["name"] == "GND"]
assert len(_gndpins) == 22, f"MINI-1 GND pins: {len(_gndpins)} (want 22)"


def R(ref, value, x, y, rot, fp, lcsc):
    inst = Instance("Device:R", reg["R"], ref, value, x, y, rot, fp,
                    {"LCSC": lcsc})
    sch.add_instance(inst)
    return inst


def C(ref, value, x, y, rot, fp, lcsc):
    inst = Instance("Device:C", reg["C"], ref, value, x, y, rot, fp,
                    {"LCSC": lcsc})
    sch.add_instance(inst)
    return inst


# ================= BLOCK A - USB-C POWER INPUT =================
j1 = Instance("MiniParts:USB_C_16P_HRO", reg["USB_HRO"], "J1", "USB_C_16P_HRO",
              40, 70, 0, FP_HRO, {"LCSC": "C165948", "REF_DY": 26, "VAL_DY": -19})
sch.add_instance(j1)
for vbus in ["A4", "A9", "B4", "B9"]:
    sch.connect_by_num(j1, vbus, "+5V")
for gnd in ["A1", "B1", "A12", "B12"]:
    sch.connect_by_num(j1, gnd, "GND")
sch.connect_by_num(j1, "S1", "GND")  # shield (all 4 S1 pads share the number)
r_cc1 = R("R1", "5.1k", 80, 59.76, 90, FP_0805_R, "C27834")
r_cc1.ref_dy = 6
r_cc1.val_dy = -11
sch.route(j1, "A5", r_cc1, "1", "CC1")
sch.connect(r_cc1, "2", "GND")
r_cc2 = R("R2", "5.1k", 90, 62.30, 90, FP_0805_R, "C27834")
sch.route(j1, "B5", r_cc2, "1", "CC2")
sch.connect(r_cc2, "2", "GND")
c_vbus = C("C1", "1uF", 70, 52, 90, FP_0805_C, "C28323")
c_vbus.ref_dy = 14
sch.connect(c_vbus, "1", "+5V")
sch.connect(c_vbus, "2", "GND")
sch.connect_by_num(j1, "A6", "USB_D+")
sch.connect_by_num(j1, "B6", "USB_D+")
sch.connect_by_num(j1, "A7", "USB_D-")
sch.connect_by_num(j1, "B7", "USB_D-")
for nc in ["A8", "B8"]:
    pa = j1.pin_abs_num(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])

# ================= BLOCK A2 - USB POWER PATH (Q1/D3) =================
# Same proven topology as rev0.4: D3 feeds USB into Q1 source; Q1 gate on
# +5V keeps the channel off (no backfeed to USB); body diode powers /VBAT
# from USB when the battery is dead or missing.
q1 = Instance("Transistor_FET:Q_PMOS_GSD", reg["Q_PMOS"], "Q1", "AO3401A",
              40, 100, 0, FP_SOT23, {"LCSC": "C15127", "REF_DY": 12, "VAL_DY": -15})
sch.add_instance(q1)
d3 = Instance("Device:D_Schottky", reg["D_SCHOTTKY"], "D3", "B5819W",
              70, 100, 0, FP_SOD123, {"LCSC": "C8598", "REF_DY": 7, "VAL_DY": -7})
sch.add_instance(d3)
sch.connect(q1, "G", "+5V")
sch.connect(q1, "S", "USB_PWR")
sch.connect(q1, "D", "VBAT")
sch.connect(d3, "A", "+5V")
sch.connect(d3, "K", "USB_PWR")

# ================= BLOCK B - TP4056 CHARGER =================
u2 = Instance("Battery_Management:TP4056-42-ESOP8", reg["TP4056"], "U2",
              "TP4056", 165, 70, 0, FP_ESOP8, {"LCSC": "C725790"})
sch.add_instance(u2)
sch.connect(u2, "V_{CC}", "+5V")
sch.connect(u2, "GND", "GND")
sch.connect(u2, "CE", "+5V")
sch.connect(u2, "TEMP", "+5V")  # disable NTC sensing
sch.connect(u2, "EPAD", "GND")
r_prog = R("R3", "2k", 195, 78, 0, FP_0805_R, "C17604")
sch.connect(u2, "PROG", "PROG")
sch.connect(r_prog, "1", "PROG")
sch.connect(r_prog, "2", "GND")
led_c = Instance("Device:LED", reg["LED"], "D1", "LED (CHRG)", 120, 70, 180,
                 FP_LED, {"LCSC": "C98222"})
sch.add_instance(led_c)
sch.route(u2, "~{CHRG}", led_c, "K", "CHRG")
r_ledc = R("R4", "1k", 90, 70, 90, FP_0805_R, "C17513")
sch.route(led_c, "A", r_ledc, "2", "CHRG_ANODE")
sch.connect(r_ledc, "1", "+5V")
led_s = Instance("Device:LED", reg["LED"], "D2", "LED (STDBY)", 120, 85, 180,
                 FP_LED, {"LCSC": "C94868"})
sch.add_instance(led_s)
sch.route(u2, "~{STDBY}", led_s, "K", "STDBY")
r_leds = R("R5", "1k", 90, 85, 90, FP_0805_R, "C17513")
sch.route(led_s, "A", r_leds, "2", "STDBY_ANODE")
sch.connect(r_leds, "1", "+5V")

# ================= BLOCK C - BATTERY + SWITCH + LDO =================
j2 = Instance("MiniParts:WAFER-PH2.0-2PWB", reg["JST_PH"], "J2",
              "Battery JST-PH", 225, 70, 0, FP_PH, {"LCSC": "C3029440"})
sch.add_instance(j2)
sch.connect(u2, "BAT", "VBAT")
sch.connect(j2, "1", "VBAT")
sch.connect(j2, "2", "GND")
for nc in ["3", "4"]:  # mechanical pads
    pa = j2.pin_abs_num(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])
c_vbat = C("C2", "10uF", 260, 55, 0, FP_0805_C, "C440198")
sch.connect(c_vbat, "1", "VBAT")
sch.connect(c_vbat, "2", "GND")
sw1 = Instance("MiniParts:MSK12C02", reg["SW_MSK"], "SW1", "MSK12C02",
               260, 85, 90, FP_MSK, {"LCSC": "C431540"})
sch.add_instance(sw1)
sw1.stub_len = 5.08
sch.connect(sw1, "1", "VBAT")
sch.connect(sw1, "2", "VBAT_SW")
for nc in ["3", "4"]:
    pa = sw1.pin_abs_num(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])
u3 = Instance("Regulator_Linear:AP2112K-3.3", reg["AP2112"], "U3",
              "AP2112K-3.3", 300, 70, 0, FP_SOT235, {"LCSC": "C23380830"})
sch.add_instance(u3)
sch.connect(u3, "VIN", "VBAT_SW")
sch.connect(u3, "EN", "VBAT_SW")
sch.connect(u3, "GND", "GND")
# U3 pin 4 (NC) is hidden+unconnected in the symbol: no marker needed
c_3v3 = C("C3", "10uF", 312, 95, 0, FP_0805_C, "C440198")
c_3v3.val_dx = 8
sch.route(u3, "VOUT", c_3v3, "1", "+3.3V")
sch.connect(c_3v3, "2", "GND")

# ================= BLOCK D - LOAD CELL + ANALOG FILTER =================
x1 = Instance("MiniParts:BX-XH2.54-4PWT", reg["JST_XH"], "X1",
              "LoadCell XH-4", 50, 170, 180, FP_XH,
              {"LCSC": "C18077874", "REF_DY": 10, "VAL_DY": -10})
sch.add_instance(x1)
sch.connect(x1, "1", "+3.3V")  # EXC+ (ratiometric excitation)
sch.connect(x1, "4", "GND")    # EXC-
sch.connect(x1, "2", "SIG+")
sch.connect(x1, "3", "SIG-")
for nc in ["5", "6"]:  # mechanical pads
    pa = x1.pin_abs_num(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])
r_sigp = R("R6", "1k", 120, 163.57, 90, FP_0805_R, "C17513")
sch.connect(r_sigp, "1", "SIG+")
r_sign = R("R7", "1k", 120, 167.38, 90, FP_0805_R, "C17513")
sch.connect(r_sign, "1", "SIG-")

# ================= BLOCK E - ADS1220 ADC =================
u4 = Instance("Analog_ADC:ADS1220xPW", reg["ADS1220"], "U4", "ADS1220",
              235, 170, 0, FP_TSSOP16, {"LCSC": "C48263"})
sch.add_instance(u4)
sch.connect(u4, "AVDD", "+3.3V")
sch.connect(u4, "DVDD", "+3.3V")
sch.connect(u4, "AVSS", "GND")
sch.connect(u4, "DGND", "GND")
sch.connect(u4, "REFP0", "+3.3V")  # ratiometric reference = AVDD
sch.connect(u4, "REFN0", "GND")
sch.connect(u4, "CLK", "GND")  # internal oscillator
sch.route(r_sigp, "2", u4, "AIN0/REFP1", "AIN0")
sch.route(r_sign, "2", u4, "AIN1", "AIN1")
c_diff = C("C4", "100nF", 190, 170, 90, FP_01005_C, "C161362")
sch.connect(c_diff, "1", "AIN0")
sch.connect(c_diff, "2", "AIN1")
c_cm0 = C("C5", "10nF", 190, 135, 0, FP_01005_C, "C913610")
sch.connect(c_cm0, "1", "AIN0")
sch.connect(c_cm0, "2", "GND")
c_cm1 = C("C6", "10nF", 190, 205, 0, FP_01005_C, "C913610")
sch.connect(c_cm1, "1", "AIN1")
sch.connect(c_cm1, "2", "GND")
for nc_pin in ["AIN2", "AIN3/REFN1"]:
    pa = u4.pin_abs(nc_pin)
    if pa:
        sch.noconnect(pa[0], pa[1])
c_avdd = C("C7", "1uF", 300, 130, 0, FP_0805_C, "C28323")
sch.connect(c_avdd, "1", "+3.3V")
sch.connect(c_avdd, "2", "GND")
# CS pull-up: keeps ADS1220 deselected (DOUT Hi-Z) through boot strapping
r_cs = R("R11", "10k", 300, 200, 0, FP_0805_R, "C17414")
sch.connect(u4, "~{CS}", "SPI_CS")
sch.connect(r_cs, "1", "SPI_CS")
sch.connect(r_cs, "2", "+3.3V")

# ================= BLOCK F - ESP32-C3-MINI-1 MCU =================
u1 = Instance("MiniParts:ESP32-C3-MINI-1-N4", reg["MINI1"], "U1",
              "ESP32-C3-MINI-1-N4", 350, 180, 0, FP_MINI1,
              {"LCSC": "C2838502", "REF_DY": 42, "VAL_DY": -42, "STUB": 7.62})
sch.add_instance(u1)
sch.connect_all(u1, "GND", "GND")  # all 22 GND pads (incl. 9x thermal 49)
sch.connect(u1, "3V3", "+3.3V")
sch.connect(u1, "IO18", "USB_D-")  # pin 26 = USB_D-
sch.connect(u1, "IO19", "USB_D+")  # pin 27 = USB_D+
# SPI (netlabels, same firmware pins as rev0.4: SCK=4 MOSI=3 MISO=2 CS=5 DRDY=6)
sch.connect(u4, "SCLK", "SPI_SCLK")
sch.connect(u1, "IO4", "SPI_SCLK")
sch.connect(u4, "DIN", "SPI_MOSI")
sch.connect(u1, "IO3", "SPI_MOSI")
sch.connect(u4, "DOUT/~{DRDY}", "SPI_MISO")
sch.connect(u1, "IO2", "SPI_MISO")
sch.connect(u1, "IO5", "SPI_CS")
sch.connect(u4, "~{DRDY}", "DRDY")
sch.connect(u1, "IO6", "DRDY")
# MISO pull-up: datasheet recommends pulling GPIO2 up (strapping glitches);
# harmless to SPI (ADS1220 drives push-pull)
r_miso = R("R12", "10k", 380, 120, 0, FP_0805_R, "C17414")
sch.connect(r_miso, "1", "SPI_MISO")
sch.connect(r_miso, "2", "+3.3V")
# GPIO8 strapping pull-up (must be 1 for SPI boot)
r_g8 = R("R8", "10k", 380, 163, 0, FP_0805_R, "C17414")
sch.connect(u1, "IO8", "GPIO8")
sch.connect(r_g8, "1", "GPIO8")
sch.connect(r_g8, "2", "+3.3V")
# GPIO9 strapping pull-up + BOOT button (BOOT low at reset = download mode)
r_g9 = R("R9", "10k", 380, 188, 0, FP_0805_R, "C17414")
sch.connect(u1, "IO9", "BOOT")
sch.connect(r_g9, "1", "BOOT")
sch.connect(r_g9, "2", "+3.3V")
sw_boot = Instance("MiniParts:TS-1187A-B-A-B", reg["TACT"], "SW2",
                   "BOOT", 350, 238, 0, FP_TACT,
                   {"LCSC": "C318884", "REF_DY": 8})
sch.add_instance(sw_boot)
sch.connect(sw_boot, "A", "BOOT")
sch.connect(sw_boot, "C", "GND")
for nc in ["B", "D"]:
    pa = sw_boot.pin_abs(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])
# EN: 10k pull-up + 1uF (datasheet RC delay) + reset button
r_en = R("R10", "10k", 380, 213, 0, FP_0805_R, "C17414")
sch.connect(u1, "EN", "EN")
sch.connect(r_en, "1", "EN")
sch.connect(r_en, "2", "+3.3V")
c_en = C("C8", "1uF", 372, 228, 0, FP_0805_C, "C28323")
sch.connect(c_en, "1", "EN")
sch.connect(c_en, "2", "GND")
sw_en = Instance("MiniParts:TS-1187A-B-A-B", reg["TACT"], "SW3",
                 "EN", 395, 238, 0, FP_TACT,
                 {"LCSC": "C318884", "REF_DY": 8})
sch.add_instance(sw_en)
sch.connect(sw_en, "A", "EN")
sch.connect(sw_en, "C", "GND")
for nc in ["B", "D"]:
    pa = sw_en.pin_abs(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])
# module 3V3 decoupling (100nF at the pin + shared 10uF bulk C3)
c_mcu = C("C9", "100nF", 330, 232, 0, FP_01005_C, "C161362")
sch.connect(c_mcu, "1", "+3.3V")
sch.connect(c_mcu, "2", "GND")
# unused MCU pins -> no-connect
for nc in ["IO0", "IO1", "IO7", "IO10", "RXD0", "TXD0"]:
    pa = u1.pin_abs(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])
for pnum, p in u1.sym.pin_by_num.items():
    if p["name"] == "NC":
        pa = u1.pin_abs_num(pnum)
        if pa:
            sch.noconnect(pa[0], pa[1])

# Section frames + titles (colored borders, drawn behind everything)
sch.rect(12, 28, 212, 117, 180, 90, 0)      # USB + power: orange
sch.text("USB + POWER PATH + CHARGER", 20, 38, 3.5)
sch.rect(213, 28, 324, 110, 200, 150, 0)    # battery + LDO: amber
sch.text("BATTERY + SWITCH + LDO", 226, 38, 3.5)
sch.rect(12, 118, 318, 225, 0, 130, 0)      # analog: green
sch.text("LOAD CELL + ADC", 20, 128, 3.5)
sch.rect(325, 100, 405, 249, 0, 80, 200)    # MCU: blue
sch.text("MCU + STRAPPING", 333, 110, 3.5)

# Power flags ONLY on nets without a power-output driver (+5V from USB,
# VBAT_SW through the switch, GND). +3.3V (U3 VOUT) and VBAT (U2 BAT)
# already have drivers: flagging them raises power-output conflicts.
sch.power_flag("+5V", 30, 272)
sch.power_flag("GND", 70, 272)
sch.power_flag("VBAT_SW", 110, 272)
sch.rect(12, 260, 132, 284, 120, 120, 120)
sch.text("POWER", 20, 266, 2.5)

out = sch.render()
out_path = "/home/mario/proyectos/chalkin_sense/hardware/kicad/chalkin_sense_mini/chalkin_sense_mini.kicad_sch"
import os as _os
if _os.environ.get("MINI_SCH_WRITE") == "1":
    open(out_path, "w").write(out)
    print(f"written {out_path}: {len(out)} bytes, {len(sch.instances)} instances, {len(sch.wires)} wires, {len(sch.labels)} labels")
else:
    print(f"dry run: {len(sch.instances)} instances (set MINI_SCH_WRITE=1 to write)")
