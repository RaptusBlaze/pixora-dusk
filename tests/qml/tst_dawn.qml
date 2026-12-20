import QtQuick
import QtTest
import org.kde.plasma.wallpapers.image as Wallpaper

TestCase {
    name: "Dawn"
    when: windowShown
    Component {
        id: proxy
        Wallpaper.MediaProxy {
            source: Qt.resolvedUrl("../../kde/wallpapers/PixoraDawn/").toString()
        }
    }

    function test_orientation_data() {
        return [
            {tag: "landscape", size: Qt.size(2560, 1440), image: "3840x2160.png"},
            {tag: "portrait", size: Qt.size(1080, 1920), image: "1080x1920.png"}
        ]
    }

    function test_orientation(row) {
        const wallpaper = createTemporaryObject(proxy, this, {targetSize: row.size})
        tryVerify(() => wallpaper.modelImage.toString().includes("/contents/images/" + row.image))
    }
}
