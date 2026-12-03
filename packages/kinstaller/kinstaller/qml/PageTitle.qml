import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    property alias text: title.text
    property alias subtitle: sub.text
    spacing: 4
    Layout.fillWidth: true
    Layout.bottomMargin: 6
    Label { id: title; font.pixelSize: 22; font.bold: true }
    Label {
        id: sub
        visible: text !== ""
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        opacity: 0.75
    }
}
