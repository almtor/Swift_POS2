import sys
import os
import hashlib
from typing import Optional

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QMessageBox, QApplication,
    QSpacerItem, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QIcon, QPixmap

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.infrastructure.db.database_connection import DatabaseManager
from src.presentation.views.dashboard_window import DashboardWindow
from src.presentation.views.settings_window import SettingsWindow
from src.presentation.views.reports_window import ReportsWindow
from src.presentation.views.customers_window import CustomersWindow
from src.presentation.views.pos_window import POSWindow
from src.presentation.views.backup_window import BackupWindow
from src.presentation.views.products_window import ProductsWindow
from src.presentation.views.returns_window import ReturnsWindow
from src.presentation.styles import Colors


class LoginWindow(QWidget):
    """
    نافذة تسجيل الدخول - النافذة الأم التي لا تُغلق أبداً
    """

    def __init__(self):
        super().__init__()

        self.dashboard_window = None
        self.settings_window = None
        self.reports_window = None
        self.customers_window = None
        self.pos_window = None
        self.backup_window = None
        self.products_window = None
        self.returns_window = None

        self.password_visible = False

        self.setWindowTitle("Swift POS - تسجيل الدخول")
        self.setFixedSize(420, 570)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        DatabaseManager.get_connection()

        self._init_ui()

    def _init_ui(self):
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {Colors.BG_DARKER};
                border: none;
            }}
            QFrame#login_card {{
                background-color: {Colors.BG_CARD};
                border-radius: 18px;
                border: 1px solid {Colors.BORDER};
            }}
            QLabel {{
                color: {Colors.TEXT_PRIMARY};
                background-color: transparent;
            }}
            QLabel#title_label {{
                font-size: 24px;
                font-weight: bold;
                color: {Colors.TEXT_PRIMARY};
                letter-spacing: 1px;
            }}
            QLabel#subtitle_label {{
                font-size: 13px;
                color: {Colors.TEXT_SECONDARY};
            }}
            QLineEdit {{
                background-color: {Colors.INPUT_BG};
                color: {Colors.INPUT_TEXT};
                border: 1px solid {Colors.INPUT_BORDER};
                border-radius: 8px;
                padding: 10px 16px;
                font-size: 15px;
                height: 44px;
            }}
            QLineEdit:focus {{
                border-color: {Colors.INPUT_FOCUS_BORDER};
            }}
            QLineEdit::placeholder {{
                color: {Colors.INPUT_PLACEHOLDER};
            }}
            QPushButton#login_btn {{
                background-color: {Colors.SUCCESS};
                color: {Colors.TEXT_PRIMARY};
                font-size: 15px;
                font-weight: bold;
                padding: 11px;
                border: none;
                border-radius: 8px;
                height: 46px;
            }}
            QPushButton#login_btn:hover {{
                background-color: {Colors.SUCCESS_DARK};
            }}
            QPushButton#exit_btn {{
                background-color: transparent;
                color: {Colors.TEXT_SECONDARY};
                font-size: 13px;
                padding: 8px;
                border: none;
                border-radius: 6px;
            }}
            QPushButton#exit_btn:hover {{
                background-color: {Colors.DANGER};
                color: {Colors.TEXT_PRIMARY};
            }}
            QPushButton#toggle_password_btn {{
                background-color: transparent;
                color: {Colors.TEXT_SECONDARY};
                border: none;
                padding: 0px 12px;
                font-size: 18px;
                width: 46px;
                height: 44px;
            }}
            QPushButton#toggle_password_btn:hover {{
                color: {Colors.TEXT_PRIMARY};
            }}
            QFrame#line_separator {{
                background-color: {Colors.BORDER};
                max-height: 1px;
                min-height: 1px;
            }}
        """)

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(25, 25, 25, 25)
        main_layout.setSpacing(0)

        card = QFrame()
        card.setObjectName("login_card")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 32, 30, 32)
        card_layout.setSpacing(0)

        card_layout.addSpacerItem(QSpacerItem(20, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        logo_label = QLabel()
        logo_pixmap = QPixmap("assets/logo.png")
        if not logo_pixmap.isNull():
            logo_label.setPixmap(logo_pixmap.scaled(85, 85, Qt.AspectRatioMode.KeepAspectRatio))
        else:
            logo_label.setText("🛒")
            logo_label.setStyleSheet("font-size: 50px; background-color: transparent;")
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(logo_label)

        card_layout.addSpacerItem(QSpacerItem(20, 8, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        title_label = QLabel("Swift POS")
        title_label.setObjectName("title_label")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(title_label)

        card_layout.addSpacerItem(QSpacerItem(20, 2, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        subtitle_label = QLabel("نظام نقاط البيع الاحترافي")
        subtitle_label.setObjectName("subtitle_label")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(subtitle_label)

        card_layout.addSpacerItem(QSpacerItem(20, 16, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))
        line = QFrame()
        line.setObjectName("line_separator")
        card_layout.addWidget(line)
        card_layout.addSpacerItem(QSpacerItem(20, 18, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        username_label = QLabel("اسم المستخدم")
        username_label.setStyleSheet("font-size: 13px; font-weight: bold; background-color: transparent;")
        card_layout.addWidget(username_label)
        card_layout.addSpacerItem(QSpacerItem(20, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        self.username_edit = QLineEdit()
        self.username_edit.setPlaceholderText("أدخل اسم المستخدم")
        self.username_edit.setObjectName("username_edit")
        card_layout.addWidget(self.username_edit)

        card_layout.addSpacerItem(QSpacerItem(20, 14, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        password_label = QLabel("كلمة المرور")
        password_label.setStyleSheet("font-size: 13px; font-weight: bold; background-color: transparent;")
        card_layout.addWidget(password_label)
        card_layout.addSpacerItem(QSpacerItem(20, 5, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        password_container = QWidget()
        password_container.setStyleSheet("background-color: transparent;")
        password_container_layout = QHBoxLayout(password_container)
        password_container_layout.setContentsMargins(0, 0, 0, 0)
        password_container_layout.setSpacing(0)

        self.password_edit = QLineEdit()
        self.password_edit.setPlaceholderText("أدخل كلمة المرور")
        self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.password_edit.setObjectName("password_edit")
        password_container_layout.addWidget(self.password_edit)

        self.toggle_password_btn = QPushButton("🙈")
        self.toggle_password_btn.setObjectName("toggle_password_btn")
        self.toggle_password_btn.clicked.connect(self._toggle_password_visibility)
        password_container_layout.addWidget(self.toggle_password_btn)

        card_layout.addWidget(password_container)

        card_layout.addSpacerItem(QSpacerItem(20, 18, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))
        login_btn = QPushButton("تسجيل الدخول")
        login_btn.setObjectName("login_btn")
        login_btn.clicked.connect(self._on_login)
        card_layout.addWidget(login_btn)

        card_layout.addSpacerItem(QSpacerItem(20, 8, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))
        exit_btn = QPushButton("إلغاء")
        exit_btn.setObjectName("exit_btn")
        exit_btn.clicked.connect(self._on_exit)
        card_layout.addWidget(exit_btn)

        card_layout.addSpacerItem(QSpacerItem(20, 14, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))
        note_label = QLabel("⚡ الإصدار 1.0 • يعمل بدون إنترنت")
        note_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        note_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 11px; background-color: transparent;")
        card_layout.addWidget(note_label)

        card_layout.addSpacerItem(QSpacerItem(20, 3, QSizePolicy.Policy.Minimum, QSizePolicy.Policy.Fixed))

        main_layout.addWidget(card)

        self.username_edit.setFocus()
        self.username_edit.returnPressed.connect(self._on_login)
        self.password_edit.returnPressed.connect(self._on_login)

    def _toggle_password_visibility(self):
        self.password_visible = not self.password_visible
        if self.password_visible:
            self.password_edit.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_password_btn.setText("👁️")
        else:
            self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_password_btn.setText("🙈")

    def _on_exit(self):
        reply = QMessageBox.question(
            self,
            "تأكيد الإغلاق",
            "هل أنت متأكد من رغبتك في إغلاق البرنامج؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.close()

    def _on_login(self):
        username = self.username_edit.text().strip()
        password = self.password_edit.text().strip()

        if not username or not password:
            QMessageBox.warning(self, "تنبيه", "الرجاء إدخال اسم المستخدم وكلمة المرور")
            return

        user = self._authenticate_user(username, password)

        if user:
            user_id = user["id"]
            full_name = user["full_name"]
            role = user["role"]
            self._log_login(user_id)
            self._open_dashboard(user_id, full_name, role)
        else:
            QMessageBox.critical(self, "خطأ", "اسم المستخدم أو كلمة المرور غير صحيحة")
            self.password_edit.clear()
            self.password_edit.setFocus()

    def _authenticate_user(self, username: str, password: str) -> Optional[dict]:
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            hashed = hashlib.sha256(password.encode()).hexdigest()
            cursor.execute("""
                SELECT id, full_name, username, role, is_active
                FROM users
                WHERE username = ? AND password_hash = ? AND is_active = 1
            """, (username, hashed))
            row = cursor.fetchone()
            if row:
                return dict(row)
            return None
        except Exception as e:
            print(f"خطأ في التحقق من المستخدم: {str(e)}")
            return None

    def _log_login(self, user_id: int):
        try:
            from src.infrastructure.db.audit_log_repository import AuditLogRepository
            audit_repo = AuditLogRepository()
            audit_repo.log_event(user_id, "login", "تسجيل الدخول إلى النظام", "LOCAL")
        except Exception as e:
            print(f"خطأ في تسجيل الدخول: {str(e)}")

    # ================== فتح لوحة التحكم ==================

    def _open_dashboard(self, user_id: int, full_name: str, role: str):
        try:
            self.dashboard_window = DashboardWindow(user_id, full_name, role)

            # ربط إشارات التنقل
            self.dashboard_window.open_settings_signal.connect(self._open_settings_window)
            self.dashboard_window.open_reports_signal.connect(self._open_reports_window)
            self.dashboard_window.open_returns_signal.connect(self._open_returns_window)
            self.dashboard_window.open_customers_signal.connect(self._open_customers_window)
            self.dashboard_window.open_users_signal.connect(self._open_users_window)
            self.dashboard_window.open_backup_signal.connect(self._open_backup_window)
            self.dashboard_window.open_products_signal.connect(self._open_products_window)
            self.dashboard_window.open_inventory_signal.connect(self._open_inventory_window)
            self.dashboard_window.open_pos_signal.connect(self._open_pos_window)

            self.dashboard_window.logout_signal.connect(self._on_logout)

            # ====== إخفاء نافذة تسجيل الدخول ======
            self.hide()

            # ====== عرض لوحة التحكم بحجم Full Screen ======
            self.dashboard_window.showFullScreen()
            self.dashboard_window.activateWindow()
            self.dashboard_window.raise_()

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح لوحة التحكم:\n{str(e)}")
            self.show()

    # ================== دوال النوافذ الفرعية (جميعها Full Screen) ==================

    def _open_settings_window(self):
        try:
            self.settings_window = SettingsWindow(
                self.dashboard_window.user_id,
                self.dashboard_window.username,
                self.dashboard_window.user_role
            )
            self.settings_window.back_to_dashboard.connect(self._close_settings_window)
            self.dashboard_window.hide()
            self.settings_window.showFullScreen()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح الإعدادات:\n{str(e)}")

    def _close_settings_window(self):
        if hasattr(self, 'settings_window') and self.settings_window:
            self.settings_window.close()
            self.settings_window = None
        self._restore_dashboard()

    def _open_reports_window(self):
        try:
            self.reports_window = ReportsWindow(
                self.dashboard_window.user_id,
                self.dashboard_window.username,
                self.dashboard_window.user_role
            )
            self.reports_window.back_to_dashboard.connect(self._close_reports_window)
            self.dashboard_window.hide()
            self.reports_window.showFullScreen()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح التقارير:\n{str(e)}")

    def _close_reports_window(self):
        if hasattr(self, 'reports_window') and self.reports_window:
            self.reports_window.close()
            self.reports_window = None
        self._restore_dashboard()

    def _open_returns_window(self):
        try:
            self.returns_window = ReturnsWindow(
                self.dashboard_window.user_id,
                self.dashboard_window.username,
                self.dashboard_window.user_role
            )
            self.returns_window.back_to_dashboard.connect(self._close_returns_window)
            self.dashboard_window.hide()
            self.returns_window.showFullScreen()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح المرتجعات:\n{str(e)}")

    def _close_returns_window(self):
        if hasattr(self, 'returns_window') and self.returns_window:
            self.returns_window.close()
            self.returns_window = None
        self._restore_dashboard()

    def _open_customers_window(self):
        try:
            self.customers_window = CustomersWindow(
                self.dashboard_window.user_id,
                self.dashboard_window.username,
                self.dashboard_window.user_role
            )
            self.customers_window.back_to_dashboard.connect(self._close_customers_window)
            self.dashboard_window.hide()
            self.customers_window.showFullScreen()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح العملاء:\n{str(e)}")

    def _close_customers_window(self):
        if hasattr(self, 'customers_window') and self.customers_window:
            self.customers_window.close()
            self.customers_window = None
        self._restore_dashboard()

    def _open_users_window(self):
        self._open_settings_window()

    def _open_backup_window(self):
        try:
            self.backup_window = BackupWindow(
                self.dashboard_window.user_id,
                self.dashboard_window.username,
                self.dashboard_window.user_role
            )
            self.backup_window.back_to_dashboard.connect(self._close_backup_window)
            self.dashboard_window.hide()
            self.backup_window.showFullScreen()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح النسخ الاحتياطي:\n{str(e)}")

    def _close_backup_window(self):
        if hasattr(self, 'backup_window') and self.backup_window:
            self.backup_window.close()
            self.backup_window = None
        self._restore_dashboard()

    def _open_products_window(self):
        self._open_inventory_window()

    def _open_inventory_window(self):
        try:
            self.products_window = ProductsWindow(
                self.dashboard_window.user_id,
                self.dashboard_window.username,
                self.dashboard_window.user_role
            )
            self.products_window.back_to_dashboard.connect(self._close_products_window)
            self.dashboard_window.hide()
            self.products_window.showFullScreen()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح المخزون:\n{str(e)}")

    def _close_products_window(self):
        if hasattr(self, 'products_window') and self.products_window:
            self.products_window.close()
            self.products_window = None
        self._restore_dashboard()

    def _open_pos_window(self):
        try:
            self.pos_window = POSWindow(
                self.dashboard_window.user_id,
                self.dashboard_window.username,
                self.dashboard_window.user_role
            )
            self.pos_window.back_to_dashboard.connect(self._close_pos_window)
            self.dashboard_window.hide()
            self.pos_window.showFullScreen()
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"تعذر فتح البيع السريع:\n{str(e)}")

    def _close_pos_window(self):
        if hasattr(self, 'pos_window') and self.pos_window:
            self.pos_window.close()
            self.pos_window = None
        self._restore_dashboard()

    # ================== استعادة لوحة التحكم ==================

    def _restore_dashboard(self):
        """استعادة لوحة التحكم مع الحفاظ على Full Screen"""
        if self.dashboard_window:
            self.dashboard_window.showFullScreen()
            self.dashboard_window.activateWindow()
            self.dashboard_window.raise_()
            self.dashboard_window.updateGeometry()
            self.dashboard_window.repaint()

    # ================== تسجيل الخروج ==================

    def _on_logout(self):
        """معالج تسجيل الخروج"""
        if self.dashboard_window:
            # إغلاق النوافذ الفرعية
            self._close_settings_window()
            self._close_reports_window()
            self._close_customers_window()
            self._close_backup_window()
            self._close_pos_window()
            self._close_products_window()
            self._close_returns_window()

            # إظهار نافذة تسجيل الدخول
            self.show()
            self.showNormal()
            self.activateWindow()
            self.raise_()

            # تنظيف الحقول
            self.username_edit.clear()
            self.password_edit.clear()
            self.password_edit.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_password_btn.setText("🙈")
            self.password_visible = False
            self.username_edit.setFocus()

            # إخفاء لوحة التحكم
            self.dashboard_window.hide()
            self.dashboard_window = None

            # تسجيل الخروج
            try:
                from src.infrastructure.db.audit_log_repository import AuditLogRepository
                audit_repo = AuditLogRepository()
                audit_repo.log_event(1, "logout", "تسجيل الخروج من النظام", "LOCAL")
            except Exception as e:
                print(f"خطأ في تسجيل الخروج: {str(e)}")

    # ================== إغلاق البرنامج ==================

    def closeEvent(self, event):
        if self.dashboard_window and self.dashboard_window.isVisible():
            reply = QMessageBox.question(
                self,
                "تأكيد الإغلاق",
                "هل أنت متأكد من رغبتك في إغلاق البرنامج؟",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.Yes:
                self._close_settings_window()
                self._close_reports_window()
                self._close_customers_window()
                self._close_backup_window()
                self._close_pos_window()
                self._close_products_window()
                self._close_returns_window()
                if self.dashboard_window:
                    self.dashboard_window.close()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()