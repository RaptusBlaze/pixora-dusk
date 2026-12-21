import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: wallpaper
    Twilight {
        anchors.fill: parent
        mode: wallpaper.configuration.Mode
        twinkle: wallpaper.configuration.Twinkle
        panorama: wallpaper.configuration.Panorama
    }
    Loader {
        anchors.fill: parent
        active: wallpaper.configuration.PixelClock
        source: "PixelClock.qml"
    }
}
