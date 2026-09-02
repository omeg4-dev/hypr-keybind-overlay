# keybind-overlay

Your actual keyboard, floating in glass, with every bound key lit up.

![the overlay](demo.gif)

Press `Super+K` and a full German ISO keyboard fades in over the desktop. Every
key that has a binding is coloured; every key that does not is dark. Hold
`Super` and the board re-filters live to just the Super bindings — add `Shift`
and it narrows again, in real time, as you hold. Let go and it opens back up.

It reads your live Hyprland config, so it can never be out of date the way a
hand-written cheat sheet always is.

## Why it exists

Everyone with a tiling window manager has the same problem: forty keybindings,
and a memory for about twelve of them. The usual answer is a printed list, which
is a document you have to read. This is not a document. It is a picture of the
keyboard in front of you, and the answer to "what was that shortcut" is a shape
rather than a line of text.

## The glass is real

The surface asks Hyprland to blur what is behind it, via a layer rule on the
`keybind-glass` namespace, so the desktop genuinely shows through rather than
being faked with a screenshot.

Add this to your Hyprland config:

```
layerrule = blur, keybind-glass
layerrule = ignorezero, keybind-glass
```

## Install

```sh
paru -S python-gobject gtk4 gtk4-layer-shell   # Arch
install -Dm755 keybind-overlay.py ~/.local/bin/keybind-overlay
```

Then bind it:

```
bind = SUPER, K, exec, ~/.local/bin/keybind-overlay
```

Running it a second time closes the first, so one key toggles it.

## Where the bindings come from

`~/.config/hypr/keybindings.lua` by default — the Lua config format, not
`keybindings.conf`. Point it elsewhere with `--bindings PATH` or
`KEYBIND_OVERLAY_CONFIG`. `keybindings.example.lua` shows the shape it reads:
`hl.bind("SUPER + Q", hl.dsp.window.close())`, with box-drawing comment rules
becoming the section each binding is filed under.

Commands are given readable names where it can — `dolphin` becomes *Files*,
`playerctl next` becomes *Next track* — and fall back to the command itself.
The name table is a dict at the top of the file; add your own.

## Options

```
--layout full|tkl     full includes the number pad (default: full)
--unit N              key size in pixels (default: 62)
--legend              show the modifier legend
--filter MODS         open pre-filtered, e.g. --filter "SUPER SHIFT"
--bindings PATH       config to read
--no-toggle           always open a new instance instead of closing the old one
```

Colours come from Noctalia's wallpaper-derived palette if
`~/.config/hypr/noctalia.conf` is there, and from a built-in fallback if not.

## Tests

```sh
python -m pytest
```

The GTK stack is stubbed out so the parser can be checked without starting a
display.

## Licence

MIT.
