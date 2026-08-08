import sys
import os
import shutil
import zipfile
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QGroupBox, QGridLayout,
    QSpinBox, QCheckBox, QFileDialog, QProgressDialog,
    QComboBox, QTabWidget, QTextEdit, QScrollArea,
    QSpacerItem, QSizePolicy, QDialog, QDialogButtonBox,
    QFormLayout
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QFont, QColor

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.infrastructure.db.database_connection import DatabaseManager
from src.presentation.styles import Styles, Colors


class BackupWindow(QWidget):
    """
    نافذة النسخ الاحتياطي والاستعادة - Dark Mode
    """

    back_to_dashboard = pyqtSignal()

    def __init__(self, user_id: int, username: str, user_role: str):
        super().__init__()

        self.user_id = user_id
        self.username = username
        self.user_role = user_role

        self.backup_path = "backups"
        self.max_backup_count = 5
        self.auto_backup = True
        self.compress_backup = False
        self.backup_interval = 0

        self.setWindowTitle("Swift POS - النسخ الاحتياطي والاستعادة")
        self.setMinimumSize(1000, 650)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        # ====== تطبيق Dark Mode ======
        self.setStyleSheet(Styles.WINDOW + Styles.TABS)

        self._load_settings()
        self._init_ui()
        self._refresh_backup_list()

    def _load_settings(self):
        """تحميل إعدادات النسخ الاحتياطي من قاعدة البيانات"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT value FROM settings WHERE key = 'backup_path'")
            row = cursor.fetchone()
            if row:
                self.backup_path = row["value"]

            cursor.execute("SELECT value FROM settings WHERE key = 'max_backup_count'")
            row = cursor.fetchone()
            if row:
                self.max_backup_count = int(row["value"])

            cursor.execute("SELECT value FROM settings WHERE key = 'auto_backup_on_exit'")
            row = cursor.fetchone()
            if row:
                self.auto_backup = row["value"] == "1"

            cursor.execute("SELECT value FROM settings WHERE key = 'backup_compress'")
            row = cursor.fetchone()
            if row:
                self.compress_backup = row["value"] == "1"

            cursor.execute("SELECT value FROM settings WHERE key = 'backup_interval_hours'")
            row = cursor.fetchone()
            if row:
                self.backup_interval = int(row["value"])

        except Exception as e:
            print(f"خطأ في تحميل إعدادات النسخ الاحتياطي: {str(e)}")

    def _init_ui(self):
        """تهيئة واجهة المستخدم"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # شريط العنوان
        self._create_header(main_layout)

        # التبويبات
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet(Styles.TABS)

        self.tab_backup = self._create_backup_tab()
        self.tab_restore = self._create_restore_tab()
        self.tab_settings = self._create_settings_tab()

        self.tab_widget.addTab(self.tab_backup, "💾 نسخ احتياطي")
        self.tab_widget.addTab(self.tab_restore, "🔄 استعادة")
        self.tab_widget.addTab(self.tab_settings, "⚙️ الإعدادات")

        main_layout.addWidget(self.tab_widget)

    def _create_header(self, parent_layout: QVBoxLayout):
        """إنشاء شريط العنوان العلوي"""
        header_frame = QFrame()
        header_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_HEADER};
                border-radius: 10px;
                padding: 8px;
            }}
        """)

        layout = QHBoxLayout(header_frame)

        back_btn = QPushButton("←")
        back_btn.setFixedSize(40, 40)
        back_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.BG_CARD};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                font-size: 18px;
            }}
            QPushButton:hover {{
                background-color: {Colors.BG_CARD_HOVER};
            }}
        """)
        back_btn.clicked.connect(self._on_back)
        layout.addWidget(back_btn)

        title_label = QLabel("💾 النسخ الاحتياطي والاستعادة")
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)

        layout.addStretch()

        user_label = QLabel(f"👤 {self.username}")
        user_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 14px; margin: 0 10px;")
        layout.addWidget(user_label)

        parent_layout.addWidget(header_frame)

    def _create_backup_tab(self) -> QWidget:
        """تبويب النسخ الاحتياطي"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        # زر النسخ الاحتياطي الفوري
        backup_now_btn = QPushButton("📀 عمل نسخ احتياطي الآن")
        backup_now_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.SUCCESS};
                color: {Colors.TEXT_PRIMARY};
                border: none;
                padding: 15px;
                border-radius: 10px;
                font-size: 18px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Colors.SUCCESS_DARK};
            }}
        """)
        backup_now_btn.clicked.connect(self._do_backup)
        layout.addWidget(backup_now_btn)

        # معلومات مسار النسخ الاحتياطي
        info_group = QGroupBox("📍 مسار النسخ الاحتياطي")
        info_group.setStyleSheet(Styles.GROUPBOX)
        info_layout = QHBoxLayout(info_group)

        self.path_label = QLabel(f"📁 المسار: {self.backup_path}")
        self.path_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 14px;")
        info_layout.addWidget(self.path_label)

        info_layout.addStretch()

        open_folder_btn = QPushButton("📂 فتح المجلد")
        open_folder_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        open_folder_btn.clicked.connect(self._open_backup_folder)
        info_layout.addWidget(open_folder_btn)

        layout.addWidget(info_group)

        # قائمة النسخ الاحتياطية
        list_group = QGroupBox("📋 قائمة النسخ الاحتياطية")
        list_group.setStyleSheet(Styles.GROUPBOX)
        list_layout = QVBoxLayout(list_group)

        self.backup_table = QTableWidget()
        self.backup_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.backup_table.verticalHeader().setDefaultSectionSize(45)
        self.backup_table.setColumnCount(5)
        self.backup_table.setHorizontalHeaderLabels(["#", "اسم الملف", "التاريخ", "الحجم", "الإجراءات"])
        self.backup_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.backup_table.verticalHeader().setVisible(False)
        self.backup_table.setAlternatingRowColors(True)
        list_layout.addWidget(self.backup_table)

        layout.addWidget(list_group)

        return tab

    def _create_restore_tab(self) -> QWidget:
        """تبويب الاستعادة"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        # معلومات التحذير
        warning_frame = QFrame()
        warning_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.DANGER}30;
                border: 2px solid {Colors.DANGER};
                border-radius: 8px;
                padding: 12px;
            }}
        """)
        warning_layout = QHBoxLayout(warning_frame)

        warning_label = QLabel("⚠️ تحذير: استعادة النسخة الاحتياطية ستحل محل قاعدة البيانات الحالية بالكامل")
        warning_label.setStyleSheet(f"color: {Colors.DANGER}; font-size: 14px; font-weight: bold;")
        warning_layout.addWidget(warning_label)

        layout.addWidget(warning_frame)

        # اختيار ملف الاستعادة
        restore_group = QGroupBox("📂 اختيار ملف الاستعادة")
        restore_group.setStyleSheet(Styles.GROUPBOX)
        restore_layout = QHBoxLayout(restore_group)

        self.restore_file_edit = QLineEdit()
        self.restore_file_edit.setPlaceholderText("اختر ملف النسخ الاحتياطي...")
        self.restore_file_edit.setReadOnly(True)
        self.restore_file_edit.setStyleSheet(Styles.INPUT)
        restore_layout.addWidget(self.restore_file_edit)

        browse_btn = QPushButton("📂 استعراض")
        browse_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        browse_btn.clicked.connect(self._browse_restore_file)
        restore_layout.addWidget(browse_btn)

        layout.addWidget(restore_group)

        # زر الاستعادة
        restore_btn = QPushButton("🔄 استعادة النسخة الاحتياطية")
        restore_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.WARNING};
                color: {Colors.TEXT_PRIMARY};
                border: none;
                padding: 15px;
                border-radius: 10px;
                font-size: 18px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Colors.WARNING_DARK};
            }}
        """)
        restore_btn.clicked.connect(self._do_restore)
        layout.addWidget(restore_btn)

        layout.addStretch()
        return tab

    def _create_settings_tab(self) -> QWidget:
        """تبويب إعدادات النسخ الاحتياطي"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        settings_group = QGroupBox("⚙️ إعدادات النسخ الاحتياطي")
        settings_group.setStyleSheet(Styles.GROUPBOX)
        grid = QGridLayout(settings_group)
        grid.setVerticalSpacing(12)
        grid.setHorizontalSpacing(15)

        row = 0
        grid.addWidget(QLabel("مسار حفظ النسخ الاحتياطي:"), row, 0)
        path_layout = QHBoxLayout()
        self.settings_path_edit = QLineEdit()
        self.settings_path_edit.setText(self.backup_path)
        self.settings_path_edit.setStyleSheet(Styles.INPUT)
        path_layout.addWidget(self.settings_path_edit)
        browse_settings_btn = QPushButton("استعراض")
        browse_settings_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        browse_settings_btn.clicked.connect(self._browse_settings_path)
        path_layout.addWidget(browse_settings_btn)
        grid.addLayout(path_layout, row, 1, 1, 2)

        row += 1
        grid.addWidget(QLabel("الحد الأقصى لعدد النسخ:"), row, 0)
        self.settings_max_count = QSpinBox()
        self.settings_max_count.setRange(1, 999)
        self.settings_max_count.setValue(self.max_backup_count)
        self.settings_max_count.setStyleSheet(Styles.INPUT)
        grid.addWidget(self.settings_max_count, row, 1)

        row += 1
        grid.addWidget(QLabel("النسخ التلقائي عند الإغلاق:"), row, 0)
        self.settings_auto_check = QCheckBox()
        self.settings_auto_check.setChecked(self.auto_backup)
        self.settings_auto_check.setStyleSheet(f"""
            QCheckBox {{
                color: {Colors.TEXT_PRIMARY};
                spacing: 10px;
            }}
            QCheckBox::indicator {{
                width: 20px;
                height: 20px;
                border: 2px solid {Colors.BORDER};
                border-radius: 4px;
                background-color: {Colors.BG_DARK};
            }}
            QCheckBox::indicator:checked {{
                background-color: {Colors.ACCENT};
                border-color: {Colors.ACCENT};
            }}
        """)
        grid.addWidget(self.settings_auto_check, row, 1)

        row += 1
        grid.addWidget(QLabel("النسخ الدوري (كل ساعات):"), row, 0)
        self.settings_interval = QSpinBox()
        self.settings_interval.setRange(0, 24)
        self.settings_interval.setSpecialValueText("معطل")
        self.settings_interval.setValue(self.backup_interval)
        self.settings_interval.setStyleSheet(Styles.INPUT)
        grid.addWidget(self.settings_interval, row, 1)

        row += 1
        grid.addWidget(QLabel("ضغط ملف النسخ الاحتياطي:"), row, 0)
        self.settings_compress_check = QCheckBox()
        self.settings_compress_check.setChecked(self.compress_backup)
        self.settings_compress_check.setStyleSheet(f"""
            QCheckBox {{
                color: {Colors.TEXT_PRIMARY};
                spacing: 10px;
            }}
            QCheckBox::indicator {{
                width: 20px;
                height: 20px;
                border: 2px solid {Colors.BORDER};
                border-radius: 4px;
                background-color: {Colors.BG_DARK};
            }}
            QCheckBox::indicator:checked {{
                background-color: {Colors.ACCENT};
                border-color: {Colors.ACCENT};
            }}
        """)
        grid.addWidget(self.settings_compress_check, row, 1)

        layout.addWidget(settings_group)

        # زر حفظ الإعدادات
        save_settings_btn = QPushButton("💾 حفظ الإعدادات")
        save_settings_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.SUCCESS};
                color: {Colors.TEXT_PRIMARY};
                border: none;
                padding: 12px;
                border-radius: 8px;
                font-size: 16px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Colors.SUCCESS_DARK};
            }}
        """)
        save_settings_btn.clicked.connect(self._save_settings)
        layout.addWidget(save_settings_btn)

        layout.addStretch()
        return tab

    def _refresh_backup_list(self):
        """تحديث قائمة النسخ الاحتياطية"""
        try:
            backup_path = self.backup_path
            if not os.path.exists(backup_path):
                os.makedirs(backup_path, exist_ok=True)

            files = []
            for f in os.listdir(backup_path):
                if f.startswith("pos_backup_") and (f.endswith(".db") or f.endswith(".zip")):
                    file_path = os.path.join(backup_path, f)
                    stat = os.stat(file_path)
                    files.append({
                        "name": f,
                        "path": file_path,
                        "size": stat.st_size,
                        "modified": datetime.fromtimestamp(stat.st_mtime)
                    })

            files.sort(key=lambda x: x["modified"], reverse=True)

            self.backup_table.setRowCount(len(files))
            for row, file_info in enumerate(files):
                num_item = QTableWidgetItem(str(row + 1))
                num_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.backup_table.setItem(row, 0, num_item)

                self.backup_table.setItem(row, 1, QTableWidgetItem(file_info["name"]))

                date_str = file_info["modified"].strftime("%Y-%m-%d %H:%M:%S")
                self.backup_table.setItem(row, 2, QTableWidgetItem(date_str))

                size_str = self._format_size(file_info["size"])
                self.backup_table.setItem(row, 3, QTableWidgetItem(size_str))

                actions_widget = QWidget()
                actions_widget.setStyleSheet(f"background-color: transparent;")
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)
                actions_layout.setSpacing(5)

                delete_btn = QPushButton("🗑️")
                delete_btn.setFixedSize(32, 28)
                delete_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {Colors.DANGER};
                        color: {Colors.TEXT_PRIMARY};
                        border: none;
                        border-radius: 6px;
                        font-size: 14px;
                    }}
                    QPushButton:hover {{
                        background-color: {Colors.DANGER_DARK};
                    }}
                """)
                delete_btn.clicked.connect(lambda _, f=file_info["path"]: self._delete_backup(f))
                actions_layout.addWidget(delete_btn)

                self.backup_table.setCellWidget(row, 4, actions_widget)

        except Exception as e:
            print(f"خطأ في تحديث قائمة النسخ الاحتياطية: {str(e)}")

    def _do_backup(self):
        """عمل نسخ احتياطي"""
        try:
            backup_path = self.backup_path
            if not backup_path:
                QMessageBox.warning(self, "تنبيه", "الرجاء تحديد مسار النسخ الاحتياطي")
                return

            os.makedirs(backup_path, exist_ok=True)

            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            db_path = "data/pos_system.db"

            if not os.path.exists(db_path):
                QMessageBox.warning(self, "تنبيه", "قاعدة البيانات غير موجودة")
                return

            progress = QProgressDialog("جاري عمل نسخ احتياطي...", "إلغاء", 0, 100, self)
            progress.setWindowTitle("تقدم النسخ الاحتياطي")
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.setStyleSheet(f"""
                QProgressDialog {{
                    background-color: {Colors.BG_CARD};
                    color: {Colors.TEXT_PRIMARY};
                }}
                QProgressDialog QLabel {{
                    color: {Colors.TEXT_PRIMARY};
                }}
                QProgressBar {{
                    background-color: {Colors.BG_DARKER};
                    border: 1px solid {Colors.BORDER};
                    border-radius: 4px;
                    height: 20px;
                }}
                QProgressBar::chunk {{
                    background-color: {Colors.ACCENT};
                    border-radius: 4px;
                }}
            """)
            progress.show()

            dest_file = os.path.join(backup_path, f"pos_backup_{timestamp}.db")

            progress.setValue(50)
            shutil.copy2(db_path, dest_file)
            progress.setValue(80)

            self._cleanup_old_backups(backup_path)

            if self.compress_backup:
                zip_name = dest_file + ".zip"
                with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
                    zf.write(dest_file, os.path.basename(dest_file))
                os.remove(dest_file)
                final_file = zip_name
            else:
                final_file = dest_file

            progress.setValue(100)

            QMessageBox.information(
                self,
                "نجاح",
                f"تم عمل نسخ احتياطي بنجاح\n\nالملف: {os.path.basename(final_file)}\nالمسار: {final_file}"
            )

            self._refresh_backup_list()

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل النسخ الاحتياطي: {str(e)}")

    def _cleanup_old_backups(self, backup_path: str):
        """حذف النسخ القديمة إذا تجاوز العدد"""
        try:
            files = [f for f in os.listdir(backup_path)
                    if f.startswith("pos_backup_") and (f.endswith(".db") or f.endswith(".zip"))]

            if len(files) > self.max_backup_count:
                files.sort()
                for f in files[:len(files) - self.max_backup_count]:
                    os.remove(os.path.join(backup_path, f))

        except Exception as e:
            print(f"خطأ في حذف النسخ القديمة: {str(e)}")

    def _delete_backup(self, file_path: str):
        """حذف نسخة احتياطية"""
        reply = QMessageBox.question(
            self,
            "تأكيد الحذف",
            f"هل أنت متأكد من حذف الملف: {os.path.basename(file_path)}؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            try:
                os.remove(file_path)
                QMessageBox.information(self, "نجاح", "تم حذف الملف بنجاح")
                self._refresh_backup_list()
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل حذف الملف: {str(e)}")

    def _browse_restore_file(self):
        """اختيار ملف للاستعادة"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "اختر ملف النسخ الاحتياطي",
            self.backup_path,
            "قاعدة بيانات (*.db);;ملف مضغوط (*.zip)"
        )
        if file_path:
            self.restore_file_edit.setText(file_path)

    def _do_restore(self):
        """استعادة نسخة احتياطية"""
        file_path = self.restore_file_edit.text().strip()

        if not file_path:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار ملف النسخ الاحتياطي")
            return

        if not os.path.exists(file_path):
            QMessageBox.warning(self, "تنبيه", "الملف غير موجود")
            return

        reply = QMessageBox.question(
            self,
            "تأكيد الاستعادة",
            f"⚠️ تحذير: سيتم استبدال قاعدة البيانات الحالية بالكامل!\n\n"
            f"الملف المختار: {os.path.basename(file_path)}\n\n"
            "هل أنت متأكد من الاستعادة؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.No:
            return

        try:
            db_path = "data/pos_system.db"

            backup_current = "data/pos_system_backup_before_restore.db"
            if os.path.exists(db_path):
                shutil.copy2(db_path, backup_current)

            progress = QProgressDialog("جاري استعادة قاعدة البيانات...", "إلغاء", 0, 100, self)
            progress.setWindowTitle("تقدم الاستعادة")
            progress.setWindowModality(Qt.WindowModality.WindowModal)
            progress.setStyleSheet(f"""
                QProgressDialog {{
                    background-color: {Colors.BG_CARD};
                    color: {Colors.TEXT_PRIMARY};
                }}
                QProgressDialog QLabel {{
                    color: {Colors.TEXT_PRIMARY};
                }}
                QProgressBar {{
                    background-color: {Colors.BG_DARKER};
                    border: 1px solid {Colors.BORDER};
                    border-radius: 4px;
                    height: 20px;
                }}
                QProgressBar::chunk {{
                    background-color: {Colors.ACCENT};
                    border-radius: 4px;
                }}
            """)
            progress.show()

            progress.setValue(30)
            if file_path.endswith(".zip"):
                with zipfile.ZipFile(file_path, 'r') as zf:
                    db_files = [f for f in zf.namelist() if f.endswith(".db")]
                    if not db_files:
                        raise Exception("الملف المضغوط لا يحتوي على قاعدة بيانات")
                    with zf.open(db_files[0]) as src, open(db_path, 'wb') as dst:
                        dst.write(src.read())
            else:
                progress.setValue(50)
                shutil.copy2(file_path, db_path)

            progress.setValue(80)

            DatabaseManager.close_connection()
            DatabaseManager.get_connection()

            progress.setValue(100)

            QMessageBox.information(
                self,
                "نجاح",
                f"تم استعادة قاعدة البيانات بنجاح\n\n"
                f"تم إنشاء نسخة احتياطية تلقائية للبيانات السابقة في:\n{backup_current}"
            )

            self.restore_file_edit.clear()
            self._refresh_backup_list()

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل استعادة النسخ الاحتياطي: {str(e)}")

    def _open_backup_folder(self):
        """فتح مجلد النسخ الاحتياطي"""
        try:
            if os.path.exists(self.backup_path):
                os.startfile(self.backup_path)
            else:
                QMessageBox.warning(self, "تنبيه", "المجلد غير موجود")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل فتح المجلد: {str(e)}")

    def _browse_settings_path(self):
        """اختيار مسار النسخ الاحتياطي من الإعدادات"""
        path = QFileDialog.getExistingDirectory(self, "اختر مجلد النسخ الاحتياطي")
        if path:
            self.settings_path_edit.setText(path)

    def _save_settings(self):
        """حفظ إعدادات النسخ الاحتياطي"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            new_path = self.settings_path_edit.text().strip()
            new_max_count = self.settings_max_count.value()
            new_auto = self.settings_auto_check.isChecked()
            new_interval = self.settings_interval.value()
            new_compress = self.settings_compress_check.isChecked()

            settings_to_save = {
                "backup_path": new_path,
                "max_backup_count": str(new_max_count),
                "auto_backup_on_exit": "1" if new_auto else "0",
                "backup_interval_hours": str(new_interval),
                "backup_compress": "1" if new_compress else "0"
            }

            for key, value in settings_to_save.items():
                cursor.execute("""
                    INSERT OR REPLACE INTO settings (key, value, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                """, (key, value))

            conn.commit()

            self.backup_path = new_path
            self.max_backup_count = new_max_count
            self.auto_backup = new_auto
            self.backup_interval = new_interval
            self.compress_backup = new_compress

            self.path_label.setText(f"📁 المسار: {self.backup_path}")

            QMessageBox.information(self, "نجاح", "تم حفظ إعدادات النسخ الاحتياطي بنجاح")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل حفظ الإعدادات: {str(e)}")

    def _format_size(self, size: int) -> str:
        """تنسيق حجم الملف"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size < 1024:
                return f"{size:.2f} {unit}"
            size /= 1024
        return f"{size:.2f} TB"

    def _on_back(self):
        """العودة إلى لوحة التحكم"""
        self.back_to_dashboard.emit()

    def closeEvent(self, event):
        """معالج إغلاق النافذة"""
        event.accept()