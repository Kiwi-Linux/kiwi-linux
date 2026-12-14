import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Page {
    id: page
    background: null

    readonly property var snapshot: backend.snapshots.find(s => s.number === win.chosen) || null
    readonly property string name: snapshot ? snapshot.title + " (" + snapshot.date + ")" : "#" + win.chosen
    property var picked: ({})                  // path -> true
    readonly property int pickedCount: Object.keys(picked).length

    function pick(path, on) {
        const p = Object.assign({}, picked)
        if (on) p[path] = true; else delete p[path]
        picked = p
    }
    function look() { if (tabs.currentIndex === 1 && win.chosen && visible) backend.loadChanges(win.chosen) }

    Connections {
        target: win
        function onChosenChanged() { page.picked = ({}); page.look() }
    }
    onVisibleChanged: look()

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12

        Label { text: qsTr("Restore"); font.pixelSize: 18; font.bold: true }

        Frame {
            Layout.fillWidth: true
            visible: backend.bootedSnapshot > 0
            background: Rectangle {
                radius: 6
                color: Qt.rgba(0.95, 0.6, 0.1, 0.12)
                border.color: Qt.rgba(0.95, 0.6, 0.1, 0.6)
            }
            Label {
                anchors.fill: parent
                wrapMode: Text.WordWrap
                text: qsTr("You started the computer from snapshot %1, and changes you make now are not kept. If everything works, restore it to make it your system again.").arg(backend.bootedSnapshot)
            }
        }

        ComboBox {
            id: chooser
            Layout.fillWidth: true
            visible: backend.snapshots.length > 0
            model: backend.snapshots.map(s => s.title + "  ·  " + s.date + "  ·  #" + s.number)
            currentIndex: backend.snapshots.findIndex(s => s.number === win.chosen)
            displayText: currentIndex < 0 ? qsTr("Choose a snapshot") : currentText
            onActivated: (i) => win.chosen = backend.snapshots[i].number
            // the list is rebuilt after every change: keep pointing at the chosen one
            onModelChanged: currentIndex = Qt.binding(() => backend.snapshots.findIndex(s => s.number === win.chosen))
        }

        TabBar {
            id: tabs
            Layout.fillWidth: true
            visible: backend.bootedSnapshot === 0 && win.chosen > 0
            onCurrentIndexChanged: page.look()
            TabButton { text: qsTr("The whole system") }
            TabButton { text: qsTr("Single files") }
        }

        StackLayout {
            Layout.fillWidth: true
            Layout.fillHeight: true
            currentIndex: tabs.currentIndex
            visible: win.chosen > 0

            // ---- the whole system ----------------------------------------------
            ColumnLayout {
                spacing: 12
                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    text: qsTr("The system goes back to how it was when this snapshot was made. The system you have now is saved as a snapshot first, so you can come back to it.")
                }
                GridLayout {
                    Layout.fillWidth: true
                    columns: 2
                    columnSpacing: 12
                    rowSpacing: 10
                    Image { source: "image://theme/edit-undo"; sourceSize: Qt.size(22, 22); Layout.alignment: Qt.AlignTop }
                    Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        textFormat: Text.StyledText
                        text: qsTr("<b>Goes back:</b> installed apps and updates, system settings, user accounts and passwords, saved Wi-Fi networks, and data that system services keep in /var.")
                    }
                    Image { source: "image://theme/user-home"; sourceSize: Qt.size(22, 22); Layout.alignment: Qt.AlignTop }
                    Label {
                        Layout.fillWidth: true
                        wrapMode: Text.WordWrap
                        textFormat: Text.StyledText
                        text: qsTr("<b>Stays as it is:</b> everything in your home folder, system logs and the other snapshots.")
                    }
                }
                Button {
                    Layout.topMargin: 8
                    text: qsTr("Restore the system…")
                    icon.name: "edit-undo"
                    highlighted: true
                    enabled: !backend.busy && !backend.restored
                    onClicked: systemDialog.open()
                }
                Item { Layout.fillHeight: true }
            }

            // ---- single files ----------------------------------------------------
            ColumnLayout {
                spacing: 8
                RowLayout {
                    Layout.fillWidth: true
                    visible: backend.changesState === "ready" && backend.changeCount > 0
                    TextField {
                        id: filter
                        Layout.fillWidth: true
                        placeholderText: qsTr("Search %1 changed files").arg(backend.changeCount)
                    }
                    Button {
                        text: page.pickedCount ? qsTr("Restore %1 chosen…").arg(page.pickedCount) : qsTr("Restore chosen…")
                        highlighted: page.pickedCount > 0
                        enabled: page.pickedCount > 0 && !backend.busy && !backend.restored
                        onClicked: filesDialog.open()
                    }
                }
                ListView {
                    id: files
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    clip: true
                    reuseItems: true
                    model: backend.changesState === "ready" ? backend.findChanges(filter.text) : []
                    delegate: ItemDelegate {
                        id: file
                        required property var modelData
                        width: files.width
                        onClicked: page.pick(modelData.path, !page.picked[modelData.path])
                        contentItem: RowLayout {
                            CheckBox {
                                checked: page.picked[file.modelData.path] === true
                                onClicked: page.pick(file.modelData.path, !page.picked[file.modelData.path])
                            }
                            Label { Layout.fillWidth: true; text: file.modelData.path; elide: Text.ElideMiddle }
                            Label {
                                opacity: 0.6; font.pixelSize: 12
                                text: file.modelData.change === "added" ? qsTr("new since then")
                                    : file.modelData.change === "removed" ? qsTr("deleted since then") : qsTr("changed")
                            }
                        }
                    }
                    ScrollBar.vertical: ScrollBar { }
                    ColumnLayout {
                        anchors.centerIn: parent
                        visible: files.count === 0
                        BusyIndicator { Layout.alignment: Qt.AlignHCenter; visible: running; running: backend.changesState === "loading" }
                        Label {
                            opacity: 0.7
                            text: backend.changesState === "loading" ? qsTr("Comparing the snapshot with the system…")
                                : backend.changesState === "error" ? qsTr("The snapshot could not be compared.")
                                : backend.changeCount ? qsTr("No file matches the search.") : qsTr("Nothing has changed since this snapshot.")
                        }
                    }
                }
                Label {
                    visible: files.count === 500
                    opacity: 0.7; font.pixelSize: 12
                    text: qsTr("Only the first 500 files are shown. Use the search to find others.")
                }
            }
        }
        Label {
            Layout.fillWidth: true
            visible: win.chosen === 0
            wrapMode: Text.WordWrap
            opacity: 0.75
            text: qsTr("Pick the snapshot to go back to. You can restore the whole system or only single files, and see what changed since then.")
        }
        Item { Layout.fillHeight: true; visible: win.chosen === 0 }
    }

    Dialog {
        id: systemDialog
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 480)
        modal: true
        title: qsTr("Restore the system?")
        Label {
            width: parent.width
            wrapMode: Text.WordWrap
            text: qsTr("The system goes back to “%1”. Apps and updates installed after that are gone, and passwords changed after that go back to the old ones.").arg(page.name)
                  + "\n\n" + qsTr("Save your work first: you need to restart the computer right afterwards.")
        }
        footer: DialogButtonBox {
            Button { text: qsTr("Restore"); highlighted: true; DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole }
            Button { text: qsTr("Cancel"); DialogButtonBox.buttonRole: DialogButtonBox.RejectRole }
        }
        onAccepted: backend.restore(win.chosen)
    }

    Dialog {
        id: filesDialog
        anchors.centerIn: parent
        width: Math.min(parent.width - 48, 480)
        modal: true
        title: qsTr("Restore these files?")
        Label {
            width: parent.width
            wrapMode: Text.WordWrap
            text: qsTr("%1 files go back to how they were in the snapshot. Files that are new since then are deleted. The system you have now is saved as a snapshot first.").arg(page.pickedCount)
        }
        footer: DialogButtonBox {
            Button { text: qsTr("Restore"); highlighted: true; DialogButtonBox.buttonRole: DialogButtonBox.AcceptRole }
            Button { text: qsTr("Cancel"); DialogButtonBox.buttonRole: DialogButtonBox.RejectRole }
        }
        onAccepted: { backend.restoreFiles(win.chosen, Object.keys(page.picked)); page.picked = ({}) }
    }
}
