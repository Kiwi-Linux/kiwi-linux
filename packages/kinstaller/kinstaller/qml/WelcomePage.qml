import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: page
    spacing: 14

    Item { Layout.fillHeight: true }
    Image {
        visible: page.height >= 520     // very short windows: room for the system check first
        Layout.alignment: Qt.AlignHCenter
        source: artDir + "/kiwi-mascot.svg"
        // smaller on short windows, so the system check fits
        sourceSize.width: page.height < 600 ? 110 : 160; sourceSize.height: sourceSize.width
        fillMode: Image.PreserveAspectFit
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        text: qsTr("Welcome to Kiwi Linux")
        font.pixelSize: 28; font.bold: true
    }
    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.preferredWidth: Math.min(520, page.width - 20)
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        opacity: 0.8
        text: qsTr("Kiwi the Bird will walk you through a few questions, then copy Kiwi Linux to your computer. It takes about ten minutes. Nothing changes on your disks until you press Install.")
    }

    // System check: each item rated "recommended", "minimum" or "below"
    // (kiwi_install/requirements.py), with an overall verdict on top.
    readonly property var req: backend.system.requirements || ({ overall: "below", items: [] })
    function levelColor(level) {
        return level === "recommended" ? win.accent : (level === "minimum" ? "#c87f0a" : "#c0392b")
    }
    function itemText(it) {
        switch (it.id) {
        case "cpu":
            return qsTr("Processor threads: %1").arg(it.value) + (it.model ? " · " + it.model : "")
                + (it.level === "recommended" ? "" : "  " + qsTr("(%1 or more recommended)").arg(it.recommended))
        case "memory":
            return qsTr("Memory: %1").arg(win.human(it.value))
                + (it.level === "recommended" ? "" : "  " + qsTr("(%1 recommended)").arg(win.human(it.recommended)))
        case "disk":
            if (it.value === 0) return backend.busy ? qsTr("Looking for disks…") : qsTr("No disk found to install to")
            return qsTr("Largest disk: %1").arg(win.human(it.value))
                + (it.level === "recommended" ? "" : "  " + qsTr("(%1 needed, %2 recommended)").arg(win.human(it.minimum)).arg(win.human(it.recommended)))
        case "ssd":
            return it.value ? qsTr("Solid-state drive (SSD)") : qsTr("Hard disk: works, but an SSD is much faster")
        case "firmware":
            return it.value === "uefi" ? qsTr("UEFI firmware") : qsTr("BIOS (legacy) firmware: supported, UEFI recommended")
        case "network":
            return it.value ? qsTr("Internet connection") : qsTr("No internet connection (optional)")
        case "graphics":
            if (!it.nvidia) return ""
            return it.nvidia_edition ? qsTr("NVIDIA graphics: NVIDIA's driver is included")
                : qsTr("NVIDIA graphics: the NVIDIA edition of Kiwi Linux includes NVIDIA's driver")
        }
        return ""
    }

    Label {
        Layout.alignment: Qt.AlignHCenter
        Layout.topMargin: 6
        Layout.preferredWidth: Math.min(560, page.width - 20)
        horizontalAlignment: Text.AlignHCenter
        wrapMode: Text.WordWrap
        font.bold: true
        color: backend.busy ? palette.text : levelColor(req.overall)
        text: backend.busy ? qsTr("Checking your PC…")
            : req.overall === "recommended" ? qsTr("Your PC meets the recommended requirements.")
            : req.overall === "minimum" ? qsTr("Your PC meets the minimum requirements. Kiwi Linux will run, but some things may be slower.")
            : qsTr("Your PC is below the minimum requirements. Installing may fail, or Kiwi Linux may run poorly.")
    }
    ColumnLayout {
        Layout.alignment: Qt.AlignHCenter
        Layout.maximumWidth: Math.min(620, page.width - 20)
        spacing: 4
        Repeater {
            model: page.req.items
            delegate: Check {
                required property var modelData
                Layout.fillWidth: true
                visible: text !== ""
                level: modelData.level === null || modelData.level === undefined ? "" : modelData.level
                text: page.itemText(modelData)
            }
        }
    }
    Item { Layout.fillHeight: true }

    component Check: RowLayout {
        property string level       // recommended | minimum | below | "" (information)
        property alias text: lbl.text
        spacing: 8
        Label {
            text: level === "recommended" ? "✓" : level === "minimum" ? "!" : level === "below" ? "✗" : "–"
            color: level === "" ? palette.text : page.levelColor(level)
            font.bold: true
            Layout.alignment: Qt.AlignTop
            Layout.preferredWidth: 14
            horizontalAlignment: Text.AlignHCenter
        }
        Label { id: lbl; Layout.fillWidth: true; wrapMode: Text.WordWrap }
    }
}
