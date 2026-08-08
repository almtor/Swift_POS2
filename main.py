import sys
import os
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtGui import QIcon
from PyQt6.QtCore import QTimer

# إضافة مسار المشروع للـ path
project_root = os.path.dirname(os.path.abspath(__file__))
src_path = os.path.join(project_root, "src")

if src_path not in sys.path:
    sys.path.insert(0, src_path)


def get_asset_path(relative_path):
    """دالة للحصول على المسار الصحيح للأصول البرمجية (لضمان عملها بعد التحويل لـ exe)"""
    try:
        # عند استخدام PyInstaller
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)


def main():
    app = QApplication(sys.argv)

    # تصحيح: استخدام دالة المسار الآمن للأيقونة
    icon_path = get_asset_path(os.path.join("assets", "logo.ico"))
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))
    else:
        print(f"⚠️ تحذير: لم يتم العثور على أيقونة التطبيق في المسار: {icon_path}")

    login_window = None

    def show_login():
        nonlocal login_window
        try:
            from src.presentation.views.login_window import LoginWindow
            if login_window is None:
                login_window = LoginWindow()
            login_window.show()
            login_window.activateWindow()
            login_window.raise_()
            print("✅ تم فتح نافذة تسجيل الدخول")
        except Exception as e:
            print(f"❌ خطأ فادح أثناء تهيئة نافذة الدخول: {e}")
            QMessageBox.critical(
                None,
                "خطأ في تهيئة البرنامج",
                f"تعذر فتح نافذة تسجيل الدخول.\n\n{str(e)}"
            )
            # إغلاق آمن بدلاً من sys.exit(1) المباشر داخل الـ event loop
            QTimer.singleShot(0, app.quit)

    # ====== عرض واجهة الترحيب ======
    try:
        from src.presentation.views.splash_screen import SplashScreen
        print("✅ تم استيراد SplashScreen")

        splash = SplashScreen()
        splash.show()
        print("✅ تم عرض واجهة الترحيب")

        def open_login():
            print("✅ تم إغلاق واجهة الترحيب")
            splash.close()
            show_login()

        # تأخير 4 ثوانٍ
        QTimer.singleShot(4000, open_login)

    except (ImportError, Exception) as e:
        print(f"❌ خطأ أثناء عرض واجهة الترحيب: {e}")
        # في حال الفشل، ننتقل مباشرة للدخول
        QTimer.singleShot(0, show_login)

    print("🚀 بدء حلقة الأحداث...")
    sys.exit(app.exec())


if __name__ == "__main__":
    main()