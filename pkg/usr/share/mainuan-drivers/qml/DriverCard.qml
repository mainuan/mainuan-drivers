import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

// One driver / device card: badge, title, text, status chip and its buttons.
Rectangle {
    id: card
    property var info: ({})
    property color accent: "#1fa3b8"
    property bool dark: false
    property color surfaceColor: "#ffffff"
    property color borderColor: "#d6dbe3"
    property color textColor: "#20252d"
    property color mutedColor: "#657080"
    property color successColor: "#258b4b"
    property color warningColor: "#94600b"
    property bool busy: false
    signal activated(var action)

    readonly property string st: info.status || ""
    readonly property color chipColor: st === "installed" ? successColor : (st === "active" ? accent
                                       : (st === "partial" || st === "different" ? warningColor : mutedColor))

    implicitHeight: content.implicitHeight + 36
    radius: 14
    color: surfaceColor
    border.color: borderColor
    border.width: 1

    ColumnLayout {
        id: content
        anchors.fill: parent
        anchors.margins: 18
        spacing: 12

        RowLayout {
            Layout.fillWidth: true
            spacing: 14

            // Badge: outlined short text, like a maker label.
            Rectangle {
                Layout.alignment: Qt.AlignTop
                Layout.preferredWidth: 58
                Layout.preferredHeight: 58
                radius: 14
                color: Qt.rgba(card.accent.r, card.accent.g, card.accent.b, card.dark ? 0.18 : 0.10)
                border.color: Qt.rgba(card.accent.r, card.accent.g, card.accent.b, 0.45)
                border.width: 1
                SvgIcon {
                    anchors.centerIn: parent
                    visible: (info.icon || "").length > 0 && (info.big || "").length > 5
                    size: 28
                    name: info.icon || ""
                    color: card.accent
                }
                Controls.Label {
                    anchors.centerIn: parent
                    width: parent.width - 6
                    horizontalAlignment: Text.AlignHCenter
                    visible: (info.big || "").length > 0 && (info.big || "").length <= 5
                    text: info.big || ""
                    font.pixelSize: (info.big || "").length > 3 ? 12 : 15
                    font.weight: Font.Bold
                    font.letterSpacing: 0.5
                    color: card.accent
                    elide: Text.ElideRight
                }
                SvgIcon {
                    anchors.centerIn: parent
                    visible: (info.big || "").length === 0
                    size: 28
                    name: info.icon || "package"
                    color: card.accent
                }
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    Controls.Label {
                        Layout.fillWidth: true
                        text: info.title || ""
                        wrapMode: Text.Wrap
                        font.pixelSize: 16
                        font.weight: Font.DemiBold
                        color: card.textColor
                    }
                }
                Controls.Label {
                    Layout.fillWidth: true
                    visible: (info.hint || "").length > 0
                    text: info.hint || ""
                    wrapMode: Text.Wrap
                    color: card.mutedColor
                    font.pixelSize: 13
                    lineHeight: 1.15
                }
                Flow {
                    Layout.fillWidth: true
                    spacing: 8
                    Rectangle {
                        visible: (info.statusText || "").length > 0
                        height: 24
                        width: chipText.implicitWidth + 22
                        radius: 12
                        color: Qt.rgba(card.chipColor.r, card.chipColor.g, card.chipColor.b, card.dark ? 0.20 : 0.13)
                        Controls.Label {
                            id: chipText
                            anchors.centerIn: parent
                            text: info.statusText || ""
                            font.pixelSize: 12
                            font.weight: Font.DemiBold
                            color: card.chipColor
                        }
                    }
                    Rectangle {
                        visible: (info.badge || "").length > 0
                        height: 24
                        width: badgeText.implicitWidth + 22
                        radius: 12
                        color: card.accent
                        Controls.Label {
                            id: badgeText
                            anchors.centerIn: parent
                            text: info.badge || ""
                            font.pixelSize: 12
                            font.weight: Font.DemiBold
                            color: "#ffffff"
                        }
                    }
                }
                Controls.Label {
                    Layout.fillWidth: true
                    visible: (info.note || "").length > 0
                    text: info.note || ""
                    wrapMode: Text.Wrap
                    color: card.mutedColor
                    font.pixelSize: 12
                    font.italic: true
                }
            }
        }

        Flow {
            Layout.fillWidth: true
            visible: (info.actions || []).length > 0
            spacing: 8
            Repeater {
                model: info.actions || []
                ActionButton {
                    required property var modelData
                    text: modelData.label
                    accent: card.accent
                    dark: card.dark
                    primary: modelData.primary !== false
                    danger: modelData.danger === true
                    enabled: modelData.enabled !== false && !card.busy
                    Controls.ToolTip.visible: hovered && (modelData.enabled === false) && (modelData.reason || "").length > 0
                    Controls.ToolTip.text: modelData.reason || ""
                    onClicked: card.activated(modelData)
                }
            }
        }
    }
}
