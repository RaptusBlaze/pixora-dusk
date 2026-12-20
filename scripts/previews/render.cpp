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
    engine.load(QUrl::fromLocalFile(QDir::current().absoluteFilePath(scene + ".qml")));
    auto window = qobject_cast<QQuickWindow *>(engine.rootObjects().value(0));
    if (!window) {
        return 1;
    }
    // Allow layouts and Plasma's popup transitions to settle before grabbing this window.
    QTimer::singleShot(750, [&] {
        const auto file = output.filePath(scene.toLower() + ".png");
        app.exit(window->isVisible() && window->grabWindow().save(file) ? 0 : 1);
    });
    return app.exec();
}
