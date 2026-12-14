import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Page {
    background: null
    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12

        Label { text: qsTr("Storage"); font.pixelSize: 18; font.bold: true }

        Frame {
            Layout.fillWidth: true
            ColumnLayout {
                anchors.fill: parent
                spacing: 8
                Label { text: qsTr("System disk"); font.bold: true }
                Rectangle {
                    readonly property real share: backend.disk.used / Math.max(1, backend.disk.total)
                    Layout.fillWidth: true
                    implicitHeight: 8
                    radius: 4
                    color: Qt.rgba(0.5, 0.5, 0.5, 0.25)
                    Rectangle {
                        width: Math.max(8, parent.width * parent.share); height: 8; radius: 4
                        color: parent.share > 0.9 ? "#da4453" : win.accent
                    }
                }
                Label {
                    opacity: 0.75
                    text: qsTr("%1 free of %2").arg(win.size(backend.disk.free)).arg(win.size(backend.disk.total))
                }
            }
        }

        Frame {
            Layout.fillWidth: true
            ColumnLayout {
                anchors.fill: parent
                spacing: 8
                RowLayout {
                    Layout.fillWidth: true
                    Label { Layout.fillWidth: true; text: qsTr("Space used by snapshots"); font.bold: true }
                    Button { text: qsTr("Measure"); enabled: !backend.busy && backend.snapshots.length > 0; onClicked: backend.measure() }
                }
                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.75
                    text: backend.measured
                          ? qsTr("The Snapshots page now shows how much space each one frees when you delete it. Data that several snapshots share is freed only when the last of them is gone.")
                          : qsTr("A snapshot only takes space for what changed after it was made. Measuring reads all of them and can take a few minutes.")
                }
            }
        }

        Frame {
            Layout.fillWidth: true
            ColumnLayout {
                anchors.fill: parent
                spacing: 8
                RowLayout {
                    Layout.fillWidth: true
                    Label { Layout.fillWidth: true; text: qsTr("Check the disk for errors"); font.bold: true }
                    Button { text: qsTr("Check now"); enabled: !backend.busy; onClicked: backend.scrub() }
                }
                Label {
                    Layout.fillWidth: true
                    wrapMode: Text.WordWrap
                    opacity: 0.75
                    text: qsTr("Reads everything on the disk and compares it with its checksums. You can keep working meanwhile.")
                }
                Label {
                    Layout.fillWidth: true
                    visible: text !== ""
                    wrapMode: Text.WordWrap
                    font.bold: true
                    text: ({
                        clean: qsTr("No errors found."),
                        corrected: qsTr("Errors were found and repaired. If it happens again, the disk may be failing: make a backup."),
                        damaged: qsTr("Some data is damaged and can't be repaired. Make a backup of your files now: the disk may be failing."),
                        cancelled: qsTr("The check was cancelled.")
                    })[backend.scrubResult] || ""
                }
            }
        }
        Item { Layout.fillHeight: true }
    }
}
