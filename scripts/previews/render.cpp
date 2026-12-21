// One process per scene so Plasma's notification singletons never leak between previews.
#include <QApplication>
#include <QDir>
#include <QLibrary>
#include <QLibraryInfo>
#include <QQmlApplicationEngine>
#include <QQmlContext>
#include <QQuickWindow>
#include <QTimer>
#include <KLocalizedQmlContext>

int main(int argc, char **argv)
{
    QApplication app(argc, argv);
    if (argc != 3) {
        return 1;
    }
    const QString scene = QString::fromLocal8Bit(argv[1]);
    const QDir output(QString::fromLocal8Bit(argv[2]));
    QLibrary notifications(QLibraryInfo::path(QLibraryInfo::PluginsPath)
                           + "/plasma/applets/org.kde.plasma.notifications.so");
    if ((scene == "Notification" || scene == "Transfer") && !notifications.load()) {
        qCritical() << notifications.errorString();
        return 1;
    }
    QQmlApplicationEngine engine;
    KLocalization::setupLocalizedContext(&engine);
    engine.rootContext()->setContextProperty("outputDir", QUrl::fromLocalFile(output.absolutePath() + "/").toString());
    if (scene == "Logout") {
        // The real greeter supplies these context properties. No session
        // actions are connected to the preview's QML signals.
        auto context = engine.rootContext();
        context->setContextProperty("ShutdownType", QVariantMap{
            {"ShutdownTypeDefault", -1}, {"ShutdownTypeNone", 0},
            {"ShutdownTypeReboot", 1}, {"ShutdownTypeHalt", 2}});
        context->setContextProperty("sdtype", -1);
        context->setContextProperty("spdMethods", QVariantMap{{"SuspendState", true}, {"HibernateState", true}});
        context->setContextProperty("isUefi", true);
        context->setContextProperty("canLogout", true);
        context->setContextProperty("maysd", true);
        context->setContextProperty("softwareUpdatePending", false);
        context->setContextProperty("rebootToFirmwareSetup", false);
        context->setContextProperty("rebootToBootLoaderMenu", false);
        context->setContextProperty("rebootToBootLoaderEntry", QString());
    }
    engine.load(QUrl::fromLocalFile(QDir::current().absoluteFilePath(scene + ".qml")));
    auto window = qobject_cast<QQuickWindow *>(engine.rootObjects().value(0));
    if (!window) {
        return 1;
    }
    // Allow layouts and Plasma's popup transitions to settle before grabbing this window.
    QTimer::singleShot(750, [&] {
        if ((scene == "Login" || scene == "Lock" || scene == "Logout") && !window->property("ready").toBool()) {
            qCritical() << "Plasma did not load the wallpaper for" << scene;
            app.exit(1);
            return;
        }
        if (scene == "Logout" && (!window->findChild<QObject *>("pixoraSessionPanel")
                                  || !window->findChild<QObject *>("pixoraSessionTile"))) {
            qCritical() << "Unsupported Plasma logout layout. Refusing to capture the native user profile.";
            app.exit(1);
            return;
        }
        const auto file = output.filePath(scene.toLower() + ".png");
        app.exit(window->isVisible() && window->grabWindow().save(file) ? 0 : 1);
    });
    return app.exec();
}
