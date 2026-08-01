#!/usr/bin/env python3
"""Generate the Chalkin Sense schematic (.kicad_sch) programmatically.

Assembles symbol definitions (official KiCad libs flattened + custom
ESP32-C3-MINI-1 and LOAD_CELL), places components, and wires them using
wire stubs + netlabels and power symbols.
"""
import re
import sys
import uuid
from importlib import util

SPEC = util.spec_from_file_location("exs", "extract_syms.py")
exs = util.module_from_spec(SPEC)
SPEC.loader.exec_module(exs)

CUSTOM_DIR = "/tmp/opencode/chalkin"

GRID = 1.27


def uid() -> str:
    return str(uuid.uuid4())


def snap(v: float) -> float:
    """Round a coordinate to the nearest KiCad connection grid (1.27mm)."""
    return round(round(v / GRID) * GRID, 4)


def load_custom(name: str) -> str:
    return open(f"{CUSTOM_DIR}/{name}.sym").read()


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
    "USB_C": ("Connector:USB_C_Receptacle_USB2.0_16P", "Connector:USB_C_Receptacle_USB2.0_16P"),
    "R": ("Device:R", "Device:R"),
    "C": ("Device:C", "Device:C"),
    "LED": ("Device:LED", "Device:LED"),
    "SW_PUSH": ("Switch:SW_Push", "Switch:SW_Push"),
    "CONN2": ("Connector_Generic:Conn_01x02", "Connector_Generic:Conn_01x02"),
    "ESP32": ("Custom:ESP32-C3-DevKitM-1", "Custom:ESP32-C3-DevKitM-1"),
    "LOAD_CELL": ("Custom:LOAD_CELL", "Custom:LOAD_CELL"),
    "PWR_5V": ("power:+5V", "power:+5V"),
    "PWR_3V3": ("power:+3.3V", "power:+3.3V"),
    "PWR_GND": ("power:GND", "power:GND"),
}


def build_registry():
    reg = {}
    blocks = {}
    for key, (lib_id, _) in SYM_DEFS.items():
        lib, symname = lib_id.split(":", 1)
        if lib == "Custom":
            block = load_custom(symname)
        else:
            block = exs.get(f"{lib}:{symname}")
        # lib_symbols top-level name must carry the library prefix
        block = re.sub(r'\(symbol "([^"]+)"', f'(symbol "{lib_id}"', block, count=1)
        if key == "ESP32":
            # DevKitM-1 hides one of its two 3V3 pins; hidden power pins
            # auto-connect by pin NAME, which would create a stray "3V3" net.
            # Rename the hidden pin so it joins our +3.3V rail instead.
            block = re.sub(
                r'(\(pin power_in line[\s\S]*?\(hide yes\)[\s\S]*?\(name ")(3V3)(")',
                r'\g<1>+3.3V\g<3>',
                block,
                count=1,
            )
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
        self.lib_symbol_blocks = []

    def add_instance(self, inst: Instance):
        self.instances.append(inst)

    def label(self, text, x, y, rot=0, size=1.27):
        self.labels.append((text, snap(x), snap(y), rot, size, uid()))

    def wire(self, x1, y1, x2, y2):
        if (snap(x1), snap(y1)) == (snap(x2), snap(y2)):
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
        if rot == 0:
            dx, dy, lrot = -2.54, 0.0, 0
        elif rot == 180:
            dx, dy, lrot = 2.54, 0.0, 0
        elif rot == 90:
            dx, dy, lrot = 0.0, 2.54, 90
        elif rot == 270:
            dx, dy, lrot = 0.0, -2.54, 90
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
        if rot == 0:
            dx, dy, lrot = -2.54, 0.0, 0
        elif rot == 180:
            dx, dy, lrot = 2.54, 0.0, 0
        elif rot == 90:
            dx, dy, lrot = 0.0, 2.54, 90
        elif rot == 270:
            dx, dy, lrot = 0.0, -2.54, 90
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
            if text == net:
                self._place_power(pwr_key, x, y, 0)
                return
        # fallback: standalone stub wire + flag
        x = snap(250.0)
        y = snap(280.0)
        self.wire(x, y, x, snap(y - 2.54))
        self._place_power(pwr_key, x, y, 0)

    # -- rendering ---------------------------------------------------------
    def render_instances(self):
        lines = []
        for inst in self.instances:
            lines.append(f'  (symbol (lib_id "{inst.lib_id}") (at {inst.x} {inst.y} {inst.rot}) (unit 1)')
            lines.append("    (in_bom yes) (on_board yes)")
            lines.append(f"    (uuid {uid()})")
            ref_id = 0
            lines.append(f'    (property "Reference" "{inst.ref}" (id 0) (at {inst.x} {inst.y + 5.08} 0)')
            lines.append("      (effects (font (size 1.27 1.27)))")
            lines.append("    )")
            lines.append(f'    (property "Value" "{inst.value}" (id 1) (at {inst.x} {inst.y - 5.08} 0)')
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
        parts.append('    (title "Chalkin Sense - Dinamometro BLE de traccion para escalada")')
        parts.append('    (date "2026-08-01")')
        parts.append('    (rev "0.2")')
        parts.append('    (company "Chalkin Sense (open source)")')
        parts.append('  )')
        # lib_symbols
        parts.append('  (lib_symbols')
        for block in self.lib_symbol_blocks:
            for line in block.split("\n"):
                parts.append(f"    {line}" if not line.startswith("    ") else f"  {line}")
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
# Build
# --------------------------------------------------------------------------
reg, blocks = build_registry()
sch = Schematic()
sch.lib_symbol_blocks = [convert_lib_to_sch(b) for b in blocks.values()]

