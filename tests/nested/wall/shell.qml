import Quickshell
import Quickshell.Wayland
import QtQuick
// A wallpaper for the nested desktop: WALL=/path/to/picture or a colour
ShellRoot { Variants { model: Quickshell.screens
    PanelWindow {
        id: w
        required property var modelData
        readonly property string wall: Quickshell.env("WALL") || "#204060"
        screen: modelData; WlrLayershell.layer: WlrLayer.Background; WlrLayershell.namespace: "wall"; exclusionMode: ExclusionMode.Ignore
        anchors { top: true; left: true; right: true; bottom: true } color: wall[0] === "#" ? wall : "black"
        Image { anchors.fill: parent; source: w.wall[0] === "/" ? "file://" + w.wall : ""; fillMode: Image.PreserveAspectCrop }
    } } }
