import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ScrollView {
    id: page
    contentWidth: availableWidth
    clip: true
    property string chosen: backend.branch

    ColumnLayout {
        width: page.availableWidth
        spacing: 10

        Label { text: "Updates"; font.pixelSize: 22; font.bold: true }

        // ---- Debian branch ----------------------------------------------------
        Label { text: "Debian branch"; font.bold: true; font.pixelSize: 15; Layout.topMargin: 6 }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.75
            text: "Kiwi Linux is built on Debian and follows one of its branches. You are on <b>"
                + backend.branch + "</b>."
            textFormat: Text.StyledText
        }
        ButtonGroup { id: branches }
        Repeater {
            model: [
                { id: "stable", name: "Stable", text: "Changes rarely: security and bug fixes. The safest choice." },
                { id: "testing", name: "Testing", text: "Recent software that has spent some days in Sid first." },
                { id: "sid", name: "Sid (unstable)", text: "The newest packages straight away. Expect the odd breakage." }
            ]
            delegate: RadioButton {
                id: rb
                text: modelData.name
                ButtonGroup.group: branches
                checked: page.chosen === modelData.id
                onToggled: if (checked) page.chosen = modelData.id
                contentItem: Column {
                    leftPadding: rb.indicator.width + rb.spacing
                    Label { text: modelData.name + (modelData.id === backend.branch ? "  (current)" : ""); font.bold: true }
                    Label { text: modelData.text; opacity: 0.7; font.pixelSize: 12 }
                }
            }
        }
        Label {
            Layout.fillWidth: true
            visible: ["stable", "testing", "sid"].indexOf(page.chosen) < ["stable", "testing", "sid"].indexOf(backend.branch)
            wrapMode: Text.WordWrap
            color: "#b9770e"
            text: "Moving to an older branch does not downgrade anything: your packages stay at their "
                + "current versions until " + page.chosen + " catches up with them."
        }
        RowLayout {
            Button {
                text: "Switch to " + page.chosen
                enabled: page.chosen !== backend.branch && !backend.working
                highlighted: true
                onClicked: confirm.open()
            }
            Label { text: "A snapshot is taken first, so you can go back from the boot menu."; opacity: 0.65; font.pixelSize: 12 }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4; Layout.topMargin: 10; Layout.bottomMargin: 6 }

        // ---- kernel -------------------------------------------------------------------
        Label { text: "CachyOS kernel"; font.bold: true; font.pixelSize: 15 }
        Switch {
            text: "Check for a new BORE kernel after every start and install it"
            checked: backend.kernelUpdates
            enabled: !backend.working
            onToggled: backend.setKernelUpdates(checked)
        }
        Label { text: backend.kernelInfo; opacity: 0.65; font.pixelSize: 12 }

        Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4; Layout.topMargin: 10; Layout.bottomMargin: 6 }

        // ---- everything ------------------------------------------------------------------
        Label { text: "Update now"; font.bold: true; font.pixelSize: 15 }
        RowLayout {
            Button {
                text: "Update everything"
                icon.name: "update-none"
                enabled: !backend.working
                onClicked: backend.updateEverything()
            }
            Label { text: "Debian packages and Flatpak apps. Kiwi Orchard shows the details."; opacity: 0.65; font.pixelSize: 12 }
        }
    }

    Dialog {
        id: confirm
        anchors.centerIn: Overlay.overlay
        modal: true
        title: "Switch to Debian " + page.chosen + "?"
        standardButtons: Dialog.Cancel | Dialog.Ok
        Label {
            width: 420
            wrapMode: Text.WordWrap
            text: "Kiwi will take a snapshot, point apt at " + page.chosen + " and run a full upgrade. "
                + "This downloads a lot and can take a while. Keep the computer plugged in."
        }
        onAccepted: backend.setBranch(page.chosen)
    }
}
