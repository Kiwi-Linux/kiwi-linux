import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

Page {
    id: page
    background: null

    function load() {
        const s = backend.settings
        if (!s.loaded) return
        number.value = s.NUMBER_LIMIT; important.value = s.NUMBER_LIMIT_IMPORTANT
        schedule.checked = s.TIMELINE_CREATE
        hourly.value = s.TIMELINE_LIMIT_HOURLY; daily.value = s.TIMELINE_LIMIT_DAILY
        weekly.value = s.TIMELINE_LIMIT_WEEKLY; monthly.value = s.TIMELINE_LIMIT_MONTHLY
    }
    Connections { target: backend; function onSettingsChanged() { page.load() } }
    Component.onCompleted: load()

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 16
        spacing: 12
        enabled: backend.settings.loaded && !backend.busy

        Label { text: qsTr("Settings"); font.pixelSize: 18; font.bold: true }

        Label { text: qsTr("Automatic snapshots"); font.bold: true; Layout.topMargin: 8 }
        Label {
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            opacity: 0.75
            text: qsTr("The oldest ones are removed when there are more than this. An update makes two snapshots, one before and one after.")
        }
        GridLayout {
            columns: 2
            columnSpacing: 16
            Label { text: qsTr("Keep from software changes:") }
            SpinBox { id: number; from: 2; to: 100; editable: true }
            Label { text: qsTr("Keep from important changes, like switching the Debian branch:") }
            SpinBox { id: important; from: 1; to: 100; editable: true }
        }

        Switch { id: schedule; Layout.topMargin: 16; text: qsTr("Also make snapshots on a schedule") }
        GridLayout {
            columns: 2
            columnSpacing: 16
            Layout.leftMargin: 24
            enabled: schedule.checked
            Label { text: qsTr("Keep hourly:") }
            SpinBox { id: hourly; from: 0; to: 48; editable: true }
            Label { text: qsTr("Keep daily:") }
            SpinBox { id: daily; from: 0; to: 60; editable: true }
            Label { text: qsTr("Keep weekly:") }
            SpinBox { id: weekly; from: 0; to: 52; editable: true }
            Label { text: qsTr("Keep monthly:") }
            SpinBox { id: monthly; from: 0; to: 24; editable: true }
        }

        Button {
            Layout.topMargin: 16
            text: qsTr("Save")
            icon.name: "document-save"
            highlighted: true
            onClicked: backend.saveSettings({
                NUMBER_LIMIT: number.value, NUMBER_LIMIT_IMPORTANT: important.value, TIMELINE_CREATE: schedule.checked,
                TIMELINE_LIMIT_HOURLY: hourly.value, TIMELINE_LIMIT_DAILY: daily.value,
                TIMELINE_LIMIT_WEEKLY: weekly.value, TIMELINE_LIMIT_MONTHLY: monthly.value })
        }
        Item { Layout.fillHeight: true }
    }
}
