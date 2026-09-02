<div align="center">

# ⌨️ keybind-overlay

**Your actual keyboard, floating in glass, with every bound key lit up.**

<img src="demo.gif" width="720" alt="The board filtering live as modifiers are held">

</div>

---

### ✨ Why

Everyone with a tiling window manager has the same problem: forty keybindings and a memory for
about twelve. The usual answer is a printed list — a document you have to *read*.

This isn't a document. It's a picture of the keyboard in front of you, and the answer to
"what was that shortcut" is a **shape**.

### 🎛️ How it feels

Press `Super+K` and a full ISO keyboard fades in over the desktop. Bound keys are coloured,
unbound keys are dark.

Then **hold a modifier** and the board re-filters live to just that combination — add `Shift`
and it narrows again, as you hold. Let go and it opens back up.

It reads your live Hyprland config, so it can never drift out of date the way a hand-written
cheat sheet always does.

### 🪟 The glass is real

The surface asks Hyprland to blur what's behind it, so the desktop genuinely shows through:

```conf
layerrule = blur, keybind-glass
layerrule = ignorezero, keybind-glass
```

### 📦 Install

```sh
paru -S python-gobject gtk4 gtk4-layer-shell
install -Dm755 keybind-overlay.py ~/.local/bin/keybind-overlay
```

```conf
bind = SUPER, K, exec, ~/.local/bin/keybind-overlay
```

Running it again closes it, so one key toggles.

### 🔧 Options

| flag | |
|---|---|
| `--layout full\|tkl` | with or without the number pad |
| `--unit N` | key size in pixels *(62)* |
| `--filter "SUPER SHIFT"` | open pre-filtered |
| `--bindings PATH` | which config to read |
| `--legend` | show the modifier legend |

Bindings come from `~/.config/hypr/keybindings.lua` — the **Lua** format, not
`keybindings.conf`. See [`keybindings.example.lua`](keybindings.example.lua) for the shape it
parses; box-drawing comment rules become the section each binding is filed under.

Commands get readable names where it can (`dolphin` → *Files*, `playerctl next` → *Next
track*). The name table is a dict at the top of the file — add your own.

Colours come from Noctalia's wallpaper-derived palette if it's there, and a built-in fallback
if not.

### ✅ Tests

```sh
python -m pytest
```

GTK is stubbed out, so the parser is checked without starting a display.

---

<div align="center"><sub>MIT</sub></div>
