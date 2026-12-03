import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

// A horizontal bar showing a disk's partitions, now or after the chosen change.
Item {
    id: bar
    property var disk
    property string mode: "now"
    implicitHeight: 44

    readonly property var colors: ["#3d6fb6", "#b6803d", "#7d4cb0", "#3da5a5", "#b63d6f", "#8a8f3d"]

    function segments() {
        if (!disk) return []
        var total = disk.size
        var MiB = 1048576
        var a = win.cfg.disk
        var kiwi = { label: "Kiwi Linux", color: win.accent, kiwi: true }
        if (mode === "erase") return [Object.assign({ size: total }, kiwi)]
        var segs = []
        var used = 0
        disk.partitions.forEach(function (p, i) {
            var s = { label: (p.label || p.fstype || p.path.replace("/dev/", "")), size: p.size,
                      color: p.esp ? "#777" : bar.colors[i % bar.colors.length] }
            if (mode === "alongside" && p.path === a.alongside.partition && a.alongside.shrink_to_mib > 0) {
                var keep = a.alongside.shrink_to_mib * MiB
                segs.push(Object.assign({}, s, { size: keep }))
                segs.push(Object.assign({ size: p.size - keep }, kiwi))
            } else {
                segs.push(s)
            }
            used += p.size
        })
        if (mode === "free") {
            var big = disk.free.reduce((m, r) => r.size_mib > (m ? m.size_mib : 0) ? r : m, null)
            if (big) segs.push(Object.assign({ size: big.size_mib * MiB }, kiwi))
        } else if (total - used > 64 * MiB) {
            segs.push({ label: "free", size: total - used, color: "transparent", free: true })
        }
        return segs
    }

    Rectangle {
        anchors.fill: parent
        radius: 4
        color: "transparent"
        border.color: palette.mid
        clip: true
        Row {
            anchors.fill: parent
            anchors.margins: 1
            Repeater {
                model: bar.segments()
                delegate: Rectangle {
                    width: Math.max(3, (bar.width - 2) * modelData.size / bar.disk.size)
                    height: parent.height
                    color: modelData.color
                    border.color: modelData.free ? palette.mid : "transparent"
                    Label {
                        anchors.centerIn: parent
                        width: parent.width - 6
                        horizontalAlignment: Text.AlignHCenter
                        elide: Text.ElideRight
                        visible: parent.width > 50
                        color: modelData.free ? palette.text : "white"
                        font.pixelSize: 11
                        font.bold: modelData.kiwi === true
                        text: modelData.label + "\n" + win.human(modelData.size)
                    }
                }
            }
        }
    }
}
