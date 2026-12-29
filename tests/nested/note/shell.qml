import Quickshell
import Quickshell.Wayland
import QtQuick
// Something that pops up and goes away, like a notification
ShellRoot {
    id: r
    property bool up: true
    Timer { running: true; interval: 500; onTriggered: r.up = false }
    PanelWindow { visible: r.up; implicitWidth: 300; implicitHeight: 90; anchors { top: true; right: true } color: "#cc885522"; WlrLayershell.layer: WlrLayer.Overlay; WlrLayershell.namespace: "note" }
}
