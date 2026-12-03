import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 12
    readonly property var c: win.cfg
    readonly property var problems: { win.cfg; return backend.problems() }

    PageTitle { text: "Ready to install"; subtitle: "Check that everything looks right." }

    GridLayout {
        columns: 2
        columnSpacing: 24
        rowSpacing: 8
        Row2 { k: "Disk"; v: {
            var d = c.disk
            if (d.mode === "manual") return d.manual.map(p => p.device + " → " + p.mountpoint + (p.format ? " (format " + p.filesystem + ")" : "")).join("\n")
            return d.device + ({ erase: ", erase everything", alongside: ", alongside " + d.alongside.partition, free: ", free space" })[d.mode]
        } }
        Row2 { k: "File system"; v: c.disk.filesystem + (c.disk.encrypt ? ", encrypted" : "") }
        Row2 { k: "Boot loader"; v: (c.disk.bootloader === "grub" ? "GRUB" : "systemd-boot") + " (" + backend.firmware.toUpperCase() + ")" }
        Row2 { k: "Language"; v: c.locale }
        Row2 { k: "Keyboard"; v: c.keyboard.layout + (c.keyboard.variant ? " (" + c.keyboard.variant + ")" : "") }
        Row2 { k: "Time zone"; v: c.timezone }
        Row2 { k: "User"; v: c.user.fullname ? c.user.fullname + " (" + c.user.name + ")" : c.user.name }
        Row2 { k: "Computer name"; v: c.hostname }
        Row2 { k: "Debian branch"; v: c.branch }
        Row2 { k: "Kernel updates"; v: c.kernel_updates ? "on" : "off" }
    }

    Label {
        Layout.fillWidth: true
        Layout.topMargin: 8
        wrapMode: Text.WordWrap
        font.bold: true
        text: problems.length ? "Before you can install:\n• " + problems.join("\n• ") : win.summaryWarning()
        color: problems.length ? "#c0392b" : palette.text
    }
    Item { Layout.fillHeight: true }
    Button {
        text: "Save these settings…"
        flat: true
        icon.name: "document-save"
        onClicked: saved.text = backend.saveConfig("/tmp/kiwi-install.json")
                   ? "Saved to /tmp/kiwi-install.json (passwords as hashes, no passphrase). kiwiinstall --config can use it."
                   : "Could not save."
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
