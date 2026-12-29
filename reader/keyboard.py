"""The keyboard itself: where the keys sit, what is printed on them, and which key a name in the config means.

xkbcommon answers the last two, the library Hyprland uses for the same questions, so every layout works.
Positions are in key units (1 = a letter key).
"""
import ctypes as C
import ctypes.util

from names import CAPS, CAPS_DE, DEAD, SIGNS

ROW = 1.25      # the gap under the F keys


def geometry(form="iso", size="full", media=()):
    """[(xkb key name, x, y, w, h)], width, height"""
    k = [("ESC", 0, 0, 1, 1)]
    for i in range(12): k.append((f"FK{i + 1:02}", (2, 6.5, 11)[i // 4] + i % 4, 0, 1, 1))
    y = ROW
    k += [("TLDE", 0, y, 1, 1)] + [(f"AE{i:02}", i, y, 1, 1) for i in range(1, 13)] + [("BKSP", 13, y, 2, 1)]
    k += [("TAB", 0, y + 1, 1.5, 1)] + [(f"AD{i:02}", .5 + i, y + 1, 1, 1) for i in range(1, 13)]
    k += [("CAPS", 0, y + 2, 1.75, 1)] + [(f"AC{i:02}", .75 + i, y + 2, 1, 1) for i in range(1, 12)]
    if form == "iso":
        k += [("RTRN", 13.5, y + 1, 1.5, 2), ("BKSL", 12.75, y + 2, 1, 1), ("LFSH", 0, y + 3, 1.25, 1), ("LSGT", 1.25, y + 3, 1, 1)]
    else:
        k += [("BKSL", 13.5, y + 1, 1.5, 1), ("RTRN", 12.75, y + 2, 2.25, 1), ("LFSH", 0, y + 3, 2.25, 1)]
    k += [(f"AB{i:02}", 1.25 + i, y + 3, 1, 1) for i in range(1, 11)] + [("RTSH", 12.25, y + 3, 2.75, 1)]
    y += 4
    k += [("LCTL", 0, y, 1.25, 1), ("LWIN", 1.25, y, 1.25, 1), ("LALT", 2.5, y, 1.25, 1), ("SPCE", 3.75, y, 6.25, 1),
          ("RALT", 10, y, 1.25, 1), ("RWIN", 11.25, y, 1.25, 1), ("COMP", 12.5, y, 1.25, 1), ("RCTL", 13.75, y, 1.25, 1)]
    x, y = 15.25, ROW
    k += [(n, x + i, 0, 1, 1) for i, n in enumerate(("PRSC", "SCLK", "PAUS"))]
    k += [(n, x + i % 3, y + i // 3, 1, 1) for i, n in enumerate(("INS", "HOME", "PGUP", "DELE", "END", "PGDN"))]
    k += [("UP", x + 1, y + 3, 1, 1), ("LEFT", x, y + 4, 1, 1), ("DOWN", x + 1, y + 4, 1, 1), ("RGHT", x + 2, y + 4, 1, 1)]
    if size != "full": return k, 18.25, ROW + 5
    x = 18.5
    k += [(n, x + i, y, 1, 1) for i, n in enumerate(("NMLK", "KPDV", "KPMU", "KPSU"))]
    k += [(f"KP{n}", x + i, y + 1 + r, 1, 1) for r, row in enumerate(("789", "456", "123")) for i, n in enumerate(row)]
    k += [("KPAD", x + 3, y + 1, 1, 2), ("KPEN", x + 3, y + 3, 1, 2), ("KP0", x, y + 4, 2, 1), ("KPDL", x + 2, y + 4, 1, 1)]
    k += [("sym:" + s, x + i, 0, 1, 1) for i, s in enumerate(media[:4])]
    return k, 22.5, ROW + 5


class Names(C.Structure):
    _fields_ = [(f, C.c_char_p) for f in ("rules", "model", "layout", "variant", "options")]


class Layout:
    """One compiled keyboard layout."""

    def __init__(self, layout="us", variant="", options="", model="", group=0):
        x = self.x = C.CDLL(ctypes.util.find_library("xkbcommon") or "libxkbcommon.so.0")
        for f in ("xkb_context_new", "xkb_keymap_new_from_names"): getattr(x, f).restype = C.c_void_p
        x.xkb_keymap_new_from_names.argtypes = [C.c_void_p, C.POINTER(Names), C.c_int]
        x.xkb_keymap_key_by_name.argtypes = [C.c_void_p, C.c_char_p]; x.xkb_keymap_key_by_name.restype = C.c_uint32
        x.xkb_keymap_key_get_syms_by_level.argtypes = [C.c_void_p, C.c_uint32, C.c_uint32, C.c_uint32, C.POINTER(C.POINTER(C.c_uint32))]
        x.xkb_keymap_num_layouts_for_key.argtypes = [C.c_void_p, C.c_uint32]
        x.xkb_keysym_from_name.argtypes = [C.c_char_p, C.c_int]; x.xkb_keysym_from_name.restype = C.c_uint32
        x.xkb_keysym_get_name.argtypes = [C.c_uint32, C.c_char_p, C.c_size_t]
        x.xkb_keysym_to_utf32.argtypes = [C.c_uint32]; x.xkb_keysym_to_utf32.restype = C.c_uint32
        ctx = x.xkb_context_new(0)
        def compile(*names): return x.xkb_keymap_new_from_names(ctx, C.byref(Names(b"", *[(n or "").encode() for n in names])), 0)
        self.map = compile(model, layout, variant, options) or compile("", "us", "", "")
        self.name, self.group = layout.split(",")[group if group < len(layout.split(",")) else 0].strip(), group
        self.by_sym = {}                        # keysym -> [(level, code)], as printed on the first layout
        for code in range(8, 256):
            for level in range(4):
                s = self.sym(code, level, 0)
                if s: self.by_sym.setdefault(s, []).append((level, code))

    def sym(self, code, level, group=None):
        out = C.POINTER(C.c_uint32)()
        g = self.group if group is None else group
        if g >= max(1, self.x.xkb_keymap_num_layouts_for_key(self.map, code)): g = 0
        return out[0] if self.x.xkb_keymap_key_get_syms_by_level(self.map, code, g, level, C.byref(out)) > 0 else 0

    def sym_name(self, sym):
        b = C.create_string_buffer(64); self.x.xkb_keysym_get_name(sym, b, 64); return b.value.decode()

    def code(self, name):
        if name.startswith("sym:"): return (self.codes(name[4:]) or [0])[0]
        c = self.x.xkb_keymap_key_by_name(self.map, name.encode()); return 0 if c == 0xffffffff else c

    def codes(self, key):
        """Every key that a bind's key name means: [xkb code]"""
        if key.lower().startswith("code:"): return [int(key[5:])] if key[5:].isdigit() else []
        s = self.x.xkb_keysym_from_name(key.encode(), 1)
        hits = self.by_sym.get(s) or self.by_sym.get(self.x.xkb_keysym_from_name(key.lower().encode(), 1)) or []
        best = min((level for level, _ in hits), default=0)
        return sorted({code for level, code in hits if level == best})

    def sign(self, code, level):
        """What this level of a key prints: one character, or nothing."""
        s = self.sym(code, level)
        if not s: return ""
        u = self.x.xkb_keysym_to_utf32(s)
        return DEAD.get(self.sym_name(s), chr(u) if u > 32 and u != 127 else "")


def board(layout, form, size, media):
    """Everything the window needs to draw the bare keyboard."""
    words = CAPS | (CAPS_DE if layout.name in ("de", "at", "ch") else {})
    keys, width, height = geometry(form, size, media)
    out = []
    for name, x, y, w, h in keys:
        code = layout.code(name)
        k = dict(id=name, code=code, x=x, y=y, w=w, h=h, cap="", shift="", altgr="", icon="", mod="", iso=name == "RTRN" and h == 2)
        if name.startswith("sym:"): k["icon"] = SIGNS.get(name[4:], "keyboard")
        elif name.startswith("FK"): k["cap"] = "F" + str(int(name[2:]))
        elif name in words: k["cap"] = words[name]
        elif name.startswith("KP"):
            k["cap"] = {"KPDV": "/", "KPMU": "×", "KPSU": "−", "KPAD": "+"}.get(name) or (name[2:] if name[2:].isdigit() else "," if layout.name in ("de", "at", "ch") else ".")
        else:
            low, up, alt = (layout.sign(code, i) for i in range(3))
            letter = low.upper() == up and low != up
            k["cap"] = low.upper() if letter and len(low.upper()) == 1 else low
            k["shift"] = "" if letter else up
            k["altgr"] = alt if alt and alt in "@€~|\\{}[]²³µ#" and alt not in (low, up) else ""     # what keyboards really print
        s = layout.sym_name(layout.sym(code, 0)) if code else ""
        for part, mod in (("Super", "SUPER"), ("Shift_", "SHIFT"), ("Control", "CTRL"), ("Alt_", "ALT")):
            if s.startswith(part): k["mod"] = mod
        if s == "ISO_Level3_Shift": k["cap"] = "AltGr"
        out.append(k)
    return out, width, height
