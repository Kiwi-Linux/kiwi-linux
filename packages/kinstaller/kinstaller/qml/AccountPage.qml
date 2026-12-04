import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    id: page
    spacing: 12

    property bool nameEdited: false
    property bool hostEdited: false
    // Functions, not bindings: push() runs from the fields' onTextChanged, before a
    // binding on the same text would have been updated.
    function passGood() { return noPass.checked || (pw1.text.length > 0 && pw1.text === pw2.text) }
    function rootGood() { return !rootBox.checked || (rp1.text.length > 0 && rp1.text === rp2.text) }
    readonly property bool ok: backend.validUser(user.text) && backend.validHost(host.text)
                               && (noPass.checked || (pw1.text.length > 0 && pw1.text === pw2.text))
                               && (!rootBox.checked || (rp1.text.length > 0 && rp1.text === rp2.text))

    function slug(s) {
        return s.toLowerCase().normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^a-z0-9]/g, "")
    }
    function push() {
        backend.set("user.fullname", full.text)
        backend.set("user.name", user.text)
        backend.set("user.no_password", noPass.checked)
        backend.set("user.password", !noPass.checked && passGood() ? pw1.text : "")
        backend.set("user.password_hash", "")
        backend.set("hostname", host.text)
        backend.set("root_password", rootBox.checked && rootGood() ? rp1.text : "")
    }

    PageTitle { text: qsTr("Who will use this computer?") }

    Component.onCompleted: {
        var u = win.cfg.user
        if (u.name) { nameEdited = true; hostEdited = true }
        full.text = u.fullname || ""
        user.text = u.name || ""
    }

    GridLayout {
        columns: 2
        columnSpacing: 16
        rowSpacing: 10
        Layout.fillWidth: true

        Label { text: qsTr("Your name") }
        TextField {
            id: full
            Layout.fillWidth: true
            placeholderText: qsTr("Ada Lovelace")
            onTextChanged: {
                if (!page.nameEdited) user.text = page.slug(text.split(" ")[0])
                if (!page.hostEdited && page.slug(text.split(" ")[0]) !== "") host.text = page.slug(text.split(" ")[0]) + "-pc"
                page.push()
            }
        }

        Label { text: qsTr("User name") }
        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true
            TextField {
                id: user
                Layout.fillWidth: true
                onTextEdited: page.nameEdited = true
                onTextChanged: page.push()
            }
            Hint { visible: user.text !== "" && !backend.validUser(user.text); text: qsTr("Lowercase letters, digits, '-' and '_', starting with a letter.") }
        }

        Label { text: qsTr("Computer name") }
        ColumnLayout {
            spacing: 2
            Layout.fillWidth: true
            TextField {
                id: host
                Layout.fillWidth: true
                Component.onCompleted: text = win.cfg.hostname
                onTextEdited: page.hostEdited = true
                onTextChanged: page.push()
            }
            Hint { visible: !backend.validHost(host.text); text: qsTr("Letters, digits and '-' only.") }
        }

        Label { text: qsTr("Password") }
        RowLayout {
            Layout.fillWidth: true
            enabled: !noPass.checked
            TextField { id: pw1; Layout.fillWidth: true; echoMode: TextInput.Password; placeholderText: qsTr("Password"); onTextChanged: page.push() }
            TextField { id: pw2; Layout.fillWidth: true; echoMode: TextInput.Password; placeholderText: qsTr("Repeat"); onTextChanged: page.push() }
        }
        Item { width: 1; visible: mismatch.visible }
        Hint { id: mismatch; visible: !noPass.checked && pw2.text !== "" && pw1.text !== pw2.text; text: qsTr("The passwords do not match.") }

        Item { width: 1 }
        CheckBox {
            id: noPass
            text: qsTr("No password")
            Component.onCompleted: checked = win.cfg.user.no_password === true
            onToggled: {
                if (checked) backend.set("user.autologin", true)
                page.push()
            }
        }
        Item { width: 1; visible: noPass.checked }
        Hint {
            visible: noPass.checked
            Layout.fillWidth: true
            wrapMode: Text.WordWrap
            text: qsTr("Anyone at this computer can log in and change the system; sudo and admin prompts never ask.")
        }

        Item { width: 1 }
        CheckBox {
            text: qsTr("Log in automatically")
            checked: win.cfg.user.autologin
            onToggled: backend.set("user.autologin", checked)
        }
        Item { width: 1 }
        CheckBox {
            id: rootBox
            text: qsTr("Use a separate administrator (root) password")
            onToggled: page.push()
        }
        Item { width: 1; visible: rootBox.checked }
        RowLayout {
            visible: rootBox.checked
            Layout.fillWidth: true
            TextField { id: rp1; Layout.fillWidth: true; echoMode: TextInput.Password; placeholderText: qsTr("Root password"); onTextChanged: page.push() }
            TextField { id: rp2; Layout.fillWidth: true; echoMode: TextInput.Password; placeholderText: qsTr("Repeat"); onTextChanged: page.push() }
        }
    }
    Label {
        Layout.fillWidth: true
        wrapMode: Text.WordWrap
        opacity: 0.7
        text: rootBox.checked ? "" : qsTr("Your account can administer the system with sudo; the root account stays locked.")
    }
    Item { Layout.fillHeight: true }

    component Hint: Label { color: "#c0392b"; font.pixelSize: 12 }
}
