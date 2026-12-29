import QtQuick

// One icon of the bundled font.
Text {
    property var app
    property string icon: ""
    property real size: 24
    text: app.icons[icon] || ""
    font.family: app.iconFamily; font.pixelSize: size
    color: app.pal.on_surface
}
