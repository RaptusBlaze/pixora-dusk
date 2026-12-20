import QtQuick
import org.kde.kwin as KWin
import org.kde.plasma.core as PlasmaCore

KWin.TabBoxSwitcher {
    id: switcher

    Instantiator {
        active: switcher.visible
        delegate: PlasmaCore.Dialog {
            location: PlasmaCore.Types.Floating
            flags: Qt.ToolTip | Qt.X11BypassWindowManagerHint
            x: switcher.screenGeometry.x + Math.round((switcher.screenGeometry.width - width) / 2)
            y: switcher.screenGeometry.y + Math.round((switcher.screenGeometry.height - height) / 2)
            visible: true

            mainItem: WindowGrid {
                windows: switcher.model
                screenSize: Qt.size(switcher.screenGeometry.width, switcher.screenGeometry.height)
                selected: switcher.currentIndex
                onNavigate: index => switcher.currentIndex = index
                onActivate: index => switcher.model.activate(index)
            }
        }
    }
}
