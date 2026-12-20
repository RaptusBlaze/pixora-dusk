import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: wallpaper
    Daycycle {
        anchors.fill: parent
        mode: wallpaper.configuration.Mode
        animate: wallpaper.configuration.Animate
        panorama: wallpaper.configuration.Panorama
    }
}
