import QtQuick
import QtQuick.Controls as Controls
import QtQuick.Layouts

// Bottom bar with the progress and the output of the running (or last) installation.
Rectangle {
    id: panel
    property var ui
    property bool expanded: false
    readonly property string status: drivers.jobStatus
    visible: status !== ""
    height: visible ? (expanded ? 300 : 66) : 0
    color: ui.surfaceColor
    border.color: ui.borderColor
    border.width: 1
    clip: true
    Behavior on height { NumberAnimation { duration: 140; easing.type: Easing.OutCubic } }

    readonly property color stateColor: status === "failed" ? ui.errorColor : (status === "done" ? ui.successColor : ui.accent)

    Connections {
        target: drivers
        function onJobChanged() { if (panel.expanded) logArea.cursorPosition = logArea.length }
    }

    ColumnLayout {
        anchors.fill: parent
        anchors.margins: 14
        spacing: 10

        RowLayout {
            Layout.fillWidth: true
            spacing: 12
            SvgIcon {
                size: 24
                name: panel.status === "failed" ? "alert" : (panel.status === "done" ? "check" : "download")
                color: panel.stateColor
            }
            ColumnLayout {
                Layout.fillWidth: true
                spacing: 4
                Controls.Label {
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                    font.weight: Font.DemiBold
                    color: panel.ui.textColor
                    text: panel.status === "running" ? tr.tf("job_running", [drivers.jobTitle])
                          : (panel.status === "done" ? tr.tf("job_done", [drivers.jobTitle]) : tr.tf("job_failed", [drivers.jobTitle]))
                }
                Controls.ProgressBar {
                    Layout.fillWidth: true
                    visible: panel.status === "running"
                    indeterminate: true
                    implicitHeight: 4
                }
                Controls.Label {
                    visible: panel.status === "done"
                    text: tr.t("reboot_note")
                    color: panel.ui.mutedColor
                    font.pixelSize: 12
                }
            }
            ActionButton {
                text: panel.expanded ? tr.t("hide_output") : tr.t("show_output")
                primary: false
                accent: panel.ui.accent
                dark: panel.ui.dark
                onClicked: panel.expanded = !panel.expanded
            }
            ActionButton {
                visible: panel.status !== "running"
                text: tr.t("dismiss")
                primary: false
                accent: panel.ui.accent
                dark: panel.ui.dark
                onClicked: { panel.expanded = false; drivers.dismissJob() }
            }
        }

        Controls.ScrollView {
            Layout.fillWidth: true
            Layout.fillHeight: true
            visible: panel.expanded
            Controls.TextArea {
                id: logArea
                readOnly: true
                text: drivers.jobLog
                wrapMode: TextEdit.Wrap
                font.family: "monospace"
                font.pixelSize: 12
                color: panel.ui.textColor
                background: Rectangle { radius: 8; color: panel.ui.dark ? "#14181d" : "#f2f4f7"; border.color: panel.ui.borderColor }
            }
        }
    }
}
