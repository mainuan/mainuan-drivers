import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

// About: logo, name, version and creator.
Item {
    id: page
    property var ui

    Controls.ScrollView {
        anchors.fill: parent
        contentWidth: availableWidth
        clip: true

        ColumnLayout {
            width: parent.width
            spacing: 0

            Item { Layout.preferredHeight: 48 }

            Rectangle {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: Math.min(560, page.width - 56)
                implicitHeight: box.implicitHeight + 72
                radius: 24
                color: page.ui.surfaceColor
                border.color: page.ui.borderColor
                border.width: 1

                ColumnLayout {
                    id: box
                    anchors.fill: parent
                    anchors.margins: 36
                    spacing: 10

                    Image {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.preferredWidth: 144
                        Layout.preferredHeight: 144
                        source: app.logoSource
                        sourceSize: Qt.size(288, 288)
                        fillMode: Image.PreserveAspectFit
                        smooth: true
                        Accessible.name: tr.t("app_title")
                    }
                    Controls.Label {
                        Layout.alignment: Qt.AlignHCenter
                        text: tr.t("app_title")
                        font.pixelSize: 30
                        font.weight: Font.Bold
                        color: page.ui.textColor
                    }
                    Rectangle {
                        Layout.alignment: Qt.AlignHCenter
                        height: 28
                        width: ver.implicitWidth + 28
                        radius: 14
                        color: Qt.rgba(page.ui.accent.r, page.ui.accent.g, page.ui.accent.b, page.ui.dark ? 0.22 : 0.14)
                        Controls.Label {
                            id: ver
                            anchors.centerIn: parent
                            text: tr.t("about_version") + " " + app.appVersion
                            font.weight: Font.DemiBold
                            color: page.ui.accent
                        }
                    }
                    Controls.Label {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.fillWidth: true
                        Layout.topMargin: 6
                        horizontalAlignment: Text.AlignHCenter
                        wrapMode: Text.Wrap
                        text: tr.t("about_subtitle")
                        color: page.ui.mutedColor
                        font.pixelSize: 14
                    }
                    Rectangle { Layout.fillWidth: true; Layout.topMargin: 14; Layout.preferredHeight: 1; color: page.ui.borderColor }

                    GridLayout {
                        Layout.fillWidth: true
                        Layout.topMargin: 10
                        columns: 2
                        columnSpacing: 20
                        rowSpacing: 12
                        Controls.Label { text: tr.t("about_creator"); color: page.ui.mutedColor }
                        Controls.Label { Layout.fillWidth: true; text: app.creator; font.weight: Font.DemiBold; color: page.ui.textColor; horizontalAlignment: Text.AlignRight }
                        Controls.Label { text: tr.t("about_version"); color: page.ui.mutedColor }
                        Controls.Label { Layout.fillWidth: true; text: app.appVersion; font.weight: Font.DemiBold; color: page.ui.textColor; horizontalAlignment: Text.AlignRight }
                        Controls.Label { text: tr.t("about_copyright"); color: page.ui.mutedColor }
                        Controls.Label { Layout.fillWidth: true; text: "© 2026 " + app.creator; font.weight: Font.DemiBold; color: page.ui.textColor; horizontalAlignment: Text.AlignRight }
                        Controls.Label { text: tr.t("about_license"); color: page.ui.mutedColor }
                        Controls.Label { Layout.fillWidth: true; text: tr.t("about_license_text"); font.weight: Font.DemiBold; color: page.ui.textColor; horizontalAlignment: Text.AlignRight; wrapMode: Text.Wrap }
                    }

                    Controls.Label {
                        Layout.alignment: Qt.AlignHCenter
                        Layout.topMargin: 18
                        text: tr.tf("created_by", [app.creator])
                        font.pixelSize: 15
                        color: page.ui.accent
                        font.weight: Font.DemiBold
                    }
                }
            }
            Item { Layout.preferredHeight: 48 }
        }
    }
}
