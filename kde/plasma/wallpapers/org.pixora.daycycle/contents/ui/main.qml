import QtQuick
import org.kde.plasma.plasmoid
import org.kde.plasma.clock as PlasmaClock

WallpaperItem {
    id: wallpaper
    LayoutStore { id: store }
    Timer {
        interval: 1500
        repeat: true
        triggeredOnStart: true
        running: wallpaper.configuration.Panorama
        onTriggered: {
            const saved = store.readOffsets(layout.key)
            if (JSON.stringify(saved) !== JSON.stringify(layout.offsets)) layout.offsets = saved
        }
    }
    PanoramaLayout {
        id: layout
        fallbackHeight: wallpaper.configuration.LeftHeight
        alignment: wallpaper.configuration.Alignment
        adjustment: wallpaper.configuration.Adjustment
    }
    Daycycle {
        anchors.fill: parent
        clock: PlasmaClock.Clock { trackSeconds: false }
        viewport: panorama ? layout.viewport(Screen.name) : Qt.rect(0, 0, 0, 0)
        leftHeight: layout.span
        leftTop: layout.cropTop
        mode: wallpaper.configuration.Mode
        animate: wallpaper.configuration.Animate
        panorama: wallpaper.configuration.Panorama
    }
}
