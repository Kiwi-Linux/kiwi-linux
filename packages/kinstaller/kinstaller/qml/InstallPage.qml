import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: page
    spacing: 14
    property real progress: 0
    property string stepTitle: qsTr("Starting…")

    readonly property var tips: [
        qsTr("Kiwi the Bird can't fly, but your new kernel is quick: it uses CachyOS's BORE scheduler."),
        qsTr("Btrfs snapshots are taken before every upgrade. Pick one in the GRUB menu to go back in time."),
        qsTr("Kiwi Orchard installs apps from Debian and Flathub in one place."),
        qsTr("Switch between Debian Stable, Testing and Sid any time from Kiwi Welcome."),
        qsTr("Real kiwis lay the largest eggs relative to body size of any bird.")
    ]
    property int tip: 0

    Connections {
        target: backend
        function onInstallStep(id, title) { page.stepTitle = title }
        function onInstallProgress(p) { page.progress = p }
        function onInstallLog(line) { log.append(line) }
    }
    Timer { interval: 9000; running: win.installing; repeat: true; onTriggered: page.tip = (page.tip + 1) % page.tips.length }

    Item { Layout.fillHeight: true }
    Image {
        Layout.alignment: Qt.AlignHCenter
        source: artDir + "/kiwi-mascot.svg"
        sourceSize.width: 170; sourceSize.height: 170
        // a little hop while working
        transform: Translate { id: hop }
        SequentialAnimation {
            running: win.installing
            loops: Animation.Infinite
            NumberAnimation { target: hop; property: "y"; to: -8; duration: 280; easing.type: Easing.OutQuad }
            NumberAnimation { target: hop; property: "y"; to: 0; duration: 280; easing.type: Easing.InQuad }
            PauseAnimation { duration: 1400 }
        }
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        font.pixelSize: 22; font.bold: true
        text: win.finished ? qsTr("All done!") : win.failed ? qsTr("The installation failed") : page.stepTitle
    }
    ProgressBar {
        Layout.fillWidth: true
        Layout.maximumWidth: 520
        Layout.alignment: Qt.AlignHCenter
        visible: !win.failed
        value: page.progress
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: 520
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        opacity: 0.75
        text: win.finished ? qsTr("Kiwi Linux is installed. Restart and remove the installation medium.")
            : win.failed ? win.errorText + "\n\n" + qsTr("The full log is in /var/log/kiwi-install.log.")
            : page.tips[page.tip]
    }
    RowLayout {
        Layout.alignment: Qt.AlignHCenter
        visible: !win.installing
        Button { text: qsTr("Keep trying Kiwi Linux"); onClicked: Qt.quit() }
        Button { text: qsTr("Restart now"); highlighted: true; visible: win.finished; onClicked: backend.reboot() }
        Button { text: qsTr("Back to the summary"); visible: win.failed; onClicked: { win.failed = false; win.page = 5 } }
    }
    Item { Layout.fillHeight: true }

    Button {
        text: details.visible ? qsTr("Hide details") : qsTr("Show details")
        flat: true
        onClicked: details.visible = !details.visible
    }
    ScrollView {
        id: details
        visible: win.failed
        Layout.fillWidth: true
        Layout.preferredHeight: 150
        TextArea { id: log; readOnly: true; font.family: "monospace"; font.pixelSize: 11; wrapMode: TextEdit.Wrap }
    }
}
