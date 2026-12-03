import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 12

    PageTitle {
        text: "Updates"
        subtitle: "Kiwi Linux follows a Debian branch. You can switch later in Kiwi Welcome."
    }

    ButtonGroup { id: branches }
    Repeater {
        model: [
            { id: "stable", name: "Stable", text: "Changes rarely. Security and bug fixes only." },
            { id: "testing", name: "Testing (recommended)", text: "Recent software that has been tried for a while." },
            { id: "sid", name: "Sid", text: "The newest packages first. Things break now and then." }
        ]
        delegate: RadioButton {
            ButtonGroup.group: branches
            checked: win.cfg.branch === modelData.id
            onToggled: if (checked) backend.set("branch", modelData.id)
            contentItem: ColumnLayout {
                spacing: 0
                anchors.left: parent.indicator.right
                anchors.leftMargin: 8
                Label { text: modelData.name; font.bold: true }
                Label { text: modelData.text; opacity: 0.7; font.pixelSize: 12 }
            }
        }
    }

    Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4; Layout.topMargin: 8 }

    Switch {
        text: "Keep the CachyOS kernel up to date"
        checked: win.cfg.kernel_updates
        onToggled: backend.set("kernel_updates", checked)
    }
    Label {
        Layout.fillWidth: true
        Layout.leftMargin: 4
        wrapMode: Text.WordWrap
        opacity: 0.7
        text: "Kiwi checks for a new BORE kernel a couple of minutes after every start and installs it "
            + "in the background. A snapshot is taken first."
    }
    Item { Layout.fillHeight: true }
}
