import QtQuick

// A key combination as small keys: Super  Ctrl  Q
Row {
    id: caps
    property var app
    property var names: []
    property real h: 26
    property bool strong: false
    spacing: Math.round(h * 0.17)
    Repeater {
        model: caps.names
        delegate: Rectangle {
            required property string modelData
            width: Math.max(caps.h, t.implicitWidth + caps.h * 0.62); height: caps.h; radius: caps.h * 0.29
            color: caps.strong ? caps.app.pal.primary : Qt.alpha(caps.app.pal.on_surface, 0.10)
            Text {
                id: t; anchors.centerIn: parent; text: parent.modelData; textFormat: Text.PlainText
                color: caps.strong ? caps.app.pal.on_primary : caps.app.pal.on_surface
                font.family: caps.app.font; font.weight: 700; font.pixelSize: Math.round(caps.h * 0.5)
            }
        }
    }
}
