import QtQuick

// A line icon from qml/icons painted in any colour (served by the mdicon image provider).
Item {
    id: icon
    property string name: ""
    property color color: "#000000"
    property int size: 24
    width: size
    height: size

    function hex(c) {
        const h = (v) => ("0" + Math.round(v * 255).toString(16)).slice(-2)
        return h(c.r) + h(c.g) + h(c.b)
    }

    Image {
        anchors.fill: parent
        source: icon.name.length > 0 ? "image://mdicon/" + icon.name + "/" + icon.hex(icon.color) : ""
        sourceSize: Qt.size(icon.size * 2, icon.size * 2)
        smooth: true
        opacity: icon.color.a
    }
}
