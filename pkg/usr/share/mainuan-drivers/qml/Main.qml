import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts
import QtQuick.Window

Controls.ApplicationWindow {
    id: root
    visible: false
    width: 1180
    height: 780
    minimumWidth: 760
    minimumHeight: 560
    title: tr.t("app_title")
    Component.onCompleted: { fitToScreen(); visible = true }

    function fitToScreen() {
        const availW = Screen.desktopAvailableWidth > 0 ? Screen.desktopAvailableWidth : Screen.width
        const availH = Screen.desktopAvailableHeight > 0 ? Screen.desktopAvailableHeight : Screen.height
        const maxW = Math.max(400, availW - 48)
        const maxH = Math.max(360, availH - 96)
        minimumWidth = Math.min(760, maxW)
        minimumHeight = Math.min(560, maxH)
        width = Math.max(minimumWidth, Math.min(Math.round(availW * 0.88), 2000, maxW))
        height = Math.max(minimumHeight, Math.min(Math.round(availH * 0.88), 1300, maxH))
        x = Screen.virtualX + Math.max(0, Math.round((availW - width) / 2))
        y = Screen.virtualY + Math.max(0, Math.round((availH - height) / 2) - 16)
    }

    // The window follows the system light/dark mode and accent colour.
    property bool dark: app.darkTheme
    property color accent: app.accentColor
    property color pageColor: dark ? "#1b1f26" : "#f2f4f7"
    property color surfaceColor: dark ? "#242a33" : "#ffffff"
    property color elevatedColor: dark ? "#2d3440" : "#f7f8fa"
    property color borderColor: dark ? "#3d4653" : "#d6dbe3"
    property color textColor: dark ? "#f1f4f8" : "#20252d"
    property color mutedColor: dark ? "#aeb8c8" : "#657080"
    property color successColor: dark ? "#7fdda5" : "#258b4b"
    property color warningColor: dark ? "#f2c46d" : "#94600b"
    property color errorColor: dark ? "#ff8f87" : "#c0392b"

    property string currentPage: "hardware"
    property string currentColor: "#1fa3b8"
    property var folded: ({})
    property bool sidebarExpanded: false
    property real sidebarWidth: sidebarExpanded ? 304 : 80
    Behavior on sidebarWidth { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }

    palette.window: pageColor
    palette.windowText: textColor
    palette.base: surfaceColor
    palette.text: textColor
    palette.button: elevatedColor
    palette.buttonText: textColor
    palette.highlight: accent
    palette.toolTipBase: elevatedColor
    palette.toolTipText: textColor

    function go(page, color) {
        if (drivers.busy && false) return
        currentPage = page
        currentColor = color
    }

    function groupHasCurrent(key) {
        for (let n of app.navigation) if (n.type === "page" && n.group === key && n.page === currentPage) return true
        return false
    }

    // Asks before anything that changes the system; opens the link or runs the job otherwise.
    function request(action) {
        if (action.kind === "job" && action.confirm && action.confirm.length > 0) {
            confirmDialog.action = action
            confirmDialog.open()
        } else {
            drivers.runAction(action)
        }
    }

    onClosing: (close) => {
        if (drivers.busy) {
            close.accepted = false
            noticeDialog.title = tr.t("app_title")
            noticeDialog.text = tr.t("close_busy")
            noticeDialog.open()
        }
    }

    Connections {
        target: drivers
        function onNotice(title, text) {
            noticeDialog.title = title
            noticeDialog.text = text
            noticeDialog.open()
        }
    }

    background: Rectangle { color: root.pageColor }

    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ------------------------------------------------------------------ sidebar
        Rectangle {
            id: sidebar
            Layout.fillHeight: true
            Layout.preferredWidth: root.sidebarWidth
            color: root.dark ? "#20252d" : "#e7ebf1"
            border.color: root.borderColor
            border.width: 1
            clip: true

            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 12
                spacing: 6

                SidebarButton {
                    Layout.fillWidth: true
                    collapsed: !root.sidebarExpanded
                    iconFile: "menu"
                    label: root.sidebarExpanded ? tr.t("sidebar_collapse") : tr.t("sidebar_expand")
                    dark: root.dark
                    accent: root.accent
                    mutedColor: root.mutedColor
                    textColor: root.textColor
                    onClicked: root.sidebarExpanded = !root.sidebarExpanded
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.topMargin: 4
                    Layout.bottomMargin: 6
                    spacing: 10
                    Item { Layout.fillWidth: !root.sidebarExpanded; visible: !root.sidebarExpanded; Layout.preferredWidth: 0 }
                    Image {
                        Layout.preferredWidth: root.sidebarExpanded ? 44 : 40
                        Layout.preferredHeight: root.sidebarExpanded ? 44 : 40
                        Layout.alignment: root.sidebarExpanded ? Qt.AlignLeft : Qt.AlignHCenter
                        Layout.leftMargin: root.sidebarExpanded ? 4 : 0
                        source: app.logoSource
                        sourceSize: Qt.size(128, 128)
                        smooth: true
                        fillMode: Image.PreserveAspectFit
                    }
                    Controls.Label {
                        visible: root.sidebarExpanded
                        Layout.fillWidth: true
                        text: tr.t("app_title")
                        font.pixelSize: 18
                        font.weight: Font.Bold
                        color: root.textColor
                        elide: Text.ElideRight
                    }
                    Item { Layout.fillWidth: !root.sidebarExpanded; visible: !root.sidebarExpanded; Layout.preferredWidth: 0 }
                }

                Item {
                    id: navHolder
                    Layout.fillWidth: true
                    Layout.fillHeight: true

                Flickable {
                    id: navFlick
                    anchors.fill: parent
                    contentWidth: width
                    contentHeight: navColumn.implicitHeight
                    clip: true
                    boundsBehavior: Flickable.StopAtBounds
                    // The scroll bar lives in the empty gutter to the right of the list, so it never covers icons or names.
                    Controls.ScrollBar.vertical: Controls.ScrollBar {
                        id: navBar
                        parent: navHolder
                        x: navHolder.width + 3
                        y: 0
                        width: 6
                        height: navHolder.height
                        policy: Controls.ScrollBar.AsNeeded
                        padding: 0
                        contentItem: Rectangle {
                            implicitWidth: 4
                            radius: 2
                            color: root.mutedColor
                            opacity: navBar.pressed ? 0.9 : (navBar.hovered ? 0.7 : 0.45)
                        }
                        background: Item {}
                    }

                    Column {
                        id: navColumn
                        width: navFlick.width
                        spacing: 2

                        Repeater {
                            model: app.navigation
                            delegate: Item {
                                id: entry
                                required property var modelData
                                readonly property bool isGroup: modelData.type === "group"
                                readonly property bool isAbout: modelData.type === "page" && modelData.group === ""
                                readonly property bool isFolded: root.folded[modelData.group] === true
                                visible: !isAbout && (isGroup || !isFolded || !root.sidebarExpanded)
                                width: navColumn.width
                                height: !visible ? 0 : (isGroup ? (root.sidebarExpanded ? 38 : 12) : 46)

                                // Collapsed sidebar: a thin divider where a group starts.
                                Rectangle {
                                    visible: entry.isGroup && !root.sidebarExpanded
                                    anchors.centerIn: parent
                                    width: parent.width - 24
                                    height: 1
                                    color: root.borderColor
                                }

                                // Expanded sidebar: the menu title (Drivers / Instalar Drivers), foldable.
                                Controls.Button {
                                    id: groupButton
                                    visible: entry.isGroup && root.sidebarExpanded
                                    anchors.fill: parent
                                    readonly property bool hasCurrent: root.groupHasCurrent(entry.modelData.key)
                                    Accessible.name: entry.modelData.title
                                    onClicked: {
                                        const f = Object.assign({}, root.folded)
                                        f[entry.modelData.key] = !(f[entry.modelData.key] === true)
                                        root.folded = f
                                    }
                                    background: Rectangle {
                                        radius: 8
                                        color: groupButton.hovered ? Qt.rgba(1, 1, 1, root.dark ? 0.06 : 0.45) : "transparent"
                                        border.color: groupButton.visualFocus ? root.accent : "transparent"
                                        border.width: groupButton.visualFocus ? 2 : 0
                                    }
                                    contentItem: RowLayout {
                                        spacing: 8
                                        SvgIcon {
                                            size: 18
                                            name: entry.modelData.icon
                                            color: groupButton.hasCurrent ? root.accent : root.mutedColor
                                        }
                                        Controls.Label {
                                            Layout.fillWidth: true
                                            text: entry.modelData.title.toUpperCase()
                                            font.pixelSize: 12
                                            font.weight: Font.Bold
                                            font.letterSpacing: 1
                                            color: groupButton.hasCurrent ? root.accent : root.mutedColor
                                            elide: Text.ElideRight
                                        }
                                        SvgIcon {
                                            size: 18
                                            name: entry.isFolded ? "chevron-right" : "chevron-down"
                                            color: root.mutedColor
                                        }
                                    }
                                }

                                SidebarButton {
                                    visible: !entry.isGroup
                                    anchors.fill: parent
                                    collapsed: !root.sidebarExpanded
                                    iconFile: entry.modelData.icon || ""
                                    label: entry.modelData.title || ""
                                    selected: !entry.isGroup && root.currentPage === entry.modelData.page
                                    dark: root.dark
                                    accent: root.accent
                                    mutedColor: root.mutedColor
                                    textColor: root.textColor
                                    onClicked: root.go(entry.modelData.page, entry.modelData.color)
                                }
                            }
                        }
                    }
                }
                }

                // About lives at the bottom, outside the scrolling list.
                Rectangle { Layout.fillWidth: true; Layout.preferredHeight: 1; color: root.borderColor }
                SidebarButton {
                    Layout.fillWidth: true
                    collapsed: !root.sidebarExpanded
                    iconFile: "info"
                    label: tr.t("nav_about")
                    selected: root.currentPage === "about"
                    dark: root.dark
                    accent: root.accent
                    mutedColor: root.mutedColor
                    textColor: root.textColor
                    onClicked: root.go("about", root.accent)
                }
            }
        }

        // ------------------------------------------------------------------ content
        Item {
            Layout.fillWidth: true
            Layout.fillHeight: true

            Loader {
                id: pageLoader
                anchors.fill: parent
                anchors.bottomMargin: jobPanel.height
                source: root.currentPage === "about" ? "AboutPage.qml" : "CardsPage.qml"
                onLoaded: {
                    item.ui = root
                    if (root.currentPage !== "about") {
                        item.navColor = Qt.binding(() => root.currentColor)
                        item.pageId = Qt.binding(() => root.currentPage)
                        item.confirmRequested.connect(root.request)
                    }
                }
            }

            JobPanel {
                id: jobPanel
                ui: root
                anchors.left: parent.left
                anchors.right: parent.right
                anchors.bottom: parent.bottom
            }
        }
    }

    // ---------------------------------------------------------------------- dialogs
    Controls.Popup {
        id: confirmDialog
        property var action: ({})
        parent: Controls.Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(460, root.width - 48)
        modal: true
        focus: true
        padding: 24
        closePolicy: Controls.Popup.CloseOnEscape
        background: Rectangle { radius: 18; color: root.surfaceColor; border.color: root.borderColor; border.width: 1 }
        Controls.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, root.dark ? 0.55 : 0.35) }
        contentItem: ColumnLayout {
            spacing: 16
            Controls.Label {
                Layout.fillWidth: true
                text: confirmDialog.action.title || ""
                font.pixelSize: 19
                font.weight: Font.Bold
                color: root.textColor
                wrapMode: Text.Wrap
            }
            Controls.Label {
                Layout.fillWidth: true
                text: confirmDialog.action.confirm || ""
                wrapMode: Text.Wrap
                color: root.mutedColor
                lineHeight: 1.2
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 10
                Item { Layout.fillWidth: true }
                ActionButton { text: tr.t("cancel"); primary: false; accent: root.accent; dark: root.dark; onClicked: confirmDialog.close() }
                ActionButton {
                    text: confirmDialog.action.danger ? tr.t("remove") : tr.t("confirm")
                    accent: root.accent
                    danger: confirmDialog.action.danger === true
                    dark: root.dark
                    onClicked: { confirmDialog.close(); drivers.runAction(confirmDialog.action) }
                }
            }
        }
    }

    Controls.Popup {
        id: noticeDialog
        property string title: ""
        property string text: ""
        parent: Controls.Overlay.overlay
        anchors.centerIn: parent
        width: Math.min(460, root.width - 48)
        modal: true
        padding: 24
        background: Rectangle { radius: 18; color: root.surfaceColor; border.color: root.borderColor; border.width: 1 }
        Controls.Overlay.modal: Rectangle { color: Qt.rgba(0, 0, 0, root.dark ? 0.55 : 0.35) }
        contentItem: ColumnLayout {
            spacing: 16
            Controls.Label { Layout.fillWidth: true; text: noticeDialog.title; font.pixelSize: 19; font.weight: Font.Bold; color: root.textColor; wrapMode: Text.Wrap }
            Controls.Label { Layout.fillWidth: true; text: noticeDialog.text; wrapMode: Text.Wrap; color: root.mutedColor; lineHeight: 1.2 }
            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                ActionButton { text: tr.t("close"); accent: root.accent; dark: root.dark; onClicked: noticeDialog.close() }
            }
        }
    }
}
