import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 16
    Item { Layout.fillHeight: true }
    Image {
        Layout.alignment: Qt.AlignHCenter
        source: artDir + "/kiwi-mascot.svg"
        sourceSize.width: 210; sourceSize.height: 210
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        text: "Hello! I'm Kiwi."
        font.pixelSize: 28; font.bold: true
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: 560
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        opacity: 0.8
        text: "Let's get your new system ready. In a few steps you can pick your apps, install drivers "
            + "for your hardware and choose how Kiwi Linux keeps itself up to date. "
            + "Everything here can be changed later: open Kiwi Welcome from the app menu any time."
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        visible: backend.live
        text: "You are in the live session: changes here are lost when you restart."
        color: "#b9770e"
    }
    Item { Layout.fillHeight: true }
}
