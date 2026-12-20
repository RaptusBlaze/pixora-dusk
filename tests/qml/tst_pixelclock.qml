import QtQuick
import QtTest
import org.kde.kirigami as Kirigami
import "../../kde/plasma/wallpapers/org.pixora.twilight/contents/ui" as Pixora

TestCase {
    name: "PixelClock"
    when: windowShown

    Pixora.PixelClock { id: clock }

    function test_format() {
        compare(clock.family, Kirigami.Theme.fixedWidthFont.family)
        for (const instant of [new Date(2026, 11, 31, 23, 59), new Date(2027, 0, 1, 0, 0)]) {
            clock.instant = instant
            compare(clock.timeText, Qt.formatTime(instant, Qt.locale(), Locale.ShortFormat))
            compare(clock.dateText, Qt.formatDate(instant, Qt.locale(), Locale.LongFormat))
        }
    }

    function test_fit_data() {
        return [
            {tag: "wide", w: 2560, h: 1440},
            {tag: "tall", w: 1080, h: 1920},
            {tag: "small", w: 480, h: 800}
        ]
    }

    function test_fit(row) {
        clock.width = row.w
        clock.height = row.h
        clock.instant = new Date(2026, 8, 30, 18, 58)
        const layout = clock.children[0]
        layout.forceLayout()
        const time = layout.children[0].children[1]
        const date = layout.children[1].children[0]
        tryVerify(() => layout.height > 0)
        verify(layout.y > 0 && layout.y + layout.height < row.h * 0.4)
        for (const text of [time, date]) {
            verify(text.contentWidth > 0 && text.contentWidth <= text.width)
            verify(!text.truncated)
        }
    }
}
