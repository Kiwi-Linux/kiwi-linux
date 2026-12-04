import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 10
    readonly property int pending: backend.drivers.filter(d => d.selected && !d.installed).length

    RowLayout {
        Layout.fillWidth: true
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Label { text: qsTr("Drivers"); font.pixelSize: 22; font.bold: true }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                opacity: 0.75
                text: qsTr("Kiwi looked at your hardware. The recommended ones are already ticked.")
            }
        }
        Button {
            text: qsTr("Install")
            highlighted: true
            icon.name: "download"
            enabled: pending > 0 && !backend.working
            onClicked: backend.installDrivers()
        }
    }

    ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        contentWidth: availableWidth
        clip: true
        ColumnLayout {
            width: parent.width
            spacing: 8
            Repeater {
                model: backend.drivers
                delegate: Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: row.implicitHeight + 20
                    radius: 6
                    color: palette.base
                    border.color: Qt.rgba(0, 0, 0, 0.1)
                    RowLayout {
                        id: row
                        anchors.fill: parent
                        anchors.margins: 10
                        spacing: 12
                        CheckBox {
                            enabled: !modelData.installed
                            checked: modelData.installed || modelData.selected
                            onToggled: backend.selectDriver(modelData.id, checked)
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            RowLayout {
                                Label { text: modelData.title; font.bold: true }
                                Label {
                                    visible: modelData.recommended && !modelData.installed
                                    text: qsTr("Recommended"); color: win.accent; font.pixelSize: 11
                                }
                                Label { visible: modelData.installed; text: qsTr("Installed"); color: win.accent; font.pixelSize: 11 }
                            }
                            Label { text: modelData.detail; wrapMode: Text.WordWrap; Layout.fillWidth: true; opacity: 0.8 }
                            Label { text: modelData.packages.join(", "); opacity: 0.5; font.pixelSize: 11; font.family: "monospace" }
                        }
                    }
                }
            }
        }
    }
    Label {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        opacity: 0.65
        font.pixelSize: 12
        text: qsTr("Some of these come from Debian's non-free section. NVIDIA's driver is compiled for your kernel during installation, which takes a few minutes; restart afterwards.")
    }
}
