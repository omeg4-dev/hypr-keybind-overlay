<div align="center">

# ⌨️ keybind-overlay

**Your actual keyboard, floating in frosted glass, with every Hyprland shortcut on its key.**

<img src="docs/demo.webp" width="900" alt="Opening the overlay, holding Super and Shift, pressing a shortcut and searching">

</div>

### ✨ Why

Everyone with a tiling window manager has the same problem: a hundred shortcuts and a memory for about twelve.
The usual answer is a list you have to *read*. This is a picture of the keyboard in front of you, and the answer to
"what was that shortcut" is a **place**.

### 🎛️ What it does

- **Hold** `Super`, `Ctrl`, `Alt` or `Shift` and only those shortcuts stay lit.
- **Press any shortcut** and it tells you what it does. Nothing runs while the overlay is open, so `Super+Q` is safe to try.
- **Type** to search: `clip`, `workspace`, `screenshot`. Arrow keys walk through the hits.
- **Point at a key** for the command behind it, the line in your config, and what else is on that key.
- **Submaps** get their own page. Mouse, wheel and media shortcuts are listed below the keys.
- `Super+K` or `Esc` closes it.

It shows what Hyprland really has bound (`hyprctl binds`), not what a config file might mean. The layout comes from your own
keymap, so QWERTZ, AZERTY and friends are printed correctly, with a tall Enter where there should be one.

<div align="center">
<img src="docs/search.webp" width="440" alt="Searching for window"> <img src="docs/light.webp" width="440" alt="The light theme with Super held">
</div>

### 🚀 Install

You need Hyprland with the **Lua config**, [Quickshell](https://quickshell.org), Python 3.11 or newer, `lua` and `libxkbcommon`.
Tested with Hyprland 0.56 and Quickshell 0.3.2.

```sh
git clone https://github.com/omeg4-dev/hypr-keybind-overlay ~/.local/share/keybind-overlay
~/.local/share/keybind-overlay/install.sh
```

It starts a small user service and prints the three lines for your Hyprland config; it never edits that itself:

```lua
hl.bind("SUPER + K", require("keybind-overlay"), { dont_inhibit = true, description = "Keyboard shortcuts" })
hl.layer_rule({ no_anim = true, match = { namespace = "^(keybind-overlay)$" } })
hl.exec_cmd("systemctl --user restart keybind-overlay.service")   -- inside hl.on("hyprland.start", …)
```

Update with `git pull` and `install.sh`, remove with `uninstall.sh`.

### 🏷️ Better names

Common commands are recognised, apps get the name and icon from their desktop entry. For everything else, add a description:

```lua
hl.bind("SUPER + G", hl.dsp.exec_cmd("~/bin/water.sh"), { description = "Water the plants" })
```

### 🎨 Make it yours

Everything is optional and lives in `~/.config/keybind-overlay/config.toml`, see [`config.example.toml`](config.example.toml):
fonts, solid instead of glass, ISO or ANSI, without number pad, extra media keys, custom keycaps, names for submaps.

<div align="center"><img src="docs/panel.webp" width="640" alt="The solid look"></div>

Colours come from `~/.config/keybind-overlay/palette.json` and change live. With [Noctalia](https://noctalia.dev), copy
[`noctalia/keybind-overlay.json`](noctalia/keybind-overlay.json) to `~/.config/noctalia/templates/` and add:

```toml
[theme.templates.user.keybind_overlay]
input_path  = "templates/keybind-overlay.json"
output_path = "~/.config/keybind-overlay/palette.json"
```

Any other tool that can write eight hex colours into a file works too.

### 🔍 How it works

| Part | Job |
|---|---|
| [`reader/`](reader) | Asks Hyprland for its shortcuts, then runs your Lua config against a stand-in that only takes notes, to learn commands, sections and line numbers. If that fails you lose detail, never a key. |
| [`shell/`](shell) | The Quickshell window. It waits in the background, uses no CPU while closed and is on screen about 40 ms after the key press. |
| [`hypr/keybind-overlay.lua`](hypr/keybind-overlay.lua) | The shortcut. If the window ever hangs, pressing it again restarts it. |

Shortcuts are paused with Wayland's shortcut inhibitor. It belongs to the window, so they come back by themselves even if the program dies.

> [!NOTE]
> Shortcuts of your own with `dont_inhibit` still run while the overlay is open. Let them ask first:
> ```lua
> if #hl.get_layers({ namespace = "keybind-overlay" }) > 0 then
>     return hl.dispatch(hl.dsp.event("keybind-overlay:pressed,ALT + Tab"))   -- show it instead
> end
> ```

### 🧪 Tests

`pytest` checks the reader. `make test-tools && tests/nested/all.sh` presses every shortcut with a virtual keyboard inside a hidden,
nested Hyprland, and then does the unfriendly things: kills it, freezes it, unplugs a screen, hammers the key.

### 📜 Licence

MIT. Icons from [Tabler Icons](https://tabler.io/icons) (MIT). The first version, a single GTK script, is still there as [`v1-gtk`](../../tree/v1-gtk).
