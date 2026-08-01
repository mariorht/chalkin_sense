#!/usr/bin/env python3
"""Extract flattened KiCad 9 symbol definitions from system libraries.

Resolves `extends` inheritance so each symbol can be embedded as a complete
lib_symbol entry inside a .kicad_sch file.
"""
import re
import sys

SYMLIB_DIR = "/usr/share/kicad/symbols"


def find_block(content: str, start: int) -> int:
    """Return index just after the top-level paren block starting at `start`."""
    depth = 0
    i = start
    while i < len(content):
        c = content[i]
        if c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    return -1


def load_symbol(lib: str, name: str) -> dict:
    if not lib.endswith(".kicad_sym"):
        lib += ".kicad_sym"
    content = open(f"{SYMLIB_DIR}/{lib}").read()
    idx = content.find(f'(symbol "{name}"')
    if idx < 0:
        raise KeyError(f"symbol {name} not in {lib}")
    end = find_block(content, idx)
    block = content[idx:end]
    # properties
    props = {}
    for m in re.finditer(r'\(property "([^"]+)" "([^"]*)"\s*\(at ([\d.\-]+) ([\d.\-]+) 0\)', block):
        props[m.group(1)] = {"value": m.group(2), "at": (float(m.group(3)), float(m.group(4)))}
    m = re.search(r'\(extends "([^"]+)"\)', block)
    extends = m.group(1) if m else None
    return {"lib": lib, "name": name, "block": block, "props": props, "extends": extends}


def flatten(lib: str, name: str, seen=None) -> dict:
    """Resolve inheritance: returns full expanded symbol with its own block
    rewritten as a self-contained symbol (keeping base sub-symbols merged)."""
    if seen is None:
        seen = set()
    key = f"{lib}:{name}"
    if key in seen:
        raise RuntimeError(f"circular extends: {key}")
    seen.add(key)
    sym = load_symbol(lib, name)
    if sym["extends"]:
        # find base in same lib first, then scan all libs
        base = None
        try:
            base = flatten(lib, sym["extends"], seen)
        except KeyError:
            for libname in _lib_list():
                if libname == lib:
                    continue
                try:
                    base = flatten(libname, sym["extends"], seen)
                    break
                except KeyError:
                    continue
        if base is None:
            raise KeyError(f"base {sym['extends']} not found")
        return merge(base, sym)
    return sym


_lib_cache = None


def _lib_list():
    global _lib_cache
    if _lib_cache is None:
        import os
        _lib_cache = [f for f in os.listdir(SYMLIB_DIR) if f.endswith(".kicad_sym")]
    return _lib_cache


def merge(base: dict, child: dict) -> dict:
    """Merge child (extends) into base block. Child properties override base."""
    # Start from base block, replace the symbol name header and any property that
    # the child redefines, then append child-only sub-symbols.
    name = child["name"]
    # replace first-line header
    base_block = re.sub(r'\(symbol "[^"]+"', f'(symbol "{name}"', base["block"], count=1)
    # Build merged property map
    merged_props = dict(base["props"])
    merged_props.update(child["props"])
    # For properties present in child, replace their blocks in base_block
    for pname in child["props"]:
        pat = re.compile(
            rf'\(property "{re.escape(pname)}" "([^"]*)"\s*\(at [\d.\-]+ [\d.\-]+ 0\)[\s\S]*?\n\t\t\)'
        )
        new_block = (
            f'(property "{pname}" "{child["props"][pname]["value"]}"\n'
            f'\t\t\t(at {child["props"][pname]["at"][0]} {child["props"][pname]["at"][1]} 0)\n'
            f'\t\t\t(effects\n\t\t\t\t(font\n\t\t\t\t\t(size 1.27 1.27)\n\t\t\t\t)\n'
            f'\t\t\t\t(justify left)\n\t\t\t)\n\t\t)'
        )
        if pat.search(base_block):
            base_block = pat.sub(new_block, base_block, count=1)
        else:
            # insert before first sub-symbol definition
            sub_idx = base_block.find(f'(symbol "{name}')
            base_block = base_block[:sub_idx] + new_block + "\n" + base_block[sub_idx:]
    # remove any extends line from base
    base_block = re.sub(r'\n\t\t\(extends "[^"]+"\)', "", base_block)
    # fix sub-symbol names: base sub-symbols are named "basename_X_Y", must be "name_X_Y"
    base_subs = re.findall(r'\(symbol "([^"]+)_(\d+_\d+)"', base_block)
    for sub_name, suffix in base_subs:
        base_block = base_block.replace(f'(symbol "{sub_name}_{suffix}"', f'(symbol "{name}_{suffix}"')
    return {"lib": child["lib"], "name": name, "block": base_block, "props": merged_props, "extends": None}


def get(name: str) -> str:
    """Get flattened symbol block by "lib:name" or "name" (scans all libs)."""
    if ":" in name:
        lib, sym = name.split(":", 1)
        return flatten(lib, sym)["block"]
    for lib in _lib_list():
        try:
            return flatten(lib, name)["block"]
        except KeyError:
            continue
    raise KeyError(name)


if __name__ == "__main__":
    for n in sys.argv[1:]:
        b = get(n)
        print(f"### {n}: {len(b)} bytes")
        print(b[:200])
