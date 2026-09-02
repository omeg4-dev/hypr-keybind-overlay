"""The Lua parser, checked without a display.

The overlay imports GTK at module scope, which a test runner has no business
starting, so the GObject stack is stubbed out before the file is loaded. The
parser itself touches none of it.
"""
import importlib.util
import pathlib
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent


class Anything:
    """Answers to any attribute and any call. Enough GTK to load the file."""

    def __getattr__(self, name):
        return Anything()

    def __call__(self, *args, **kwargs):
        return Anything()

    def __mro_entries__(self, bases):
        # The overlay subclasses Gtk.Application. Stand in as a plain object
        # so the class body still defines its methods.
        return (object,)


def _stub(name, **attrs):
    module = types.ModuleType(name)
    for key, value in attrs.items():
        setattr(module, key, value)
    module.__getattr__ = lambda _name: Anything()
    sys.modules[name] = module
    return module


@pytest.fixture(scope="module")
def overlay():
    _stub("gi", require_version=lambda *a: None)
    _stub("gi.repository", **{n: Anything()
                              for n in ("Gdk", "Gio", "GLib", "Gtk", "Pango",
                                        "PangoCairo", "Gtk4LayerShell")})
    _stub("cairo")
    spec = importlib.util.spec_from_file_location(
        "keybind_overlay", ROOT / "keybind-overlay.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def binds(overlay):
    return overlay.parse_bindings(str(ROOT / "keybindings.example.lua"))


def test_it_reads_every_binding(binds):
    assert len(binds) == 23


def test_it_files_them_under_their_section_heading(binds):
    assert {b.category for b in binds} >= {
        "Windows", "Focus", "Workspaces", "Launching", "Media", "Session"}


def test_a_modifier_chain_is_split_into_mods_and_a_key(overlay):
    mods, key = overlay.parse_combo("SUPER + SHIFT + 1")
    assert mods == ["SUPER", "SHIFT"]
    assert key == "1"


def test_a_bare_key_has_no_modifiers(overlay):
    assert overlay.parse_combo("XF86AudioPlay") == ([], "XF86AudioPlay")


def test_a_missing_config_is_empty_rather_than_an_error(overlay):
    assert overlay.parse_bindings("/nonexistent/keybindings.lua") == []


def test_commented_out_binds_are_ignored(overlay, tmp_path):
    config = tmp_path / "k.lua"
    config.write_text('-- hl.bind("SUPER + X", hl.dsp.window.close())\n'
                      'hl.bind("SUPER + Y", hl.dsp.window.close())\n')
    assert len(overlay.parse_bindings(str(config))) == 1
