import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.impl

ApplicationWindow {
    id: win
    width: 1000
    height: 680
    minimumWidth: 820
    minimumHeight: 540
    visible: true
    title: "Kiwi Welcome"

    readonly property color accent: "#5A8F29"
    readonly property color accentDark: "#1E4D2B"
    readonly property var pages: [
        { id: "welcome", name: qsTr("Welcome"), icon: "go-home" },
        { id: "apps", name: qsTr("Apps"), icon: "view-list-icons" },
        { id: "drivers", name: qsTr("Drivers"), icon: "show-gpu-effects" },
        { id: "system", name: qsTr("Updates"), icon: "update-none" },
        { id: "done", name: qsTr("All set"), icon: "checkmark" }
    ]
    property int page: Math.max(0, pages.findIndex(p => p.id === startPage))

    Connections {
        target: backend
        function onMessage(text) { toast.show(text) }
        function onLogLine(line) { log.append(line) }
    }

    RowLayout {
        anchors.fill: parent
        spacing: 0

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
                    Image { source: artDir + "/kiwi-logo.svg"; sourceSize.width: 36; sourceSize.height: 36 }
                    Label { text: "Kiwi Linux"; color: "white"; font.pixelSize: 19; font.bold: true }
                }
                Item { height: 20 }
                Repeater {
                    model: win.pages
                    delegate: ItemDelegate {
                        id: nav
                        readonly property bool current: index === win.page
                        Layout.fillWidth: true
                        onClicked: win.page = index
                        background: Rectangle {
                            radius: 6
                            color: nav.current ? Qt.rgba(1, 1, 1, 0.14) : (nav.hovered ? Qt.rgba(1, 1, 1, 0.06) : "transparent")
                        }
                        // same as Kiwi Orchard's sidebar
                        contentItem: RowLayout {
                            spacing: 10
                            IconImage {
                                Layout.leftMargin: 6
                                name: modelData.icon
                                sourceSize.width: 18; sourceSize.height: 18
                                color: nav.current ? "white" : "#c4dcc9"
                            }
                            Label {
                                Layout.fillWidth: true
                                text: modelData.name
                                color: nav.current ? "white" : "#c4dcc9"
                                font.bold: nav.current
                                font.pixelSize: 14
                                elide: Text.ElideRight
                            }
                        }
                    }
                }
                Item { Layout.fillHeight: true }
                RowLayout {
                    spacing: 4
                    CheckBox {
                        id: auto
                        checked: backend.autostart
                        onToggled: backend.setAutostart(checked)
                    }
                    Label {
                        text: qsTr("Show at login")
                        color: "#c4dcc9"
                        MouseArea { anchors.fill: parent; onClicked: { auto.toggle(); backend.setAutostart(auto.checked) } }
                    }
                }
            }
        }

        ColumnLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            spacing: 0

            StackLayout {
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: 26
                currentIndex: win.page
                WelcomePage { }
                AppsPage { }
                DriversPage { }
                SystemPage { }
                DonePage { }
            }

            // ---- running tasks + log --------------------------------------------
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: details.checked ? 230 : 52
                visible: backend.working || details.checked
                color: Qt.darker(palette.window, 1.05)
                ColumnLayout {
                    anchors.fill: parent
                    anchors.margins: 10
                    RowLayout {
                        Layout.fillWidth: true
                        spacing: 12
                        BusyIndicator { running: backend.working; visible: running; Layout.preferredWidth: 28; Layout.preferredHeight: 28 }
                        ColumnLayout {
                            Layout.fillWidth: true
                            spacing: 2
                            Label { text: backend.working ? backend.status : qsTr("Finished"); elide: Text.ElideRight; Layout.fillWidth: true }
                            ProgressBar {
                                Layout.fillWidth: true
                                visible: backend.working
                                indeterminate: backend.progress < 0
                                value: Math.max(0, backend.progress)
                            }
                        }
                        Label { visible: backend.waiting > 0; text: qsTr("%1 more").arg(backend.waiting); opacity: 0.7 }
                        Button { id: details; checkable: true; text: checked ? qsTr("Hide details") : qsTr("Details"); flat: true }
                    }
                    ScrollView {
                        visible: details.checked
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        TextArea {
                            id: log
                            readOnly: true
                            font.family: "monospace"
                            font.pixelSize: 11
                            wrapMode: TextEdit.NoWrap
                            onTextChanged: cursorPosition = length
                        }
                    }
                }
            }

            Rectangle { Layout.fillWidth: true; height: 1; color: palette.mid; opacity: 0.4 }
            RowLayout {
                Layout.fillWidth: true
                Layout.margins: 12
                Item { Layout.fillWidth: true }
                Button { text: qsTr("Back"); visible: win.page > 0; icon.name: "go-previous"; onClicked: win.page-- }
                Button {
                    text: win.page === win.pages.length - 1 ? qsTr("Close") : qsTr("Next")
                    highlighted: true
                    icon.name: win.page === win.pages.length - 1 ? "dialog-ok" : "go-next"
                    onClicked: win.page === win.pages.length - 1 ? Qt.quit() : win.page++
                }
            }
        }
    }

    Popup {
        id: toast
        function show(t) { toastText.text = t; open(); toastTimer.restart() }
        x: (win.width - width) / 2
        y: win.height - height - 90
        padding: 12
        background: Rectangle { color: "#2b2b2b"; radius: 6; opacity: 0.95 }
        Label { id: toastText; color: "white"; wrapMode: Text.WordWrap; width: Math.min(implicitWidth, 560) }
        Timer { id: toastTimer; interval: 7000; onTriggered: toast.close() }
    }
}
