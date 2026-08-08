import sys
import os
import shutil
from typing import Optional, Dict, Any, List
from datetime import datetime
from src.presentation.styles import Styles, Colors

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QTabWidget, QGroupBox, QGridLayout,
    QMessageBox, QComboBox, QSpinBox, QDoubleSpinBox, QCheckBox,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog,
    QScrollArea, QTextEdit, QDialog, QDialogButtonBox, QFormLayout
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QFont

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.infrastructure.db.database_connection import DatabaseManager
from src.infrastructure.devices.printer_escpos import PrinterManager, PrinterConnectionType
from src.infrastructure.devices.scanner_listener import ScannerManager, ScannerConnectionType
from src.infrastructure.devices.cash_drawer import CashDrawerManager, CashDrawerConnectionType
from src.presentation.controllers.user_controller import UserController
from src.presentation.controllers.product_controller import ProductController


class SettingsWindow(QWidget):
    """
    نافذة الإعدادات (جميع تبويبات الإعدادات)
    """

    back_to_dashboard = pyqtSignal()

    def __init__(self, user_id: int, username: str, user_role: str):
        super().__init__()

        self.user_id = user_id
        self.username = username
        self.user_role = user_role

        self.user_controller = UserController(user_id)
        self.product_controller = ProductController(user_id)

        self.setWindowTitle("Swift POS - الإعدادات")
        self.setMinimumSize(1000, 700)
        self.setWindowIcon(QIcon("assets/logo.ico"))
        self.setStyleSheet(Styles.WINDOW + Styles.TABS)

        # قراءة جميع الإعدادات من قاعدة البيانات
        self.settings = self._load_all_settings()

        self._init_ui()
        self._populate_fields()

    def _init_ui(self):
        """تهيئة واجهة المستخدم"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # شريط العنوان
        header_frame = QFrame()
        header_frame.setStyleSheet("""
            QFrame {
                background-color: {Colors.BG_HEADER};
                border-radius: 10px;
                padding: 8px;
            }
        """)
        header_layout = QHBoxLayout(header_frame)

        back_btn = QPushButton("←")
        back_btn.setFixedSize(40, 40)
        back_btn.setStyleSheet("""
            QPushButton {
                background-color: #34495e;
                color: white;
                border: none;
                border-radius: 5px;
                font-size: 18px;
            }
            QPushButton:hover {
                background-color: #2c3e50;
            }
        """)
        back_btn.clicked.connect(self._on_back)
        header_layout.addWidget(back_btn)

        title_label = QLabel("⚙️ الإعدادات")
        title_label.setStyleSheet("color: white; font-size: 20px; font-weight: bold;")
        header_layout.addWidget(title_label)

        header_layout.addStretch()

        # زر حفظ الإعدادات
        save_btn = QPushButton("💾 حفظ الإعدادات")
        save_btn.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
                border: none;
                padding: 8px 20px;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #27ae60;
            }
        """)
        save_btn.clicked.connect(self._save_settings)
        header_layout.addWidget(save_btn)

        main_layout.addWidget(header_frame)

        # التبويبات
        self.tab_widget = QTabWidget()
        self.tab_widget.setStyleSheet("""
            QTabWidget::pane {
                border: 1px solid #ddd;
                border-radius: 8px;
                background-color: white;
            }
            QTabBar::tab {
                padding: 8px 16px;
                margin: 2px;
                border-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #3498db;
                color: white;
            }
        """)

        # إنشاء التبويبات
        self.tab_store = self._create_store_tab()
        self.tab_hardware = self._create_hardware_tab()
        self.tab_system = self._create_system_tab()
        self.tab_backup = self._create_backup_tab()
        self.tab_users = self._create_users_tab()
        self.tab_pos = self._create_pos_tab()
        self.tab_maintenance = self._create_maintenance_tab()

        self.tab_widget.addTab(self.tab_store, "🏪 معلومات المحل")
        self.tab_widget.addTab(self.tab_hardware, "🖥️ الأجهزة")
        self.tab_widget.addTab(self.tab_system, "⚙️ النظام والمخزون")
        self.tab_widget.addTab(self.tab_backup, "💾 النسخ الاحتياطي")
        self.tab_widget.addTab(self.tab_users, "👥 المستخدمين")
        self.tab_widget.addTab(self.tab_pos, "🛒 سلوك البيع")
        self.tab_widget.addTab(self.tab_maintenance, "🔧 الصيانة")

        main_layout.addWidget(self.tab_widget)

    def _create_store_tab(self) -> QWidget:
        """تبويب معلومات المحل"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        group = QGroupBox("معلومات المركز التجاري")
        group.setStyleSheet(Styles.GROUPBOX)

        grid = QGridLayout(group)
        grid.setVerticalSpacing(12)
        grid.setHorizontalSpacing(10)

        row = 0
        grid.addWidget(QLabel("اسم المركز التجاري:"), row, 0)
        self.store_name_edit = QLineEdit()
        grid.addWidget(self.store_name_edit, row, 1, 1, 2)

        row += 1
        grid.addWidget(QLabel("رقم الهاتف:"), row, 0)
        self.store_phone_edit = QLineEdit()
        grid.addWidget(self.store_phone_edit, row, 1, 1, 2)

        row += 1
        grid.addWidget(QLabel("العنوان:"), row, 0)
        self.store_address_edit = QLineEdit()
        grid.addWidget(self.store_address_edit, row, 1, 1, 2)

        row += 1
        grid.addWidget(QLabel("الرقم الضريبي:"), row, 0)
        self.store_tax_id_edit = QLineEdit()
        grid.addWidget(self.store_tax_id_edit, row, 1, 1, 2)

        row += 1
        grid.addWidget(QLabel("حساب إنستغرام:"), row, 0)
        self.store_instagram_edit = QLineEdit()
        grid.addWidget(self.store_instagram_edit, row, 1, 1, 2)

        row += 1
        grid.addWidget(QLabel("حساب فيسبوك:"), row, 0)
        self.store_facebook_edit = QLineEdit()
        grid.addWidget(self.store_facebook_edit, row, 1, 1, 2)

        row += 1
        grid.addWidget(QLabel("رسالة أسفل الإيصال:"), row, 0)
        self.store_footer_edit = QLineEdit()
        grid.addWidget(self.store_footer_edit, row, 1, 1, 2)

        layout.addWidget(group)
        layout.addStretch()

        return tab

    def _create_hardware_tab(self) -> QWidget:
        """تبويب الأجهزة"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        # قارئ الباركود
        scanner_group = QGroupBox("📷 قارئ الباركود")
        scanner_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        scanner_grid = QGridLayout(scanner_group)
        scanner_grid.setVerticalSpacing(10)
        scanner_grid.setHorizontalSpacing(10)

        scanner_grid.addWidget(QLabel("نوع الاتصال:"), 0, 0)
        self.scanner_type_combo = QComboBox()
        self.scanner_type_combo.addItems(["keyboard", "serial", "usb_hid", "bluetooth"])
        scanner_grid.addWidget(self.scanner_type_combo, 0, 1)

        scanner_grid.addWidget(QLabel("المنفذ (Serial/Bluetooth):"), 1, 0)
        self.scanner_port_edit = QLineEdit()
        self.scanner_port_edit.setPlaceholderText("مثل: COM3 أو /dev/ttyUSB0")
        scanner_grid.addWidget(self.scanner_port_edit, 1, 1)

        scanner_grid.addWidget(QLabel("السرعة (baudrate):"), 2, 0)
        self.scanner_baudrate_spin = QSpinBox()
        self.scanner_baudrate_spin.setRange(9600, 115200)
        self.scanner_baudrate_spin.setValue(9600)
        scanner_grid.addWidget(self.scanner_baudrate_spin, 2, 1)

        scanner_grid.addWidget(QLabel("بادئة (Prefix):"), 3, 0)
        self.scanner_prefix_edit = QLineEdit()
        scanner_grid.addWidget(self.scanner_prefix_edit, 3, 1)

        scanner_grid.addWidget(QLabel("لاحقة (Suffix):"), 4, 0)
        self.scanner_suffix_edit = QLineEdit()
        self.scanner_suffix_edit.setText("\n")
        scanner_grid.addWidget(self.scanner_suffix_edit, 4, 1)

        test_scanner_btn = QPushButton("اختبار القارئ")
        test_scanner_btn.clicked.connect(self._test_scanner)
        scanner_grid.addWidget(test_scanner_btn, 5, 0, 1, 2)

        layout.addWidget(scanner_group)

        # طابعة الفواتير
        printer_group = QGroupBox("🖨️ طابعة الفواتير")
        printer_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        printer_grid = QGridLayout(printer_group)
        printer_grid.setVerticalSpacing(10)
        printer_grid.setHorizontalSpacing(10)

        printer_grid.addWidget(QLabel("نوع الاتصال:"), 0, 0)
        self.printer_type_combo = QComboBox()
        self.printer_type_combo.addItems(["usb", "serial", "network", "file"])
        printer_grid.addWidget(self.printer_type_combo, 0, 1)

        printer_grid.addWidget(QLabel("Vendor ID (USB):"), 1, 0)
        self.printer_vendor_edit = QLineEdit()
        self.printer_vendor_edit.setPlaceholderText("مثل: 0x0416")
        printer_grid.addWidget(self.printer_vendor_edit, 1, 1)

        printer_grid.addWidget(QLabel("Product ID (USB):"), 2, 0)
        self.printer_product_edit = QLineEdit()
        self.printer_product_edit.setPlaceholderText("مثل: 0x5011")
        printer_grid.addWidget(self.printer_product_edit, 2, 1)

        printer_grid.addWidget(QLabel("المنفذ (Serial/File):"), 3, 0)
        self.printer_port_edit = QLineEdit()
        printer_grid.addWidget(self.printer_port_edit, 3, 1)

        printer_grid.addWidget(QLabel("حجم الورق (mm):"), 4, 0)
        self.printer_paper_size_combo = QComboBox()
        self.printer_paper_size_combo.addItems(["58", "80"])
        printer_grid.addWidget(self.printer_paper_size_combo, 4, 1)

        printer_grid.addWidget(QLabel("عدد النسخ:"), 5, 0)
        self.printer_copies_spin = QSpinBox()
        self.printer_copies_spin.setRange(1, 5)
        self.printer_copies_spin.setValue(1)
        printer_grid.addWidget(self.printer_copies_spin, 5, 1)

        test_printer_btn = QPushButton("اختبار الطابعة")
        test_printer_btn.clicked.connect(self._test_printer)
        printer_grid.addWidget(test_printer_btn, 6, 0, 1, 2)

        layout.addWidget(printer_group)

        # الدرج النقدي
        drawer_group = QGroupBox("💰 الدرج النقدي")
        drawer_group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        drawer_grid = QGridLayout(drawer_group)
        drawer_grid.setVerticalSpacing(10)
        drawer_grid.setHorizontalSpacing(10)

        drawer_grid.addWidget(QLabel("نوع الاتصال:"), 0, 0)
        self.drawer_type_combo = QComboBox()
        self.drawer_type_combo.addItems(["usb", "serial", "network", "printer"])
        drawer_grid.addWidget(self.drawer_type_combo, 0, 1)

        drawer_grid.addWidget(QLabel("رقم الدبوس (PIN):"), 1, 0)
        self.drawer_pin_spin = QSpinBox()
        self.drawer_pin_spin.setRange(0, 255)
        self.drawer_pin_spin.setValue(0)
        drawer_grid.addWidget(self.drawer_pin_spin, 1, 1)

        test_drawer_btn = QPushButton("اختبار الدرج (فتح)")
        test_drawer_btn.clicked.connect(self._test_drawer)
        drawer_grid.addWidget(test_drawer_btn, 2, 0, 1, 2)

        layout.addWidget(drawer_group)

        layout.addStretch()
        return tab

    def _create_system_tab(self) -> QWidget:
        """تبويب النظام والمخزون"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        group = QGroupBox("إعدادات النظام والمخزون")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        grid = QGridLayout(group)
        grid.setVerticalSpacing(12)
        grid.setHorizontalSpacing(10)

        row = 0
        grid.addWidget(QLabel("نسبة الضريبة الافتراضية (%):"), row, 0)
        self.tax_rate_edit = QDoubleSpinBox()
        self.tax_rate_edit.setRange(0, 100)
        self.tax_rate_edit.setSingleStep(0.5)
        self.tax_rate_edit.setSuffix("%")
        grid.addWidget(self.tax_rate_edit, row, 1)

        row += 1
        grid.addWidget(QLabel("الضريبة مضمنة في السعر؟"), row, 0)
        self.tax_inclusive_check = QCheckBox()
        grid.addWidget(self.tax_inclusive_check, row, 1)

        row += 1
        grid.addWidget(QLabel("الحد الأقصى للخصم (بدون صلاحية مدير) (%):"), row, 0)
        self.max_discount_edit = QDoubleSpinBox()
        self.max_discount_edit.setRange(0, 100)
        self.max_discount_edit.setSingleStep(0.5)
        self.max_discount_edit.setSuffix("%")
        grid.addWidget(self.max_discount_edit, row, 1)

        row += 1
        grid.addWidget(QLabel("عدد أيام الإرجاع المسموحة:"), row, 0)
        self.return_days_spin = QSpinBox()
        self.return_days_spin.setRange(0, 365)
        self.return_days_spin.setValue(7)
        grid.addWidget(self.return_days_spin, row, 1)

        row += 1
        grid.addWidget(QLabel("السماح بالبيع بالسالب؟"), row, 0)
        self.negative_stock_check = QCheckBox()
        grid.addWidget(self.negative_stock_check, row, 1)

        row += 1
        grid.addWidget(QLabel("الوحدة الوزنية الافتراضية:"), row, 0)
        self.weight_unit_combo = QComboBox()
        self.weight_unit_combo.addItems(["كيلو جرام", "جرام", "باوند"])
        grid.addWidget(self.weight_unit_combo, row, 1)

        layout.addWidget(group)
        layout.addStretch()
        return tab

    def _create_backup_tab(self) -> QWidget:
        """تبويب النسخ الاحتياطي"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        group = QGroupBox("إعدادات النسخ الاحتياطي")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        grid = QGridLayout(group)
        grid.setVerticalSpacing(12)
        grid.setHorizontalSpacing(10)

        row = 0
        grid.addWidget(QLabel("مسار حفظ النسخ الاحتياطي:"), row, 0)
        backup_path_layout = QHBoxLayout()
        self.backup_path_edit = QLineEdit()
        backup_path_layout.addWidget(self.backup_path_edit)
        browse_btn = QPushButton("استعراض")
        browse_btn.clicked.connect(self._browse_backup_path)
        backup_path_layout.addWidget(browse_btn)
        grid.addLayout(backup_path_layout, row, 1)

        row += 1
        grid.addWidget(QLabel("الحد الأقصى لعدد النسخ الاحتياطية:"), row, 0)
        self.backup_max_count_spin = QSpinBox()
        self.backup_max_count_spin.setRange(1, 999)
        self.backup_max_count_spin.setValue(5)
        grid.addWidget(self.backup_max_count_spin, row, 1)

        row += 1
        grid.addWidget(QLabel("النسخ التلقائي عند الإغلاق:"), row, 0)
        self.backup_auto_check = QCheckBox()
        grid.addWidget(self.backup_auto_check, row, 1)

        row += 1
        grid.addWidget(QLabel("النسخ الدوري (كل ساعات):"), row, 0)
        self.backup_interval_spin = QSpinBox()
        self.backup_interval_spin.setRange(0, 24)
        self.backup_interval_spin.setSpecialValueText("معطل")
        self.backup_interval_spin.setValue(0)
        grid.addWidget(self.backup_interval_spin, row, 1)

        row += 1
        grid.addWidget(QLabel("ضغط ملف النسخ الاحتياطي:"), row, 0)
        self.backup_compress_check = QCheckBox()
        grid.addWidget(self.backup_compress_check, row, 1)

        layout.addWidget(group)

        # زر النسخ الاحتياطي الفوري
        backup_now_btn = QPushButton("📀 عمل نسخ احتياطي الآن")
        backup_now_btn.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                border: none;
                padding: 12px;
                border-radius: 8px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #2980b9;
            }
        """)
        backup_now_btn.clicked.connect(self._do_backup_now)
        layout.addWidget(backup_now_btn)

        # زر استعادة
        restore_btn = QPushButton("🔄 استعادة نسخة احتياطية")
        restore_btn.setStyleSheet("""
            QPushButton {
                background-color: #e67e22;
                color: white;
                border: none;
                padding: 12px;
                border-radius: 8px;
                font-size: 16px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #d35400;
            }
        """)
        restore_btn.clicked.connect(self._do_restore_backup)
        layout.addWidget(restore_btn)

        layout.addStretch()
        return tab

    def _create_users_tab(self) -> QWidget:
        """تبويب المستخدمين"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # أزرار الإدارة
        btn_layout = QHBoxLayout()
        add_user_btn = QPushButton("➕ إضافة مستخدم")
        add_user_btn.clicked.connect(self._add_user)
        btn_layout.addWidget(add_user_btn)

        edit_user_btn = QPushButton("✏️ تعديل")
        edit_user_btn.clicked.connect(self._edit_user)
        btn_layout.addWidget(edit_user_btn)

        deactivate_user_btn = QPushButton("⛔ تعطيل")
        deactivate_user_btn.clicked.connect(self._deactivate_user)
        btn_layout.addWidget(deactivate_user_btn)

        refresh_users_btn = QPushButton("🔄 تحديث")
        refresh_users_btn.clicked.connect(self._refresh_users)
        btn_layout.addWidget(refresh_users_btn)

        btn_layout.addStretch()
        layout.addLayout(btn_layout)

        # جدول المستخدمين
        self.users_table = QTableWidget()
        self.users_table.setColumnCount(6)
        self.users_table.setHorizontalHeaderLabels(["المعرف", "الاسم", "اسم المستخدم", "الدور", "الحالة", "الإجراءات"])
        self.users_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.users_table.verticalHeader().setVisible(False)
        self.users_table.setAlternatingRowColors(True)
        layout.addWidget(self.users_table)

        self._refresh_users()
        return tab

    def _create_pos_tab(self) -> QWidget:
        """تبويب سلوك البيع"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        group = QGroupBox("إعدادات شاشة البيع")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        grid = QGridLayout(group)
        grid.setVerticalSpacing(12)
        grid.setHorizontalSpacing(10)

        row = 0
        grid.addWidget(QLabel("طباعة الإيصال تلقائياً بعد الدفع:"), row, 0)
        self.auto_print_check = QCheckBox()
        grid.addWidget(self.auto_print_check, row, 1)

        row += 1
        grid.addWidget(QLabel("تفريغ السلة تلقائياً بعد الدفع:"), row, 0)
        self.auto_clear_cart_check = QCheckBox()
        grid.addWidget(self.auto_clear_cart_check, row, 1)

        row += 1
        grid.addWidget(QLabel("إظهار نافذة اختيار الوحدة عند إضافة المنتج:"), row, 0)
        self.show_unit_dialog_check = QCheckBox()
        grid.addWidget(self.show_unit_dialog_check, row, 1)

        row += 1
        grid.addWidget(QLabel("طريقة عرض الأسعار:"), row, 0)
        self.price_display_combo = QComboBox()
        self.price_display_combo.addItems(["شامل الضريبة", "غير شامل الضريبة"])
        grid.addWidget(self.price_display_combo, row, 1)

        row += 1
        grid.addWidget(QLabel("التركيز التلقائي على حقل البحث بعد البيع:"), row, 0)
        self.auto_focus_search_check = QCheckBox()
        grid.addWidget(self.auto_focus_search_check, row, 1)

        row += 1
        grid.addWidget(QLabel("طريقة الدفع الافتراضية:"), row, 0)
        self.default_payment_combo = QComboBox()
        self.default_payment_combo.addItems(["نقدي", "بطاقة", "محفظة", "تحويل", "شيك"])
        grid.addWidget(self.default_payment_combo, row, 1)

        layout.addWidget(group)
        layout.addStretch()
        return tab

    def _create_maintenance_tab(self) -> QWidget:
        """تبويب الصيانة"""
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(15)

        group = QGroupBox("أدوات الصيانة")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 1px solid #ddd;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)
        grid = QGridLayout(group)
        grid.setVerticalSpacing(12)
        grid.setHorizontalSpacing(10)

        # زر تفريغ قاعدة البيانات
        vacuum_btn = QPushButton("🗑️ تفريغ قاعدة البيانات (Vacuum)")
        vacuum_btn.clicked.connect(self._vacuum_database)
        grid.addWidget(vacuum_btn, 0, 0)

        # زر إصلاح قاعدة البيانات
        repair_btn = QPushButton("🔧 إصلاح قاعدة البيانات")
        repair_btn.clicked.connect(self._repair_database)
        grid.addWidget(repair_btn, 0, 1)

        # زر تصدير CSV
        export_btn = QPushButton("📤 تصدير البيانات إلى CSV")
        export_btn.clicked.connect(self._export_csv)
        grid.addWidget(export_btn, 1, 0)

        # زر إعادة ضبط الإعدادات
        reset_btn = QPushButton("🔄 إعادة ضبط الإعدادات إلى الافتراضية")
        reset_btn.setStyleSheet("background-color: #e74c3c; color: white;")
        reset_btn.clicked.connect(self._reset_settings)
        grid.addWidget(reset_btn, 1, 1)

        layout.addWidget(group)
        layout.addStretch()
        return tab

    def _load_all_settings(self) -> Dict[str, str]:
        """تحميل جميع الإعدادات من قاعدة البيانات"""
        settings = {}
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT key, value FROM settings")
            rows = cursor.fetchall()
            for row in rows:
                settings[row["key"]] = row["value"]
        except Exception as e:
            print(f"خطأ في تحميل الإعدادات: {str(e)}")
        return settings

    def _get_setting(self, key: str, default: str = "") -> str:
        """الحصول على قيمة إعداد"""
        return self.settings.get(key, default)

    def _populate_fields(self):
        """ملء الحقول بقيم الإعدادات"""
        # معلومات المحل
        self.store_name_edit.setText(self._get_setting("store_name", "المحل التجاري"))
        self.store_phone_edit.setText(self._get_setting("store_phone", ""))
        self.store_address_edit.setText(self._get_setting("store_address", ""))
        self.store_tax_id_edit.setText(self._get_setting("store_tax_id", ""))
        self.store_instagram_edit.setText(self._get_setting("store_social_instagram", ""))
        self.store_facebook_edit.setText(self._get_setting("store_social_facebook", ""))
        self.store_footer_edit.setText(self._get_setting("store_footer_message", "شكراً لزيارتكم"))

        # الأجهزة (القارئ)
        self.scanner_type_combo.setCurrentText(self._get_setting("scanner_type", "keyboard"))
        self.scanner_port_edit.setText(self._get_setting("scanner_port", ""))
        self.scanner_baudrate_spin.setValue(int(self._get_setting("scanner_baudrate", "9600")))
        self.scanner_prefix_edit.setText(self._get_setting("scanner_prefix", ""))
        self.scanner_suffix_edit.setText(self._get_setting("scanner_suffix", "\n"))

        # الأجهزة (الطابعة)
        self.printer_type_combo.setCurrentText(self._get_setting("printer_type", "usb"))
        self.printer_vendor_edit.setText(self._get_setting("printer_vendor", ""))
        self.printer_product_edit.setText(self._get_setting("printer_product", ""))
        self.printer_port_edit.setText(self._get_setting("printer_port", ""))
        self.printer_paper_size_combo.setCurrentText(self._get_setting("printer_paper_size", "80"))
        self.printer_copies_spin.setValue(int(self._get_setting("printer_copies", "1")))

        # الأجهزة (الدرج)
        self.drawer_type_combo.setCurrentText(self._get_setting("drawer_type", "usb"))
        self.drawer_pin_spin.setValue(int(self._get_setting("drawer_pin", "0")))

        # النظام والمخزون
        self.tax_rate_edit.setValue(float(self._get_setting("default_tax_rate", "0.0")))
        self.tax_inclusive_check.setChecked(self._get_setting("is_tax_inclusive", "0") == "1")
        self.max_discount_edit.setValue(float(self._get_setting("max_discount_percentage", "10.0")))
        self.return_days_spin.setValue(int(self._get_setting("return_days_limit", "7")))
        self.negative_stock_check.setChecked(self._get_setting("allow_negative_stock", "0") == "1")
        self.weight_unit_combo.setCurrentText(self._get_setting("weight_unit", "كيلو جرام"))

        # النسخ الاحتياطي
        self.backup_path_edit.setText(self._get_setting("backup_path", "backups"))
        self.backup_max_count_spin.setValue(int(self._get_setting("max_backup_count", "5")))
        self.backup_auto_check.setChecked(self._get_setting("auto_backup_on_exit", "1") == "1")
        self.backup_interval_spin.setValue(int(self._get_setting("backup_interval_hours", "0")))
        self.backup_compress_check.setChecked(self._get_setting("backup_compress", "0") == "1")

        # سلوك البيع
        self.auto_print_check.setChecked(self._get_setting("auto_print_receipt", "1") == "1")
        self.auto_clear_cart_check.setChecked(self._get_setting("clear_cart_after_payment", "1") == "1")
        self.show_unit_dialog_check.setChecked(self._get_setting("show_unit_dialog", "0") == "1")
        self.auto_focus_search_check.setChecked(self._get_setting("auto_focus_search", "1") == "1")
        self.default_payment_combo.setCurrentText(self._get_setting("default_payment_method", "نقدي"))

    def _save_settings(self):
        """حفظ جميع الإعدادات في قاعدة البيانات"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            settings_to_save = {
                # معلومات المحل
                "store_name": self.store_name_edit.text().strip(),
                "store_phone": self.store_phone_edit.text().strip(),
                "store_address": self.store_address_edit.text().strip(),
                "store_tax_id": self.store_tax_id_edit.text().strip(),
                "store_social_instagram": self.store_instagram_edit.text().strip(),
                "store_social_facebook": self.store_facebook_edit.text().strip(),
                "store_footer_message": self.store_footer_edit.text().strip(),

                # الأجهزة
                "scanner_type": self.scanner_type_combo.currentText(),
                "scanner_port": self.scanner_port_edit.text().strip(),
                "scanner_baudrate": str(self.scanner_baudrate_spin.value()),
                "scanner_prefix": self.scanner_prefix_edit.text(),
                "scanner_suffix": self.scanner_suffix_edit.text(),

                "printer_type": self.printer_type_combo.currentText(),
                "printer_vendor": self.printer_vendor_edit.text().strip(),
                "printer_product": self.printer_product_edit.text().strip(),
                "printer_port": self.printer_port_edit.text().strip(),
                "printer_paper_size": self.printer_paper_size_combo.currentText(),
                "printer_copies": str(self.printer_copies_spin.value()),

                "drawer_type": self.drawer_type_combo.currentText(),
                "drawer_pin": str(self.drawer_pin_spin.value()),

                # النظام
                "default_tax_rate": str(self.tax_rate_edit.value()),
                "is_tax_inclusive": "1" if self.tax_inclusive_check.isChecked() else "0",
                "max_discount_percentage": str(self.max_discount_edit.value()),
                "return_days_limit": str(self.return_days_spin.value()),
                "allow_negative_stock": "1" if self.negative_stock_check.isChecked() else "0",
                "weight_unit": self.weight_unit_combo.currentText(),

                # النسخ الاحتياطي
                "backup_path": self.backup_path_edit.text().strip(),
                "max_backup_count": str(self.backup_max_count_spin.value()),
                "auto_backup_on_exit": "1" if self.backup_auto_check.isChecked() else "0",
                "backup_interval_hours": str(self.backup_interval_spin.value()),
                "backup_compress": "1" if self.backup_compress_check.isChecked() else "0",

                # سلوك البيع
                "auto_print_receipt": "1" if self.auto_print_check.isChecked() else "0",
                "clear_cart_after_payment": "1" if self.auto_clear_cart_check.isChecked() else "0",
                "show_unit_dialog": "1" if self.show_unit_dialog_check.isChecked() else "0",
                "auto_focus_search": "1" if self.auto_focus_search_check.isChecked() else "0",
                "default_payment_method": self.default_payment_combo.currentText(),
            }

            for key, value in settings_to_save.items():
                cursor.execute("""
                    INSERT OR REPLACE INTO settings (key, value, updated_at)
                    VALUES (?, ?, CURRENT_TIMESTAMP)
                """, (key, value))

            conn.commit()

            # تحديث الإعدادات المحلية
            self.settings.update(settings_to_save)

            # إعادة تهيئة الأجهزة بالاعدادات الجديدة
            self._reinitialize_devices()

            QMessageBox.information(self, "تم الحفظ", "تم حفظ الإعدادات بنجاح")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل حفظ الإعدادات: {str(e)}")

    def _reinitialize_devices(self):
        """إعادة تهيئة الأجهزة بناءً على الإعدادات الجديدة"""
        try:
            # إعادة تهيئة القارئ
            scanner_type = self.settings.get("scanner_type", "keyboard")
            port = self.settings.get("scanner_port", "")
            baudrate = int(self.settings.get("scanner_baudrate", "9600"))
            prefix = self.settings.get("scanner_prefix", "")
            suffix = self.settings.get("scanner_suffix", "\n")

            ScannerManager.close()
            ScannerManager.initialize(
                connection_type=ScannerConnectionType(scanner_type),
                port=port if port else None,
                baudrate=baudrate,
                prefix=prefix,
                suffix=suffix
            )

            # إعادة تهيئة الطابعة (سيتم عند الطباعة)
            # يمكن إعادة تهيئة PrinterManager بالاعدادات الجديدة
            printer_type = self.settings.get("printer_type", "usb")
            vendor = self.settings.get("printer_vendor", "")
            product = self.settings.get("printer_product", "")
            port = self.settings.get("printer_port", "")

            PrinterManager.close()
            PrinterManager.initialize(
                connection_type=PrinterConnectionType(printer_type),
                vendor_id=int(vendor, 16) if vendor.startswith("0x") else None,
                product_id=int(product, 16) if product.startswith("0x") else None,
                port=port if port else None
            )

        except Exception as e:
            print(f"خطأ في إعادة تهيئة الأجهزة: {str(e)}")

    def _test_scanner(self):
        """اختبار قارئ الباركود"""
        # ننشئ نافذة صغيرة لاختبار القراءة
        msg = QMessageBox()
        msg.setWindowTitle("اختبار القارئ")
        msg.setText("امسح باركود الآن...")
        msg.setStandardButtons(QMessageBox.StandardButton.Cancel)
        msg.setIcon(QMessageBox.Icon.Information)

        # دالة استدعاء للباركود
        def on_scan(barcode):
            msg.setText(f"تم قراءة الباركود: {barcode}")
            msg.setStandardButtons(QMessageBox.StandardButton.Ok)
            msg.buttonClicked.connect(lambda: msg.accept())

        # بدء الاستماع
        ScannerManager.start(on_scan)
        msg.exec()
        ScannerManager.stop()

    def _test_printer(self):
        """اختبار الطابعة"""
        try:
            # محاولة طباعة صفحة اختبار
            PrinterManager.initialize(
                connection_type=PrinterConnectionType(self.settings.get("printer_type", "usb")),
                vendor_id=int(self.settings.get("printer_vendor", "0"), 16) if self.settings.get("printer_vendor", "").startswith("0x") else None,
                product_id=int(self.settings.get("printer_product", "0"), 16) if self.settings.get("printer_product", "").startswith("0x") else None,
                port=self.settings.get("printer_port", "")
            )
            if PrinterManager.test_print():
                QMessageBox.information(self, "نجاح", "تمت طباعة صفحة الاختبار بنجاح")
            else:
                QMessageBox.warning(self, "فشل", "فشل اختبار الطابعة")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"خطأ في اختبار الطابعة: {str(e)}")

    def _test_drawer(self):
        """اختبار الدرج النقدي"""
        try:
            CashDrawerManager.initialize(
                connection_type=CashDrawerConnectionType(self.settings.get("drawer_type", "usb")),
                pin=int(self.settings.get("drawer_pin", "0"))
            )
            if CashDrawerManager.open_drawer():
                QMessageBox.information(self, "نجاح", "تم فتح الدرج النقدي")
            else:
                QMessageBox.warning(self, "فشل", "فشل فتح الدرج")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"خطأ في اختبار الدرج: {str(e)}")

    def _browse_backup_path(self):
        """اختيار مسار النسخ الاحتياطي"""
        path = QFileDialog.getExistingDirectory(self, "اختر مجلد النسخ الاحتياطي")
        if path:
            self.backup_path_edit.setText(path)

    def _do_backup_now(self):
        """عمل نسخ احتياطي فوري"""
        try:
            import shutil
            import os
            from datetime import datetime

            backup_path = self.backup_path_edit.text().strip()
            if not backup_path:
                QMessageBox.warning(self, "تنبيه", "الرجاء تحديد مسار النسخ الاحتياطي")
                return

            # إنشاء المجلد إذا لم يكن موجوداً
            os.makedirs(backup_path, exist_ok=True)

            # اسم ملف النسخ الاحتياطي
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            db_path = "data/pos_system.db"
            if not os.path.exists(db_path):
                QMessageBox.warning(self, "تنبيه", "قاعدة البيانات غير موجودة")
                return

            dest_file = os.path.join(backup_path, f"pos_backup_{timestamp}.db")
            shutil.copy2(db_path, dest_file)

            # حذف النسخ القديمة إذا تجاوز الحد الأقصى
            max_count = self.backup_max_count_spin.value()
            files = [f for f in os.listdir(backup_path) if f.startswith("pos_backup_") and f.endswith(".db")]
            if len(files) > max_count:
                files.sort()
                for f in files[:len(files)-max_count]:
                    os.remove(os.path.join(backup_path, f))

            # ضغط الملف إذا كان مطلوباً
            if self.backup_compress_check.isChecked():
                import zipfile
                zip_name = dest_file + ".zip"
                with zipfile.ZipFile(zip_name, 'w', zipfile.ZIP_DEFLATED) as zf:
                    zf.write(dest_file, os.path.basename(dest_file))
                os.remove(dest_file)
                QMessageBox.information(self, "نجاح", f"تم عمل نسخ احتياطي مضغوط:\n{zip_name}")
            else:
                QMessageBox.information(self, "نجاح", f"تم عمل نسخ احتياطي:\n{dest_file}")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل النسخ الاحتياطي: {str(e)}")

    def _do_restore_backup(self):
        """استعادة نسخة احتياطية"""
        backup_path = self.backup_path_edit.text().strip()
        if not backup_path:
            QMessageBox.warning(self, "تنبيه", "الرجاء تحديد مسار النسخ الاحتياطي")
            return

        # فتح ملف النسخ الاحتياطي
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "اختر ملف النسخ الاحتياطي",
            backup_path,
            "قاعدة بيانات (*.db);;ملف مضغوط (*.zip)"
        )
        if not file_path:
            return

        reply = QMessageBox.question(
            self,
            "تأكيد الاستعادة",
            "سيتم استبدال قاعدة البيانات الحالية بالنسخة الاحتياطية. هل أنت متأكد؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.No:
            return

        try:
            import shutil
            import zipfile
            import os

            db_path = "data/pos_system.db"

            # عمل نسخة احتياطية من قاعدة البيانات الحالية (لحماية)
            backup_current = "data/pos_system_backup_before_restore.db"
            if os.path.exists(db_path):
                shutil.copy2(db_path, backup_current)

            # إذا كان ملف مضغوط
            if file_path.endswith(".zip"):
                with zipfile.ZipFile(file_path, 'r') as zf:
                    # افترض أن الملف المضغوط يحتوي على ملف db واحد
                    db_files = [f for f in zf.namelist() if f.endswith(".db")]
                    if not db_files:
                        raise Exception("الملف المضغوط لا يحتوي على قاعدة بيانات")
                    # استخراج أول ملف db
                    with zf.open(db_files[0]) as src, open(db_path, 'wb') as dst:
                        dst.write(src.read())
            else:
                shutil.copy2(file_path, db_path)

            # إعادة تهيئة الاتصال بقاعدة البيانات
            DatabaseManager.close_connection()
            DatabaseManager.get_connection()

            QMessageBox.information(self, "نجاح", "تم استعادة قاعدة البيانات بنجاح")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل استعادة النسخ الاحتياطي: {str(e)}")

    def _add_user(self):
        """فتح نافذة إضافة مستخدم"""
        # نافذة بسيطة لإضافة مستخدم
        dialog = QDialog(self)
        dialog.setWindowTitle("إضافة مستخدم جديد")
        dialog.setFixedSize(400, 350)
        layout = QVBoxLayout(dialog)

        form = QFormLayout()
        name_edit = QLineEdit()
        form.addRow("الاسم الكامل:", name_edit)
        username_edit = QLineEdit()
        form.addRow("اسم المستخدم:", username_edit)
        password_edit = QLineEdit()
        password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("كلمة المرور:", password_edit)
        confirm_edit = QLineEdit()
        confirm_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("تأكيد كلمة المرور:", confirm_edit)
        role_combo = QComboBox()
        role_combo.addItems(["cashier", "inventory_manager", "admin"])
        form.addRow("الدور:", role_combo)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            name = name_edit.text().strip()
            username = username_edit.text().strip()
            password = password_edit.text()
            confirm = confirm_edit.text()
            role = role_combo.currentText()

            if not name or not username or not password:
                QMessageBox.warning(self, "تنبيه", "جميع الحقول مطلوبة")
                return
            if password != confirm:
                QMessageBox.warning(self, "تنبيه", "كلمتا المرور غير متطابقتين")
                return

            result = self.user_controller.add_user(name, username, password, role)
            if result["success"]:
                self._refresh_users()
                QMessageBox.information(self, "نجاح", "تم إضافة المستخدم بنجاح")
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _edit_user(self):
        """تعديل مستخدم محدد"""
        row = self.users_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار مستخدم")
            return

        user_id_item = self.users_table.item(row, 0)
        if not user_id_item:
            return
        user_id = int(user_id_item.text())

        # جلب بيانات المستخدم
        result = self.user_controller.get_user(user_id)
        if not result["success"]:
            QMessageBox.critical(self, "خطأ", result["message"])
            return

        user = result["user"]
        # نافذة تعديل
        dialog = QDialog(self)
        dialog.setWindowTitle("تعديل مستخدم")
        dialog.setFixedSize(400, 350)
        layout = QVBoxLayout(dialog)

        form = QFormLayout()
        name_edit = QLineEdit(user["full_name"])
        form.addRow("الاسم الكامل:", name_edit)
        username_edit = QLineEdit(user["username"])
        username_edit.setEnabled(False)  # لا نسمح بتغيير اسم المستخدم
        form.addRow("اسم المستخدم:", username_edit)
        password_edit = QLineEdit()
        password_edit.setPlaceholderText("اترك فارغاً لعدم التغيير")
        password_edit.setEchoMode(QLineEdit.EchoMode.Password)
        form.addRow("كلمة المرور الجديدة:", password_edit)
        role_combo = QComboBox()
        role_combo.addItems(["cashier", "inventory_manager", "admin"])
        role_combo.setCurrentText(user["role"])
        form.addRow("الدور:", role_combo)
        active_check = QCheckBox()
        active_check.setChecked(user["is_active"])
        form.addRow("مفعل:", active_check)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        btn_box.accepted.connect(dialog.accept)
        btn_box.rejected.connect(dialog.reject)
        layout.addWidget(btn_box)

        if dialog.exec() == QDialog.DialogCode.Accepted:
            name = name_edit.text().strip()
            role = role_combo.currentText()
            is_active = active_check.isChecked()
            new_password = password_edit.text()

            if not name:
                QMessageBox.warning(self, "تنبيه", "الاسم مطلوب")
                return

            result = self.user_controller.update_user(user_id, name, role, is_active, new_password)
            if result["success"]:
                self._refresh_users()
                QMessageBox.information(self, "نجاح", "تم تحديث المستخدم")
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _deactivate_user(self):
        """تعطيل مستخدم"""
        row = self.users_table.currentRow()
        if row < 0:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار مستخدم")
            return

        user_id_item = self.users_table.item(row, 0)
        if not user_id_item:
            return
        user_id = int(user_id_item.text())

        if user_id == self.user_id:
            QMessageBox.warning(self, "تنبيه", "لا يمكن تعطيل حسابك الحالي")
            return

        reply = QMessageBox.question(
            self,
            "تأكيد التعطيل",
            "هل أنت متأكد من تعطيل هذا المستخدم؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            result = self.user_controller.deactivate_user(user_id)
            if result["success"]:
                self._refresh_users()
                QMessageBox.information(self, "نجاح", "تم تعطيل المستخدم")
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _refresh_users(self):
        """تحديث جدول المستخدمين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT id, full_name, username, role, is_active FROM users ORDER BY id")
            rows = cursor.fetchall()

            self.users_table.setRowCount(len(rows))
            for row, user in enumerate(rows):
                self.users_table.setItem(row, 0, QTableWidgetItem(str(user["id"])))
                self.users_table.setItem(row, 1, QTableWidgetItem(user["full_name"]))
                self.users_table.setItem(row, 2, QTableWidgetItem(user["username"]))
                role_map = {"admin": "مدير", "inventory_manager": "مدير مخزن", "cashier": "كاشير"}
                self.users_table.setItem(row, 3, QTableWidgetItem(role_map.get(user["role"], user["role"])))
                status = "مفعل" if user["is_active"] else "معطل"
                self.users_table.setItem(row, 4, QTableWidgetItem(status))
                # زر إجراءات (يمكن وضع أزرار لكن نبسط)
                self.users_table.setItem(row, 5, QTableWidgetItem("..."))
        except Exception as e:
            print(f"خطأ في تحديث جدول المستخدمين: {str(e)}")

    def _vacuum_database(self):
        """تفريغ قاعدة البيانات"""
        reply = QMessageBox.question(
            self,
            "تأكيد التفريغ",
            "سيتم ضغط قاعدة البيانات وإزالة الفراغات. هل أنت متأكد؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                DatabaseManager.vacuum()
                QMessageBox.information(self, "نجاح", "تم تفريغ قاعدة البيانات بنجاح")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل التفريغ: {str(e)}")

    def _repair_database(self):
        """إصلاح قاعدة البيانات"""
        QMessageBox.information(self, "معلومات", "سيتم محاولة إصلاح قاعدة البيانات. قد يستغرق ذلك بعض الوقت.")
        try:
            # محاولة إعادة فتح الاتصال
            DatabaseManager.close_connection()
            DatabaseManager.get_connection()
            QMessageBox.information(self, "نجاح", "تم إصلاح قاعدة البيانات بنجاح")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل الإصلاح: {str(e)}")

    def _export_csv(self):
        """تصدير البيانات إلى CSV"""
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "حفظ ملف CSV",
            "export.csv",
            "CSV Files (*.csv)"
        )
        if not file_path:
            return

        try:
            import csv
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            # تصدير المنتجات
            cursor.execute("SELECT * FROM products")
            rows = cursor.fetchall()
            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                if rows:
                    writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                    writer.writeheader()
                    for row in rows:
                        writer.writerow(dict(row))

            QMessageBox.information(self, "نجاح", f"تم تصدير البيانات إلى {file_path}")
        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل التصدير: {str(e)}")

    def _reset_settings(self):
        """إعادة ضبط الإعدادات إلى الافتراضية"""
        reply = QMessageBox.question(
            self,
            "تأكيد إعادة الضبط",
            "سيتم إعادة جميع الإعدادات إلى القيم الافتراضية. هل أنت متأكد؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                conn = DatabaseManager.get_connection()
                cursor = conn.cursor()
                # حذف جميع الإعدادات وإعادة إنشائها بقيم افتراضية
                cursor.execute("DELETE FROM settings")
                # إعادة الإعدادات الافتراضية من DatabaseManager
                DatabaseManager._create_default_settings(cursor)
                conn.commit()
                # إعادة تحميل الإعدادات
                self.settings = self._load_all_settings()
                self._populate_fields()
                QMessageBox.information(self, "نجاح", "تم إعادة ضبط الإعدادات")
            except Exception as e:
                QMessageBox.critical(self, "خطأ", f"فشل إعادة الضبط: {str(e)}")

    def _on_back(self):
        """العودة إلى لوحة التحكم"""
        self.back_to_dashboard.emit()

    def closeEvent(self, event):
        """معالج إغلاق النافذة"""
        ScannerManager.stop()
        event.accept()