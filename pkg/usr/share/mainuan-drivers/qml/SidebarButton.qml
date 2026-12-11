import QtQuick
import QtQuick.Controls as Controls

// Sidebar entry: line icon painted in the text/accent colour, plus a label.
Controls.Button {
    id: control

    property bool selected: false
    property bool collapsed: false
    property string label: ""
    property string iconFile: ""
    property bool dark: false
    property color accent: "#1fa3b8"
    property color mutedColor: "#697286"
    property color textColor: "#202532"

    readonly property int iconSize: 24

    implicitHeight: 46
    implicitWidth: collapsed ? 52 : 196
    leftPadding: collapsed ? (width - iconSize) / 2 : 16
    rightPadding: collapsed ? (width - iconSize) / 2 : 12
    Accessible.name: label
    Controls.ToolTip.visible: collapsed && hovered
    Controls.ToolTip.text: label

    background: Rectangle {
        radius: 10
        color: control.selected ? Qt.rgba(control.accent.r, control.accent.g, control.accent.b, control.dark ? 0.20 : 0.12)
                                : (control.hovered ? Qt.rgba(1, 1, 1, control.dark ? 0.07 : 0.50) : "transparent")
        border.color: control.visualFocus ? control.accent
                    : (control.selected ? Qt.rgba(control.accent.r, control.accent.g, control.accent.b, 0.45) : "transparent")
        border.width: control.visualFocus ? 2 : (control.selected ? 1 : 0)
        Rectangle {
            visible: control.selected
            width: 3
            height: parent.height * 0.5
            radius: 2
            anchors.left: parent.left
            anchors.leftMargin: 2
            anchors.verticalCenter: parent.verticalCenter
            color: control.accent
        }
    }

    contentItem: Row {
        spacing: 12
        layoutDirection: Qt.LeftToRight
        SvgIcon {
            anchors.verticalCenter: parent.verticalCenter
            size: control.iconSize
            name: control.iconFile
            color: control.selected ? control.accent : (control.hovered || control.visualFocus ? control.textColor : control.mutedColor)
        }
        Controls.Label {
            visible: !control.collapsed
            width: control.width - control.leftPadding - control.rightPadding - control.iconSize - 12
            anchors.verticalCenter: parent.verticalCenter
            text: control.label
            color: control.selected ? control.accent : control.textColor
            elide: Text.ElideRight
            font.weight: control.selected ? Font.DemiBold : Font.Normal
        }
    }
}
