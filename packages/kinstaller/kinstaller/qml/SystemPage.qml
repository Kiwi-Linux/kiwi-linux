import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 12

    PageTitle {
        text: qsTr("Updates")
        subtitle: qsTr("Kiwi Linux follows a Debian branch. You can switch later in Kiwi Welcome.")
    }

    ButtonGroup { id: branches }
    Repeater {
        model: [
            { id: "stable", name: qsTr("Stable"), text: qsTr("Changes rarely. Security and bug fixes only.") },
            { id: "testing", name: qsTr("Testing (recommended)"), text: qsTr("Recent software that has been tried for a while.") },
            { id: "sid", name: qsTr("Sid"), text: qsTr("The newest packages first. Things break now and then.") }
        ]
        delegate: RadioButton {
            id: rb
            text: modelData.name
            ButtonGroup.group: branches
            checked: win.cfg.branch === modelData.id
            onToggled: if (checked) backend.set("branch", modelData.id)
            contentItem: Column {
                leftPadding: rb.indicator.width + rb.spacing
                Label { text: modelData.name; font.bold: true }
                Label { text: modelData.text; opacity: 0.7; font.pixelSize: 12 }
            }
        }
    }

    Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4; Layout.topMargin: 8 }

    Switch {
        text: qsTr("Keep the CachyOS kernel up to date")
        checked: win.cfg.kernel_updates
        onToggled: backend.set("kernel_updates", checked)
    }
    Label {
        Layout.fillWidth: true
        Layout.leftMargin: 4
        wrapMode: Text.WordWrap
        opacity: 0.7
        text: qsTr("Kiwi checks for a new BORE kernel a couple of minutes after every start and installs it in the background. A snapshot is taken first.")
    }
    Item { Layout.fillHeight: true }
}
