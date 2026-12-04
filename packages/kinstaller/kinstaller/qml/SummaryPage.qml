import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 12
    readonly property var c: win.cfg
    readonly property var problems: { win.cfg; return backend.problems() }

    PageTitle { text: qsTr("Ready to install"); subtitle: qsTr("Check that everything looks right.") }

    GridLayout {
        columns: 2
        columnSpacing: 24
        rowSpacing: 8
        Row2 { k: qsTr("Disk"); v: {
            var d = c.disk
            if (d.mode === "manual") return d.manual.map(p => p.device + " → " + p.mountpoint + (p.format ? " " + qsTr("(format %1)").arg(p.filesystem) : "")).join("\n")
            return ({ erase: qsTr("%1, erase everything").arg(d.device), alongside: qsTr("%1, alongside %2").arg(d.device).arg(d.alongside.partition), free: qsTr("%1, free space").arg(d.device) })[d.mode]
        } }
        Row2 { k: qsTr("File system"); v: (c.disk.encrypt ? qsTr("%1, encrypted").arg(c.disk.filesystem) : c.disk.filesystem) }
        Row2 { k: qsTr("Boot loader"); v: (c.disk.bootloader === "grub" ? "GRUB" : "systemd-boot") + " (" + backend.firmware.toUpperCase() + ")" }
        Row2 { k: qsTr("Language"); v: c.locale }
        Row2 { k: qsTr("Keyboard"); v: c.keyboard.layout + (c.keyboard.variant ? " (" + c.keyboard.variant + ")" : "") }
        Row2 { k: qsTr("Time zone"); v: c.timezone }
        Row2 { k: qsTr("User"); v: (c.user.fullname ? c.user.fullname + " (" + c.user.name + ")" : c.user.name) + (c.user.no_password ? " · " + qsTr("no password") : "") }
        Row2 { k: qsTr("Computer name"); v: c.hostname }
        Row2 { k: qsTr("Debian branch"); v: c.branch }
        Row2 { k: qsTr("Kernel updates"); v: c.kernel_updates ? qsTr("on") : qsTr("off") }
    }

    Label {
        Layout.fillWidth: true
        Layout.topMargin: 8
        wrapMode: Text.WordWrap
        font.bold: true
        text: problems.length ? qsTr("Before you can install:") + "\n• " + problems.join("\n• ") : win.summaryWarning()
        color: problems.length ? "#c0392b" : palette.text
    }
    Item { Layout.fillHeight: true }
    Button {
        text: qsTr("Save these settings…")
        flat: true
        icon.name: "document-save"
        onClicked: saved.text = backend.saveConfig("/tmp/kiwi-install.json")
                   ? qsTr("Saved to /tmp/kiwi-install.json (passwords as hashes, no passphrase). kiwiinstall --config can use it.")
                   : qsTr("Could not save.")
    }
    Label { id: saved; opacity: 0.7; font.pixelSize: 12 }

    component Row2: Item {
        property string k
        property string v
        Layout.columnSpan: 2
        Layout.fillWidth: true
        implicitHeight: Math.max(kl.implicitHeight, vl.implicitHeight)
        Label { id: kl; text: k; opacity: 0.7; width: 140 }
        Label { id: vl; text: v; x: 150; width: parent.width - 150; wrapMode: Text.WordWrap }
    }
}
