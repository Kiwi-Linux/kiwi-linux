import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 18

    Item { Layout.fillHeight: true }
    Image {
        Layout.alignment: Qt.AlignHCenter
        source: artDir + "/kiwi-mascot.svg"
        sourceSize.width: 200; sourceSize.height: 200
        fillMode: Image.PreserveAspectFit
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        text: qsTr("Welcome to Kiwi Linux")
        font.pixelSize: 28; font.bold: true
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: 520
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        opacity: 0.8
        text: qsTr("Kiwi the Bird will walk you through a few questions, then copy Kiwi Linux to your computer. It takes about ten minutes. Nothing changes on your disks until you press Install.")
    }

    // Quick system check
    ColumnLayout {
        Layout.alignment: Qt.AlignHCenter
        Layout.topMargin: 10
        spacing: 4
        Check {
            ok: backend.system.disks !== undefined && backend.system.disks.some(d => !d.live_medium && d.size >= 20 * win.gib)
            text: backend.busy ? qsTr("Looking for disks…") : qsTr("A disk with at least 20 GiB")
        }
        Check { ok: (backend.system.memory || 0) >= 2 * win.gib; text: qsTr("At least 2 GiB of memory (%1)").arg(win.human(backend.system.memory || 0)) }
        Check { ok: backend.system.network === true; optional: true; text: qsTr("Internet connection (optional)") }
    }
    Item { Layout.fillHeight: true }

    component Check: RowLayout {
        property bool ok
        property bool optional: false
        property alias text: lbl.text
        spacing: 8
        Label {
            text: ok ? "✓" : (optional ? "–" : "✗")
            color: ok ? win.accent : (optional ? palette.text : "#c0392b")
            font.bold: true
        }
        Label { id: lbl }
    }
}
