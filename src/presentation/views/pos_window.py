import os
import sys
from datetime import datetime
from typing import Any, Dict, List, Optional

from PyQt6.QtCore import QSize, QStringListModel, Qt, pyqtSignal
from PyQt6.QtGui import QColor, QFont, QIcon, QKeyEvent, QPalette, QStandardItem, QStandardItemModel
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QCompleter,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSpinBox,
    QDoubleSpinBox,
    QSplitter,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

# إضافة مسار المشروع
project_root = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
if project_root not in sys.path:
  sys.path.insert(0, project_root)

from src.infrastructure.db.database_connection import DatabaseManager
from src.infrastructure.devices.printer_escpos import (
    PrinterConnectionType,
    PrinterManager,
)
from src.infrastructure.devices.scanner_listener import (
    ScannerConnectionType,
    ScannerManager,
)
from src.presentation.controllers.pos_controller import POSController
from src.presentation.controllers.product_controller import ProductController
from src.presentation.controllers.report_controller import ReportController
from src.presentation.styles import Colors, Styles


class POSWindow(QWidget):
  """نافذة البيع السريع (Point of Sale) - Dark Mode (معدلة ومحسنة لمعالجة وحدات الصناديق)"""

  back_to_dashboard = pyqtSignal()

  def __init__(self, user_id: int, username: str, user_role: str):
    super().__init__()

    self.user_id = user_id
    self.username = username
    self.user_role = user_role

    self.pos_controller = POSController(user_id)
    self.product_controller = ProductController(user_id)
    self.report_controller = ReportController(user_id)

    self.current_invoice_number = None
    self.is_processing = False
    self.barcode_buffer = ""
    self._suggested_products = []

    self.setWindowTitle("Swift POS - البيع السريع")
    self.setMinimumSize(1400, 750)
    self.setWindowIcon(QIcon("assets/logo.ico"))

    # ====== تطبيق Dark Mode ======
    self.setStyleSheet(Styles.WINDOW)

    # ====== تهيئة الواجهة ======
    self._init_ui()

    # ====== تحميل الإعدادات ======
    self._load_settings()

    # ====== تهيئة القارئ ======
    self._init_scanner()

  def _init_ui(self):
    """تهيئة واجهة المستخدم"""
    main_layout = QVBoxLayout(self)
    main_layout.setContentsMargins(10, 10, 10, 10)
    main_layout.setSpacing(10)

    # شريط العنوان العلوي
    self._create_header(main_layout)

    # الجسم الرئيسي (مقسم إلى قسمين)
    body_layout = QHBoxLayout()
    body_layout.setSpacing(10)

    # الجانب الأيسر: السلة والمنتجات
    left_widget = QWidget()
    left_layout = QVBoxLayout(left_widget)
    left_layout.setSpacing(10)

    # حقل البحث وإضافة المنتج
    self._create_search_section(left_layout)

    # جدول السلة
    self._create_cart_table(left_layout)

    body_layout.addWidget(left_widget, 3)

    # الجانب الأيمن: الملخص والإجراءات
    right_widget = QWidget()
    right_layout = QVBoxLayout(right_widget)
    right_layout.setSpacing(10)

    # معلومات العميل
    self._create_customer_section(right_layout)

    # ملخص الأرقام
    self._create_summary_section(right_layout)

    # أزرار الإجراءات
    self._create_actions_section(right_layout)

    body_layout.addWidget(right_widget, 1)

    main_layout.addLayout(body_layout)

    # شريط الحالة السفلي
    self._create_status_bar(main_layout)

    # تركيز على حقل البحث
    if hasattr(self, "search_edit"):
      self.search_edit.setFocus()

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

    title_label = QLabel("🛒 البيع السريع")
    title_label.setStyleSheet(
        f"color: {Colors.TEXT_PRIMARY}; font-size: 20px; font-weight: bold;"
    )
    layout.addWidget(title_label)

    layout.addStretch()

    self.invoice_number_label = QLabel("الفاتورة: -")
    self.invoice_number_label.setStyleSheet(
        f"color: {Colors.TEXT_SECONDARY}; font-size: 14px;"
    )
    layout.addWidget(self.invoice_number_label)

    user_label = QLabel(f"👤 {self.username}")
    user_label.setStyleSheet(
        f"color: {Colors.TEXT_SECONDARY}; font-size: 14px; margin: 0 10px;"
    )
    layout.addWidget(user_label)

    logout_btn = QPushButton("🚪 خروج")
    logout_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.DANGER};
                color: {Colors.TEXT_PRIMARY};
                border: none;
                padding: 5px 15px;
                border-radius: 5px;
                font-size: 13px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Colors.DANGER_DARK};
            }}
        """)
    logout_btn.clicked.connect(self._on_logout)
    layout.addWidget(logout_btn)

    parent_layout.addWidget(header_frame)

  def _create_search_section(self, parent_layout: QVBoxLayout):
    """إنشاء قسم البحث وإضافة المنتج مع اقتراح تلقائي"""
    search_frame = QFrame()
    search_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

    layout = QHBoxLayout(search_frame)

    # حقل البحث
    self.search_edit = QLineEdit()
    self.search_edit.setPlaceholderText("🔍 ابحث بالاسم أو الباركود...")
    self.search_edit.setStyleSheet(Styles.SEARCH)
    self.search_edit.textChanged.connect(self._on_search_changed)
    self.search_edit.returnPressed.connect(self._on_search_enter)

    # ====== إضافة QCompleter مع QStandardItemModel ======
    self.completer_model = QStandardItemModel()
    self.completer = QCompleter()
    self.completer.setModel(self.completer_model)
    self.completer.setCaseSensitivity(Qt.CaseSensitivity.CaseInsensitive)
    self.completer.setFilterMode(Qt.MatchFlag.MatchContains)
    self.completer.activated.connect(self._on_completer_activated)
    self.completer.popup().setStyleSheet(f"""
            QListView {{
                background-color: {Colors.BG_CARD};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 5px;
            }}
            QListView::item {{
                padding: 8px 12px;
                border-radius: 4px;
            }}
            QListView::item:hover {{
                background-color: {Colors.BG_CARD_HOVER};
            }}
            QListView::item:selected {{
                background-color: {Colors.ACCENT};
                color: {Colors.TEXT_PRIMARY};
            }}
        """)
    self.search_edit.setCompleter(self.completer)

    layout.addWidget(self.search_edit)

    # زر إضافة منتج
    add_btn = QPushButton("+ إضافة")
    add_btn.setStyleSheet(Styles.BUTTON_SUCCESS)
    add_btn.clicked.connect(self._on_add_product)
    layout.addWidget(add_btn)

    parent_layout.addWidget(search_frame)

  def _create_cart_table(self, parent_layout: QVBoxLayout):
    """إنشاء جدول السلة"""
    cart_frame = QFrame()
    cart_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

    layout = QVBoxLayout(cart_frame)

    title_label = QLabel("📋 السلة الحالية")
    title_label.setStyleSheet(
        f"font-size: 16px; font-weight: bold; color: {Colors.TEXT_PRIMARY};"
    )
    layout.addWidget(title_label)

    self.cart_table = QTableWidget()
    self.cart_table.setStyleSheet(Styles.TABLE_STRETCH)
    self.cart_table.verticalHeader().setDefaultSectionSize(60)
    self.cart_table.setColumnCount(7)
    self.cart_table.setHorizontalHeaderLabels(
        ["#", "اسم المنتج", "نوع البيع", "العدد", "سعر الوحدة", "الإجمالي", ""]
    )
    self.cart_table.horizontalHeader().setSectionResizeMode(
        QHeaderView.ResizeMode.Stretch
    )
    self.cart_table.verticalHeader().setVisible(False)
    self.cart_table.setAlternatingRowColors(True)
    self.cart_table.setMinimumHeight(200)
    layout.addWidget(self.cart_table)

    parent_layout.addWidget(cart_frame)

  def _create_customer_section(self, parent_layout: QVBoxLayout):
    """إنشاء قسم معلومات العميل"""
    customer_group = QGroupBox("👤 معلومات العميل")
    customer_group.setStyleSheet(Styles.GROUPBOX)

    layout = QVBoxLayout(customer_group)

    customer_layout = QHBoxLayout()
    customer_layout.addWidget(QLabel("رقم العميل:"))
    self.customer_edit = QLineEdit()
    self.customer_edit.setPlaceholderText("اختياري")
    self.customer_edit.setStyleSheet(Styles.INPUT)
    customer_layout.addWidget(self.customer_edit)

    search_customer_btn = QPushButton("🔍")
    search_customer_btn.setFixedWidth(40)
    search_customer_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
    customer_layout.addWidget(search_customer_btn)

    layout.addLayout(customer_layout)

    notes_layout = QHBoxLayout()
    notes_layout.addWidget(QLabel("ملاحظات:"))
    self.notes_edit = QLineEdit()
    self.notes_edit.setPlaceholderText("ملاحظات على الفاتورة")
    self.notes_edit.setStyleSheet(Styles.INPUT)
    notes_layout.addWidget(self.notes_edit)

    layout.addLayout(notes_layout)

    parent_layout.addWidget(customer_group)

  def _create_summary_section(self, parent_layout: QVBoxLayout):
    """إنشاء قسم ملخص الأرقام"""
    summary_group = QGroupBox("💰 ملخص الفاتورة")
    summary_group.setStyleSheet(Styles.GROUPBOX)

    layout = QVBoxLayout(summary_group)

    subtotal_layout = QHBoxLayout()
    subtotal_layout.addWidget(QLabel("المجموع الفرعي:"))
    subtotal_layout.addStretch()
    self.subtotal_label = QLabel("0.00")
    self.subtotal_label.setStyleSheet(
        f"font-size: 14px; font-weight: bold; color: {Colors.TEXT_PRIMARY};"
    )
    subtotal_layout.addWidget(self.subtotal_label)
    layout.addLayout(subtotal_layout)

    discount_layout = QHBoxLayout()
    discount_layout.addWidget(QLabel("الخصم:"))
    discount_layout.addStretch()
    self.discount_type_combo = QComboBox()
    self.discount_type_combo.addItems(["نسبة %", "مبلغ ثابت"])
    self.discount_type_combo.setFixedWidth(100)
    self.discount_type_combo.setStyleSheet(Styles.INPUT)
    discount_layout.addWidget(self.discount_type_combo)

    self.discount_value_edit = QLineEdit()
    self.discount_value_edit.setPlaceholderText("0")
    self.discount_value_edit.setFixedWidth(80)
    self.discount_value_edit.setStyleSheet(Styles.INPUT)
    self.discount_value_edit.textChanged.connect(self._on_discount_changed)
    discount_layout.addWidget(self.discount_value_edit)

    self.discount_amount_label = QLabel("0.00")
    self.discount_amount_label.setStyleSheet(
        f"font-size: 14px; font-weight: bold; color: {Colors.DANGER};"
    )
    discount_layout.addWidget(self.discount_amount_label)

    layout.addLayout(discount_layout)

    tax_layout = QHBoxLayout()
    tax_layout.addWidget(QLabel("الضريبة (%):"))
    tax_layout.addStretch()
    self.tax_rate_edit = QLineEdit()
    self.tax_rate_edit.setPlaceholderText("0")
    self.tax_rate_edit.setFixedWidth(80)
    self.tax_rate_edit.setStyleSheet(Styles.INPUT)
    self.tax_rate_edit.textChanged.connect(self._on_tax_changed)
    tax_layout.addWidget(self.tax_rate_edit)

    self.tax_amount_label = QLabel("0.00")
    self.tax_amount_label.setStyleSheet(
        f"font-size: 14px; font-weight: bold; color: {Colors.TEXT_SECONDARY};"
    )
    tax_layout.addWidget(self.tax_amount_label)

    layout.addLayout(tax_layout)

    total_layout = QHBoxLayout()
    total_layout.addWidget(QLabel("الإجمالي:"))
    total_layout.addStretch()
    self.total_label = QLabel("0.00")
    self.total_label.setStyleSheet(
        f"font-size: 20px; font-weight: bold; color: {Colors.TEXT_PRIMARY};"
    )
    total_layout.addWidget(self.total_label)

    layout.addLayout(total_layout)

    payment_layout = QHBoxLayout()
    payment_layout.addWidget(QLabel("طريقة الدفع:"))
    self.payment_combo = QComboBox()
    self.payment_combo.addItems(["نقدي", "بطاقة", "محفظة", "تحويل", "شيك"])
    self.payment_combo.setStyleSheet(Styles.INPUT)
    payment_layout.addWidget(self.payment_combo)
    payment_layout.addStretch()

    payment_layout.addWidget(QLabel("المدفوع:"))
    self.paid_edit = QLineEdit()
    self.paid_edit.setPlaceholderText("0")
    self.paid_edit.setFixedWidth(100)
    self.paid_edit.setStyleSheet(Styles.INPUT)
    self.paid_edit.textChanged.connect(self._on_paid_changed)
    payment_layout.addWidget(self.paid_edit)

    self.change_label = QLabel("0.00")
    self.change_label.setStyleSheet(
        f"font-size: 14px; font-weight: bold; color: {Colors.SUCCESS};"
    )
    payment_layout.addWidget(self.change_label)

    layout.addLayout(payment_layout)

    parent_layout.addWidget(summary_group)

  def _create_actions_section(self, parent_layout: QVBoxLayout):
    """إنشاء قسم أزرار الإجراءات"""
    actions_frame = QFrame()
    actions_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

    layout = QGridLayout(actions_frame)

    buttons = [
        ("💳", "إتمام البيع", self._on_checkout, Colors.SUCCESS, 0, 0),
        ("🔄", "إلغاء الفاتورة", self._on_void_invoice, Colors.DANGER, 0, 1),
        ("⏸️", "تعليق", self._on_hold, Colors.WARNING, 0, 2),
        ("▶️", "استدعاء معلق", self._on_restore_hold, Colors.ACCENT, 0, 3),
        ("💰", "فتح الدرج", self._on_open_drawer, Colors.GRAY_400, 1, 0),
        ("🖨️", "إعادة طباعة", self._on_reprint, Colors.PURPLE, 1, 1),
        ("🧹", "تفريغ السلة", self._on_clear_cart, Colors.WARNING_DARK, 1, 2),
        ("📊", "تقرير سريع", self._on_quick_report, Colors.INFO, 1, 3),
    ]

    for icon, text, callback, color, row, col in buttons:
      btn = QPushButton(f"{icon} {text}")
      btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color};
                    color: {Colors.TEXT_PRIMARY};
                    border: none;
                    padding: 12px;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: bold;
                }}
                QPushButton:hover {{
                    opacity: 0.85;
                }}
            """)
      btn.clicked.connect(callback)
      layout.addWidget(btn, row, col)

    parent_layout.addWidget(actions_frame)

  def _create_status_bar(self, parent_layout: QVBoxLayout):
    """إنشاء شريط الحالة السفلي"""
    status_frame = QFrame()
    status_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_HEADER};
                border-radius: 10px;
                padding: 8px 14px;
            }}
        """)

    layout = QHBoxLayout(status_frame)
    layout.setContentsMargins(10, 5, 10, 5)

    self.items_count_label = QLabel("📦 المنتجات: 0")
    self.items_count_label.setStyleSheet(
        f"color: {Colors.TEXT_SECONDARY}; font-size: 13px;"
    )
    layout.addWidget(self.items_count_label)

    layout.addStretch()

    self.scanner_status = QLabel("📷 القارئ: متصل")
    self.scanner_status.setStyleSheet(
        f"color: {Colors.TEXT_SECONDARY}; font-size: 13px;"
    )
    layout.addWidget(self.scanner_status)

    layout.addStretch()

    self.printer_status = QLabel("🖨️ الطابعة: متصلة")
    self.printer_status.setStyleSheet(
        f"color: {Colors.TEXT_SECONDARY}; font-size: 13px;"
    )
    layout.addWidget(self.printer_status)

    parent_layout.addWidget(status_frame)

  def _init_scanner(self):
    """تهيئة قارئ الباركود"""
    try:
      success = ScannerManager.initialize(
          connection_type=ScannerConnectionType.KEYBOARD, suffix="\n"
      )
      if success:
        ScannerManager.start(self._on_barcode_scanned)
        self.scanner_status.setText("📷 القارئ: متصل")
      else:
        self.scanner_status.setText("📷 القارئ: غير متصل")
    except Exception as e:
      print(f"خطأ في تهيئة القارئ: {str(e)}")
      self.scanner_status.setText("📷 القارئ: خطأ")

  def _load_settings(self):
    """تحميل الإعدادات من قاعدة البيانات بشكل آمن"""
    try:
      with DatabaseManager.get_connection() as conn:
        cursor = conn.cursor()

        cursor.execute(
            "SELECT value FROM settings WHERE key = 'default_tax_rate'"
        )
        row = cursor.fetchone()
        if row:
          self.tax_rate_edit.setText(str(row["value"]))

        cursor.execute(
            "SELECT value FROM settings WHERE key = 'default_payment_method'"
        )
        row = cursor.fetchone()
        if row and row["value"] in ["نقدي", "بطاقة", "محفظة", "تحويل", "شيك"]:
          index = self.payment_combo.findText(row["value"])
          if index >= 0:
            self.payment_combo.setCurrentIndex(index)
    except Exception as e:
      print(f"خطأ في تحميل الإعدادات: {str(e)}")

  # ================== دوال معالجة الأحداث ==================

  def _on_search_changed(self, text: str):
    """معالج تغيير النص في حقل البحث - تحديث الاقتراحات"""
    self.completer_model.clear()

    if len(text) >= 2:
      result = self.product_controller.search_products(text)
      if result.get("success"):
        products = result.get("products", [])
        self._suggested_products = products
        for p in products:
          item = QStandardItem(p["name"])
          item.setData(p["id"], Qt.ItemDataRole.UserRole)
          self.completer_model.appendRow(item)
      else:
        self._suggested_products = []
    else:
      self._suggested_products = []

  def _on_completer_activated(self, index):
    """معالج اختيار منتج من الاقتراحات"""
    item = self.completer_model.itemFromIndex(index)
    if item is not None:
      product_id = item.data(Qt.ItemDataRole.UserRole)
      if product_id:
        self._add_product_to_cart(product_id, 1.0, "قطعة")
        self.search_edit.clear()
        self.search_edit.setFocus()

  def _on_search_enter(self):
    """معالج الضغط على Enter في حقل البحث"""
    text = self.search_edit.text().strip()
    if not text:
      return

    # أولاً: البحث كباركود
    result = self.product_controller.get_product_by_barcode(text)
    if result.get("success"):
      product = result.get("product")
      self._add_product_to_cart(product["id"], 1.0, "قطعة")
      self.search_edit.clear()
      return

    # ثانياً: البحث كاسم
    result = self.product_controller.search_products(text)
    if result.get("success"):
      products = result.get("products", [])
      if len(products) == 1:
        product = products[0]
        self._add_product_to_cart(product["id"], 1.0, "قطعة")
        self.search_edit.clear()
      elif len(products) > 1:
        names = [p["name"] for p in products]
        msg = (
            "توجد عدة منتجات:\n"
            + "\n".join(names)
            + "\n\nاختر من القائمة المنسدلة."
        )
        QMessageBox.information(self, "اختر منتجاً", msg)
      else:
        QMessageBox.warning(self, "تنبيه", "المنتج غير موجود")
    else:
      QMessageBox.warning(self, "تنبيه", result.get("message", "المنتج غير موجود"))

  def _on_add_product(self):
    """معالج الضغط على زر إضافة منتج"""
    dialog = QDialog(self)
    dialog.setWindowTitle("إضافة منتج")
    dialog.setFixedSize(350, 200)
    dialog.setStyleSheet(f"background-color: {Colors.BG_DARKER};")

    layout = QVBoxLayout(dialog)

    form = QFormLayout()
    form.setStyleSheet(f"""
            QLabel {{
                color: {Colors.TEXT_PRIMARY};
                font-size: 14px;
            }}
        """)

    search_edit = QLineEdit()
    search_edit.setPlaceholderText("اكتب اسم المنتج أو الباركود...")
    search_edit.setStyleSheet(Styles.INPUT)
    form.addRow("المنتج:", search_edit)

    qty_spin = QDoubleSpinBox()
    qty_spin.setRange(0.01, 99999)
    qty_spin.setValue(1.0)
    qty_spin.setSingleStep(1.0)
    qty_spin.setStyleSheet(Styles.INPUT)
    form.addRow("الكمية:", qty_spin)

    unit_label = QLabel("قطعة (افتراضي)")
    unit_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY};")
    form.addRow("الوحدة:", unit_label)

    layout.addLayout(form)

    btn_box = QDialogButtonBox(
        QDialogButtonBox.StandardButton.Ok
        | QDialogButtonBox.StandardButton.Cancel
    )
    btn_box.accepted.connect(
        lambda: self._add_product_from_dialog(
            dialog, search_edit.text().strip(), qty_spin.value()
        )
    )
    btn_box.rejected.connect(dialog.reject)

    ok_btn = btn_box.button(QDialogButtonBox.StandardButton.Ok)
    ok_btn.setText("إضافة")
    ok_btn.setStyleSheet(Styles.BUTTON_SUCCESS)

    cancel_btn = btn_box.button(QDialogButtonBox.StandardButton.Cancel)
    cancel_btn.setText("إلغاء")
    cancel_btn.setStyleSheet(Styles.BUTTON_DANGER)

    layout.addWidget(btn_box)

    dialog.exec()

  def _add_product_from_dialog(self, dialog, search_text: str, quantity: float):
    """إضافة المنتج من نافذة الإضافة"""
    if not search_text:
      QMessageBox.warning(dialog, "تنبيه", "الرجاء إدخال اسم المنتج")
      return

    result = self.product_controller.search_products(search_text)
    if result.get("success"):
      products = result.get("products", [])
      if len(products) == 1:
        product = products[0]
        self._add_product_to_cart(product["id"], quantity, "قطعة")
        dialog.accept()
      elif len(products) > 1:
        names = [p["name"] for p in products]
        msg = "توجد عدة منتجات:\n" + "\n".join(names)
        QMessageBox.information(dialog, "اختر منتجاً", msg)
      else:
        QMessageBox.warning(dialog, "تنبيه", "المنتج غير موجود")
    else:
      QMessageBox.warning(dialog, "تنبيه", result.get("message", "خطأ في البحث"))

  def _on_barcode_scanned(self, barcode: str):
    """معالج قراءة الباركود - مع حماية كاملة ضد الأعطال"""
    try:
      result = self.product_controller.get_product_by_barcode(barcode)
      if result.get("success"):
        product = result.get("product")
        self._add_product_to_cart(product["id"], 1.0, "قطعة")
        QApplication.beep()
      else:
        QMessageBox.warning(
            self, "تنبيه", f"المنتج بالباركود '{barcode}' غير موجود"
        )
    except Exception as e:
      print(f"خطأ في معالجة الباركود: {str(e)}")
      QMessageBox.warning(
          self, "خطأ", f"حدث خطأ أثناء قراءة الباركود: {str(e)}"
      )

  def _add_product_to_cart(
      self, product_id: int, quantity: float = 1.0, unit: str = "قطعة"
  ):
    """إضافة منتج إلى السلة مع تحديث العرض"""
    try:
      result = self.pos_controller.add_product(product_id, quantity, unit)
      if result.get("success"):
        self._refresh_cart_display()
        self.search_edit.clear()
        self.search_edit.setFocus()
      else:
        QMessageBox.warning(
            self, "تنبيه", result.get("message", "خطأ في إضافة المنتج")
        )
    except Exception as e:
      QMessageBox.warning(self, "خطأ", f"حدث خطأ أثناء إضافة المنتج: {str(e)}")

  def _adjust_quantity(self, row: int, delta: int):
    """تعديل كمية منتج في السلة (زيادة أو نقصان) لتعمل بشكل صحيح مع الصناديق والقطع"""
    try:
      cart = self.pos_controller.get_cart()
      if row < 0 or row >= len(cart):
        return

      item = cart[row]
      current_qty = item.get("quantity", 1.0)
      new_qty = current_qty + delta

      if new_qty <= 0:
        self.pos_controller.remove_product(row)
      else:
        # تحديث الكمية بناءً على نوع وحدة البيع الحالية (إذا كان صندوقاً يزداد بالصندوق، إذا كان قطعة يزداد بالقطعة)
        self.pos_controller.update_quantity(row, new_qty)

      self._refresh_cart_display()
    except Exception as e:
      print(f"خطأ في تعديل الكمية: {str(e)}")

  def _remove_from_cart(self, row: int):
    """حذف منتج من السلة"""
    try:
      result = self.pos_controller.remove_product(row)
      if result.get("success"):
        self._refresh_cart_display()
    except Exception as e:
      print(f"خطأ في حذف المنتج: {str(e)}")

  def _change_sale_unit(self, row: int, new_unit: str):
    """معالجة تغيير وحدة البيع (قطعة / صندوق / درزن) بشكل دقيق وصحيح لضمان ثبات العدد 1 أو مضاعفته عند الزيادة"""
    try:
      cart = self.pos_controller.get_cart()
      if row < 0 or row >= len(cart):
        return

      item = cart[row]
      product_id = item["product_id"]
      product_result = self.product_controller.get_product(product_id)
      if not product_result.get("success"):
        return

      product_data = product_result["product"]
      new_price = self._get_unit_price(product_data, new_unit)
      if new_price is None:
        return

      conversion_factor = (
          self._get_conversion_factor(product_data, new_unit) or 1.0
      )

      # الحفاظ على الكمية الأساسية بالمخزن صحيحة وتحديث عدد الوحدات المعروض (مثلاً: صندوق واحد = 1 بدلاً من تحويله لخبطة قطع)
      old_unit = item.get("unit_name", "قطعة")
      old_conversion = item.get("conversion_factor", 1.0)

      # حساب الكمية المطلوبة بالوحدة الجديدة: إذا كانت الكمية القديمة مثلاً 24 قطعة ونحولها لصندوق تصبح 1 صندوق
      current_base_qty = item.get(
          "quantity_base", item["quantity"] * old_conversion
      )
      new_display_qty = current_base_qty / conversion_factor

      # في حال تحويل مباشر ولم تكن الكمية متوافقة تماماً، نضبطها على 1 كبداية عند اختيار الصندوق لأول مرة إذا أردت، أو نحسبها بدقة:
      if new_display_qty < 1.0:
        new_display_qty = 1.0

      # تحديث بيانات العنصر في السلة
      item["unit_name"] = new_unit
      item["selling_price"] = new_price
      item["conversion_factor"] = conversion_factor
      item["quantity"] = new_display_qty
      item["subtotal"] = new_display_qty * new_price
      item["quantity_base"] = new_display_qty * conversion_factor

      # تحديث في المتحكم الخلفي إذا وجد دعم لذلك
      if hasattr(self.pos_controller, "update_item_unit"):
        self.pos_controller.update_item_unit(
            row, new_unit, new_price, conversion_factor
        )
      else:
        self.pos_controller.update_quantity(row, new_display_qty)

      self._update_row_display(row)
      self._update_summary()
    except Exception as e:
      print(f"خطأ في تغيير وحدة البيع: {str(e)}")

  def _get_unit_price(self, product_data: Dict, unit: str) -> Optional[float]:
    base_unit = product_data.get("base_unit", "قطعة")
    if unit == base_unit or unit == "قطعة" or unit == "علبة":
      return product_data.get("sell_price_unit", 0.0)
    elif unit == "صندوق":
      return product_data.get(
          "sell_price_pack", product_data.get("sell_price_unit", 0.0)
      )
    elif unit == "درزن":
      return product_data.get("sell_price_dozen") or (
          product_data.get("sell_price_unit", 0.0) * 12.0
      )
    return None

  def _get_conversion_factor(
      self, product_data: Dict, unit: str
  ) -> Optional[float]:
    base_unit = product_data.get("base_unit", "قطعة")
    if unit == base_unit or unit == "قطعة" or unit == "علبة":
      return 1.0
    elif unit == "صندوق":
      return product_data.get("pack_size", 1)
    elif unit == "درزن":
      return 12.0
    return None

  def _update_row_display(self, row: int):
    cart = self.pos_controller.get_cart()
    if row < 0 or row >= len(cart):
      return
    item = cart[row]

    qty_item = QTableWidgetItem(f"{item.get('quantity', 0):.2f}")
    qty_item.setTextAlignment(
        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
    )
    self.cart_table.setItem(row, 3, qty_item)

    price = item.get("selling_price", 0)
    price_item = QTableWidgetItem(f"{price:.2f}")
    price_item.setTextAlignment(
        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
    )
    self.cart_table.setItem(row, 4, price_item)

    subtotal = item.get("subtotal", 0)
    subtotal_item = QTableWidgetItem(f"{subtotal:.2f}")
    subtotal_item.setTextAlignment(
        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
    )
    self.cart_table.setItem(row, 5, subtotal_item)

  def _refresh_cart_display(self):
    """تحديث عرض السلة بالكامل"""
    cart = self.pos_controller.get_cart()
    current_rows = self.cart_table.rowCount()
    new_rows = len(cart)

    if new_rows != current_rows:
      self.cart_table.setRowCount(new_rows)

    for row, item in enumerate(cart):
      num_item = QTableWidgetItem(str(row + 1))
      num_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
      self.cart_table.setItem(row, 0, num_item)

      name_item = QTableWidgetItem(item.get("product_name", ""))
      self.cart_table.setItem(row, 1, name_item)

      product_id = item["product_id"]
      product_result = self.product_controller.get_product(product_id)
      available_units = ["قطعة"]
      if product_result.get("success"):
        p = product_result["product"]
        if p.get("is_pack_item", False):
          available_units.append("صندوق")
          pack_size = p.get("pack_size", 0)
          if pack_size > 0 and pack_size % 12 == 0:
            available_units.append("درزن")

      unit_widget = self.cart_table.cellWidget(row, 2)
      if unit_widget is None:
        unit_widget = QWidget()
        unit_widget.setStyleSheet("background-color: transparent;")
        unit_layout = QHBoxLayout(unit_widget)
        unit_layout.setContentsMargins(2, 2, 2, 2)
        unit_layout.setSpacing(2)
        unit_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        combo = QComboBox()
        combo.setStyleSheet(f"""
                    QComboBox {{
                        background-color: {Colors.INPUT_BG};
                        color: {Colors.INPUT_TEXT};
                        border: 1px solid {Colors.INPUT_BORDER};
                        border-radius: 4px;
                        padding: 2px 6px;
                        font-size: 12px;
                        min-width: 70px;
                    }}
                """)
        combo.addItems(available_units)
        combo.setCurrentText(item.get("unit_name", "قطعة"))
        combo.currentTextChanged.connect(
            lambda text, r=row: self._change_sale_unit(r, text)
        )
        unit_layout.addWidget(combo)
        self.cart_table.setCellWidget(row, 2, unit_widget)
      else:
        combo = unit_widget.findChild(QComboBox)
        if combo:
          combo.blockSignals(True)
          current_text = combo.currentText()
          combo.clear()
          combo.addItems(available_units)
          if current_text in available_units:
            combo.setCurrentText(current_text)
          else:
            combo.setCurrentText(item.get("unit_name", "قطعة"))
          combo.blockSignals(False)

      self._update_row_display(row)

      actions_widget = self.cart_table.cellWidget(row, 6)
      if actions_widget is None:
        actions_widget = QWidget()
        actions_widget.setStyleSheet("background-color: transparent;")
        actions_layout = QHBoxLayout(actions_widget)
        actions_layout.setContentsMargins(4, 2, 4, 2)
        actions_layout.setSpacing(4)
        actions_layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        minus_btn = QPushButton("−")
        minus_btn.setFixedSize(24, 24)
        minus_btn.setStyleSheet(
            f"background-color: {Colors.DANGER}; color:"
            f" {Colors.TEXT_PRIMARY}; border-radius: 4px; font-weight: bold;"
        )
        minus_btn.clicked.connect(lambda _, r=row: self._adjust_quantity(r, -1))
        actions_layout.addWidget(minus_btn)

        plus_btn = QPushButton("+")
        plus_btn.setFixedSize(24, 24)
        plus_btn.setStyleSheet(
            f"background-color: {Colors.SUCCESS}; color:"
            f" {Colors.TEXT_PRIMARY}; border-radius: 4px; font-weight: bold;"
        )
        plus_btn.clicked.connect(lambda _, r=row: self._adjust_quantity(r, 1))
        actions_layout.addWidget(plus_btn)

        delete_btn = QPushButton("✕")
        delete_btn.setFixedSize(24, 24)
        delete_btn.setStyleSheet(
            f"background-color: {Colors.DANGER}; color:"
            f" {Colors.TEXT_PRIMARY}; border-radius: 4px;"
        )
        delete_btn.clicked.connect(lambda _, r=row: self._remove_from_cart(r))
        actions_layout.addWidget(delete_btn)

        self.cart_table.setCellWidget(row, 6, actions_widget)

    self._update_summary()

  def _update_summary(self):
    try:
      summary = self.pos_controller.get_cart_summary()
      self.subtotal_label.setText(f"{summary['subtotal']:.2f}")
      self.discount_amount_label.setText(f"{summary['discount_amount']:.2f}")
      self.tax_amount_label.setText(f"{summary['tax_amount']:.2f}")
      self.total_label.setText(f"{summary['total']:.2f}")
      self.items_count_label.setText(f"📦 المنتجات: {summary['items_count']}")
    except Exception as e:
      print(f"خطأ في تحديث الملخص: {str(e)}")

  def _on_discount_changed(self):
    try:
      discount_type = (
          "percentage"
          if self.discount_type_combo.currentText() == "نسبة %"
          else "fixed"
      )
      discount_value = float(self.discount_value_edit.text() or "0")
      result = self.pos_controller.set_discount(discount_type, discount_value)
      if result.get("success"):
        self._update_summary()
    except ValueError:
      pass

  def _on_tax_changed(self):
    try:
      tax_rate = float(self.tax_rate_edit.text() or "0")
      result = self.pos_controller.set_tax(tax_rate)
      if result.get("success"):
        self._update_summary()
    except ValueError:
      pass

  def _on_paid_changed(self):
    try:
      paid = float(self.paid_edit.text() or "0")
      total = float(self.total_label.text())
      change = paid - total
      if change > 0:
        self.change_label.setText(f"{change:.2f}")
      else:
        self.change_label.setText("0.00")
    except ValueError:
      self.change_label.setText("0.00")

  def _on_checkout(self):
    if not self.pos_controller.get_cart():
      QMessageBox.warning(self, "تنبيه", "السلة فارغة")
      return

    reply = QMessageBox.question(
        self,
        "تأكيد البيع",
        "هل أنت متأكد من إتمام عملية البيع؟",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )
    if reply == QMessageBox.StandardButton.No:
      return

    self.pos_controller.set_payment_method(self.payment_combo.currentText())
    result = self.pos_controller.checkout()

    if result.get("success"):
      data = result.get("data", {})
      invoice_number = data.get("invoice_number", "")
      total = data.get("total_amount", 0)
      self._print_invoice(invoice_number)
      QMessageBox.information(
          self,
          "تم البيع",
          f"تم إتمام البيع بنجاح\nرقم الفاتورة: {invoice_number}\nالإجمالي:"
          f" {total:.2f}",
      )
      self._refresh_cart_display()
      self.paid_edit.clear()
      self.change_label.setText("0.00")
      if hasattr(self, "search_edit"):
        self.search_edit.setFocus()
    else:
      QMessageBox.critical(
          self, "خطأ", result.get("message", "فشل في إتمام البيع")
      )

  def _on_hold(self):
    result = self.pos_controller.hold_invoice()
    if result.get("success"):
      QMessageBox.information(self, "تم التعليق", result.get("message"))
      self._refresh_cart_display()
    else:
      QMessageBox.warning(self, "تنبيه", result.get("message"))

  def _on_restore_hold(self):
    pending = self.pos_controller.get_pending_invoices()
    if not pending:
      QMessageBox.information(self, "معلومات", "لا توجد فواتير معلقة")
      return
    result = self.pos_controller.restore_held_invoice(pending[0]["id"])
    if result.get("success"):
      self._refresh_cart_display()
      QMessageBox.information(self, "تم الاستدعاء", result.get("message"))
    else:
      QMessageBox.warning(self, "تنبيه", result.get("message"))

  def _on_clear_cart(self):
    reply = QMessageBox.question(
        self,
        "تأكيد التفريغ",
        "هل أنت متأكد من تفريغ السلة؟",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )
    if reply == QMessageBox.StandardButton.Yes:
      self.pos_controller.clear_cart()
      self._refresh_cart_display()

  def _on_void_invoice(self):
    QMessageBox.information(self, "معلومات", "هذه الميزة تتطلب صلاحية المدير")

  def _on_open_drawer(self):
    try:
      from src.infrastructure.devices.cash_drawer import CashDrawerManager

      if CashDrawerManager.open_drawer():
        QMessageBox.information(self, "تم الفتح", "تم فتح الدرج النقدي")
      else:
        QMessageBox.warning(self, "تنبيه", "تعذر فتح الدرج النقدي")
    except Exception as e:
      QMessageBox.warning(self, "خطأ", f"خطأ في فتح الدرج: {str(e)}")

  def _on_reprint(self):
    try:
      with DatabaseManager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT number FROM invoices WHERE is_return = 0 ORDER BY id DESC"
            " LIMIT 1"
        )
        row = cursor.fetchone()
        if row:
          self._print_invoice(row["number"])
        else:
          QMessageBox.information(self, "معلومات", "لا توجد فواتير للطباعة")
    except Exception as e:
      print(f"خطأ في إعادة الطباعة: {str(e)}")

  def _on_quick_report(self):
    report = self.report_controller.get_daily_sales_report()
    if report.get("success"):
      summary = report.get("summary", {})
      msg = f"""
            تقرير المبيعات اليومي:
            --------------------
            عدد الفواتير: {summary.get('invoice_count', 0)}
            إجمالي المبيعات: {summary.get('total_sales', 0):.2f}
            إجمالي الربح: {summary.get('total_profit', 0):.2f}
            المدفوعات النقدية: {summary.get('cash_amount', 0):.2f}
            المدفوعات البطاقية: {summary.get('card_amount', 0):.2f}
            المرتجعات: {summary.get('return_count', 0)}
            قيمة المرتجعات: {summary.get('return_amount', 0):.2f}
            صافي المبيعات: {summary.get('net_sales', 0):.2f}
            """
      QMessageBox.information(self, "تقرير سريع", msg)

  def _print_invoice(self, invoice_number: str):
    try:
      with DatabaseManager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM invoices WHERE number = ?", (invoice_number,)
        )
        inv_row = cursor.fetchone()
        if not inv_row:
          return
        cursor.execute(
            "SELECT * FROM sale_items WHERE invoice_id = ?", (inv_row["id"],)
        )
        items_rows = cursor.fetchall()

      store_info = {
          "name": self._get_setting("store_name", "المحل التجاري"),
          "phone": self._get_setting("store_phone", ""),
          "address": self._get_setting("store_address", ""),
          "social": self._get_setting("store_social_instagram", ""),
      }
      invoice_data = {
          "number": inv_row["number"],
          "date": inv_row["date_time"],
          "cashier": self.username,
      }
      items = []
      for item in items_rows:
        items.append({
            "name": item["product_name"],
            "quantity": item["quantity"],
            "unit": item["unit_name"],
            "price": item["selling_price"],
            "total": item["subtotal"],
        })
      totals = {
          "subtotal": inv_row["subtotal"],
          "discount": inv_row["discount_amount"],
          "tax": inv_row["tax_amount"],
          "total": inv_row["total_amount"],
          "payment_method": inv_row["payment_method"],
      }
      footer = self._get_setting("store_footer_message", "شكراً لزيارتكم")
      PrinterManager.print_receipt(
          store_info=store_info,
          invoice_data=invoice_data,
          items=items,
          totals=totals,
          footer_message=footer,
          print_qr=True,
      )
    except Exception as e:
      print(f"خطأ في طباعة الفاتورة: {str(e)}")

  def _get_setting(self, key: str, default: str = "") -> str:
    try:
      with DatabaseManager.get_connection() as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT value FROM settings WHERE key = ?", (key,))
        row = cursor.fetchone()
        if row:
          return row["value"]
      return default
    except Exception:
      return default

  def _on_logout(self):
    reply = QMessageBox.question(
        self,
        "تأكيد تسجيل الخروج",
        "هل أنت متأكد من رغبتك في تسجيل الخروج من البيع السريع؟",
        QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
    )
    if reply == QMessageBox.StandardButton.Yes:
      self.back_to_dashboard.emit()

  def _on_back(self):
    if self.pos_controller.get_cart():
      reply = QMessageBox.question(
          self,
          "تأكيد العودة",
          "توجد منتجات في السلة. هل تريد العودة إلى لوحة التحكم؟",
          QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
      )
      if reply == QMessageBox.StandardButton.No:
        return
    self.back_to_dashboard.emit()

  def keyPressEvent(self, event: QKeyEvent):
    key = event.key()
    if key == Qt.Key.Key_F1:
      if hasattr(self, "search_edit"):
        self.search_edit.setFocus()
        self.search_edit.selectAll()
    elif key == Qt.Key.Key_F4:
      self._on_checkout()
    elif key == Qt.Key.Key_F6:
      self._on_clear_cart()
    elif key == Qt.Key.Key_F8:
      self._on_hold()
    elif key == Qt.Key.Key_F9:
      self._on_restore_hold()
    elif key == Qt.Key.Key_F10:
      self._on_open_drawer()
    elif key == Qt.Key.Key_Escape:
      self._on_back()
    else:
      super().keyPressEvent(event)

  def closeEvent(self, event):
    ScannerManager.stop()
    event.accept()