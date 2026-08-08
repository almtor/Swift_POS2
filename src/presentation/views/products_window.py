import sys
import os
from typing import Optional, Dict, Any, List
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QDialog, QFormLayout,
    QDialogButtonBox, QComboBox, QDoubleSpinBox, QSpinBox,
    QTextEdit, QGroupBox, QTabWidget, QScrollArea,
    QFileDialog, QProgressDialog, QCheckBox, QSplitter,
    QSpacerItem, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer, QSize
from PyQt6.QtGui import QIcon, QFont, QColor

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.presentation.controllers.product_controller import ProductController
from src.presentation.controllers.inventory_controller import InventoryController
from src.infrastructure.db.database_connection import DatabaseManager
from src.presentation.styles import Styles, Colors


# ================== النافذة الرئيسية ==================
class ProductsWindow(QWidget):
    """
    نافذة إدارة المنتجات والمخزون - Dark Mode
    تعرض قائمة المنتجات وتتيح إضافة وتعديل وحذف المنتجات وإدارة المخزون
    """

    back_to_dashboard = pyqtSignal()

    def __init__(self, user_id: int, username: str, user_role: str):
        super().__init__()

        self.user_id = user_id
        self.username = username
        self.user_role = user_role

        self.product_controller = ProductController(user_id)
        self.inventory_controller = InventoryController(user_id)

        self.setWindowTitle("Swift POS - إدارة المنتجات والمخزون")
        self.setMinimumSize(1200, 700)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        # ====== تطبيق Dark Mode ======
        self.setStyleSheet(Styles.WINDOW + Styles.TABLE_STRETCH)

        self._init_ui()
        self._refresh_products()
        self._load_categories()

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

        # تبويب المنتجات
        self.tab_products = self._create_products_tab()
        self.tab_widget.addTab(self.tab_products, "📦 المنتجات")

        # تبويب المخزون
        self.tab_inventory = self._create_inventory_tab()
        self.tab_widget.addTab(self.tab_inventory, "📊 المخزون")

        # تبويب حركات المخزون
        self.tab_movements = self._create_movements_tab()
        self.tab_widget.addTab(self.tab_movements, "🔄 حركات المخزون")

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

        title_label = QLabel("📦 إدارة المنتجات والمخزون")
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)

        layout.addStretch()

        user_label = QLabel(f"👤 {self.username}")
        user_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 14px; margin: 0 10px;")
        layout.addWidget(user_label)

        parent_layout.addWidget(header_frame)

    # ================== تبويب المنتجات ==================

    def _create_products_tab(self) -> QWidget:
        """إنشاء تبويب المنتجات"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # منطقة البحث والإجراءات
        search_frame = QFrame()
        search_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

        search_layout = QHBoxLayout(search_frame)

        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("🔍 بحث بالاسم أو الباركود...")
        self.search_edit.setStyleSheet(Styles.SEARCH)
        self.search_edit.textChanged.connect(self._on_search_changed)
        search_layout.addWidget(self.search_edit)

        # فلترة حسب التصنيف
        self.category_filter = QComboBox()
        self.category_filter.addItem("جميع التصنيفات")
        self.category_filter.setFixedWidth(150)
        self.category_filter.setStyleSheet(Styles.INPUT)
        self.category_filter.currentTextChanged.connect(self._on_category_filter_changed)
        search_layout.addWidget(self.category_filter)

        add_btn = QPushButton("➕ إضافة منتج")
        add_btn.setStyleSheet(Styles.BUTTON_SUCCESS)
        add_btn.clicked.connect(self._add_product)
        search_layout.addWidget(add_btn)

        refresh_btn = QPushButton("🔄 تحديث")
        refresh_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        refresh_btn.clicked.connect(lambda: self._refresh_products())
        search_layout.addWidget(refresh_btn)

        layout.addWidget(search_frame)

        # جدول المنتجات
        table_frame = QFrame()
        table_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

        table_layout = QVBoxLayout(table_frame)

        title_label = QLabel("📋 قائمة المنتجات")
        title_label.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        table_layout.addWidget(title_label)

        self.products_table = QTableWidget()
        self.products_table.verticalHeader().setDefaultSectionSize(55)
        self.products_table.setColumnCount(9)
        self.products_table.setHorizontalHeaderLabels([
            "المعرف", "الاسم", "التصنيف", "الباركود", "الوحدة",
            "سعر البيع", "المخزون", "الحالة", "الإجراءات"
        ])
        self.products_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.products_table.verticalHeader().setVisible(False)
        self.products_table.setAlternatingRowColors(True)
        self.products_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.products_table.setMinimumHeight(300)
        table_layout.addWidget(self.products_table)

        layout.addWidget(table_frame)

        # شريط الحالة
        status_frame = QFrame()
        status_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_HEADER};
                border-radius: 10px;
                padding: 8px 14px;
            }}
        """)

        status_layout = QHBoxLayout(status_frame)
        status_layout.setContentsMargins(10, 5, 10, 5)

        self.products_count_label = QLabel("📦 عدد المنتجات: 0")
        self.products_count_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 13px;")
        status_layout.addWidget(self.products_count_label)

        status_layout.addStretch()

        self.status_label = QLabel("✅ جاهز")
        self.status_label.setStyleSheet(f"color: {Colors.SUCCESS}; font-size: 13px;")
        status_layout.addWidget(self.status_label)

        layout.addWidget(status_frame)

        return tab

    # ================== تبويب المخزون ==================

    def _create_inventory_tab(self) -> QWidget:
        """إنشاء تبويب المخزون"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # أزرار التقارير السريعة
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        low_stock_btn = QPushButton("⚠️ المنتجات منخفضة المخزون")
        low_stock_btn.setStyleSheet(Styles.BUTTON_WARNING)
        low_stock_btn.clicked.connect(self._show_low_stock)
        btn_layout.addWidget(low_stock_btn)

        out_of_stock_btn = QPushButton("❌ المنتجات النافدة")
        out_of_stock_btn.setStyleSheet(Styles.BUTTON_DANGER)
        out_of_stock_btn.clicked.connect(self._show_out_of_stock)
        btn_layout.addWidget(out_of_stock_btn)

        full_report_btn = QPushButton("📊 تقرير المخزون الكامل")
        full_report_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        full_report_btn.clicked.connect(self._show_full_inventory)
        btn_layout.addWidget(full_report_btn)

        add_stock_btn = QPushButton("➕ إضافة مخزون")
        add_stock_btn.setStyleSheet(Styles.BUTTON_PURPLE)
        add_stock_btn.clicked.connect(self._add_stock)
        btn_layout.addWidget(add_stock_btn)

        layout.addLayout(btn_layout)

        # جدول المخزون
        table_frame = QFrame()
        table_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

        table_layout = QVBoxLayout(table_frame)

        title_label = QLabel("📊 تقرير المخزون")
        title_label.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        table_layout.addWidget(title_label)

        self.inventory_table = QTableWidget()
        self.inventory_table.verticalHeader().setDefaultSectionSize(55)
        self.inventory_table.setColumnCount(6)
        self.inventory_table.setHorizontalHeaderLabels([
            "المنتج", "الكمية", "الحد الأدنى", "الحالة", "قيمة المخزون", "الإجراءات"
        ])
        self.inventory_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.inventory_table.verticalHeader().setVisible(False)
        self.inventory_table.setAlternatingRowColors(True)
        self.inventory_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.inventory_table.setMinimumHeight(300)
        table_layout.addWidget(self.inventory_table)

        layout.addWidget(table_frame)

        # ملخص المخزون
        summary_frame = QFrame()
        summary_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_HEADER};
                border-radius: 10px;
                padding: 10px 16px;
            }}
        """)

        summary_layout = QHBoxLayout(summary_frame)

        self.stock_value_label = QLabel("💰 قيمة المخزون: 0.00")
        self.stock_value_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 14px; font-weight: bold;")
        summary_layout.addWidget(self.stock_value_label)

        summary_layout.addStretch()

        self.low_stock_label = QLabel("⚠️ منخفض: 0")
        self.low_stock_label.setStyleSheet(f"color: {Colors.WARNING}; font-size: 14px; font-weight: bold;")
        summary_layout.addWidget(self.low_stock_label)

        summary_layout.addStretch()

        self.out_of_stock_label = QLabel("❌ نافد: 0")
        self.out_of_stock_label.setStyleSheet(f"color: {Colors.DANGER}; font-size: 14px; font-weight: bold;")
        summary_layout.addWidget(self.out_of_stock_label)

        layout.addWidget(summary_frame)

        return tab

    # ================== تبويب حركات المخزون ==================

    def _create_movements_tab(self) -> QWidget:
        """إنشاء تبويب حركات المخزون"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # فلترة
        filter_frame = QFrame()
        filter_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

        filter_layout = QHBoxLayout(filter_frame)

        filter_layout.addWidget(QLabel("نوع الحركة:"))
        self.movement_type_filter = QComboBox()
        self.movement_type_filter.addItems(["الكل", "purchase", "sale", "return", "manual_adjustment"])
        self.movement_type_filter.setFixedWidth(150)
        self.movement_type_filter.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.movement_type_filter)

        filter_layout.addWidget(QLabel("عدد النتائج:"))
        self.movement_limit = QSpinBox()
        self.movement_limit.setRange(10, 500)
        self.movement_limit.setValue(100)
        self.movement_limit.setFixedWidth(80)
        self.movement_limit.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.movement_limit)

        refresh_movements_btn = QPushButton("🔄 تحديث")
        refresh_movements_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        refresh_movements_btn.clicked.connect(self._refresh_movements)
        filter_layout.addWidget(refresh_movements_btn)

        filter_layout.addStretch()

        layout.addWidget(filter_frame)

        # جدول الحركات
        table_frame = QFrame()
        table_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

        table_layout = QVBoxLayout(table_frame)

        title_label = QLabel("🔄 سجل حركات المخزون")
        title_label.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        table_layout.addWidget(title_label)

        self.movements_table = QTableWidget()
        self.movements_table.verticalHeader().setDefaultSectionSize(45)
        self.movements_table.setColumnCount(6)
        self.movements_table.setHorizontalHeaderLabels([
            "التاريخ", "المنتج", "نوع الحركة", "الكمية", "التكلفة", "الملاحظات"
        ])
        self.movements_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.movements_table.verticalHeader().setVisible(False)
        self.movements_table.setAlternatingRowColors(True)
        self.movements_table.setStyleSheet(Styles.TABLE)
        self.movements_table.setMinimumHeight(300)
        table_layout.addWidget(self.movements_table)

        layout.addWidget(table_frame)

        return tab

    # ================== دوال تبويب المنتجات ==================

    def _refresh_products(self, search_text: str = "", category: str = ""):
        """تحديث قائمة المنتجات"""
        try:
            result = self.product_controller.get_all_products(
                page=1,
                page_size=200,
                active_only=True
            )

            if not result.get("success"):
                QMessageBox.warning(self, "تنبيه", result.get("message", "فشل في جلب المنتجات"))
                return

            products = result.get("products", [])

            if category and category != "جميع التصنيفات":
                products = [p for p in products if p.get("category") == category]

            if search_text:
                products = [p for p in products if
                            search_text.lower() in p.get("name", "").lower() or
                            search_text in p.get("barcode", "")]

            self.products_table.setRowCount(len(products))

            for row, product in enumerate(products):
                id_item = QTableWidgetItem(str(product.get("id", "")))
                id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.products_table.setItem(row, 0, id_item)

                self.products_table.setItem(row, 1, QTableWidgetItem(product.get("name", "")))
                self.products_table.setItem(row, 2, QTableWidgetItem(product.get("category", "")))
                self.products_table.setItem(row, 3, QTableWidgetItem(product.get("barcode", "")))
                self.products_table.setItem(row, 4, QTableWidgetItem(product.get("base_unit", "")))

                price = product.get("sell_price_unit", 0)
                price_item = QTableWidgetItem(f"{price:.2f}")
                price_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.products_table.setItem(row, 5, price_item)

                stock = product.get("current_stock", 0)
                stock_item = QTableWidgetItem(f"{stock:.2f}")
                stock_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.products_table.setItem(row, 6, stock_item)

                status = "✅ نشط" if product.get("is_active", True) else "⛔ معطل"
                status_item = QTableWidgetItem(status)
                if not product.get("is_active", True):
                    status_item.setForeground(QColor(255, 0, 0))
                self.products_table.setItem(row, 7, status_item)

                # أزرار الإجراءات
                actions_widget = QWidget()
                actions_widget.setStyleSheet(f"background-color: transparent;")
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)
                actions_layout.setSpacing(5)

                # زر تعديل
                edit_btn = QPushButton("✏️")
                edit_btn.setFixedSize(32, 28)
                edit_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {Colors.WARNING};
                        color: {Colors.TEXT_PRIMARY};
                        border: none;
                        border-radius: 6px;
                        font-size: 14px;
                    }}
                    QPushButton:hover {{
                        background-color: {Colors.WARNING_DARK};
                    }}
                """)
                edit_btn.clicked.connect(lambda _, r=row: self._edit_product(r))
                actions_layout.addWidget(edit_btn)

                # زر تعطيل/تفعيل
                if product.get("is_active", True):
                    deactivate_btn = QPushButton("⛔")
                    deactivate_btn.setFixedSize(32, 28)
                    deactivate_btn.setStyleSheet(f"""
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
                    deactivate_btn.clicked.connect(lambda _, r=row: self._deactivate_product(r))
                    actions_layout.addWidget(deactivate_btn)
                else:
                    activate_btn = QPushButton("✅")
                    activate_btn.setFixedSize(32, 28)
                    activate_btn.setStyleSheet(f"""
                        QPushButton {{
                            background-color: {Colors.SUCCESS};
                            color: {Colors.TEXT_PRIMARY};
                            border: none;
                            border-radius: 6px;
                            font-size: 14px;
                        }}
                        QPushButton:hover {{
                            background-color: {Colors.SUCCESS_DARK};
                        }}
                    """)
                    activate_btn.clicked.connect(lambda _, r=row: self._activate_product(r))
                    actions_layout.addWidget(activate_btn)

                self.products_table.setCellWidget(row, 8, actions_widget)

            self.products_count_label.setText(f"📦 عدد المنتجات: {len(products)}")
            self.status_label.setText(f"✅ تم تحميل {len(products)} منتج")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحديث القائمة: {str(e)}")

    def _load_categories(self):
        """تحميل التصنيفات للفلترة"""
        try:
            result = self.product_controller.get_categories()
            if result.get("success"):
                categories = result.get("categories", [])
                for cat in categories:
                    self.category_filter.addItem(cat)
        except Exception as e:
            print(f"خطأ في تحميل التصنيفات: {str(e)}")

    def _on_search_changed(self, text: str):
        """معالج تغيير نص البحث"""
        category = self.category_filter.currentText()
        if len(text) >= 2 or len(text) == 0:
            self._refresh_products(text, category)

    def _on_category_filter_changed(self, category: str):
        """معالج تغيير فلتر التصنيف"""
        self._refresh_products(self.search_edit.text(), category)

    def _add_product(self):
        """فتح نافذة إضافة منتج جديد"""
        dialog = ProductDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            result = self.product_controller.add_product(data)
            if result["success"]:
                QMessageBox.information(self, "نجاح", "تم إضافة المنتج بنجاح")
                self._refresh_products()
                self._load_categories()
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _edit_product(self, row: int):
        """فتح نافذة تعديل منتج"""
        product_id_item = self.products_table.item(row, 0)
        if not product_id_item:
            return

        product_id = int(product_id_item.text())
        result = self.product_controller.get_product(product_id)

        if not result["success"]:
            QMessageBox.critical(self, "خطأ", result["message"])
            return

        product = result["product"]

        dialog = ProductDialog(self, product)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            result = self.product_controller.update_product(product_id, data)
            if result["success"]:
                QMessageBox.information(self, "نجاح", "تم تحديث المنتج بنجاح")
                self._refresh_products()
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _deactivate_product(self, row: int):
        """تعطيل منتج"""
        product_id_item = self.products_table.item(row, 0)
        if not product_id_item:
            return

        product_id = int(product_id_item.text())
        name_item = self.products_table.item(row, 1)
        name = name_item.text() if name_item else ""

        reply = QMessageBox.question(
            self,
            "تأكيد التعطيل",
            f"هل أنت متأكد من تعطيل المنتج '{name}'؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            result = self.product_controller.delete_product(product_id)
            if result["success"]:
                QMessageBox.information(self, "نجاح", "تم تعطيل المنتج بنجاح")
                self._refresh_products()
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _activate_product(self, row: int):
        """تفعيل منتج"""
        product_id_item = self.products_table.item(row, 0)
        if not product_id_item:
            return

        product_id = int(product_id_item.text())

        result = self.product_controller.update_product(product_id, {"is_active": True})
        if result["success"]:
            QMessageBox.information(self, "نجاح", "تم تفعيل المنتج بنجاح")
            self._refresh_products()
        else:
            QMessageBox.critical(self, "خطأ", result["message"])

    # ================== دوال تبويب المخزون ==================

    def _show_low_stock(self):
        """عرض المنتجات منخفضة المخزون"""
        try:
            result = self.inventory_controller.get_low_stock_products()
            products = result.get("products", [])

            self.inventory_table.setRowCount(len(products))

            for row, product in enumerate(products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(product.get("name", "")))
                self.inventory_table.setItem(row, 1, QTableWidgetItem(str(product.get("current_stock", 0))))

                min_stock = product.get("min_stock", 0)
                self.inventory_table.setItem(row, 2, QTableWidgetItem(str(min_stock)))

                status = "⚠️ منخفض"
                status_item = QTableWidgetItem(status)
                status_item.setForeground(QColor(255, 165, 0))
                self.inventory_table.setItem(row, 3, status_item)

                value = product.get("current_stock", 0) * product.get("average_cost", 0)
                self.inventory_table.setItem(row, 4, QTableWidgetItem(f"{value:.2f}"))

                # زر إضافة مخزون
                actions_widget = QWidget()
                actions_widget.setStyleSheet(f"background-color: transparent;")
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)

                add_stock_btn = QPushButton("➕")
                add_stock_btn.setFixedSize(32, 28)
                add_stock_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {Colors.SUCCESS};
                        color: {Colors.TEXT_PRIMARY};
                        border: none;
                        border-radius: 6px;
                        font-size: 14px;
                    }}
                    QPushButton:hover {{
                        background-color: {Colors.SUCCESS_DARK};
                    }}
                """)
                add_stock_btn.clicked.connect(lambda _, p=product: self._add_stock_for_product(p))
                actions_layout.addWidget(add_stock_btn)

                self.inventory_table.setCellWidget(row, 5, actions_widget)

            self.low_stock_label.setText(f"⚠️ منخفض: {len(products)}")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض المنتجات: {str(e)}")

    def _show_out_of_stock(self):
        """عرض المنتجات النافدة"""
        try:
            result = self.inventory_controller.get_out_of_stock_products()
            products = result.get("products", [])

            self.inventory_table.setRowCount(len(products))

            for row, product in enumerate(products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(product.get("name", "")))
                self.inventory_table.setItem(row, 1, QTableWidgetItem("0"))

                min_stock = product.get("min_stock", 0)
                self.inventory_table.setItem(row, 2, QTableWidgetItem(str(min_stock)))

                status = "❌ نافد"
                status_item = QTableWidgetItem(status)
                status_item.setForeground(QColor(255, 0, 0))
                self.inventory_table.setItem(row, 3, status_item)

                self.inventory_table.setItem(row, 4, QTableWidgetItem("0.00"))

                # زر إضافة مخزون
                actions_widget = QWidget()
                actions_widget.setStyleSheet(f"background-color: transparent;")
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)

                add_stock_btn = QPushButton("➕")
                add_stock_btn.setFixedSize(32, 28)
                add_stock_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {Colors.SUCCESS};
                        color: {Colors.TEXT_PRIMARY};
                        border: none;
                        border-radius: 6px;
                        font-size: 14px;
                    }}
                    QPushButton:hover {{
                        background-color: {Colors.SUCCESS_DARK};
                    }}
                """)
                add_stock_btn.clicked.connect(lambda _, p=product: self._add_stock_for_product(p))
                actions_layout.addWidget(add_stock_btn)

                self.inventory_table.setCellWidget(row, 5, actions_widget)

            self.out_of_stock_label.setText(f"❌ نافد: {len(products)}")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض المنتجات: {str(e)}")

    def _show_full_inventory(self):
        """عرض تقرير المخزون الكامل"""
        try:
            result = self.inventory_controller.get_stock_report()
            summary = result.get("summary", {})
            products = result.get("all_products", [])

            self.inventory_table.setRowCount(len(products))

            for row, product in enumerate(products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(product.get("name", "")))
                stock = product.get("current_stock", 0)
                self.inventory_table.setItem(row, 1, QTableWidgetItem(str(stock)))

                min_stock = product.get("min_stock", 0)
                self.inventory_table.setItem(row, 2, QTableWidgetItem(str(min_stock)))

                if stock <= 0:
                    status = "❌ نافد"
                    color = QColor(255, 0, 0)
                elif stock <= min_stock:
                    status = "⚠️ منخفض"
                    color = QColor(255, 165, 0)
                else:
                    status = "✅ جيد"
                    color = QColor(0, 200, 0)

                status_item = QTableWidgetItem(status)
                status_item.setForeground(color)
                self.inventory_table.setItem(row, 3, status_item)

                value = stock * product.get("average_cost", 0)
                self.inventory_table.setItem(row, 4, QTableWidgetItem(f"{value:.2f}"))

                # زر إضافة مخزون
                actions_widget = QWidget()
                actions_widget.setStyleSheet(f"background-color: transparent;")
                actions_layout = QHBoxLayout(actions_widget)
                actions_layout.setContentsMargins(2, 2, 2, 2)

                add_stock_btn = QPushButton("➕")
                add_stock_btn.setFixedSize(32, 28)
                add_stock_btn.setStyleSheet(f"""
                    QPushButton {{
                        background-color: {Colors.SUCCESS};
                        color: {Colors.TEXT_PRIMARY};
                        border: none;
                        border-radius: 6px;
                        font-size: 14px;
                    }}
                    QPushButton:hover {{
                        background-color: {Colors.SUCCESS_DARK};
                    }}
                """)
                add_stock_btn.clicked.connect(lambda _, p=product: self._add_stock_for_product(p))
                actions_layout.addWidget(add_stock_btn)

                self.inventory_table.setCellWidget(row, 5, actions_widget)

            self.stock_value_label.setText(f"💰 قيمة المخزون: {summary.get('total_value', 0):.2f}")
            self.low_stock_label.setText(f"⚠️ منخفض: {summary.get('low_stock_count', 0)}")
            self.out_of_stock_label.setText(f"❌ نافد: {summary.get('out_of_stock_count', 0)}")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض التقرير: {str(e)}")

    # ================== إضافة المخزون (نسخة مستقلة ومصححة) ==================

    def _add_stock(self):
        """فتح نافذة إضافة مخزون"""

        # ====== عرض نافذة التقدم ======
        progress = QProgressDialog("جاري تحميل المنتجات...", None, 0, 0, self)
        progress.setWindowTitle("Swift POS")
        progress.setWindowModality(Qt.WindowModality.WindowModal)
        progress.setCancelButton(None)
        progress.setStyleSheet(f"""
            QProgressDialog {{
                background-color: {Colors.BG_CARD};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
            }}
            QProgressDialog QLabel {{
                color: {Colors.TEXT_PRIMARY};
                font-size: 14px;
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

        # ====== استخدام QTimer لتأخير التحميل قليلاً (لإعطاء وقت للنافذة للظهور) ======
        QTimer.singleShot(100, lambda: self._load_products_for_stock(progress))

    def _load_products_for_stock(self, progress):
        """تحميل المنتجات في الخيط الرئيسي مع تحديث الواجهة"""
        try:
            # جلب المنتجات باستخدام ProductController (في الخيط الرئيسي)
            result = self.product_controller.get_all_products(page=1, page_size=500, active_only=True)

            if result.get("success"):
                products = result.get("products", [])
                progress.close()
                self._open_add_stock_dialog(products)
            else:
                progress.close()
                QMessageBox.critical(self, "خطأ", f"فشل تحميل المنتجات: {result.get('message', '')}")

        except Exception as e:
            progress.close()
            QMessageBox.critical(self, "خطأ", f"حدث خطأ أثناء تحميل المنتجات: {str(e)}")

    def _open_add_stock_dialog(self, products):
        """فتح نافذة إضافة المخزون مع حقل بحث عن المنتج"""

        # ====== نافذة إضافة المخزون ======
        dialog = QDialog(self)
        dialog.setWindowTitle("إضافة مخزون")
        dialog.setFixedSize(450, 350)
        dialog.setStyleSheet(f"""
            QWidget {{
                background-color: {Colors.BG_DARK};
            }}
        """)

        layout = QVBoxLayout(dialog)
        layout.setSpacing(15)

        # ====== حقل البحث عن المنتج ======
        search_label = QLabel("🔍 بحث عن المنتج:")
        search_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 14px; font-weight: bold;")
        layout.addWidget(search_label)

        self.search_product_edit = QLineEdit()
        self.search_product_edit.setPlaceholderText("اكتب اسم المنتج أو امسح الباركود...")
        self.search_product_edit.setStyleSheet(Styles.SEARCH)
        self.search_product_edit.textChanged.connect(lambda text: self._filter_products_for_stock(text, dialog))
        self.search_product_edit.returnPressed.connect(lambda: self._select_first_product_for_stock(dialog))
        layout.addWidget(self.search_product_edit)

        # ====== قائمة المنتجات المقترحة (QListWidget) ======
        from PyQt6.QtWidgets import QListWidget
        self.products_list = QListWidget()
        self.products_list.setStyleSheet(f"""
            QListWidget {{
                background-color: {Colors.BG_CARD};
                color: {Colors.TEXT_PRIMARY};
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                padding: 5px;
                max-height: 150px;
            }}
            QListWidget::item {{
                padding: 8px 12px;
                border-radius: 4px;
            }}
            QListWidget::item:hover {{
                background-color: {Colors.BG_CARD_HOVER};
            }}
            QListWidget::item:selected {{
                background-color: {Colors.ACCENT};
                color: {Colors.TEXT_PRIMARY};
            }}
        """)
        self.products_list.itemClicked.connect(lambda item: self._select_product_from_list(item, dialog))
        self.products_list.setVisible(False)
        layout.addWidget(self.products_list)

        # ====== تخزين المنتج المختار ======
        self.selected_product_id = None
        self.selected_product_name = ""

        # ====== نموذج إدخال الكمية والسعر ======
        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(15)

        label_style = f"color: {Colors.TEXT_PRIMARY}; font-size: 14px; font-weight: bold;"

        # المنتج المختار (للقراءة فقط)
        self.selected_product_label = QLabel("لم يتم اختيار منتج")
        self.selected_product_label.setStyleSheet(f"""
            color: {Colors.TEXT_SECONDARY};
            font-size: 14px;
            padding: 8px;
            background-color: {Colors.BG_HEADER};
            border-radius: 6px;
        """)
        form.addRow("المنتج المختار:", self.selected_product_label)

        # الكمية
        qty_spin = QDoubleSpinBox()
        qty_spin.setRange(0.01, 99999)
        qty_spin.setValue(1.0)
        qty_spin.setStyleSheet(Styles.INPUT)
        self.qty_spin = qty_spin

        qty_label = QLabel("الكمية:")
        qty_label.setStyleSheet(label_style)
        form.addRow(qty_label, qty_spin)

        # الوحدة
        unit_combo = QComboBox()
        unit_combo.addItems(["قطعة", "صندوق", "كيلو", "لتر", "متر"])
        unit_combo.setStyleSheet(Styles.INPUT)
        self.unit_combo = unit_combo

        unit_label = QLabel("الوحدة:")
        unit_label.setStyleSheet(label_style)
        form.addRow(unit_label, unit_combo)

        # التكلفة
        cost_spin = QDoubleSpinBox()
        cost_spin.setRange(0, 999999)
        cost_spin.setValue(0)
        cost_spin.setStyleSheet(Styles.INPUT)
        cost_spin.setPrefix("د.ع ")
        self.cost_spin = cost_spin

        cost_label = QLabel("سعر الشراء:")
        cost_label.setStyleSheet(label_style)
        form.addRow(cost_label, cost_spin)

        layout.addLayout(form)

        # ====== أزرار ======
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btn_box.accepted.connect(lambda: self._execute_add_stock_from_dialog(
            dialog,
            self.selected_product_id,
            self.qty_spin.value(),
            self.unit_combo.currentText(),
            self.cost_spin.value()
        ))
        btn_box.rejected.connect(dialog.reject)

        ok_btn = btn_box.button(QDialogButtonBox.StandardButton.Ok)
        ok_btn.setText("إضافة")
        ok_btn.setStyleSheet(Styles.BUTTON_SUCCESS)
        ok_btn.setEnabled(False)  # معطل حتى يتم اختيار منتج

        cancel_btn = btn_box.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setText("إلغاء")
        cancel_btn.setStyleSheet(Styles.BUTTON_DANGER)

        layout.addWidget(btn_box)

        # تخزين المراجع للاستخدام في دوال أخرى
        self._stock_dialog = dialog
        self._stock_ok_btn = ok_btn
        self._stock_products = products

        dialog.exec()

    def _filter_products_for_stock(self, text: str, dialog):
        """تصفية المنتجات بناءً على نص البحث"""
        if not text or len(text.strip()) < 1:
            self.products_list.setVisible(False)
            self.products_list.clear()
            return

        search_text = text.strip().lower()
        matched = []

        for p in self._stock_products:
            name = p.get("name", "").lower()
            barcode = p.get("barcode", "").lower()
            if search_text in name or search_text in barcode:
                matched.append(p)

        if matched:
            self.products_list.clear()
            for p in matched[:10]:  # عرض أول 10 نتائج فقط
                display = f"{p['name']} (الباركود: {p['barcode']})"
                self.products_list.addItem(display)
                # تخزين معرف المنتج مع العنصر
                item = self.products_list.item(self.products_list.count() - 1)
                item.setData(Qt.ItemDataRole.UserRole, p['id'])
            self.products_list.setVisible(True)

            # إذا كان هناك تطابق واحد فقط، نختاره تلقائياً
            if len(matched) == 1:
                self._select_product_for_stock(matched[0]['id'], matched[0]['name'], dialog)
        else:
            self.products_list.setVisible(False)
            self.products_list.clear()
            # إعادة تعيين المنتج المختار
            self.selected_product_id = None
            self.selected_product_name = ""
            self.selected_product_label.setText("لم يتم العثور على منتج")
            self.selected_product_label.setStyleSheet(f"""
                color: {Colors.DANGER};
                font-size: 14px;
                padding: 8px;
                background-color: {Colors.BG_HEADER};
                border-radius: 6px;
            """)
            self._stock_ok_btn.setEnabled(False)

    def _select_product_from_list(self, item, dialog):
        """اختيار منتج من القائمة"""
        product_id = item.data(Qt.ItemDataRole.UserRole)
        product_name = item.text().split(" (الباركود:")[0]
        self._select_product_for_stock(product_id, product_name, dialog)
        self.products_list.setVisible(False)

    def _select_first_product_for_stock(self, dialog):
        """اختيار أول منتج في القائمة عند الضغط Enter"""
        if self.products_list.count() > 0:
            item = self.products_list.item(0)
            self._select_product_from_list(item, dialog)

    def _select_product_for_stock(self, product_id: int, product_name: str, dialog):
        """تحديد منتج لإضافة المخزون له"""
        self.selected_product_id = product_id
        self.selected_product_name = product_name
        self.selected_product_label.setText(f"✅ {product_name}")
        self.selected_product_label.setStyleSheet(f"""
            color: {Colors.SUCCESS};
            font-size: 14px;
            font-weight: bold;
            padding: 8px;
            background-color: {Colors.BG_HEADER};
            border-radius: 6px;
        """)
        self._stock_ok_btn.setEnabled(True)
        self.search_product_edit.clear()
        self.products_list.setVisible(False)
        self.qty_spin.setFocus()

    def _execute_add_stock_from_dialog(self, dialog, product_id, quantity, unit, cost):
        """تنفيذ إضافة المخزون من النافذة المعدلة"""
        if not product_id:
            QMessageBox.warning(dialog, "تنبيه", "الرجاء اختيار منتج")
            return

        if quantity <= 0:
            QMessageBox.warning(dialog, "تنبيه", "الكمية يجب أن تكون أكبر من صفر")
            return

        result = self.inventory_controller.add_stock(
            product_id=product_id,
            quantity=quantity,
            unit_name=unit,
            purchase_cost=cost
        )

        if result["success"]:
            QMessageBox.information(dialog, "نجاح", "تم إضافة المخزون بنجاح")
            dialog.accept()
            self._refresh_products()
        else:
            QMessageBox.critical(dialog, "خطأ", result["message"])

    def _execute_add_stock(self, dialog, product_id, quantity, unit, cost):
        """تنفيذ إضافة المخزون"""
        if not product_id:
            QMessageBox.warning(dialog, "تنبيه", "الرجاء اختيار منتج")
            return

        if quantity <= 0:
            QMessageBox.warning(dialog, "تنبيه", "الكمية يجب أن تكون أكبر من صفر")
            return

        result = self.inventory_controller.add_stock(
            product_id=product_id,
            quantity=quantity,
            unit_name=unit,
            purchase_cost=cost
        )

        if result["success"]:
            QMessageBox.information(dialog, "نجاح", "تم إضافة المخزون بنجاح")
            dialog.accept()
            self._refresh_products()
        else:
            QMessageBox.critical(dialog, "خطأ", result["message"])

    def _add_stock_for_product(self, product):
        """إضافة مخزون لمنتج محدد (من جدول المخزون)"""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"إضافة مخزون - {product.get('name', '')}")
        dialog.setFixedSize(350, 200)
        dialog.setStyleSheet(f"""
            QWidget {{
                background-color: {Colors.BG_DARK};
            }}
        """)

        layout = QVBoxLayout(dialog)

        form = QFormLayout()
        form.setVerticalSpacing(10)
        form.setHorizontalSpacing(15)

        label_style = f"color: {Colors.TEXT_PRIMARY}; font-size: 14px; font-weight: bold;"

        # الكمية
        qty_spin = QDoubleSpinBox()
        qty_spin.setRange(0.01, 99999)
        qty_spin.setValue(1.0)
        qty_spin.setStyleSheet(Styles.INPUT)

        qty_label = QLabel("الكمية:")
        qty_label.setStyleSheet(label_style)
        form.addRow(qty_label, qty_spin)

        # الوحدة
        unit_combo = QComboBox()
        unit_combo.addItems(["قطعة", "صندوق", "كيلو", "لتر", "متر"])
        unit_combo.setStyleSheet(Styles.INPUT)

        unit_label = QLabel("الوحدة:")
        unit_label.setStyleSheet(label_style)
        form.addRow(unit_label, unit_combo)

        # التكلفة
        cost_spin = QDoubleSpinBox()
        cost_spin.setRange(0, 999999)
        cost_spin.setValue(0)
        cost_spin.setStyleSheet(Styles.INPUT)
        cost_spin.setPrefix("د.ع ")

        cost_label = QLabel("سعر الشراء:")
        cost_label.setStyleSheet(label_style)
        form.addRow(cost_label, cost_spin)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btn_box.accepted.connect(lambda: self._execute_add_stock(
            dialog,
            product.get("id"),
            qty_spin.value(),
            unit_combo.currentText(),
            cost_spin.value()
        ))
        btn_box.rejected.connect(dialog.reject)

        ok_btn = btn_box.button(QDialogButtonBox.StandardButton.Ok)
        ok_btn.setText("إضافة")
        ok_btn.setStyleSheet(Styles.BUTTON_SUCCESS)

        cancel_btn = btn_box.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setText("إلغاء")
        cancel_btn.setStyleSheet(Styles.BUTTON_DANGER)

        layout.addWidget(btn_box)

        dialog.exec()

    # ================== دوال تبويب حركات المخزون ==================

    def _refresh_movements(self):
        """تحديث جدول حركات المخزون"""
        try:
            movement_type = self.movement_type_filter.currentText()
            if movement_type == "الكل":
                movement_type = None

            result = self.inventory_controller.get_all_movements(
                limit=self.movement_limit.value(),
                movement_type=movement_type
            )

            if not result.get("success"):
                QMessageBox.warning(self, "تنبيه", result.get("message", "فشل في جلب الحركات"))
                return

            movements = result.get("movements", [])

            self.movements_table.setRowCount(len(movements))

            for row, move in enumerate(movements):
                timestamp = move.get("timestamp", "")
                if timestamp:
                    try:
                        dt = datetime.fromisoformat(timestamp)
                        timestamp = dt.strftime("%Y-%m-%d %H:%M")
                    except:
                        pass
                self.movements_table.setItem(row, 0, QTableWidgetItem(timestamp))

                self.movements_table.setItem(row, 1, QTableWidgetItem(
                    move.get("product_name", f"ID: {move.get('product_id', '')}")))

                move_type = move.get("movement_type", "")
                type_map = {
                    "purchase": "🟢 شراء",
                    "sale": "🔴 بيع",
                    "return": "🟡 إرجاع",
                    "manual_adjustment": "🔵 تعديل يدوي"
                }
                self.movements_table.setItem(row, 2, QTableWidgetItem(type_map.get(move_type, move_type)))

                qty = move.get("quantity", 0)
                qty_item = QTableWidgetItem(f"{qty:.2f}")
                if qty > 0:
                    qty_item.setForeground(QColor(0, 200, 0))
                else:
                    qty_item.setForeground(QColor(255, 0, 0))
                qty_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.movements_table.setItem(row, 3, qty_item)

                cost = move.get("cost", 0)
                cost_item = QTableWidgetItem(f"{cost:.2f}")
                cost_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.movements_table.setItem(row, 4, cost_item)

                notes = move.get("notes", "")
                if len(notes) > 30:
                    notes = notes[:30] + "..."
                self.movements_table.setItem(row, 5, QTableWidgetItem(notes))

            self.status_label.setText(f"✅ تم تحميل {len(movements)} حركة")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحديث الحركات: {str(e)}")

    # ================== دوال التنقل ==================

    def _on_back(self):
        """العودة إلى لوحة التحكم"""
        self.back_to_dashboard.emit()

    def closeEvent(self, event):
        """معالج إغلاق النافذة"""
        event.accept()


# ================== نافذة إضافة/تعديل منتج ==================

class ProductDialog(QDialog):
    """نافذة إضافة/تعديل منتج - Dark Mode"""

    def __init__(self, parent=None, product_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)

        self.product_data = product_data
        self.is_edit = product_data is not None

        self.setWindowTitle("تعديل منتج" if self.is_edit else "إضافة منتج جديد")
        self.setFixedSize(500, 600)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        # ====== تطبيق Dark Mode ======
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {Colors.BG_DARKER};
            }}
            QLabel {{
                color: {Colors.TEXT_PRIMARY};
            }}
            QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
                background-color: {Colors.INPUT_BG};
                color: {Colors.INPUT_TEXT};
                border: 1px solid {Colors.INPUT_BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 14px;
            }}
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus,
            QSpinBox:focus, QDoubleSpinBox:focus {{
                border-color: {Colors.INPUT_FOCUS_BORDER};
            }}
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
            QGroupBox {{
                font-weight: bold;
                border: 1px solid {Colors.BORDER};
                border-radius: 8px;
                margin-top: 12px;
                padding: 10px 5px 5px 5px;
                color: {Colors.TEXT_PRIMARY};
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 8px 0 8px;
                background-color: {Colors.BG_DARKER};
            }}
        """)

        self._init_ui()

    def _init_ui(self):
        """تهيئة واجهة النافذة"""
        layout = QVBoxLayout(self)
        layout.setSpacing(15)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(f"background-color: {Colors.BG_DARKER}; border: none;")

        content = QWidget()
        content.setStyleSheet(f"background-color: {Colors.BG_DARKER};")
        form = QFormLayout(content)
        form.setVerticalSpacing(12)
        form.setHorizontalSpacing(15)

        # الاسم
        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("اسم المنتج")
        if self.is_edit:
            self.name_edit.setText(self.product_data.get("name", ""))
        form.addRow("اسم المنتج:", self.name_edit)

        # التصنيف
        self.category_edit = QComboBox()
        self.category_edit.setEditable(True)
        self.category_edit.addItems(["مواد غذائية", "مشروبات", "خضروات", "فواكه", "لحوم", "منظفات", "ألعاب", "سجاد"])
        if self.is_edit:
            category = self.product_data.get("category", "")
            idx = self.category_edit.findText(category)
            if idx >= 0:
                self.category_edit.setCurrentIndex(idx)
            else:
                self.category_edit.setEditText(category)
        form.addRow("التصنيف:", self.category_edit)

        # الباركود
        barcode_layout = QHBoxLayout()
        self.barcode_edit = QLineEdit()
        self.barcode_edit.setPlaceholderText("باركود المنتج")
        if self.is_edit:
            self.barcode_edit.setText(self.product_data.get("barcode", ""))
        barcode_layout.addWidget(self.barcode_edit)

        generate_barcode_btn = QPushButton("توليد")
        generate_barcode_btn.setFixedWidth(60)
        generate_barcode_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.ACCENT};
                color: {Colors.TEXT_PRIMARY};
                border: none;
                padding: 8px 12px;
                border-radius: 6px;
            }}
            QPushButton:hover {{
                background-color: {Colors.ACCENT_DARK};
            }}
        """)
        generate_barcode_btn.clicked.connect(self._generate_barcode)
        barcode_layout.addWidget(generate_barcode_btn)

        form.addRow("الباركود:", barcode_layout)

        # الوحدة الأساسية
        self.base_unit_combo = QComboBox()
        self.base_unit_combo.addItems(["قطعة", "جرام", "لتر", "متر"])
        if self.is_edit:
            unit = self.product_data.get("base_unit", "قطعة")
            idx = self.base_unit_combo.findText(unit)
            if idx >= 0:
                self.base_unit_combo.setCurrentIndex(idx)
        form.addRow("الوحدة الأساسية:", self.base_unit_combo)

        # منتج صندوق/جملة
        self.is_pack_check = QCheckBox("هذا المنتج يُشترى على شكل صندوق/كرتون")
        self.is_pack_check.setChecked(self.is_edit and self.product_data.get("is_pack_item", False))
        self.is_pack_check.toggled.connect(self._on_pack_toggled)
        form.addRow("", self.is_pack_check)

        # عدد القطع داخل الصندوق
        self.pack_size_spin = QSpinBox()
        self.pack_size_spin.setRange(1, 999)
        self.pack_size_spin.setValue(self.is_edit and self.product_data.get("pack_size", 1) or 1)
        self.pack_size_spin.setEnabled(self.is_edit and self.product_data.get("is_pack_item", False))
        form.addRow("عدد القطع داخل الصندوق:", self.pack_size_spin)

        # سعر الشراء
        self.purchase_cost_edit = QDoubleSpinBox()
        self.purchase_cost_edit.setRange(0, 9999999)
        self.purchase_cost_edit.setPrefix("د.ع ")
        if self.is_edit:
            self.purchase_cost_edit.setValue(self.product_data.get("purchase_cost", 0))
        form.addRow("سعر شراء القطعة:", self.purchase_cost_edit)

        # سعر الشراء للصندوق
        self.pack_cost_edit = QDoubleSpinBox()
        self.pack_cost_edit.setRange(0, 9999999)
        self.pack_cost_edit.setPrefix("د.ع ")
        self.pack_cost_edit.setEnabled(self.is_edit and self.product_data.get("is_pack_item", False))
        if self.is_edit and self.product_data.get("is_pack_item", False):
            self.pack_cost_edit.setValue(self.product_data.get("pack_cost", 0))
        form.addRow("سعر شراء الصندوق:", self.pack_cost_edit)

        # سعر بيع المفرد
        self.sell_price_unit_edit = QDoubleSpinBox()
        self.sell_price_unit_edit.setRange(0, 9999999)
        self.sell_price_unit_edit.setPrefix("د.ع ")
        if self.is_edit:
            self.sell_price_unit_edit.setValue(self.product_data.get("sell_price_unit", 0))
        form.addRow("سعر بيع المفرد:", self.sell_price_unit_edit)

        # سعر بيع الجملة
        self.sell_price_pack_edit = QDoubleSpinBox()
        self.sell_price_pack_edit.setRange(0, 9999999)
        self.sell_price_pack_edit.setPrefix("د.ع ")
        self.sell_price_pack_edit.setEnabled(self.is_edit and self.product_data.get("is_pack_item", False))
        if self.is_edit and self.product_data.get("is_pack_item", False):
            self.sell_price_pack_edit.setValue(self.product_data.get("sell_price_pack", 0))
        form.addRow("سعر بيع الجملة (الصندوق):", self.sell_price_pack_edit)

        # الحد الأدنى للمخزون
        self.min_stock_edit = QDoubleSpinBox()
        self.min_stock_edit.setRange(0, 99999)
        if self.is_edit:
            self.min_stock_edit.setValue(self.product_data.get("min_stock", 0))
        form.addRow("الحد الأدنى للمخزون:", self.min_stock_edit)

        # المورد
        self.supplier_edit = QLineEdit()
        self.supplier_edit.setPlaceholderText("اسم المورد (اختياري)")
        if self.is_edit:
            self.supplier_edit.setText(self.product_data.get("supplier", ""))
        form.addRow("المورد:", self.supplier_edit)

        # الوصف
        self.description_edit = QTextEdit()
        self.description_edit.setMaximumHeight(60)
        self.description_edit.setPlaceholderText("وصف المنتج (اختياري)")
        self.description_edit.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Colors.INPUT_BG};
                color: {Colors.INPUT_TEXT};
                border: 1px solid {Colors.INPUT_BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 14px;
            }}
            QTextEdit:focus {{
                border-color: {Colors.INPUT_FOCUS_BORDER};
            }}
        """)
        if self.is_edit:
            self.description_edit.setText(self.product_data.get("description", ""))
        form.addRow("الوصف:", self.description_edit)

        # الملاحظات
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(60)
        self.notes_edit.setPlaceholderText("ملاحظات إضافية (اختياري)")
        self.notes_edit.setStyleSheet(f"""
            QTextEdit {{
                background-color: {Colors.INPUT_BG};
                color: {Colors.INPUT_TEXT};
                border: 1px solid {Colors.INPUT_BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 14px;
            }}
            QTextEdit:focus {{
                border-color: {Colors.INPUT_FOCUS_BORDER};
            }}
        """)
        if self.is_edit:
            self.notes_edit.setText(self.product_data.get("notes", ""))
        form.addRow("ملاحظات:", self.notes_edit)

        scroll.setWidget(content)
        layout.addWidget(scroll)

        # أزرار
        btn_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        btn_box.accepted.connect(self._validate_and_accept)
        btn_box.rejected.connect(self.reject)

        ok_btn = btn_box.button(QDialogButtonBox.StandardButton.Ok)
        ok_btn.setText("حفظ" if self.is_edit else "إضافة")
        ok_btn.setStyleSheet(Styles.BUTTON_SUCCESS)

        cancel_btn = btn_box.button(QDialogButtonBox.StandardButton.Cancel)
        cancel_btn.setText("إلغاء")
        cancel_btn.setStyleSheet(Styles.BUTTON_DANGER)

        layout.addWidget(btn_box)

        self.name_edit.setFocus()

    def _on_pack_toggled(self, checked: bool):
        """معالج تبديل حالة المنتج الجملة"""
        self.pack_size_spin.setEnabled(checked)
        self.pack_cost_edit.setEnabled(checked)
        self.sell_price_pack_edit.setEnabled(checked)

    def _generate_barcode(self):
        """توليد باركود عشوائي"""
        import random
        import time
        timestamp = str(int(time.time() * 1000))[-8:]
        random_part = str(random.randint(100, 999))
        barcode = timestamp + random_part
        self.barcode_edit.setText(barcode)

    def _validate_and_accept(self):
        """التحقق من صحة البيانات ثم إغلاق النافذة"""
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "تنبيه", "الرجاء إدخال اسم المنتج")
            self.name_edit.setFocus()
            return

        barcode = self.barcode_edit.text().strip()
        if not barcode:
            QMessageBox.warning(self, "تنبيه", "الرجاء إدخال الباركود أو توليده")
            self.barcode_edit.setFocus()
            return

        if self.sell_price_unit_edit.value() <= 0:
            QMessageBox.warning(self, "تنبيه", "الرجاء إدخال سعر بيع")
            self.sell_price_unit_edit.setFocus()
            return

        self.accept()

    def get_data(self) -> Dict[str, Any]:
        """جلب البيانات المدخلة"""
        is_pack = self.is_pack_check.isChecked()
        return {
            "name": self.name_edit.text().strip(),
            "category": self.category_edit.currentText(),
            "barcode": self.barcode_edit.text().strip(),
            "description": self.description_edit.toPlainText().strip(),
            "base_unit": self.base_unit_combo.currentText(),
            "pack_size": self.pack_size_spin.value() if is_pack else 1,
            "is_pack_item": is_pack,
            "purchase_cost": self.purchase_cost_edit.value(),
            "pack_cost": self.pack_cost_edit.value() if is_pack else None,
            "sell_price_unit": self.sell_price_unit_edit.value(),
            "sell_price_pack": self.sell_price_pack_edit.value() if is_pack else None,
            "min_stock": self.min_stock_edit.value(),
            "supplier": self.supplier_edit.text().strip(),
            "notes": self.notes_edit.toPlainText().strip(),
            "is_active": True
        }