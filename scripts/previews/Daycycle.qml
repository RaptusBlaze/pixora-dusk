import QtQuick
import "../../kde/plasma/wallpapers/org.pixora.daycycle/contents/ui" as Pixora

Window {
    visible: true
    width: 1367
    height: 723
    color: "#141426"
    Grid {
        columns: 2
        spacing: 3
        Repeater {
            model: 4
            Pixora.Daycycle {
                required property int index
                width: 682
                height: 360
                mode: index + 1
                animate: false
            }
        }
    }
}
