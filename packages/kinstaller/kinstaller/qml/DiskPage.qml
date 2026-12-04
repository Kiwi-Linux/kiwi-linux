import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ScrollView {
    id: page
    contentWidth: availableWidth
    clip: true

    readonly property int minInstall: 20 * 1024        // MiB
    readonly property var d: win.cfg.disk
    readonly property var disks: (backend.system.disks || []).filter(x => !x.live_medium)
    readonly property var disk: disks.find(x => x.path === d.device) || null
    readonly property var shrinkable: disk ? disk.partitions.filter(p => ["ntfs", "ext4", "btrfs"].indexOf(p.fstype) >= 0) : []
    readonly property var bigFree: disk ? disk.free.filter(r => r.size_mib >= minInstall) : []
    property var minSizes: ({})
    readonly property var shrinkPart: shrinkable.find(p => p.path === d.alongside.partition) || null

    readonly property bool ok: {
        if (!disk && d.mode !== "manual") return false
        if (d.mode === "alongside") return shrinkPart !== null && d.alongside.shrink_to_mib > 0
        if (d.mode === "free") return bigFree.length > 0
        if (d.mode === "manual") {
            var mps = d.manual.map(p => p.mountpoint)
            return mps.indexOf("/") >= 0 && (backend.firmware !== "uefi" || mps.indexOf("/boot/efi") >= 0)
        }
        if (d.encrypt) return d.passphrase.length > 0
        return disk.size >= minInstall * 1048576
    }

    Connections {
        target: backend
        function onMinSizeReady(part, mib) {
            var m = Object.assign({}, page.minSizes); m[part] = mib; page.minSizes = m
            if (part === d.alongside.partition && d.alongside.shrink_to_mib === 0) page.suggestShrink()
        }
    }

    function suggestShrink() {
        if (!shrinkPart) return
        var size = Math.floor(shrinkPart.size / 1048576)
        var min = minSizes[shrinkPart.path] || 0
        var room = size - min
        backend.set("disk.alongside.shrink_to_mib", Math.max(min + 1024, size - Math.max(minInstall, Math.floor(room / 2))))
    }

    ColumnLayout {
        width: page.availableWidth
        spacing: 12

        PageTitle {
            text: qsTr("Where should Kiwi Linux go?")
            subtitle: backend.busy ? qsTr("Looking at your disks…") : ""
        }

        RowLayout {
            Layout.fillWidth: true
            ComboBox {
                id: diskBox
                Layout.fillWidth: true
                model: page.disks.map(x => x.path + " — " + win.human(x.size) + "  " + (x.model || x.transport || ""))
                currentIndex: page.disks.findIndex(x => x.path === d.device)
                onActivated: backend.set("disk.device", page.disks[currentIndex].path)
            }
            Button {
                text: qsTr("Rescan")
                icon.name: "view-refresh"
                ToolTip.text: qsTr("Look for disks again")
                ToolTip.visible: hovered
                onClicked: backend.refresh()
            }
        }

        Label { text: qsTr("Now"); opacity: 0.7; visible: page.disk !== null }
        DiskBar { disk: page.disk; mode: "now"; Layout.fillWidth: true; visible: page.disk !== null }

        ButtonGroup { id: modes }
        ModeButton {
            mode: "erase"
            text: qsTr("Erase disk and install Kiwi Linux")
            detail: page.disk ? qsTr("Everything on %1 will be deleted.").arg(page.disk.path) : qsTr("Everything on the disk will be deleted.")
        }
        ModeButton {
            mode: "alongside"
            enabled: page.shrinkable.length > 0
            text: qsTr("Install alongside the existing system")
            detail: enabled ? qsTr("Shrink a partition to make room. You choose which system to start at boot.")
                            : qsTr("There is no partition here that can be shrunk.")
        }
        ModeButton {
            mode: "free"
            enabled: page.bigFree.length > 0
            text: qsTr("Use the free space")
            detail: enabled ? qsTr("%1 not used by any partition.").arg(win.human(Math.max(...page.bigFree.map(r => r.size_mib)) * 1048576))
                            : qsTr("There is no unpartitioned space of 20 GiB or more.")
        }
        ModeButton {
            mode: "manual"
            text: qsTr("Manual partitioning")
            detail: qsTr("Choose partitions and mount points yourself.")
        }

        // --- alongside: which partition and how much -----------------------
        ColumnLayout {
            visible: d.mode === "alongside"
            Layout.fillWidth: true
            Layout.leftMargin: 28
            spacing: 8
            ComboBox {
                Layout.fillWidth: true
                model: page.shrinkable.map(p => p.path + "  " + p.fstype + "  " + win.human(p.size) + "  " + (p.label || ""))
                currentIndex: page.shrinkable.findIndex(p => p.path === d.alongside.partition)
                displayText: currentIndex < 0 ? qsTr("Choose the partition to shrink…") : currentText
                onActivated: {
                    var p = page.shrinkable[currentIndex]
                    backend.set("disk.alongside", {"partition": p.path, "shrink_to_mib": 0})
                    if (page.minSizes[p.path] === undefined) backend.requestMinSize(p.path)
                    else page.suggestShrink()
                }
            }
            Label {
                visible: page.shrinkPart !== null && page.minSizes[d.alongside.partition] === undefined
                text: qsTr("Checking how far it can shrink…")
                opacity: 0.7
            }
            RowLayout {
                visible: page.shrinkPart !== null && page.minSizes[d.alongside.partition] !== undefined
                Layout.fillWidth: true
                readonly property int total: page.shrinkPart ? Math.floor(page.shrinkPart.size / 1048576) : 0
                readonly property int lo: (page.minSizes[d.alongside.partition] || 0) + 1024
                readonly property int hi: total - page.minInstall
                Label { text: (page.shrinkPart ? (page.shrinkPart.label || page.shrinkPart.fstype) : "") + "\n" + win.human(slider.value * 1048576) }
                Slider {
                    id: slider
                    Layout.fillWidth: true
                    from: parent.lo; to: Math.max(parent.lo, parent.hi)
                    enabled: parent.hi > parent.lo
                    stepSize: 1024
                    value: d.alongside.shrink_to_mib
                    onMoved: backend.set("disk.alongside.shrink_to_mib", Math.round(value))
                }
                Label { text: "Kiwi Linux\n" + win.human((parent.total - slider.value) * 1048576); horizontalAlignment: Text.AlignRight }
            }
            Label {
                visible: page.shrinkPart !== null && page.minSizes[d.alongside.partition] !== undefined
                         && (Math.floor(page.shrinkPart.size / 1048576) - page.minInstall) <= (page.minSizes[d.alongside.partition] + 1024)
                color: "#c0392b"
                text: qsTr("This partition is too full to give up 20 GiB.")
            }
        }

        // --- manual -------------------------------------------------------------
        ColumnLayout {
            visible: d.mode === "manual" && page.disk !== null
            Layout.fillWidth: true
            Layout.leftMargin: 28
            spacing: 6
            RowLayout {
                Button {
                    text: qsTr("Open partition editor")
                    icon.name: "partitionmanager"
                    onClicked: if (!backend.openPartitionEditor()) noEditor.visible = true
                }
                Button { text: qsTr("Reload partitions"); icon.name: "view-refresh"; onClicked: backend.refresh() }
                Label { id: noEditor; visible: false; text: qsTr("No partition editor installed."); opacity: 0.7 }
            }
            Repeater {
                model: page.disk ? page.disk.partitions : []
                delegate: RowLayout {
                    Layout.fillWidth: true
                    readonly property var assigned: d.manual.find(m => m.device === modelData.path) || null
                    spacing: 8
                    Label { text: modelData.path; Layout.preferredWidth: 130; font.family: "monospace" }
                    Label { text: (modelData.fstype || "–") + "  " + win.human(modelData.size); Layout.preferredWidth: 130; opacity: 0.8 }
                    ComboBox {
                        id: mp
                        Layout.preferredWidth: 150
                        editable: true
                        model: ["", "/", "/home", "/boot", "/boot/efi", "/var", "/srv", "/opt"]
                        displayText: currentText === "" ? qsTr("(not used)") : currentText
                        currentIndex: assigned ? Math.max(0, model.indexOf(assigned.mountpoint)) : 0
                        editText: assigned ? assigned.mountpoint : ""
                        onActivated: apply()
                        onAccepted: apply()
                        function apply() {
                            var m = editText || currentText
                            var efi = m === "/boot/efi"
                            backend.setManual(modelData.path, m, efi ? (modelData.fstype !== "vfat") : true,
                                              efi ? "vfat" : (fs.currentText === "keep" ? (modelData.fstype || "ext4") : fs.currentText))
                        }
                    }
                    CheckBox {
                        id: fmt
                        text: qsTr("Format")
                        enabled: assigned !== null
                        checked: assigned ? assigned.format : false
                        onToggled: backend.setManual(modelData.path, assigned.mountpoint, checked,
                                                     checked ? (assigned.filesystem === "vfat" ? "vfat" : fs.currentText) : (modelData.fstype || ""))
                    }
                    ComboBox {
                        id: fs
                        Layout.preferredWidth: 100
                        enabled: assigned !== null && assigned.format && assigned.mountpoint !== "/boot/efi"
                        model: ["btrfs", "ext4"]
                        currentIndex: assigned && assigned.filesystem === "ext4" ? 1 : 0
                        onActivated: backend.setManual(modelData.path, assigned.mountpoint, true, currentText)
                    }
                }
            }
            Label {
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                opacity: 0.75
                text: backend.firmware === "uefi" ? qsTr("A partition for / is required, and the EFI system partition at /boot/efi (keep it unformatted if another system uses it).") : qsTr("A partition for / is required.")
            }
        }

        Label { text: qsTr("After"); opacity: 0.7; visible: page.disk !== null && d.mode !== "manual" }
        DiskBar { disk: page.disk; mode: d.mode; Layout.fillWidth: true; visible: page.disk !== null && d.mode !== "manual" }

        // --- options -------------------------------------------------------------
        GroupBox {
            title: qsTr("Options")
            Layout.fillWidth: true
            GridLayout {
                columns: 2
                columnSpacing: 16
                anchors.left: parent.left; anchors.right: parent.right
                Label { text: qsTr("File system") }
                ComboBox {
                    Layout.fillWidth: true
                    model: [qsTr("Btrfs with snapshots (recommended)"), "ext4"]
                    currentIndex: d.filesystem === "ext4" ? 1 : 0
                    enabled: d.mode !== "manual"
                    onActivated: backend.set("disk.filesystem", currentIndex === 1 ? "ext4" : "btrfs")
                }
                Label { text: qsTr("Boot loader") }
                ComboBox {
                    Layout.fillWidth: true
                    model: backend.firmware === "uefi" ? [qsTr("GRUB (recommended)"), "systemd-boot"] : ["GRUB"]
                    currentIndex: d.bootloader === "systemd-boot" ? 1 : 0
                    onActivated: backend.set("disk.bootloader", currentIndex === 1 ? "systemd-boot" : "grub")
                }
                Item { width: 1 }
                CheckBox {
                    id: enc
                    text: qsTr("Encrypt the system (asks for a passphrase at every start)")
                    enabled: d.mode !== "manual"
                    checked: d.encrypt
                    onToggled: backend.set("disk.encrypt", checked)
                }
                Label { text: qsTr("Passphrase"); visible: d.encrypt }
                RowLayout {
                    visible: d.encrypt
                    TextField {
                        id: pass1
                        Layout.fillWidth: true
                        echoMode: TextInput.Password
                        placeholderText: qsTr("Passphrase")
                        onTextChanged: page.setPass()
                    }
                    TextField {
                        id: pass2
                        Layout.fillWidth: true
                        echoMode: TextInput.Password
                        placeholderText: qsTr("Repeat")
                        onTextChanged: page.setPass()
                    }
                }
                Item { width: 1; visible: d.encrypt && pass2.text !== "" && pass1.text !== pass2.text }
                Label {
                    visible: d.encrypt && pass2.text !== "" && pass1.text !== pass2.text
                    text: qsTr("The passphrases do not match.")
                    color: "#c0392b"
                }
            }
        }
    }

    function setPass() {
        backend.set("disk.passphrase", pass1.text === pass2.text ? pass1.text : "")
    }

    component ModeButton: RadioButton {
        id: mb
        property string mode
        property string detail
        ButtonGroup.group: modes
        checked: d.mode === mode
        onToggled: if (checked) backend.set("disk.mode", mode)
        contentItem: Column {
            leftPadding: mb.indicator.width + mb.spacing
            Label { text: mb.text; font.bold: true; opacity: mb.enabled ? 1 : 0.5 }
            Label { text: mb.detail; opacity: 0.7; font.pixelSize: 12 }
        }
    }
}