# ---------------- POWER SECTION ----------------
# USB-C connector (J1)
j1 = Instance("Connector:USB_C_Receptacle_USB2.0_16P", reg["USB_C"], "J1", "USB_C_Receptacle", 50, 100, 0, "Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12_Horizontal")
sch.add_instance(j1)
# A9/B4/B9 share the same symbol position as A4 (single junction ties all VBUS)
sch.connect(j1, "A4", "+5V")
# A12/B1/B12 share the same symbol position as A1 (single junction ties all GND)
sch.connect(j1, "A1", "GND")
sch.connect(j1, "A5", "CC1")
sch.connect(j1, "B5", "CC2")
sch.connect(j1, "A6", "USB_D+")
sch.connect(j1, "B6", "USB_D+")
sch.connect(j1, "A7", "USB_D-")
sch.connect(j1, "B7", "USB_D-")
# unused USB-C pins -> no-connect
for nc_pin in ["S1", "A8", "B8"]:
    pa = j1.pin_abs(nc_pin)
    if pa:
        sch.noconnect(pa[0], pa[1])

# CC pull-down resistors
r_cc1 = Instance("Device:R", reg["R"], "R4", "5.1k", 92, 115, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_cc1)
sch.connect(r_cc1, "1", "CC1")
sch.connect(r_cc1, "2", "GND")
r_cc2 = Instance("Device:R", reg["R"], "R5", "5.1k", 92, 142, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_cc2)
sch.connect(r_cc2, "1", "CC2")
sch.connect(r_cc2, "2", "GND")

# VBUS decoupling
c_vbus = Instance("Device:C", reg["C"], "C5", "1uF", 92, 70, 0, "Capacitor_SMD:C_0805_2012Metric")
sch.add_instance(c_vbus)
sch.connect(c_vbus, "1", "+5V")
sch.connect(c_vbus, "2", "GND")

