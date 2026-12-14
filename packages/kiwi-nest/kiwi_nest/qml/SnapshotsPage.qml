import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Page {
    id: page
    background: null

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            Label {
                Layout.fillWidth: true
                text: qsTr("Snapshots")
                font.pixelSize: 18; font.bold: true
            }
            Button {
                text: qsTr("New snapshot…")
                icon.name: "list-add"
                highlighted: true
                enabled: !backend.busy && backend.state === "ready"
                onClicked: { nameDialog.number = 0; nameField.text = ""; nameDialog.open() }
            }
        }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.75
            text: qsTr("Kiwi Linux takes a snapshot of the system before every software change. Your home folder is not part of it, and snapshots are on the same disk, so they don't replace a backup.")
        }

        ListView {
            id: list
            Layout.fillWidth: true
            Layout.fillHeight: true
            clip: true
            spacing: 2
            model: backend.snapshots
            delegate: ItemDelegate {
                id: row
                required property var modelData
                width: list.width
                hoverEnabled: true
                onClicked: win.restoreFrom(modelData.number)
                contentItem: RowLayout {
                    spacing: 12
                    Image { source: "image://theme/" + row.modelData.icon; sourceSize: Qt.size(24, 24) }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 1
                        Label { Layout.fillWidth: true; text: row.modelData.title; elide: Text.ElideRight }
                        Label {
                            Layout.fillWidth: true
                            opacity: 0.6; font.pixelSize: 12
                            elide: Text.ElideRight
                            text: "#" + row.modelData.number + "  ·  " + row.modelData.date
                                  + (row.modelData.measured ? "  ·  " + win.size(row.modelData.space) : "")
                                  + (row.modelData.protected ? "  ·  " + qsTr("kept until you delete it") : "")
                        }
                    }
                    ToolButton {
                        icon.name: row.modelData.protected ? "object-locked" : "object-unlocked"
                        opacity: row.modelData.protected ? 1 : 0.5
                        enabled: !backend.busy
                        onClicked: backend.protect(row.modelData.number, !row.modelData.protected)
                        ToolTip.visible: hovered
                        ToolTip.text: row.modelData.protected ? qsTr("Let automatic cleanup remove it") : qsTr("Protect from automatic cleanup")
                        Accessible.name: ToolTip.text
                    }
                    ToolButton {
                        icon.name: "edit-rename"
                        visible: row.modelData.manual
                        enabled: !backend.busy
                        onClicked: {
                            nameDialog.number = row.modelData.number
                            nameField.text = row.modelData.title
                            nameDialog.open()
                        }
                        ToolTip.visible: hovered; ToolTip.text: qsTr("Rename")
                        Accessible.name: ToolTip.text
                    }
                    ToolButton {
                        icon.name: "edit-delete"
                        enabled: !backend.busy
                        onClicked: { deleteDialog.snapshot = row.modelData; deleteDialog.open() }
                        ToolTip.visible: hovered; ToolTip.text: qsTr("Delete")
                        Accessible.name: ToolTip.text
                    }
                    Button { text: qsTr("Restore…"); onClicked: win.restoreFrom(row.modelData.number) }
                }
            }
            ScrollBar.vertical: ScrollBar { }

            Label {
                anchors.centerIn: parent
                width: Math.min(parent.width - 48, 420)
                horizontalAlignment: Text.AlignHCenter
                wrapMode: Text.WordWrap
                opacity: 0.7
                visible: list.count === 0
                text: backend.state === "loading" ? qsTr("Loading…")
                    : qsTr("No snapshots yet. The next software change makes one, or make one yourself.")
            }
        }
    }

    Dialog {
        id: nameDialog
        property int number: 0
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 420)
        modal: true
        title: number ? qsTr("Rename snapshot") : qsTr("New snapshot")
        onOpened: { nameField.forceActiveFocus(); nameField.selectAll() }
        ColumnLayout {
            width: parent.width
            spacing: 8
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: qsTr("A name that tells you later why you made it:")
            }
            TextField {
                id: nameField
                Layout.fillWidth: true
                maximumLength: 120
                placeholderText: qsTr("Before trying new drivers")
                onAccepted: nameDialog.accept()
            }
            Label {
                Layout.fillWidth: true
                visible: nameDialog.number === 0
                wrapMode: Text.WordWrap
                opacity: 0.7; font.pixelSize: 12
                text: qsTr("Snapshots you make yourself are kept until you delete them.")
            }
        }
        footer: DialogButtonBox {
            Button {
                text: nameDialog.number ? qsTr("Rename") : qsTr("Create")
                highlighted: true
                DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole
            }
            Button { text: qsTr("Cancel"); DialogButtonBox.buttonRole: DialogButtonBox.RejectRole }
        }
        onAccepted: number ? backend.rename(number, nameField.text) : backend.create(nameField.text)
    }

    Dialog {
        id: deleteDialog
        property var snapshot: ({})
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 420)
        modal: true
        title: qsTr("Delete this snapshot?")
        Label {
            width: parent.width
            wrapMode: Text.WordWrap
            text: qsTr("“%1” from %2 will be gone for good. The system you are using now doesn't change.")
                  .arg(deleteDialog.snapshot.title || "").arg(deleteDialog.snapshot.date || "")
        }
        footer: DialogButtonBox {
            Button { text: qsTr("Delete"); DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole }
            Button { text: qsTr("Cancel"); DialogButtonBox.buttonRole: DialogButtonBox.RejectRole }
        }
        onAccepted: backend.remove(snapshot.number)
    }
}
