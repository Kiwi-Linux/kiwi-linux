import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: win
    width: 980
    height: 660
    minimumWidth: 820
    minimumHeight: 560
    visible: true
    title: "Install Kiwi Linux"

    readonly property color accent: "#5A8F29"
    readonly property color accentDark: "#1E4D2B"
    readonly property var cfg: backend.config
    readonly property int gib: 1024 * 1024 * 1024
    property int page: startPage
    property bool installing: false
    property bool finished: false
    property bool failed: false
    property string errorText: ""

    readonly property var steps: ["Welcome", "Location", "Disk", "Account", "System", "Summary", "Install"]

    function human(bytes) {
        return bytes >= gib ? (bytes / gib).toFixed(1) + " GiB" : Math.round(bytes / 1048576) + " MiB"
    }

    // Can the user leave page i?
    function pageOk(i) {
        if (i === 2) return disk.ok
        if (i === 3) return account.ok
        if (i === 5) return backend.problems().length === 0
        return true
    }

    Connections {
        target: backend
        function onInstallFinished(ok, message) {
            win.installing = false
            win.finished = ok
            win.failed = !ok
            win.errorText = message
        }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ---- sidebar ------------------------------------------------------
        Rectangle {
            Layout.fillHeight: true
            Layout.preferredWidth: 220
            color: win.accentDark

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 20
                spacing: 6

                RowLayout {
                    spacing: 10
                    Image {
                        source: artDir + "/kiwi-logo.svg"
                        sourceSize.width: 40; sourceSize.height: 40
                    }
                    Label {
                        text: "Kiwi Linux"
                        color: "white"
                        font.pixelSize: 20; font.bold: true
                    }
                }
                Item { Layout.preferredHeight: 24 }

                Repeater {
                    model: win.steps
                    delegate: RowLayout {
                        spacing: 10
                        Layout.fillWidth: true
                        Rectangle {
                            width: 22; height: 22; radius: 11
                            color: index < win.page ? win.accent : (index === win.page ? "white" : "transparent")
                            border.color: index <= win.page ? "transparent" : "#7fa88a"
                            border.width: 1
                            Label {
                                anchors.centerIn: parent
                                text: index < win.page ? "✓" : (index + 1)
                                color: index === win.page ? win.accentDark : (index < win.page ? "white" : "#a9c7b0")
                                font.pixelSize: 11; font.bold: true
                            }
                        }
                        Label {
                            text: modelData
                            color: index === win.page ? "white" : "#bcd6c2"
                            font.bold: index === win.page
                            font.pixelSize: 14
                        }
                    }
                }
                Item { Layout.fillHeight: true }
                Label {
                    text: "Firmware: " + backend.firmware.toUpperCase()
                    color: "#a9c7b0"; font.pixelSize: 11
                }
            }
        }

        // ---- content ------------------------------------------------------
        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            StackLayout {
                id: stack
                currentIndex: win.page
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 28

                WelcomePage { }
                LocationPage { }
                DiskPage { id: disk }
                AccountPage { id: account }
                SystemPage { }
                SummaryPage { }
                InstallPage { }
            }

            // ---- navigation ------------------------------------------------
            Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4 }
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: 14
                visible: win.page < 6
                spacing: 8
                Button {
                    text: "Terminal installer"
                    flat: true
                    icon.name: "utilities-terminal"
                    onClicked: quitDialog.open()
                }
                Item { Layout.fillWidth: true }
                Button {
                    text: "Back"
                    enabled: win.page > 0
                    icon.name: "go-previous"
                    onClicked: win.page--
                }
                Button {
                    id: next
                    text: win.page === 5 ? "Install" : "Next"
                    highlighted: true
                    icon.name: win.page === 5 ? "run-install" : "go-next"
                    enabled: win.pageOk(win.page) && !backend.busy
                    onClicked: win.page === 5 ? confirm.open() : win.page++
                }
            }
        }
    }

    Dialog {
        id: confirm
        anchors.centerIn: parent
        modal: true
        title: "Start the installation?"
        standardButtons: Dialog.Cancel | Dialog.Ok
        Label {
            width: 420
            wrapMode: Text.WordWrap
            text: summaryWarning() + "\n\nThis cannot be undone."
        }
        onAccepted: {
            win.page = 6
            win.installing = true
            backend.install()
        }
    }

    Dialog {
        id: quitDialog
        anchors.centerIn: parent
        modal: true
        title: "Use the terminal installer?"
        standardButtons: Dialog.Cancel | Dialog.Ok
        Label {
            width: 420
            wrapMode: Text.WordWrap
            text: "Kinstaller will close and kiwiinstall will open in a terminal. It offers the same "
                + "options as a menu, and can save and load install.json files."
        }
        onAccepted: { backend.terminalInstaller(); Qt.quit() }
    }

    function summaryWarning() {
        var d = cfg.disk
        if (d.mode === "erase") return "Everything on " + d.device + " will be erased."
        if (d.mode === "alongside") return d.alongside.partition + " will be shrunk to "
                                          + human(d.alongside.shrink_to_mib * 1048576) + ". Have a backup ready."
        if (d.mode === "free") return "Kiwi Linux will be installed into the free space on " + d.device + "."
        return "The partitions marked for formatting will be erased."
    }
}
