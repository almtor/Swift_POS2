import sys
import os
from typing import Optional, Dict, Any, List
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QComboBox, QDoubleSpinBox,
    QGroupBox, QCheckBox, QDialog, QDialogButtonBox,
    QFormLayout, QScrollArea, QTabWidget, QDateEdit,
    QTextEdit, QSpacerItem, QSizePolicy, QGridLayout
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QDate
from PyQt6.QtGui import QIcon, QColor, QFont

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.presentation.controllers.return_controller import ReturnController
from src.presentation.controllers.product_controller import ProductController
from src.presentation.controllers.inventory_controller import InventoryController
from src.infrastructure.db.database_connection import DatabaseManager
from src.presentation.styles import Styles, Colors


class ReturnsWindow(QWidget):
    """
    نافذة إدارة المرتجعات (Returns)
    """

    back_to_dashboard = pyqtSignal()

    def __init__(self, user_id: int, username: str, user_role: str):
        super().__init__()

        self.user_id = user_id
        self.username = username
        self.user_role = user_role

        self.return_controller = ReturnController(user_id)
        self.product_controller = ProductController(user_id)
        self.inventory_controller = InventoryController(user_id)

        self.current_invoice_number = None
        self.selected_items = {}
        self.invoice_items = []
        self.original_invoice_id = None

        self.setWindowTitle("Swift POS - المرتجعات")
        self.setMinimumSize(850, 550)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        # ====== تطبيق Dark Mode ======
        self.setStyleSheet(Styles.WINDOW + Styles.TABS)

        self._init_ui()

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

        # تبويب الإرجاع الرئيسي
        self.tab_return = self._create_return_tab()
        self.tab_widget.addTab(self.tab_return, "🔄 إرجاع منتج")

        # تبويب تاريخ الإرجاع
        self.tab_history = self._create_history_tab()
        self.tab_widget.addTab(self.tab_history, "📋 تاريخ المرتجعات")

        # تبويب ملخص الإرجاع
        self.tab_summary = self._create_summary_tab()
        self.tab_widget.addTab(self.tab_summary, "📊 ملخص المرتجعات")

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
        header_frame.setMinimumHeight(50)
        header_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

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

        title_label = QLabel("🔄 إدارة المرتجعات")
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 18px; font-weight: bold;")
        layout.addWidget(title_label)

        layout.addStretch()

        user_label = QLabel(f"👤 {self.username}")
        user_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 13px; margin: 0 10px;")
        layout.addWidget(user_label)

        parent_layout.addWidget(header_frame)

    # ================== تبويب الإرجاع ==================

    def _create_return_tab(self) -> QWidget:
        """إنشاء تبويب الإرجاع الرئيسي"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")

        # ====== التخطيط الرئيسي ======
        main_layout = QVBoxLayout(tab)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # ====== منطقة البحث (صف علوي) ======
        search_frame = QFrame()
        search_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        search_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        search_layout = QHBoxLayout(search_frame)
        search_layout.setSpacing(10)

        search_layout.addWidget(QLabel("رقم الفاتورة:"))
        self.invoice_search_edit = QLineEdit()
        self.invoice_search_edit.setPlaceholderText("أدخل رقم الفاتورة...")
        self.invoice_search_edit.setStyleSheet(Styles.INPUT)
        self.invoice_search_edit.setMinimumHeight(38)
        self.invoice_search_edit.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        search_layout.addWidget(self.invoice_search_edit)

        search_btn = QPushButton("بحث")
        search_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        search_btn.setMinimumHeight(38)
        search_btn.setFixedWidth(80)
        search_btn.clicked.connect(self._search_invoice)
        search_layout.addWidget(search_btn)

        clear_btn = QPushButton("مسح")
        clear_btn.setStyleSheet(Styles.BUTTON_DANGER)
        clear_btn.setMinimumHeight(38)
        clear_btn.setFixedWidth(80)
        clear_btn.clicked.connect(self._clear_invoice)
        search_layout.addWidget(clear_btn)

        main_layout.addWidget(search_frame)

        # ====== معلومات الفاتورة ======
        invoice_frame = QFrame()
        invoice_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        invoice_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        invoice_frame.setMinimumHeight(65)

        invoice_layout = QGridLayout(invoice_frame)
        invoice_layout.setVerticalSpacing(5)
        invoice_layout.setHorizontalSpacing(10)

        row = 0
        invoice_layout.addWidget(QLabel("📄 معلومات الفاتورة:"), row, 0, 1, 4)

        invoice_layout.addWidget(QLabel("رقم الفاتورة:"), row + 1, 0)
        self.invoice_number_display = QLabel("-")
        self.invoice_number_display.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        invoice_layout.addWidget(self.invoice_number_display, row + 1, 1)

        invoice_layout.addWidget(QLabel("التاريخ:"), row + 1, 2)
        self.invoice_date_display = QLabel("-")
        self.invoice_date_display.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        invoice_layout.addWidget(self.invoice_date_display, row + 1, 3)

        invoice_layout.addWidget(QLabel("الإجمالي:"), row + 2, 0)
        self.invoice_total_display = QLabel("-")
        self.invoice_total_display.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold;")
        invoice_layout.addWidget(self.invoice_total_display, row + 2, 1)

        invoice_layout.addWidget(QLabel("الكاشير:"), row + 2, 2)
        self.invoice_cashier_display = QLabel("-")
        self.invoice_cashier_display.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        invoice_layout.addWidget(self.invoice_cashier_display, row + 2, 3)

        main_layout.addWidget(invoice_frame)

        # ====== جدول المنتجات (يأخذ المساحة المتبقية) ======
        items_frame = QFrame()
        items_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        items_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        items_layout = QVBoxLayout(items_frame)

        items_title = QLabel("📦 منتجات الفاتورة")
        items_title.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        items_layout.addWidget(items_title)

        self.return_items_table = QTableWidget()
        self.return_items_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.return_items_table.verticalHeader().setDefaultSectionSize(42)
        self.return_items_table.setColumnCount(7)
        self.return_items_table.setHorizontalHeaderLabels([
            "اختيار", "المنتج", "الوحدة", "المباع", "المرتجع", "سعر الوحدة", "المبلغ"
        ])
        self.return_items_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.return_items_table.verticalHeader().setVisible(False)
        self.return_items_table.setAlternatingRowColors(True)
        self.return_items_table.setMinimumHeight(150)
        self.return_items_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        items_layout.addWidget(self.return_items_table)

        main_layout.addWidget(items_frame, 1)

        # ====== ملخص الإرجاع والإجراءات (صف سفلي) ======
        action_frame = QFrame()
        action_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        action_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        action_frame.setMinimumHeight(70)

        action_layout = QHBoxLayout(action_frame)
        action_layout.setSpacing(15)

        # ملخص الإرجاع
        summary_layout = QVBoxLayout()
        summary_layout.setSpacing(2)

        summary_layout.addWidget(QLabel("💰 ملخص الإرجاع:"))

        refund_layout = QHBoxLayout()
        refund_layout.addWidget(QLabel("المبلغ المسترد:"))
        self.total_refund_label = QLabel("0.00")
        self.total_refund_label.setStyleSheet(f"color: {Colors.SUCCESS}; font-size: 16px; font-weight: bold;")
        refund_layout.addWidget(self.total_refund_label)
        refund_layout.addStretch()
        summary_layout.addLayout(refund_layout)

        items_count_layout = QHBoxLayout()
        items_count_layout.addWidget(QLabel("عدد المنتجات:"))
        self.items_count_label = QLabel("0")
        self.items_count_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: bold;")
        items_count_layout.addWidget(self.items_count_label)
        items_count_layout.addStretch()
        summary_layout.addLayout(items_count_layout)

        action_layout.addLayout(summary_layout, 1)

        # خيارات الإرجاع
        options_layout = QVBoxLayout()
        options_layout.setSpacing(5)

        return_type_layout = QHBoxLayout()
        return_type_layout.addWidget(QLabel("نوع الإرجاع:"))
        self.return_type_combo = QComboBox()
        self.return_type_combo.addItems(["نقدي", "رصيد", "استبدال"])
        self.return_type_combo.setStyleSheet(Styles.INPUT)
        self.return_type_combo.setMinimumHeight(32)
        return_type_layout.addWidget(self.return_type_combo)
        options_layout.addLayout(return_type_layout)

        notes_layout = QHBoxLayout()
        notes_layout.addWidget(QLabel("ملاحظات:"))
        self.notes_edit = QLineEdit()
        self.notes_edit.setPlaceholderText("سبب الإرجاع (اختياري)")
        self.notes_edit.setStyleSheet(Styles.INPUT)
        self.notes_edit.setMinimumHeight(32)
        notes_layout.addWidget(self.notes_edit)
        options_layout.addLayout(notes_layout)

        action_layout.addLayout(options_layout, 1)

        # أزرار الإجراءات
        btn_layout = QVBoxLayout()
        btn_layout.setSpacing(5)

        self.confirm_btn = QPushButton("تأكيد الإرجاع")
        self.confirm_btn.setStyleSheet(Styles.BUTTON_SUCCESS)
        self.confirm_btn.setMinimumHeight(34)
        self.confirm_btn.setEnabled(False)
        self.confirm_btn.clicked.connect(self._confirm_return)
        btn_layout.addWidget(self.confirm_btn)

        self.print_btn = QPushButton("طباعة الإيصال")
        self.print_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        self.print_btn.setMinimumHeight(34)
        self.print_btn.setEnabled(False)
        self.print_btn.clicked.connect(self._print_return_receipt)
        btn_layout.addWidget(self.print_btn)

        action_layout.addLayout(btn_layout)

        main_layout.addWidget(action_frame)

        # ====== حالة عدم العثور ======
        self.not_found_label = QLabel("🔍 الرجاء إدخال رقم الفاتورة والبحث")
        self.not_found_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.not_found_label.setStyleSheet(f"""
            font-size: 16px;
            color: {Colors.TEXT_SECONDARY};
            padding: 20px;
        """)
        main_layout.addWidget(self.not_found_label)

        return tab

    # ================== تبويب تاريخ الإرجاع ==================

    def _create_history_tab(self) -> QWidget:
        """إنشاء تبويب تاريخ المرتجعات"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)

        # فلترة
        filter_frame = QFrame()
        filter_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        filter_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        filter_frame.setMinimumHeight(50)

        filter_layout = QHBoxLayout(filter_frame)
        filter_layout.setSpacing(10)

        filter_layout.addWidget(QLabel("التاريخ من:"))
        self.history_from_date = QDateEdit()
        self.history_from_date.setDate(QDate.currentDate().addDays(-30))
        self.history_from_date.setCalendarPopup(True)
        self.history_from_date.setStyleSheet(Styles.INPUT)
        self.history_from_date.setMinimumHeight(32)
        filter_layout.addWidget(self.history_from_date)

        filter_layout.addWidget(QLabel("إلى:"))
        self.history_to_date = QDateEdit()
        self.history_to_date.setDate(QDate.currentDate())
        self.history_to_date.setCalendarPopup(True)
        self.history_to_date.setStyleSheet(Styles.INPUT)
        self.history_to_date.setMinimumHeight(32)
        filter_layout.addWidget(self.history_to_date)

        filter_btn = QPushButton("عرض")
        filter_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        filter_btn.setMinimumHeight(32)
        filter_btn.clicked.connect(self._load_return_history)
        filter_layout.addWidget(filter_btn)

        filter_layout.addStretch()

        refresh_btn = QPushButton("تحديث")
        refresh_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        refresh_btn.setMinimumHeight(32)
        refresh_btn.clicked.connect(self._load_return_history)
        filter_layout.addWidget(refresh_btn)

        layout.addWidget(filter_frame)

        # جدول التاريخ
        table_frame = QFrame()
        table_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        table_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        table_layout = QVBoxLayout(table_frame)

        title_label = QLabel("📋 سجل المرتجعات")
        title_label.setStyleSheet(f"font-size: 14px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        table_layout.addWidget(title_label)

        self.history_table = QTableWidget()
        self.history_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.history_table.verticalHeader().setDefaultSectionSize(40)
        self.history_table.setColumnCount(7)
        self.history_table.setHorizontalHeaderLabels([
            "رقم الإرجاع", "الفاتورة الأصلية", "التاريخ", "الكاشير", "نوع الإرجاع", "المبلغ", "الإجراءات"
        ])
        self.history_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setMinimumHeight(200)
        self.history_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        table_layout.addWidget(self.history_table)

        layout.addWidget(table_frame, 1)

        return tab

    # ================== تبويب ملخص الإرجاع ==================

    def _create_summary_tab(self) -> QWidget:
        """إنشاء تبويب ملخص المرتجعات"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)
        layout.setContentsMargins(10, 10, 10, 10)

        # ملخص اليوم
        summary_frame = QFrame()
        summary_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 15px;
            }}
        """)
        summary_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        summary_frame.setMinimumHeight(150)

        summary_layout = QGridLayout(summary_frame)
        summary_layout.setVerticalSpacing(8)
        summary_layout.setHorizontalSpacing(15)

        summary_layout.addWidget(QLabel("📊 ملخص المرتجعات"), 0, 0, 1, 4)
        summary_layout.addWidget(QLabel("التاريخ:"), 1, 0)
        self.summary_date_display = QLabel(datetime.now().strftime("%Y-%m-%d"))
        self.summary_date_display.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        summary_layout.addWidget(self.summary_date_display, 1, 1)

        summary_layout.addWidget(QLabel("عدد المرتجعات:"), 2, 0)
        self.summary_count_label = QLabel("0")
        self.summary_count_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-weight: bold;")
        summary_layout.addWidget(self.summary_count_label, 2, 1)

        summary_layout.addWidget(QLabel("إجمالي المبالغ المستردة:"), 2, 2)
        self.summary_total_label = QLabel("0.00")
        self.summary_total_label.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: bold;")
        summary_layout.addWidget(self.summary_total_label, 2, 3)

        summary_layout.addWidget(QLabel("نقدي:"), 3, 0)
        self.summary_cash_label = QLabel("0.00")
        self.summary_cash_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        summary_layout.addWidget(self.summary_cash_label, 3, 1)

        summary_layout.addWidget(QLabel("رصيد:"), 3, 2)
        self.summary_credit_label = QLabel("0.00")
        self.summary_credit_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        summary_layout.addWidget(self.summary_credit_label, 3, 3)

        summary_layout.addWidget(QLabel("استبدال:"), 4, 0)
        self.summary_exchange_label = QLabel("0.00")
        self.summary_exchange_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY};")
        summary_layout.addWidget(self.summary_exchange_label, 4, 1)

        summary_layout.addWidget(QLabel("تجاوزات المدير:"), 4, 2)
        self.summary_override_label = QLabel("0")
        self.summary_override_label.setStyleSheet(f"color: {Colors.WARNING}; font-weight: bold;")
        summary_layout.addWidget(self.summary_override_label, 4, 3)

        layout.addWidget(summary_frame)

        # زر تحديث
        refresh_summary_btn = QPushButton("تحديث الملخص")
        refresh_summary_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        refresh_summary_btn.setMinimumHeight(38)
        refresh_summary_btn.clicked.connect(self._load_return_summary)
        layout.addWidget(refresh_summary_btn)

        layout.addStretch()

        return tab

    # ================== دوال البحث ==================

    def _search_invoice(self):
        """البحث عن الفاتورة للإرجاع"""
        invoice_number = self.invoice_search_edit.text().strip()

        if not invoice_number:
            QMessageBox.warning(self, "تنبيه", "الرجاء إدخال رقم الفاتورة")
            return

        result = self.return_controller.get_invoice_for_return(invoice_number)

        if not result.get("success"):
            QMessageBox.warning(self, "تنبيه", result.get("message", "فشل في جلب الفاتورة"))
            self._clear_invoice()
            return

        # عرض بيانات الفاتورة
        invoice = result.get("invoice", {})
        items = result.get("items", [])
        self.original_invoice_id = invoice.get("id")
        self.current_invoice_number = invoice_number

        self.invoice_number_display.setText(invoice_number)
        self.invoice_date_display.setText(invoice.get("date_time", "-"))
        self.invoice_cashier_display.setText(f"مستخدم {invoice.get('user_id', '-')}")
        self.invoice_total_display.setText(f"{invoice.get('total_amount', 0):.2f}")

        # عرض المنتجات في الجدول
        self.invoice_items = items
        self._display_return_items(items)

        # تمكين زر التأكيد
        self.confirm_btn.setEnabled(True)

    def _clear_invoice(self):
        """مسح بيانات الفاتورة"""
        self.invoice_number_display.setText("-")
        self.invoice_date_display.setText("-")
        self.invoice_cashier_display.setText("-")
        self.invoice_total_display.setText("-")
        self.return_items_table.setRowCount(0)
        self.total_refund_label.setText("0.00")
        self.items_count_label.setText("0")
        self.current_invoice_number = None
        self.original_invoice_id = None
        self.invoice_items = []
        self.confirm_btn.setEnabled(False)
        self.print_btn.setEnabled(False)
        self.invoice_search_edit.clear()

    def _display_return_items(self, items: List[Dict[str, Any]]):
        """عرض منتجات الفاتورة في جدول الإرجاع"""
        self.return_items_table.setRowCount(len(items))

        self.selected_items = {}
        total_refund = 0.0
        items_count = 0

        for row, item in enumerate(items):
            # عمود الاختيار (Checkbox)
            checkbox_widget = QWidget()
            checkbox_widget.setStyleSheet("background-color: transparent;")
            checkbox_layout = QHBoxLayout(checkbox_widget)
            checkbox_layout.setContentsMargins(0, 0, 0, 0)
            checkbox_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

            checkbox = QCheckBox()
            checkbox.setStyleSheet(f"""
                QCheckBox::indicator {{
                    width: 18px;
                    height: 18px;
                }}
                QCheckBox::indicator:checked {{
                    background-color: {Colors.ACCENT};
                }}
            """)
            checkbox.stateChanged.connect(lambda state, r=row: self._on_item_selected(r, state))
            checkbox_layout.addWidget(checkbox)
            self.return_items_table.setCellWidget(row, 0, checkbox_widget)

            # اسم المنتج
            name_item = QTableWidgetItem(item.get("product_name", ""))
            self.return_items_table.setItem(row, 1, name_item)

            # الوحدة
            unit_item = QTableWidgetItem(item.get("unit_name", "قطعة"))
            unit_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.return_items_table.setItem(row, 2, unit_item)

            # الكمية المباعة
            qty_sold = item.get("quantity", 0)
            qty_sold_item = QTableWidgetItem(f"{qty_sold:.2f}")
            qty_sold_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.return_items_table.setItem(row, 3, qty_sold_item)

            # الكمية المرتجعة (حقل إدخال)
            remaining_qty = item.get("remaining_quantity", qty_sold)
            qty_spin = QDoubleSpinBox()
            qty_spin.setRange(0, remaining_qty)
            qty_spin.setValue(0)
            qty_spin.setSingleStep(1.0)
            qty_spin.setStyleSheet(Styles.INPUT)
            qty_spin.setMinimumHeight(30)
            qty_spin.valueChanged.connect(lambda value, r=row: self._on_quantity_changed(r, value))
            self.return_items_table.setCellWidget(row, 4, qty_spin)

            # سعر الوحدة
            price = item.get("selling_price", 0)
            price_item = QTableWidgetItem(f"{price:.2f}")
            price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.return_items_table.setItem(row, 5, price_item)

            # المبلغ المسترد (يتم حسابه تلقائياً)
            refund_item = QTableWidgetItem("0.00")
            refund_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            refund_item.setData(Qt.ItemDataRole.UserRole, 0)
            self.return_items_table.setItem(row, 6, refund_item)

            # تخزين بيانات العنصر
            self.selected_items[row] = {
                "sale_item_id": item.get("id"),
                "product_id": item.get("product_id"),
                "product_name": item.get("product_name"),
                "unit_name": item.get("unit_name"),
                "quantity": item.get("quantity", 0),
                "selling_price": item.get("selling_price", 0),
                "subtotal": item.get("subtotal", 0),
                "remaining_quantity": remaining_qty,
                "selected": False,
                "quantity_returned": 0,
                "refund_amount": 0
            }

    def _on_item_selected(self, row: int, state: int):
        """معالج اختيار منتج للإرجاع"""
        if row in self.selected_items:
            self.selected_items[row]["selected"] = (state == 2)
            self._update_refund_total()

    def _on_quantity_changed(self, row: int, value: float):
        """معالج تغيير الكمية المرتجعة"""
        if row in self.selected_items:
            self.selected_items[row]["quantity_returned"] = value
            self._update_refund_total()

    def _update_refund_total(self):
        """تحديث إجمالي المبلغ المسترد"""
        total_refund = 0.0
        items_count = 0

        for row, data in self.selected_items.items():
            if data["selected"] and data["quantity_returned"] > 0:
                # حساب المبلغ المسترد لهذا العنصر
                qty_returned = data["quantity_returned"]
                price = data["selling_price"]
                refund_amount = qty_returned * price
                data["refund_amount"] = refund_amount
                total_refund += refund_amount
                items_count += 1

                # تحديث خلية المبلغ
                refund_item = self.return_items_table.item(row, 6)
                if refund_item:
                    refund_item.setText(f"{refund_amount:.2f}")

        self.total_refund_label.setText(f"{total_refund:.2f}")
        self.items_count_label.setText(str(items_count))

    # ================== دوال تأكيد الإرجاع ==================

    def _confirm_return(self):
        """تأكيد عملية الإرجاع"""
        if not self.current_invoice_number:
            QMessageBox.warning(self, "تنبيه", "الرجاء البحث عن فاتورة أولاً")
            return

        # جمع المنتجات المرتجعة
        return_items = []
        for row, data in self.selected_items.items():
            if data["selected"] and data["quantity_returned"] > 0:
                return_items.append({
                    "sale_item_id": data["sale_item_id"],
                    "quantity_returned": data["quantity_returned"],
                    "unit_name": data["unit_name"]
                })

        if not return_items:
            QMessageBox.warning(self, "تنبيه", "الرجاء اختيار منتج وتحديد الكمية المرتجعة")
            return

        # تأكيد المستخدم
        total_refund = float(self.total_refund_label.text())
        reply = QMessageBox.question(
            self,
            "تأكيد الإرجاع",
            f"هل أنت متأكد من إرجاع {len(return_items)} منتج بقيمة {total_refund:.2f}؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.No:
            return

        # معالجة الإرجاع
        return_type_map = {
            "نقدي": "cash",
            "رصيد": "credit",
            "استبدال": "exchange"
        }

        result = self.return_controller.process_return(
            original_invoice_number=self.current_invoice_number,
            return_items=return_items,
            return_type=return_type_map.get(self.return_type_combo.currentText(), "cash"),
            notes=self.notes_edit.text().strip(),
            manager_override=False
        )

        if result.get("success"):
            data = result.get("data", {})
            QMessageBox.information(
                self,
                "نجاح",
                f"تمت عملية الإرجاع بنجاح\n"
                f"رقم فاتورة الإرجاع: {data.get('return_number', '')}\n"
                f"المبلغ المسترد: {data.get('total_refund', 0):.2f}"
            )
            self.print_btn.setEnabled(True)
            self._clear_invoice()
            # تحديث التاريخ
            self._load_return_history()
            self._load_return_summary()
        else:
            QMessageBox.critical(self, "خطأ", result.get("message", "فشل في عملية الإرجاع"))

    def _print_return_receipt(self):
        """طباعة إيصال الإرجاع"""
        QMessageBox.information(self, "معلومات", "سيتم طباعة إيصال الإرجاع قريباً")

    # ================== دوال التاريخ والملخص ==================

    def _load_return_history(self):
        """تحميل تاريخ المرتجعات"""
        try:
            result = self.return_controller.get_return_history(limit=100)

            if not result.get("success"):
                QMessageBox.warning(self, "تنبيه", result.get("message", "فشل في جلب التاريخ"))
                return

            returns = result.get("returns", [])
            self.history_table.setRowCount(len(returns))

            for row, ret in enumerate(returns):
                self.history_table.setItem(row, 0, QTableWidgetItem(ret.get("return_number", "")))
                self.history_table.setItem(row, 1, QTableWidgetItem(ret.get("original_invoice_number", "")))
                self.history_table.setItem(row, 2, QTableWidgetItem(ret.get("return_date", "")))
                self.history_table.setItem(row, 3, QTableWidgetItem(ret.get("user_name", "")))

                return_type = ret.get("return_type", "")
                type_map = {"cash": "نقدي", "credit": "رصيد", "exchange": "استبدال"}
                self.history_table.setItem(row, 4, QTableWidgetItem(type_map.get(return_type, return_type)))

                self.history_table.setItem(row, 5, QTableWidgetItem(f"{ret.get('total_refund', 0):.2f}"))

                # زر عرض التفاصيل
                detail_btn = QPushButton("عرض")
                detail_btn.setFixedSize(55, 25)
                detail_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
                detail_btn.clicked.connect(lambda _, r=ret: self._show_return_details(r))
                self.history_table.setCellWidget(row, 6, detail_btn)

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحميل التاريخ: {str(e)}")

    def _load_return_summary(self):
        """تحميل ملخص المرتجعات"""
        try:
            date = datetime.now().strftime("%Y-%m-%d")
            result = self.return_controller.get_return_summary(date)

            if not result.get("success"):
                QMessageBox.warning(self, "تنبيه", result.get("message", "فشل في جلب الملخص"))
                return

            summary = result.get("summary", {})
            self.summary_count_label.setText(str(summary.get("total_returns", 0)))
            self.summary_total_label.setText(f"{summary.get('total_refund', 0):.2f}")
            self.summary_cash_label.setText(f"{summary.get('cash_refund', 0):.2f}")
            self.summary_credit_label.setText(f"{summary.get('credit_refund', 0):.2f}")
            self.summary_exchange_label.setText(f"{summary.get('exchange_refund', 0):.2f}")
            self.summary_override_label.setText(str(summary.get('manager_overrides', 0)))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحميل الملخص: {str(e)}")

    def _show_return_details(self, return_data: Dict[str, Any]):
        """عرض تفاصيل عملية الإرجاع"""
        QMessageBox.information(self, "تفاصيل الإرجاع", f"تم الإرجاع: {return_data.get('return_number', '')}")

    # ================== دوال التنقل ==================

    def _on_back(self):
        """العودة إلى لوحة التحكم"""
        self.back_to_dashboard.emit()

    def closeEvent(self, event):
        """معالج إغلاق النافذة"""
        event.accept()