import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.impl

ApplicationWindow {
    id: win
    width: 980
    height: 680
    minimumWidth: 760
    minimumHeight: 500
    visible: true
    title: "Kiwi Nest"

    readonly property color accent: "#5A8F29"
    readonly property color accentDark: "#1E4D2B"
    property string section: startPage
    property int chosen: backend.bootedSnapshot      // the snapshot on the Restore page

    function restoreFrom(number) { chosen = number; section = "restore" }
    function size(bytes) {
        if (bytes >= 1073741824) return qsTr("%1 GB").arg((bytes / 1073741824).toFixed(1))
        return qsTr("%1 MB").arg(Math.round(bytes / 1048576))
    }

    Connections {
        target: backend
        function onMessage(text) { toast.show(text) }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ---- navigation (same look as Kinstaller, Kiwi Welcome and Orchard) --------
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 210
            color: win.accentDark
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 16
                spacing: 4
                RowLayout {
                    spacing: 10
                    Image { source: "image://theme/kiwi-logo"; sourceSize.width: 36; sourceSize.height: 36 }
                    Label { text: "Nest"; color: "white"; font.pixelSize: 19; font.bold: true }
                }
                Item { height: 20 }
                NavItem { name: "snapshots"; text: qsTr("Snapshots"); iconName: "view-list-details" }
                NavItem { name: "restore"; text: qsTr("Restore"); iconName: "edit-undo" }
                NavItem { name: "storage"; text: qsTr("Storage"); iconName: "drive-harddisk" }
                Item { Layout.fillHeight: true }
                NavItem { name: "settings"; text: qsTr("Settings"); iconName: "configure" }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            // ---- a restored system is waiting -----------------------------------------
            Rectangle {
                Layout.fillWidth: true
                visible: backend.restored
                implicitHeight: restartRow.implicitHeight + 24
                color: Qt.rgba(0.35, 0.56, 0.16, 0.18)
                RowLayout {
                    id: restartRow
                    anchors.fill: parent
                    anchors.margins: 12
                    spacing: 12
                    Image { source: "image://theme/system-reboot"; sourceSize: Qt.size(22, 22) }
                    Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        text: qsTr("The snapshot is in place. Restart now to use it: changes to the system before the restart are lost.")
                    }
                    Button { text: qsTr("Restart now"); highlighted: true; onClicked: backend.restart() }
                }
            }

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                visible: backend.state !== "unavailable" || backend.bootedSnapshot > 0
                currentIndex: ["snapshots", "restore", "storage", "settings"].indexOf(win.section)
                SnapshotsPage { }
                RestorePage { }
                StoragePage { }
                SettingsPage { }
            }

            // ---- no snapshots on this system ----------------------------------------------
            ColumnLayout {
                visible: backend.state === "unavailable" && backend.bootedSnapshot === 0
                Layout.alignment: Qt.AlignCenter
                Layout.fillHeight: true
                Layout.margins: 32
                spacing: 12
                Item { Layout.fillHeight: true }
                Image { Layout.alignment: Qt.AlignHCenter; source: "image://theme/kiwi-nest"; sourceSize: Qt.size(96, 96) }
                Label {
                    Layout.alignment: Qt.AlignHCenter
                    text: qsTr("No snapshots on this system")
                    font.pixelSize: 18; font.bold: true
                }
                Label {
                    Layout.fillWidth: true
                    Layout.maximumWidth: 520
                    Layout.alignment: Qt.AlignHCenter
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    opacity: 0.75
                    text: qsTr("Snapshots need Kiwi Linux installed on a Btrfs disk, which is what the installer does unless you choose ext4. They don't work in the live session.")
                }
                Label {
                    Layout.fillWidth: true
                    Layout.maximumWidth: 520
                    Layout.alignment: Qt.AlignHCenter
                    horizontalAlignment: Text.AlignHCenter
                    wrapMode: Text.WordWrap
                    opacity: 0.5
                    font.pixelSize: 12
                    text: backend.problem
                }
                Button { Layout.alignment: Qt.AlignHCenter; text: qsTr("Try again"); onClicked: backend.refresh() }
                Item { Layout.fillHeight: true }
            }

            // ---- running task -------------------------------------------------------------
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 52
                visible: backend.task !== ""
                color: Qt.darker(palette.window, 1.04)
                RowLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    spacing: 12
                    BusyIndicator { running: backend.task !== ""; Layout.preferredWidth: 28; Layout.preferredHeight: 28 }
                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 2
                        Label { text: backend.status; elide: Text.ElideRight; Layout.fillWidth: true }
                        ProgressBar {
                            Layout.fillWidth: true
                            indeterminate: backend.progress < 0
                            value: Math.max(0, backend.progress)
                        }
                    }
                    Button { visible: backend.task === "scrub"; text: qsTr("Cancel"); onClicked: backend.cancelScrub() }
                }
            }
        }
    }

    // Closing in the middle of a restore would hide how it ends
    onClosing: (close) => {
        if (backend.task === "restore") {
            close.accepted = false
            toast.show(qsTr("The system is being restored. Please wait until it is done."))
        }
    }

    // ---- small pieces -------------------------------------------------------
    component NavItem: ItemDelegate {
        id: nav
        property string name
        property string iconName
        readonly property bool current: win.section === name
        Layout.fillWidth: true
        onClicked: win.section = name
        background: Rectangle {
            radius: 6
            color: nav.current ? Qt.rgba(1, 1, 1, 0.14) : (nav.hovered ? Qt.rgba(1, 1, 1, 0.06) : "transparent")
        }
        contentItem: RowLayout {
            spacing: 10
            IconImage {
                Layout.leftMargin: 6
                name: nav.iconName
                sourceSize.width: 18; sourceSize.height: 18
                color: nav.current ? "white" : "#c4dcc9"
            }
            Label {
                Layout.fillWidth: true
                text: nav.text
                color: nav.current ? "white" : "#c4dcc9"
                font.bold: nav.current
                font.pixelSize: 14
                elide: Text.ElideRight
            }
        }
    }

    Popup {
        id: toast
        function show(t) { toastText.text = t; open(); toastTimer.restart() }
        x: (win.width - width) / 2
        y: win.height - height - 80
        padding: 12
        background: Rectangle { color: "#2b2b2b"; radius: 6; opacity: 0.95 }
        Label { id: toastText; color: "white"; wrapMode: Text.WordWrap; width: Math.min(implicitWidth, 560) }
        Timer { id: toastTimer; interval: 6000; onTriggered: toast.close() }
    }
}
