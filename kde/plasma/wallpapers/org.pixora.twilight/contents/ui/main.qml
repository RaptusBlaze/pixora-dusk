import QtQuick
import org.kde.plasma.plasmoid

WallpaperItem {
    id: wallpaper
    Twilight {
        anchors.fill: parent
        twinkle: wallpaper.configuration.Twinkle
        panorama: wallpaper.configuration.Panorama
    }
}
