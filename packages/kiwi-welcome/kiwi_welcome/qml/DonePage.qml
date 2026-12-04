import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 14
    Item { Layout.fillHeight: true }
    Image {
        Layout.alignment: Qt.AlignHCenter
        source: artDir + "/kiwi-logo.svg"
        sourceSize.width: 120; sourceSize.height: 120
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        text: qsTr("You're all set")
        font.pixelSize: 26; font.bold: true
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: 540
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        opacity: 0.8
        text: qsTr("Enjoy Kiwi Linux. A few places worth knowing:")
    }
    GridLayout {
        Layout.alignment: Qt.AlignHCenter
        columns: 2
        columnSpacing: 10; rowSpacing: 10
        Button { text: "Kiwi Orchard"; icon.name: "kiwi-orchard"; Layout.fillWidth: true; onClicked: backend.openOrchard() }
        Button { text: qsTr("System Settings"); icon.name: "systemsettings"; Layout.fillWidth: true; onClicked: backend.run("settings") }
        Button { text: qsTr("Kiwi Linux website"); icon.name: "internet-web-browser"; Layout.fillWidth: true; onClicked: backend.run("website") }
        Button { text: qsTr("Snapshots and recovery"); icon.name: "document-revert"; Layout.fillWidth: true; onClicked: backend.run("snapshots") }
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.topMargin: 10
        opacity: 0.6
        font.pixelSize: 12
        text: qsTr("In a terminal: orchard install, orchard upgrade, kiwi-branch, kiwi-kernel-update")
    }
    Item { Layout.fillHeight: true }
}
