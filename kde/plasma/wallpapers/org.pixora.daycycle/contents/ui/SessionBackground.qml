// SPDX-License-Identifier: GPL-2.0-or-later
import QtQuick
import org.kde.plasma.clock as PlasmaClock

Daycycle {
    id: backdrop
    clock: PlasmaClock.Clock { trackSeconds: false }
    property var screens: Qt.application.screens
    property string outputName: Screen.name

    readonly property bool mixedPair: screens.length === 2
        && (screens[0].width < screens[0].height) !== (screens[1].width < screens[1].height)
    property bool initialized: false
    Component.onCompleted: initialized = true

    // Session screens use the same display order and saved crops as the
    // desktop. They only need to read them when the layout first appears.
    property rect singleViewport: Qt.rect(0, 0, 0, 0)
    viewport: panorama ? layout.viewport(outputName) : singleViewport
    LayoutStore { id: store }
    PanoramaLayout {
        id: layout
        screens: backdrop.screens
        offsets: backdrop.initialized && backdrop.panorama ? store.readOffsets(key) : ({})
    }
}
