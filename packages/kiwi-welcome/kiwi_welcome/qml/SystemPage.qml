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

        Label { text: qsTr("Updates"); font.pixelSize: 22; font.bold: true }

        // ---- Debian branch ----------------------------------------------------
        Label { text: qsTr("Debian branch"); font.bold: true; font.pixelSize: 15; Layout.topMargin: 6 }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.75
            text: qsTr("Kiwi Linux is built on Debian and follows one of its branches. You are on <b>%1</b>.").arg(backend.branch)
            textFormat: Text.StyledText
        }
        ButtonGroup { id: branches }
        Repeater {
            model: [
                { id: "stable", name: qsTr("Stable"), text: qsTr("Changes rarely: security and bug fixes. The safest choice.") },
                { id: "testing", name: qsTr("Testing"), text: qsTr("Recent software that has spent some days in Sid first.") },
                { id: "sid", name: qsTr("Sid (unstable)"), text: qsTr("The newest packages straight away. Expect the odd breakage.") }
            ]
            delegate: RadioButton {
                id: rb
                text: modelData.name
                ButtonGroup.group: branches
                checked: page.chosen === modelData.id
                onToggled: if (checked) page.chosen = modelData.id
                contentItem: Column {
                    leftPadding: rb.indicator.width + rb.spacing
                    Label { text: modelData.id === backend.branch ? qsTr("%1 (current)").arg(modelData.name) : modelData.name; font.bold: true }
                    Label { text: modelData.text; opacity: 0.7; font.pixelSize: 12 }
                }
            }
        }
        Label {
            Layout.fillWidth: true
            visible: ["stable", "testing", "sid"].indexOf(page.chosen) < ["stable", "testing", "sid"].indexOf(backend.branch)
            wrapMode: Text.WordWrap
            color: "#b9770e"
            text: qsTr("Moving to an older branch does not downgrade anything: your packages stay at their current versions until %1 catches up with them.").arg(page.chosen)
        }
        RowLayout {
            Button {
                text: qsTr("Switch to %1").arg(page.chosen)
                enabled: page.chosen !== backend.branch && !backend.working
                highlighted: true
                onClicked: confirm.open()
            }
            Label { text: qsTr("A snapshot is taken first, so you can go back from the boot menu."); opacity: 0.65; font.pixelSize: 12 }
        }

        Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4; Layout.topMargin: 10; Layout.bottomMargin: 6 }

        // ---- kernel -------------------------------------------------------------------
        Label { text: qsTr("CachyOS kernel"); font.bold: true; font.pixelSize: 15 }
        Switch {
            text: qsTr("Check for a new BORE kernel after every start and install it")
            checked: backend.kernelUpdates
            enabled: !backend.working
            onToggled: backend.setKernelUpdates(checked)
        }
        Label { text: backend.kernelInfo; opacity: 0.65; font.pixelSize: 12 }

        Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4; Layout.topMargin: 10; Layout.bottomMargin: 6 }

        // ---- everything ------------------------------------------------------------------
        Label { text: qsTr("Update now"); font.bold: true; font.pixelSize: 15 }
        RowLayout {
            Button {
                text: qsTr("Update everything")
                icon.name: "update-none"
                enabled: !backend.working
                onClicked: backend.updateEverything()
            }
            Label { text: qsTr("Debian packages and Flatpak apps. Kiwi Orchard shows the details."); opacity: 0.65; font.pixelSize: 12 }
        }
    }

    Dialog {
        id: confirm
        anchors.centerIn: Overlay.overlay
        modal: true
        title: qsTr("Switch to Debian %1?").arg(page.chosen)
        standardButtons: Dialog.Cancel | Dialog.Ok
        Label {
            width: 420
            wrapMode: Text.WordWrap
            text: qsTr("Kiwi will take a snapshot, point apt at %1 and run a full upgrade. This downloads a lot and can take a while. Keep the computer plugged in.").arg(page.chosen)
        }
        onAccepted: backend.setBranch(page.chosen)
    }
}