# TP4056 charger (U2)
u2 = Instance("Battery_Management:TP4056-42-ESOP8", reg["TP4056"], "U2", "TP4056", 165, 120, 0, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm")
sch.add_instance(u2)
sch.connect(u2, "V_{CC}", "+5V")
sch.connect(u2, "GND", "GND")
sch.connect(u2, "BAT", "VBAT")
sch.connect(u2, "PROG", "R_PROG")
sch.connect(u2, "CE", "+5V")
sch.connect(u2, "TEMP", "+5V")  # disable NTC sensing (tie TEMP to VCC)
sch.connect(u2, "EPAD", "GND")
# CHRG / STDBY LEDs
sch.connect(u2, "~{CHRG}", "CHRG")
sch.connect(u2, "~{STDBY}", "STDBY")

# PROG resistor (2k for ~500mA)
r_prog = Instance("Device:R", reg["R"], "R3", "2k", 195, 95, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_prog)
sch.connect(r_prog, "1", "R_PROG")
sch.connect(r_prog, "2", "GND")

# Charge LED (CHRG active low: LED from +5V to CHRG)
led_c = Instance("Device:LED", reg["LED"], "D1", "LED (CHRG)", 200, 150, 0, "LED_SMD:LED_0805_2012Metric")
sch.add_instance(led_c)
sch.connect(led_c, "K", "CHRG")
sch.connect(led_c, "A", "CHRG_ANODE")
r_ledc = Instance("Device:R", reg["R"], "R1", "1k", 228, 165, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_ledc)
sch.connect(r_ledc, "1", "CHRG_ANODE")
sch.connect(r_ledc, "2", "+5V")

# Standby LED
led_s = Instance("Device:LED", reg["LED"], "D2", "LED (STDBY)", 200, 185, 0, "LED_SMD:LED_0805_2012Metric")
sch.add_instance(led_s)
sch.connect(led_s, "K", "STDBY")
sch.connect(led_s, "A", "STDBY_ANODE")
r_leds = Instance("Device:R", reg["R"], "R2", "1k", 228, 200, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_leds)
sch.connect(r_leds, "1", "STDBY_ANODE")
sch.connect(r_leds, "2", "+5V")

# Battery connector JST-PH 2.0 (J2)
j2 = Instance("Connector_Generic:Conn_01x02", reg["CONN2"], "J2", "Battery JST-PH", 200, 60, 90, "Connector_JST:JST_PH_B2B-PH-K_1x02_P2.00mm_Vertical")
sch.add_instance(j2)
sch.connect(j2, "1", "VBAT")
sch.connect(j2, "2", "GND")

# VBAT decoupling
c_vbat = Instance("Device:C", reg["C"], "C6", "10uF", 250, 60, 0, "Capacitor_SMD:C_0805_2012Metric")
sch.add_instance(c_vbat)
sch.connect(c_vbat, "1", "VBAT")
sch.connect(c_vbat, "2", "GND")

# AP2112K-3.3 LDO (U3)
u3 = Instance("Regulator_Linear:AP2112K-3.3", reg["AP2112"], "U3", "AP2112K-3.3", 300, 110, 0, "Package_TO_SOT_SMD:SOT-23-5")
sch.add_instance(u3)
sch.connect(u3, "VIN", "VBAT")
sch.connect(u3, "VOUT", "+3.3V")
sch.connect(u3, "GND", "GND")
sch.connect(u3, "EN", "VBAT")
# AP2112K (SOT25) has NO BYP pin: pin 4 is NC (no-connect)
for pnum, p in u3.sym.pin_by_num.items():
    if p["name"] == "NC":
        pa = u3.pin_abs_num(pnum)
        if pa:
            sch.noconnect(pa[0], pa[1])

# 3V3 decoupling
c_3v3 = Instance("Device:C", reg["C"], "C8", "10uF", 350, 60, 0, "Capacitor_SMD:C_0805_2012Metric")
sch.add_instance(c_3v3)
sch.connect(c_3v3, "1", "+3.3V")
sch.connect(c_3v3, "2", "GND")

# ---------------- ANALOG / ADC SECTION ----------------
# Load cell (X1)
x1 = Instance("Custom:LOAD_CELL", reg["LOAD_CELL"], "X1", "S-Beam 200kg", 60, 240, 0, "LoadCell:S_Beam_200kg")
sch.add_instance(x1)
sch.connect(x1, "EXC+", "+3.3V")
sch.connect(x1, "EXC-", "GND")
sch.connect(x1, "SIG+", "SIG+")
sch.connect(x1, "SIG-", "SIG-")

# Differential filter R1/R2 series + caps
r_sigp = Instance("Device:R", reg["R"], "R6", "1k", 110, 222, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_sigp)
sch.connect(r_sigp, "1", "SIG+")
sch.connect(r_sigp, "2", "AIN0")
r_sign = Instance("Device:R", reg["R"], "R7", "1k", 110, 258, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_sign)
sch.connect(r_sign, "1", "SIG-")
sch.connect(r_sign, "2", "AIN1")

c_diff = Instance("Device:C", reg["C"], "C1", "100nF", 165, 240, 90, "Capacitor_SMD:C_0402_1005Metric")
sch.add_instance(c_diff)
sch.connect(c_diff, "1", "AIN0")
sch.connect(c_diff, "2", "AIN1")

c_cm0 = Instance("Device:C", reg["C"], "C2", "10nF", 165, 205, 0, "Capacitor_SMD:C_0402_1005Metric")
sch.add_instance(c_cm0)
sch.connect(c_cm0, "1", "AIN0")
sch.connect(c_cm0, "2", "GND")
c_cm1 = Instance("Device:C", reg["C"], "C3", "10nF", 165, 275, 0, "Capacitor_SMD:C_0402_1005Metric")
sch.add_instance(c_cm1)
sch.connect(c_cm1, "1", "AIN1")
sch.connect(c_cm1, "2", "GND")

# ADS1220 (U4)
u4 = Instance("Analog_ADC:ADS1220xPW", reg["ADS1220"], "U4", "ADS1220", 260, 250, 0, "Package_SO:TSSOP-16_4.4x5mm_P0.65mm")
sch.add_instance(u4)
sch.connect(u4, "AVDD", "+3.3V")   # AVDD powered from LDO rail
sch.connect(u4, "DVDD", "+3.3V")
sch.connect(u4, "AVSS", "GND")
sch.connect(u4, "DGND", "GND")
sch.connect(u4, "REFP0", "+3.3V")  # ratiometric: ref = AVDD = +3.3V
sch.connect(u4, "REFN0", "GND")
sch.connect(u4, "AIN0/REFP1", "AIN0")
sch.connect(u4, "AIN1", "AIN1")
sch.connect(u4, "SCLK", "SPI_SCLK")
sch.connect(u4, "DIN", "SPI_MOSI")
sch.connect(u4, "DOUT/~{DRDY}", "SPI_MISO")
sch.connect(u4, "~{CS}", "SPI_CS")
sch.connect(u4, "~{DRDY}", "DRDY")
sch.connect(u4, "CLK", "GND")  # use internal oscillator

# unused ADC inputs -> no-connect
for nc_pin in ["AIN2", "AIN3/REFN1"]:
    pa = u4.pin_abs(nc_pin)
    if pa:
        sch.noconnect(pa[0], pa[1])

# AVDD decoupling (repointed to +3.3V rail)
c_avdd = Instance("Device:C", reg["C"], "C4", "1uF", 300, 210, 0, "Capacitor_SMD:C_0805_2012Metric")
sch.add_instance(c_avdd)
sch.connect(c_avdd, "1", "+3.3V")
sch.connect(c_avdd, "2", "GND")

# ---------------- MCU SECTION ----------------
# ESP32-C3-DevKitM-1 (U1) mounted in a 2x15 2.54mm socket on the PCB
u1 = Instance("Custom:ESP32-C3-DevKitM-1", reg["ESP32"], "U1", "ESP32-C3-DevKitM-1", 430, 200, 0, "PCM_Espressif:ESP32-C3-DevKitM-1")
sch.add_instance(u1)
# DevKitM-1 symbol places all GND pins and both 3V3 pins at the SAME local
# coordinate, so a single stub+label at that point junctions every pin.
sch.connect_by_num(u1, "1", "GND")    # all 10 GND share position (0,-27.94)
sch.connect_by_num(u1, "2", "+3.3V")  # both 3V3 share position (-2.54,27.94)
sch.connect(u1, "GPIO4", "SPI_SCLK")
sch.connect(u1, "GPIO3", "SPI_MOSI")
sch.connect(u1, "GPIO2", "SPI_MISO")
sch.connect(u1, "GPIO5", "SPI_CS")
sch.connect(u1, "GPIO6", "DRDY")
sch.connect(u1, "GPIO18/USB_D+", "USB_D+")
sch.connect(u1, "GPIO19/USB_D-", "USB_D-")
sch.connect(u1, "GPIO8", "GPIO8")
sch.connect(u1, "GPIO9", "GPIO9")
# unused dev-kit pins (socket pins we do not route)
for nc in ["GPIO0", "GPIO1", "GPIO7", "GPIO10", "GPIO20/U0RXD", "GPIO21/U0TXD", "RST"]:
    pa = u1.pin_abs(nc)
    if pa:
        sch.noconnect(pa[0], pa[1])
# 5V pins of the dev kit left floating (module powered via 3V3)
for pnum, p in u1.sym.pin_by_num.items():
    if p["name"] == "5V":
        pa = u1.pin_abs_num(pnum)
        if pa:
            sch.noconnect(pa[0], pa[1])
            break  # both 5V pins share the same position; one flag is enough

# GPIO8 / GPIO9 strapping pull-ups (reliable boot from our power rail)
r_g8 = Instance("Device:R", reg["R"], "R9", "10k", 495, 240, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_g8)
sch.connect(r_g8, "1", "GPIO8")
sch.connect(r_g8, "2", "+3.3V")
r_g9 = Instance("Device:R", reg["R"], "R10", "10k", 495, 260, 0, "Resistor_SMD:R_0805_2012Metric")
sch.add_instance(r_g9)
sch.connect(r_g9, "1", "GPIO9")
sch.connect(r_g9, "2", "GND")

# Section annotations
sch.text("POWER", 145, 60, 2.5)
sch.text("ADC / LOAD CELL", 145, 320, 2.5)
sch.text("MCU", 430, 60, 2.5)

# Power flags (drive the global nets by name; each placed on a netlabel anchor)
sch.power_at("PWR_5V", "+5V")
sch.power_at("PWR_3V3", "+3.3V")
sch.power_at("PWR_GND", "GND")
sch.power_at("PWR_GND", "GND")
sch.power_at("PWR_GND", "GND")
sch.power_at("PWR_GND", "GND")
sch.power_at("PWR_GND", "GND")
sch.power_at("PWR_GND", "GND")

out = sch.render()
out_path = "/home/mario/proyectos/chalkin_sense/hardware/kicad/chalkin_sense/chalkin_sense.kicad_sch"
open(out_path, "w").write(out)
print(f"written {out_path}: {len(out)} bytes, {len(sch.instances)} instances, {len(sch.wires)} wires, {len(sch.labels)} labels")
