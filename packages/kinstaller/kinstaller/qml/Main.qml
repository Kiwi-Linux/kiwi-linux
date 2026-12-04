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
    title: qsTr("Install Kiwi Linux")

    readonly property color accent: "#5A8F29"
    readonly property color accentDark: "#1E4D2B"
    readonly property var cfg: backend.config
    readonly property int gib: 1024 * 1024 * 1024
    property int page: startPage
    property bool installing: false
    property bool finished: false
    property bool failed: false
    property string errorText: ""

    readonly property var steps: [qsTr("Welcome"), qsTr("Location"), qsTr("Disk"), qsTr("Account"), qsTr("System"), qsTr("Summary"), qsTr("Install")]

    function human(bytes) {
        return bytes >= gib ? qsTr("%1 GiB").arg((bytes / gib).toFixed(1)) : qsTr("%1 MiB").arg(Math.round(bytes / 1048576))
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
                    text: qsTr("Firmware: %1").arg(backend.firmware.toUpperCase())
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

                // Each page scrolls on its own, so a page taller than the window (small or
                // scaled screens) neither pushes the buttons off-screen nor, while hidden,
                // resizes the page that is showing.
                PageScroll { WelcomePage { } }
                PageScroll { LocationPage { } }
                PageScroll { DiskPage { id: disk } }
                PageScroll { AccountPage { id: account } }
                PageScroll { SystemPage { } }
                PageScroll { SummaryPage { } }
                PageScroll { InstallPage { } }
            }

            // ---- navigation ------------------------------------------------
            Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4 }
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: 14
                visible: win.page < 6
                spacing: 8
                Button {
                    text: qsTr("Terminal installer")
                    flat: true
                    icon.name: "utilities-terminal"
                    onClicked: quitDialog.open()
                }
                Item { Layout.fillWidth: true }
                Button {
                    text: qsTr("Back")
                    enabled: win.page > 0
                    icon.name: "go-previous"
                    onClicked: win.page--
                }
                Button {
                    id: next
                    text: win.page === 5 ? qsTr("Install") : qsTr("Next")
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
        title: qsTr("Start the installation?")
        standardButtons: Dialog.Cancel | Dialog.Ok
        Label {
            width: 420
            wrapMode: Text.WordWrap
            text: summaryWarning() + "\n\n" + qsTr("This cannot be undone.")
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
        title: qsTr("Use the terminal installer?")
        standardButtons: Dialog.Cancel | Dialog.Ok
        Label {
            width: 420
            wrapMode: Text.WordWrap
            text: qsTr("Kinstaller will close and kiwiinstall will open in a terminal. It offers the same options as a menu, and can save and load install.json files.")
        }
        onAccepted: { backend.terminalInstaller(); Qt.quit() }
    }

    function summaryWarning() {
        var d = cfg.disk
        if (d.mode === "erase") return qsTr("Everything on %1 will be erased.").arg(d.device)
        if (d.mode === "alongside") return qsTr("%1 will be shrunk to %2. Have a backup ready.").arg(d.alongside.partition).arg(human(d.alongside.shrink_to_mib * 1048576))
        if (d.mode === "free") return qsTr("Kiwi Linux will be installed into the free space on %1.").arg(d.device)
        return qsTr("The partitions marked for formatting will be erased.")
    }

    // A page fills the view when it fits and scrolls when it does not.
    component PageScroll: Flickable {
        id: ps
        default property Item content
        clip: true
        contentWidth: width
        contentHeight: content ? Math.max(height, content.implicitHeight) : height
        boundsBehavior: Flickable.StopAtBounds
        ScrollBar.vertical: ScrollBar { }
        onContentChanged: if (content) {
            content.parent = ps.contentItem
            content.width = Qt.binding(() => ps.width)
            content.height = Qt.binding(() => ps.contentHeight)
        }
        // Keep the field being typed in visible.
        function reveal(item) {
            var y = item.mapToItem(ps.contentItem, 0, 0).y
            if (y < contentY) contentY = Math.max(0, y - 8)
            else if (y + item.height > contentY + height)
                contentY = Math.min(contentHeight - height, y + item.height - height + 8)
        }
    }
    onActiveFocusItemChanged: {
        for (var p = activeFocusItem; p; p = p.parent)
            if (p.reveal !== undefined && p.content !== undefined) { p.reveal(activeFocusItem); break }
    }
}
