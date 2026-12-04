import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ColumnLayout {
    spacing: 14

    PageTitle { text: qsTr("Language, time and keyboard") }

    GridLayout {
        columns: 2
        columnSpacing: 16
        rowSpacing: 12
        Layout.fillWidth: true

        Label { text: qsTr("Language") }
        ComboBox {
            Layout.fillWidth: true
            model: backend.locales
            currentIndex: backend.locales.indexOf(win.cfg.locale)
            onActivated: { backend.set("locale", currentText); backend.setUiLanguage(currentText) }
        }

        Label { text: qsTr("Region") }
        ComboBox {
            id: region
            Layout.fillWidth: true
            model: backend.regions
            currentIndex: backend.regions.indexOf(win.cfg.timezone.indexOf("/") > 0 ? win.cfg.timezone.split("/")[0] : "UTC")
            onActivated: {
                if (currentText === "UTC") { backend.set("timezone", "UTC"); return }
                var c = backend.cities(currentText)
                backend.set("timezone", currentText + "/" + c[0])
            }
        }

        Label { text: qsTr("Time zone"); visible: city.visible }
        ComboBox {
            id: city
            Layout.fillWidth: true
            visible: region.currentText !== "UTC"
            model: backend.cities(region.currentText)
            currentIndex: model.indexOf(win.cfg.timezone.split("/").slice(1).join("/"))
            onActivated: backend.set("timezone", region.currentText + "/" + currentText)
        }

        Label { text: qsTr("Keyboard") }
        ComboBox {
            id: layout
            Layout.fillWidth: true
            model: backend.keymaps
            textRole: "description"
            valueRole: "layout"
            currentIndex: indexOfValue(win.cfg.keyboard.layout)
            onActivated: {
                backend.set("keyboard.layout", currentValue)
                backend.set("keyboard.variant", "")
                backend.applyKeyboard(currentValue)
            }
        }

        Label { text: qsTr("Variant") }
        ComboBox {
            Layout.fillWidth: true
            model: backend.variants(win.cfg.keyboard.layout)
            textRole: "description"
            valueRole: "name"
            currentIndex: Math.max(0, indexOfValue(win.cfg.keyboard.variant))
            onActivated: backend.set("keyboard.variant", currentValue)
        }

        Item { width: 1 }
        TextField {
            Layout.fillWidth: true
            placeholderText: qsTr("Type here to test your keyboard")
        }
    }
    Item { Layout.fillHeight: true }
}
