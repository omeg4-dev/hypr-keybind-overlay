import QtQuick

// One piece of frosted glass. `x`/`y` are screen coordinates, so the blurred picture lines up with the desktop behind it.
ShaderEffect {
    property var frame
    property bool hasFrame: false
    property color tint: "#16161c"
    property color accent: "transparent"
    property bool light: false
    property real radius: 34
    property real pad: 44
    property real tintA: 0.52
    property real gain: 1.0
    property real edge: 0.20
    property real grain: 0.032
    property real shadow: 0.24
    property real lumCap: 0.30
    property size screen: Qt.size(1, 1)
    readonly property size size: Qt.size(width, height)
    readonly property point origin: Qt.point(x, y)
    property real hasFrameF: hasFrame ? 1 : 0
    property real lightF: light ? 1 : 0
    fragmentShader: "glass.frag.qsb"
}
