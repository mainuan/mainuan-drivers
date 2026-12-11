import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

// A page of the two driver menus: a hero and sections of cards, all described by the backend.
Item {
    id: page
    property var ui
    property string pageId: ""
    property string navColor: "#1fa3b8"
    property var pg: ({})
    property bool loading: true
    readonly property color pageAccent: (pg.color && pg.color.length > 0) ? pg.color : navColor
    signal confirmRequested(var action)

    function reload() {
        loading = true
        drivers.loadPage(pageId)
    }
    onPageIdChanged: { pg = ({}); reload() }
    Component.onCompleted: reload()

    Connections {
        target: drivers
        function onPageLoaded(id, d) {
            if (id === page.pageId) { page.pg = d; page.loading = false }
        }
        function onJobFinished(ok) { page.reload() }
    }

    Controls.ScrollView {
        id: scroll
        anchors.fill: parent
        contentWidth: availableWidth
        clip: true

        ColumnLayout {
            id: column
            width: scroll.availableWidth
            spacing: 22

            // ---------------------------------------------------------------- hero
            Rectangle {
                Layout.fillWidth: true
                Layout.leftMargin: 28
                Layout.rightMargin: 28
                Layout.topMargin: 28
                implicitHeight: heroRow.implicitHeight + 56
                radius: 20
                gradient: Gradient {
                    orientation: Gradient.Horizontal
                    GradientStop { position: 0.0; color: Qt.darker(page.pageAccent, page.ui.dark ? 1.9 : 1.15) }
                    GradientStop { position: 1.0; color: Qt.darker(page.pageAccent, page.ui.dark ? 2.6 : 1.7) }
                }
                clip: true

                // Decorative rings, like a chip being scanned.
                Repeater {
                    model: 3
                    Rectangle {
                        required property int index
                        width: 150 + index * 90
                        height: width
                        radius: width / 2
                        x: parent.width - width * 0.62
                        y: parent.height / 2 - height / 2
                        color: "transparent"
                        border.color: Qt.rgba(1, 1, 1, 0.10 - index * 0.025)
                        border.width: 2
                    }
                }

                RowLayout {
                    id: heroRow
                    anchors.fill: parent
                    anchors.margins: 28
                    spacing: 20

                    Rectangle {
                        Layout.preferredWidth: 72
                        Layout.preferredHeight: 72
                        radius: 20
                        color: Qt.rgba(1, 1, 1, 0.16)
                        SvgIcon {
                            anchors.centerIn: parent
                            size: 38
                            name: {
                                for (let n of app.navigation) if (n.page === page.pageId) return n.icon
                                return "cpu"
                            }
                            color: "#ffffff"
                        }
                    }

                    ColumnLayout {
                        Layout.fillWidth: true
                        spacing: 6
                        Controls.Label {
                            text: page.pg.title || ""
                            color: Qt.rgba(1, 1, 1, 0.80)
                            font.pixelSize: 13
                            font.weight: Font.DemiBold
                            font.capitalization: Font.AllUppercase
                            font.letterSpacing: 1
                        }
                        Controls.Label {
                            Layout.fillWidth: true
                            text: page.loading ? tr.t("loading") : ((page.pg.hero && page.pg.hero.title) ? page.pg.hero.title : (page.pg.title || ""))
                            wrapMode: Text.Wrap
                            color: "#ffffff"
                            font.pixelSize: 24
                            font.weight: Font.Bold
                        }
                        Controls.Label {
                            Layout.fillWidth: true
                            visible: text.length > 0
                            text: page.loading ? "" : ((page.pg.hero && page.pg.hero.text) ? page.pg.hero.text : (page.pg.intro || ""))
                            wrapMode: Text.Wrap
                            color: Qt.rgba(1, 1, 1, 0.88)
                            font.pixelSize: 14
                        }
                        Flow {
                            Layout.fillWidth: true
                            spacing: 10
                            visible: !page.loading
                            Rectangle {
                                visible: !!page.pg.hero && (page.pg.hero.statusText || "").length > 0
                                height: 28
                                width: heroChip.implicitWidth + 26
                                radius: 14
                                color: Qt.rgba(1, 1, 1, 0.20)
                                Controls.Label {
                                    id: heroChip
                                    anchors.centerIn: parent
                                    text: page.pg.hero ? (page.pg.hero.statusText || "") : ""
                                    color: "#ffffff"
                                    font.weight: Font.DemiBold
                                    font.pixelSize: 13
                                }
                            }
                            Repeater {
                                model: page.pg.heroActions || []
                                ActionButton {
                                    required property var modelData
                                    text: drivers.busy ? tr.t("scanning") : modelData.label
                                    enabled: !drivers.busy
                                    accent: "#ffffff"
                                    primary: false
                                    dark: true
                                    onClicked: page.confirmRequested(modelData)
                                }
                            }
                        }
                    }
                    Controls.BusyIndicator {
                        visible: page.loading
                        running: page.loading
                        Layout.preferredWidth: 44
                        Layout.preferredHeight: 44
                    }
                }
            }

            // ---------------------------------------------------------------- sections
            Repeater {
                model: page.loading ? [] : (page.pg.sections || [])

                ColumnLayout {
                    id: sec
                    required property var modelData
                    Layout.fillWidth: true
                    Layout.leftMargin: 28
                    Layout.rightMargin: 28
                    spacing: 12

                    Controls.Label {
                        text: sec.modelData.title
                        font.pixelSize: 18
                        font.weight: Font.DemiBold
                        color: page.ui.textColor
                    }
                    Flow {
                        id: grid
                        Layout.fillWidth: true
                        spacing: 16
                        readonly property int cols: Math.max(1, Math.floor((width + spacing) / 380))
                        readonly property real cardWidth: (width - (cols - 1) * spacing) / cols
                        Repeater {
                            model: sec.modelData.cards
                            DriverCard {
                                required property var modelData
                                width: grid.cardWidth
                                info: modelData
                                accent: page.pageAccent
                                dark: page.ui.dark
                                surfaceColor: page.ui.surfaceColor
                                borderColor: page.ui.borderColor
                                textColor: page.ui.textColor
                                mutedColor: page.ui.mutedColor
                                successColor: page.ui.successColor
                                warningColor: page.ui.warningColor
                                busy: drivers.busy
                                onActivated: (action) => page.confirmRequested(action)
                            }
                        }
                    }
                }
            }

            Item { Layout.fillWidth: true; Layout.preferredHeight: 28 + (drivers.jobStatus !== "" ? 70 : 0) }
        }
    }
}
