import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 10

    RowLayout {
        Layout.fillWidth: true
        ColumnLayout {
            Layout.fillWidth: true
            spacing: 2
            Label { text: qsTr("Pick your apps"); font.pixelSize: 22; font.bold: true }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                opacity: 0.75
                text: qsTr("Tick what you want and press Install. Kiwi Orchard has thousands more.")
            }
        }
        Button { text: qsTr("Open Orchard"); icon.name: "kiwi-orchard"; onClicked: backend.openOrchard() }
        Button {
            text: backend.selectedCount ? qsTr("Install (%1)").arg(backend.selectedCount) : qsTr("Install")
            highlighted: true
            icon.name: "download"
            enabled: backend.selectedCount > 0
            onClicked: backend.installSelected()
        }
    }

    TabBar {
        id: tabs
        Layout.fillWidth: true
        Repeater {
            model: backend.groups
            TabButton { text: modelData.name; width: implicitWidth }
        }
    }

    ScrollView {
        Layout.fillWidth: true
        Layout.fillHeight: true
        contentWidth: availableWidth
        clip: true
        GridLayout {
            id: grid
            width: parent.width
            columns: Math.max(1, Math.floor(width / 330))
            columnSpacing: 10; rowSpacing: 10
            Repeater {
                model: backend.groups.length && tabs.currentIndex >= 0 ? backend.groups[tabs.currentIndex].apps : []
                delegate: ItemDelegate {
                    Layout.fillWidth: true
                    implicitHeight: 74
                    enabled: !modelData.installed
                    onClicked: backend.select(modelData.ref, !modelData.selected)
                    background: Rectangle {
                        radius: 6
                        color: modelData.selected ? Qt.rgba(0.35, 0.56, 0.16, 0.16) : palette.base
                        border.color: modelData.selected ? win.accent : Qt.rgba(0, 0, 0, 0.1)
                        border.width: modelData.selected ? 2 : 1
                    }
                    contentItem: RowLayout {
                        spacing: 12
                        Image {
                            Layout.preferredWidth: 44; Layout.preferredHeight: 44
                            source: modelData.icon
                            sourceSize.width: 44; sourceSize.height: 44
                            fillMode: Image.PreserveAspectFit
                            onStatusChanged: if (status === Image.Error) source = "image://theme/application-x-executable"
                        }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 1
                            Label { text: modelData.name; font.bold: true }
                            Label { text: modelData.summary; opacity: 0.75; elide: Text.ElideRight; Layout.fillWidth: true; font.pixelSize: 12 }
                            Label {
                                text: modelData.installed ? qsTr("Installed") : modelData.source
                                color: modelData.installed ? win.accent : palette.text
                                opacity: modelData.installed ? 1 : 0.55
                                font.pixelSize: 11
                            }
                        }
                        CheckBox {
                            visible: !modelData.installed
                            checked: modelData.selected
                            onToggled: backend.select(modelData.ref, checked)
                        }
                    }
                }
            }
        }
    }
}
