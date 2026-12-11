import QtQuick
import QtQuick.Controls as Controls

// A button of a card: filled (primary), outlined, or red outlined (danger).
Controls.Button {
    id: btn
    property color accent: "#1fa3b8"
    property bool primary: true
    property bool danger: false
    property bool dark: false
    property color dangerColor: dark ? "#ff8f87" : "#c0392b"
    property color baseColor: danger ? dangerColor : accent

    implicitHeight: 36
    leftPadding: 16
    rightPadding: 16
    font.weight: Font.DemiBold
    opacity: enabled ? 1.0 : 0.45

    background: Rectangle {
        radius: 9
        color: btn.primary && !btn.danger ? (btn.down ? Qt.darker(btn.baseColor, 1.15) : (btn.hovered ? Qt.lighter(btn.baseColor, 1.08) : btn.baseColor))
                                          : (btn.hovered ? Qt.rgba(btn.baseColor.r, btn.baseColor.g, btn.baseColor.b, 0.14) : "transparent")
        border.width: btn.primary && !btn.danger ? 0 : 1.5
        border.color: btn.baseColor
        Rectangle {
            anchors.fill: parent
            radius: 9
            color: "transparent"
            border.width: btn.visualFocus ? 2 : 0
            border.color: btn.dark ? "#ffffff" : "#20252d"
        }
    }
    contentItem: Controls.Label {
        text: btn.text
        horizontalAlignment: Text.AlignHCenter
        verticalAlignment: Text.AlignVCenter
        font: btn.font
        color: btn.primary && !btn.danger ? "#ffffff" : btn.baseColor
    }
}
