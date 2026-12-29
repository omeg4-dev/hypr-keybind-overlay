import QtQuick

// What is shown, and the switches for it.
Item {
    id: head
    property var app
    readonly property color ink: app.pal.on_surface

    Row {
        anchors.verticalCenter: parent.verticalCenter; spacing: 12
        Sign { app: head.app; icon: "search"; size: 22; visible: head.app.query !== ""; anchors.verticalCenter: parent.verticalCenter; opacity: 0.75 }
        Text {
            id: title
            anchors.verticalCenter: parent.verticalCenter; textFormat: Text.PlainText
            readonly property string what: head.app.modNames(head.app.filter).join(" + ")
            text: head.app.query ? head.app.query : head.app.mode ? head.app.modeName(head.app.mode)
                : head.app.filter < 0 ? "All shortcuts" : head.app.count === 0 ? "Nothing on " + what : what
            color: head.ink; font.family: head.app.headFont; font.weight: 500; font.pixelSize: 20; font.letterSpacing: -0.3
            Rectangle {                 // the caret
                visible: head.app.query !== ""; x: parent.implicitWidth + 3; width: 2; height: 22; anchors.verticalCenter: parent.verticalCenter; color: head.app.pal.primary
            }
        }
        Text {
            anchors.baseline: title.baseline; textFormat: Text.PlainText
            readonly property int n: head.app.query ? head.app.hits.length : head.app.count
            leftPadding: head.app.query ? 8 : 0
            text: head.app.query && !n ? "nothing found" : n === 0 ? "" : n + (head.app.query ? " found" : head.app.filter < 0 ? "" : n === 1 ? " shortcut" : " shortcuts")
            color: head.ink; opacity: 0.72; font.family: head.app.font; font.weight: 500; font.pixelSize: 15
        }
    }

    Row {
        anchors.right: parent.right; anchors.verticalCenter: parent.verticalCenter; spacing: 12
        Repeater {
            model: head.app.data.modes
            delegate: Pill { required property var modelData; app: head.app; text: modelData.name; on: head.app.mode === modelData.id; alone: true
                onHit: { const now = on; head.app.query = ""; head.app.cur = null; head.app.pinned = -1; head.app.mode = now ? "" : modelData.id } }
        }
        Rectangle {
            width: mods.width + 8; height: head.height; radius: height / 2; color: Qt.alpha(head.app.light ? "white" : "black", head.app.light ? 0.45 : 0.24)
            Row {
                id: mods; x: 4; y: 4
                Repeater { model: ["SUPER", "CTRL", "ALT", "SHIFT"]
                    delegate: Pill { required property string modelData; app: head.app; text: modelData[0] + modelData.slice(1).toLowerCase(); on: head.app.filter > 0 && (head.app.filter & head.app.bits[modelData]) !== 0; onHit: head.app.flip(modelData) } }
            }
        }
    }

    component Pill: Rectangle {
        id: pill
        property var app
        property alias text: words.text
        property bool on: false
        property bool alone: false
        signal hit()
        width: Math.max(66, words.implicitWidth + 30); height: head.height - (alone ? 0 : 8); radius: height / 2
        color: on ? app.pal.primary : alone ? Qt.alpha(head.ink, area.containsMouse ? 0.14 : 0.08) : Qt.alpha(head.ink, area.containsMouse ? 0.10 : 0)
        Behavior on color { ColorAnimation { duration: 90 } }
        Text { id: words; anchors.centerIn: parent; textFormat: Text.PlainText; color: pill.on ? pill.app.pal.on_primary : head.ink; font.family: pill.app.font; font.weight: 700; font.pixelSize: 14 }
        MouseArea { id: area; anchors.fill: parent; hoverEnabled: true; cursorShape: Qt.PointingHandCursor; onClicked: pill.hit() }
    }
}
