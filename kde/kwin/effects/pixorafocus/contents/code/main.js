// SPDX-License-Identifier: GPL-2.0-or-later
/* global effects, effect, set, cancel, redirect, animationTime, Effect, QEasingCurve */
"use strict";

let saturation, brightness, duration;

function clearFocus(window) {
    if (window.pixoraFocusIds) {
        cancel(window.pixoraFocusIds);
        delete window.pixoraFocusIds;
    }
}

function updateWindow(window) {
    if (!window.managed || !(window.normalWindow || window.dialog) ||
        window.deleted || window.minimized || window.desktopWindow || window.dock ||
        window.lockScreen || window.popupWindow || window.specialWindow ||
        /(^|[ .])plasmashell( |$)/.test(window.windowClass) ||
        effects.hasActiveFullScreenEffect || effects.colorPickerActive ||
        (saturation === 1 && brightness === 1)) {
        clearFocus(window);
        return;
    }

    const active = window === effects.activeWindow;
    // Reverse an in-flight fade without jumping when the user switches rapidly.
    // KWin releases the animation at its source, so an old ID can expire.
    if (window.pixoraFocusIds) {
        if (redirect(window.pixoraFocusIds, active ? Effect.Backward : Effect.Forward)) {
            return;
        }
        clearFocus(window);
    }
    if (!active) {
        window.pixoraFocusIds = set({
            window: window,
            duration: duration,
            curve: QEasingCurve.InOutSine,
            keepAlive: false,
            animations: [
                { type: Effect.Saturation, from: 1, to: saturation },
                { type: Effect.Brightness, from: 1, to: brightness }
            ]
        });
    }
}

function refresh() {
    for (const window of effects.stackingOrder) {
        updateWindow(window);
    }
}

function configure() {
    saturation = Math.max(0, Math.min(100, effect.readConfig("Saturation", 45))) / 100;
    brightness = Math.max(30, Math.min(100, effect.readConfig("Brightness", 92))) / 100;
    duration = Math.max(1, animationTime(effect.readConfig("Duration", 150)));
    for (const window of effects.stackingOrder) {
        clearFocus(window);
    }
    refresh();
}

function watch(window) {
    window.minimizedChanged.connect(() => updateWindow(window));
}

effect.configChanged.connect(configure);
effects.windowActivated.connect(refresh);
effects.windowAdded.connect(watch);
effects.windowAdded.connect(updateWindow);
effects.windowClosed.connect(clearFocus);
effects.hasActiveFullScreenEffectChanged.connect(refresh);
effects.colorPickerActiveChanged.connect(refresh);
configure();
for (const window of effects.stackingOrder) {
    watch(window);
}
