import sys
import os
from typing import Optional, Dict, Any, List
from datetime import datetime, timedelta

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QTabWidget, QGroupBox,
    QGridLayout, QComboBox, QDateEdit, QSpinBox, QCheckBox,
    QTextEdit, QSplitter, QScrollArea, QSpacerItem, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal, QDate
from PyQt6.QtGui import QIcon, QFont, QColor

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.presentation.controllers.report_controller import ReportController
from src.presentation.controllers.product_controller import ProductController
from src.infrastructure.db.database_connection import DatabaseManager
from src.presentation.styles import Styles, Colors


class ReportsWindow(QWidget):
    """
    نافذة التقارير والإحصائيات المتقدمة - Dark Mode
    """

    back_to_dashboard = pyqtSignal()

    def __init__(self, user_id: int, username: str, user_role: str):
        super().__init__()

        self.user_id = user_id
        self.username = username
        self.user_role = user_role

        self.report_controller = ReportController(user_id)
        self.product_controller = ProductController(user_id)

        self.setWindowTitle("Swift POS - التقارير المتقدمة")
        self.setMinimumSize(1200, 700)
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

        # إنشاء التبويبات
        self.tab_sales = self._create_sales_tab()
        self.tab_products = self._create_products_tab()
        self.tab_inventory = self._create_inventory_tab()
        self.tab_profit = self._create_profit_tab()
        self.tab_customers = self._create_customers_tab()
        self.tab_audit = self._create_audit_tab()

        self.tab_widget.addTab(self.tab_sales, "📊 المبيعات")
        self.tab_widget.addTab(self.tab_products, "📦 المنتجات")
        self.tab_widget.addTab(self.tab_inventory, "📦 المخزون")
        self.tab_widget.addTab(self.tab_profit, "💰 الأرباح")
        self.tab_widget.addTab(self.tab_customers, "👥 العملاء")
        self.tab_widget.addTab(self.tab_audit, "📋 سجل العمليات")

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

        title_label = QLabel("📊 التقارير المتقدمة")
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)

        layout.addStretch()

        user_label = QLabel(f"👤 {self.username}")
        user_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 14px; margin: 0 10px;")
        layout.addWidget(user_label)

        parent_layout.addWidget(header_frame)

    def _create_sales_tab(self) -> QWidget:
        """تبويب تقارير المبيعات"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # منطقة الفلترة
        filter_group = QGroupBox("🔍 فلترة التقرير")
        filter_group.setStyleSheet(Styles.GROUPBOX)
        filter_layout = QGridLayout(filter_group)
        filter_layout.setVerticalSpacing(10)
        filter_layout.setHorizontalSpacing(10)

        row = 0
        filter_layout.addWidget(QLabel("نوع التقرير:"), row, 0)
        self.sales_report_type = QComboBox()
        self.sales_report_type.addItems(["يومي", "أسبوعي", "شهري", "فترة مخصصة"])
        self.sales_report_type.setStyleSheet(Styles.INPUT)
        self.sales_report_type.currentTextChanged.connect(self._on_sales_type_changed)
        filter_layout.addWidget(self.sales_report_type, row, 1)

        filter_layout.addWidget(QLabel("التاريخ من:"), row, 2)
        self.sales_from_date = QDateEdit()
        self.sales_from_date.setDate(QDate.currentDate())
        self.sales_from_date.setCalendarPopup(True)
        self.sales_from_date.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.sales_from_date, row, 3)

        filter_layout.addWidget(QLabel("التاريخ إلى:"), row, 4)
        self.sales_to_date = QDateEdit()
        self.sales_to_date.setDate(QDate.currentDate())
        self.sales_to_date.setCalendarPopup(True)
        self.sales_to_date.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.sales_to_date, row, 5)

        row += 1
        generate_btn = QPushButton("📊 توليد التقرير")
        generate_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        generate_btn.clicked.connect(self._generate_sales_report)
        filter_layout.addWidget(generate_btn, row, 0, 1, 6)

        layout.addWidget(filter_group)

        # منطقة العرض
        report_group = QGroupBox("📊 نتائج التقرير")
        report_group.setStyleSheet(Styles.GROUPBOX)
        report_layout = QVBoxLayout(report_group)

        # ملخص
        self.sales_summary_label = QLabel("")
        self.sales_summary_label.setStyleSheet(f"""
            font-size: 14px; 
            padding: 10px; 
            background-color: {Colors.BG_HEADER}; 
            border-radius: 8px;
            color: {Colors.TEXT_PRIMARY};
        """)
        report_layout.addWidget(self.sales_summary_label)

        # جدول النتائج
        self.sales_table = QTableWidget()
        self.sales_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.sales_table.verticalHeader().setDefaultSectionSize(45)
        self.sales_table.setColumnCount(4)
        self.sales_table.setHorizontalHeaderLabels(["التاريخ", "عدد الفواتير", "المبيعات", "الربح"])
        self.sales_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.sales_table.verticalHeader().setVisible(False)
        self.sales_table.setAlternatingRowColors(True)
        report_layout.addWidget(self.sales_table)

        layout.addWidget(report_group)

        return tab

    def _create_products_tab(self) -> QWidget:
        """تبويب تقارير المنتجات"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # منطقة الفلترة
        filter_group = QGroupBox("🔍 فلترة التقرير")
        filter_group.setStyleSheet(Styles.GROUPBOX)
        filter_layout = QGridLayout(filter_group)
        filter_layout.setVerticalSpacing(10)
        filter_layout.setHorizontalSpacing(10)

        row = 0
        filter_layout.addWidget(QLabel("نوع التقرير:"), row, 0)
        self.products_report_type = QComboBox()
        self.products_report_type.addItems(["أفضل المنتجات مبيعاً", "مبيعات المنتجات", "المنتجات الأقل مبيعاً"])
        self.products_report_type.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.products_report_type, row, 1)

        filter_layout.addWidget(QLabel("عدد النتائج:"), row, 2)
        self.products_limit = QSpinBox()
        self.products_limit.setRange(5, 100)
        self.products_limit.setValue(10)
        self.products_limit.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.products_limit, row, 3)

        row += 1
        generate_btn = QPushButton("📊 توليد التقرير")
        generate_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        generate_btn.clicked.connect(self._generate_products_report)
        filter_layout.addWidget(generate_btn, row, 0, 1, 4)

        layout.addWidget(filter_group)

        # منطقة العرض
        report_group = QGroupBox("📊 نتائج التقرير")
        report_group.setStyleSheet(Styles.GROUPBOX)
        report_layout = QVBoxLayout(report_group)

        # ملخص
        self.products_summary_label = QLabel("")
        self.products_summary_label.setStyleSheet(f"""
            font-size: 14px; 
            padding: 10px; 
            background-color: {Colors.BG_HEADER}; 
            border-radius: 8px;
            color: {Colors.TEXT_PRIMARY};
        """)
        report_layout.addWidget(self.products_summary_label)

        # جدول النتائج
        self.products_table = QTableWidget()
        self.products_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.products_table.verticalHeader().setDefaultSectionSize(45)
        self.products_table.setColumnCount(5)
        self.products_table.setHorizontalHeaderLabels(["المنتج", "الكمية المباعة", "الإيراد", "الربح", "عدد الفواتير"])
        self.products_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.products_table.verticalHeader().setVisible(False)
        self.products_table.setAlternatingRowColors(True)
        report_layout.addWidget(self.products_table)

        layout.addWidget(report_group)

        return tab

    def _create_inventory_tab(self) -> QWidget:
        """تبويب تقارير المخزون"""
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

        layout.addLayout(btn_layout)

        # منطقة العرض
        report_group = QGroupBox("📊 نتائج التقرير")
        report_group.setStyleSheet(Styles.GROUPBOX)
        report_layout = QVBoxLayout(report_group)

        # ملخص
        self.inventory_summary_label = QLabel("")
        self.inventory_summary_label.setStyleSheet(f"""
            font-size: 14px; 
            padding: 10px; 
            background-color: {Colors.BG_HEADER}; 
            border-radius: 8px;
            color: {Colors.TEXT_PRIMARY};
        """)
        report_layout.addWidget(self.inventory_summary_label)

        # جدول النتائج
        self.inventory_table = QTableWidget()
        self.inventory_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.inventory_table.verticalHeader().setDefaultSectionSize(45)
        self.inventory_table.setColumnCount(5)
        self.inventory_table.setHorizontalHeaderLabels(["المنتج", "الكمية", "الحد الأدنى", "الحالة", "قيمة المخزون"])
        self.inventory_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.inventory_table.verticalHeader().setVisible(False)
        self.inventory_table.setAlternatingRowColors(True)
        report_layout.addWidget(self.inventory_table)

        layout.addWidget(report_group)

        return tab

    def _create_profit_tab(self) -> QWidget:
        """تبويب تقارير الأرباح"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # فلترة
        filter_group = QGroupBox("🔍 فلترة التقرير")
        filter_group.setStyleSheet(Styles.GROUPBOX)
        filter_layout = QGridLayout(filter_group)
        filter_layout.setVerticalSpacing(10)
        filter_layout.setHorizontalSpacing(10)

        row = 0
        filter_layout.addWidget(QLabel("نوع التقرير:"), row, 0)
        self.profit_report_type = QComboBox()
        self.profit_report_type.addItems(["حسب التصنيف", "حسب المنتج", "ملخص مالي"])
        self.profit_report_type.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.profit_report_type, row, 1)

        filter_layout.addWidget(QLabel("التاريخ من:"), row, 2)
        self.profit_from_date = QDateEdit()
        self.profit_from_date.setDate(QDate.currentDate().addDays(-30))
        self.profit_from_date.setCalendarPopup(True)
        self.profit_from_date.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.profit_from_date, row, 3)

        filter_layout.addWidget(QLabel("التاريخ إلى:"), row, 4)
        self.profit_to_date = QDateEdit()
        self.profit_to_date.setDate(QDate.currentDate())
        self.profit_to_date.setCalendarPopup(True)
        self.profit_to_date.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.profit_to_date, row, 5)

        row += 1
        generate_btn = QPushButton("📊 توليد التقرير")
        generate_btn.setStyleSheet(Styles.BUTTON_PURPLE)
        generate_btn.clicked.connect(self._generate_profit_report)
        filter_layout.addWidget(generate_btn, row, 0, 1, 6)

        layout.addWidget(filter_group)

        # منطقة العرض
        report_group = QGroupBox("📊 نتائج التقرير")
        report_group.setStyleSheet(Styles.GROUPBOX)
        report_layout = QVBoxLayout(report_group)

        # ملخص
        self.profit_summary_label = QLabel("")
        self.profit_summary_label.setStyleSheet(f"""
            font-size: 14px; 
            padding: 10px; 
            background-color: {Colors.BG_HEADER}; 
            border-radius: 8px;
            color: {Colors.TEXT_PRIMARY};
        """)
        report_layout.addWidget(self.profit_summary_label)

        # جدول النتائج
        self.profit_table = QTableWidget()
        self.profit_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.profit_table.verticalHeader().setDefaultSectionSize(45)
        self.profit_table.setColumnCount(4)
        self.profit_table.setHorizontalHeaderLabels(["البند", "الإيراد", "التكلفة", "الربح"])
        self.profit_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.profit_table.verticalHeader().setVisible(False)
        self.profit_table.setAlternatingRowColors(True)
        report_layout.addWidget(self.profit_table)

        layout.addWidget(report_group)

        return tab

    def _create_customers_tab(self) -> QWidget:
        """تبويب تقارير العملاء"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # أزرار التقارير السريعة
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)

        top_customers_btn = QPushButton("🏆 أفضل العملاء")
        top_customers_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {Colors.WARNING};
                color: {Colors.TEXT_PRIMARY};
                border: none;
                padding: 10px 20px;
                border-radius: 8px;
                font-size: 14px;
                font-weight: bold;
            }}
            QPushButton:hover {{
                background-color: {Colors.WARNING_DARK};
            }}
        """)
        top_customers_btn.clicked.connect(self._show_top_customers)
        btn_layout.addWidget(top_customers_btn)

        credit_customers_btn = QPushButton("💰 العملاء ذوي الرصيد")
        credit_customers_btn.setStyleSheet(Styles.BUTTON_INFO)
        credit_customers_btn.clicked.connect(self._show_credit_customers)
        btn_layout.addWidget(credit_customers_btn)

        all_customers_btn = QPushButton("📊 تقرير جميع العملاء")
        all_customers_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        all_customers_btn.clicked.connect(self._show_all_customers)
        btn_layout.addWidget(all_customers_btn)

        layout.addLayout(btn_layout)

        # منطقة العرض
        report_group = QGroupBox("📊 نتائج التقرير")
        report_group.setStyleSheet(Styles.GROUPBOX)
        report_layout = QVBoxLayout(report_group)

        # ملخص
        self.customers_summary_label = QLabel("")
        self.customers_summary_label.setStyleSheet(f"""
            font-size: 14px; 
            padding: 10px; 
            background-color: {Colors.BG_HEADER}; 
            border-radius: 8px;
            color: {Colors.TEXT_PRIMARY};
        """)
        report_layout.addWidget(self.customers_summary_label)

        # جدول النتائج
        self.customers_table = QTableWidget()
        self.customers_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.customers_table.verticalHeader().setDefaultSectionSize(45)
        self.customers_table.setColumnCount(6)
        self.customers_table.setHorizontalHeaderLabels([
            "العميل", "الهاتف", "المشتريات", "المبلغ الإجمالي", "الرصيد", "نقاط الولاء"
        ])
        self.customers_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.customers_table.verticalHeader().setVisible(False)
        self.customers_table.setAlternatingRowColors(True)
        report_layout.addWidget(self.customers_table)

        layout.addWidget(report_group)

        return tab

    def _create_audit_tab(self) -> QWidget:
        """تبويب سجل العمليات"""
        tab = QWidget()
        tab.setStyleSheet(f"background-color: {Colors.BG_DARK};")
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)

        # فلترة
        filter_group = QGroupBox("🔍 فلترة السجل")
        filter_group.setStyleSheet(Styles.GROUPBOX)
        filter_layout = QGridLayout(filter_group)
        filter_layout.setVerticalSpacing(10)
        filter_layout.setHorizontalSpacing(10)

        row = 0
        filter_layout.addWidget(QLabel("التاريخ من:"), row, 0)
        self.audit_from_date = QDateEdit()
        self.audit_from_date.setDate(QDate.currentDate().addDays(-7))
        self.audit_from_date.setCalendarPopup(True)
        self.audit_from_date.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.audit_from_date, row, 1)

        filter_layout.addWidget(QLabel("التاريخ إلى:"), row, 2)
        self.audit_to_date = QDateEdit()
        self.audit_to_date.setDate(QDate.currentDate())
        self.audit_to_date.setCalendarPopup(True)
        self.audit_to_date.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.audit_to_date, row, 3)

        filter_layout.addWidget(QLabel("نوع الإجراء:"), row, 4)
        self.audit_action_combo = QComboBox()
        self.audit_action_combo.addItems(["الكل", "login", "logout", "sale", "return", "add_product", "update_product"])
        self.audit_action_combo.setStyleSheet(Styles.INPUT)
        filter_layout.addWidget(self.audit_action_combo, row, 5)

        row += 1
        generate_btn = QPushButton("📋 عرض السجل")
        generate_btn.setStyleSheet(Styles.BUTTON_INFO)
        generate_btn.clicked.connect(self._generate_audit_report)
        filter_layout.addWidget(generate_btn, row, 0, 1, 6)

        layout.addWidget(filter_group)

        # منطقة العرض
        report_group = QGroupBox("📋 سجل العمليات")
        report_group.setStyleSheet(Styles.GROUPBOX)
        report_layout = QVBoxLayout(report_group)

        # جدول النتائج
        self.audit_table = QTableWidget()
        self.audit_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.audit_table.verticalHeader().setDefaultSectionSize(45)
        self.audit_table.setColumnCount(5)
        self.audit_table.setHorizontalHeaderLabels(["التاريخ", "المستخدم", "الإجراء", "التفاصيل", "IP"])
        self.audit_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.audit_table.verticalHeader().setVisible(False)
        self.audit_table.setAlternatingRowColors(True)
        report_layout.addWidget(self.audit_table)

        layout.addWidget(report_group)

        return tab

    # ================== دوال توليد التقارير ==================

    def _on_sales_type_changed(self, text: str):
        """معالج تغيير نوع تقرير المبيعات"""
        if text == "فترة مخصصة":
            self.sales_from_date.setEnabled(True)
            self.sales_to_date.setEnabled(True)
        else:
            self.sales_from_date.setEnabled(False)
            self.sales_to_date.setEnabled(False)

    def _generate_sales_report(self):
        """توليد تقرير المبيعات"""
        try:
            report_type = self.sales_report_type.currentText()
            from_date = self.sales_from_date.date().toString("yyyy-MM-dd")
            to_date = self.sales_to_date.date().toString("yyyy-MM-dd")

            if report_type == "فترة مخصصة":
                result = self.report_controller.get_sales_report_by_period(from_date, to_date)
            else:
                result = self.report_controller.get_daily_sales_report(from_date)

            if result.get("success"):
                summary = result.get("summary", {})
                details = result.get("details", [])

                summary_text = f"""
                📊 ملخص المبيعات
                الفترة: {from_date} إلى {to_date}
                عدد الفواتير: {summary.get('total_invoices', 0)}
                إجمالي المبيعات: {summary.get('total_sales', 0):.2f}
                إجمالي الربح: {summary.get('total_profit', 0):.2f}
                متوسط الفاتورة: {summary.get('avg_invoice_value', 0):.2f}
                """
                self.sales_summary_label.setText(summary_text)

                self.sales_table.setRowCount(len(details))
                for row, item in enumerate(details):
                    self.sales_table.setItem(row, 0, QTableWidgetItem(item.get("sale_date", "")))
                    self.sales_table.setItem(row, 1, QTableWidgetItem(str(item.get("invoice_count", 0))))
                    self.sales_table.setItem(row, 2, QTableWidgetItem(f"{item.get('total_sales', 0):.2f}"))
                    self.sales_table.setItem(row, 3, QTableWidgetItem(f"{item.get('total_profit', 0):.2f}"))

            else:
                QMessageBox.warning(self, "تنبيه", result.get("message", "فشل في توليد التقرير"))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في توليد التقرير: {str(e)}")

    def _generate_products_report(self):
        """توليد تقرير المنتجات"""
        try:
            report_type = self.products_report_type.currentText()
            limit = self.products_limit.value()

            if report_type == "أفضل المنتجات مبيعاً":
                result = self.report_controller.get_top_products_report(limit)
                products = result.get("top_products", [])
                summary_text = f"🏆 أفضل {len(products)} منتج مبيعاً\nإجمالي الإيرادات: {result.get('total_revenue', 0):.2f}"

                self.products_summary_label.setText(summary_text)
                self.products_table.setRowCount(len(products))
                for row, item in enumerate(products):
                    self.products_table.setItem(row, 0, QTableWidgetItem(item.get("product_name", "")))
                    self.products_table.setItem(row, 1, QTableWidgetItem(str(item.get("total_quantity", 0))))
                    self.products_table.setItem(row, 2, QTableWidgetItem(f"{item.get('total_revenue', 0):.2f}"))
                    self.products_table.setItem(row, 3, QTableWidgetItem(f"{item.get('total_profit', 0):.2f}"))
                    self.products_table.setItem(row, 4, QTableWidgetItem(str(item.get("invoice_count", 0))))

            else:
                result = self.report_controller.get_product_sales_report()
                products = result.get("products", [])
                summary_text = f"📦 إجمالي المنتجات المباعة: {len(products)}\nإجمالي الإيرادات: {result.get('summary', {}).get('total_revenue', 0):.2f}"

                self.products_summary_label.setText(summary_text)
                self.products_table.setRowCount(len(products[:limit]))
                for row, item in enumerate(products[:limit]):
                    self.products_table.setItem(row, 0, QTableWidgetItem(item.get("product_name", "")))
                    self.products_table.setItem(row, 1, QTableWidgetItem(str(item.get("total_quantity", 0))))
                    self.products_table.setItem(row, 2, QTableWidgetItem(f"{item.get('total_revenue', 0):.2f}"))
                    self.products_table.setItem(row, 3, QTableWidgetItem(f"{item.get('total_profit', 0):.2f}"))
                    self.products_table.setItem(row, 4, QTableWidgetItem(str(item.get("invoice_count", 0))))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في توليد التقرير: {str(e)}")

    def _show_low_stock(self):
        """عرض المنتجات منخفضة المخزون"""
        try:
            result = self.product_controller.get_low_stock_products()
            products = result.get("products", [])

            self.inventory_summary_label.setText(f"⚠️ عدد المنتجات منخفضة المخزون: {len(products)}")
            self.inventory_table.setRowCount(len(products))

            for row, product in enumerate(products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(product.get("name", "")))
                self.inventory_table.setItem(row, 1, QTableWidgetItem(str(product.get("current_stock", 0))))
                self.inventory_table.setItem(row, 2, QTableWidgetItem(str(product.get("min_stock", 0))))

                status = "⚠️ منخفض"
                status_item = QTableWidgetItem(status)
                status_item.setForeground(QColor(255, 165, 0))
                self.inventory_table.setItem(row, 3, status_item)

                value = product.get("current_stock", 0) * product.get("average_cost", 0)
                self.inventory_table.setItem(row, 4, QTableWidgetItem(f"{value:.2f}"))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض المنتجات: {str(e)}")

    def _show_out_of_stock(self):
        """عرض المنتجات النافدة"""
        try:
            result = self.product_controller.get_out_of_stock_products()
            products = result.get("products", [])

            self.inventory_summary_label.setText(f"❌ عدد المنتجات النافدة: {len(products)}")
            self.inventory_table.setRowCount(len(products))

            for row, product in enumerate(products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(product.get("name", "")))
                self.inventory_table.setItem(row, 1, QTableWidgetItem("0"))
                self.inventory_table.setItem(row, 2, QTableWidgetItem(str(product.get("min_stock", 0))))

                status = "❌ نافد"
                status_item = QTableWidgetItem(status)
                status_item.setForeground(QColor(255, 0, 0))
                self.inventory_table.setItem(row, 3, status_item)

                self.inventory_table.setItem(row, 4, QTableWidgetItem("0.00"))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض المنتجات: {str(e)}")

    def _show_full_inventory(self):
        """عرض تقرير المخزون الكامل"""
        try:
            result = self.report_controller.get_inventory_report()
            summary = result.get("summary", {})
            products = result.get("products", [])

            summary_text = f"""
            📦 ملخص المخزون
            عدد المنتجات: {summary.get('total_products', 0)}
            قيمة المخزون الإجمالية: {summary.get('total_value', 0):.2f}
            منتجات منخفضة المخزون: {summary.get('low_stock_count', 0)}
            منتجات نافدة: {summary.get('out_of_stock_count', 0)}
            """
            self.inventory_summary_label.setText(summary_text)

            all_products = result.get("all_products", products)
            self.inventory_table.setRowCount(len(all_products))

            for row, product in enumerate(all_products):
                self.inventory_table.setItem(row, 0, QTableWidgetItem(product.get("name", "")))
                self.inventory_table.setItem(row, 1, QTableWidgetItem(str(product.get("current_stock", 0))))
                self.inventory_table.setItem(row, 2, QTableWidgetItem(str(product.get("min_stock", 0))))

                stock = product.get("current_stock", 0)
                if stock <= 0:
                    status = "❌ نافد"
                    color = Qt.GlobalColor.red
                elif stock <= product.get("min_stock", 0):
                    status = "⚠️ منخفض"
                    color = QColor(255, 165, 0)
                else:
                    status = "✅ جيد"
                    color = Qt.GlobalColor.darkGreen

                status_item = QTableWidgetItem(status)
                status_item.setForeground(color)
                self.inventory_table.setItem(row, 3, status_item)

                value = product.get("current_stock", 0) * product.get("average_cost", 0)
                self.inventory_table.setItem(row, 4, QTableWidgetItem(f"{value:.2f}"))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض التقرير: {str(e)}")

    def _generate_profit_report(self):
        """توليد تقرير الأرباح"""
        try:
            report_type = self.profit_report_type.currentText()
            from_date = self.profit_from_date.date().toString("yyyy-MM-dd")
            to_date = self.profit_to_date.date().toString("yyyy-MM-dd")

            if report_type == "حسب التصنيف":
                result = self.report_controller.get_profit_report_by_category()
                categories = result.get("categories", [])

                summary_text = f"""
                💰 ملخص الأرباح حسب التصنيف
                إجمالي الإيرادات: {result.get('total', {}).get('revenue', 0):.2f}
                إجمالي التكلفة: {result.get('total', {}).get('cost', 0):.2f}
                إجمالي الربح: {result.get('total', {}).get('profit', 0):.2f}
                """
                self.profit_summary_label.setText(summary_text)

                self.profit_table.setRowCount(len(categories))
                for row, cat in enumerate(categories):
                    self.profit_table.setItem(row, 0, QTableWidgetItem(cat.get("category", "غير مصنف")))
                    self.profit_table.setItem(row, 1, QTableWidgetItem(f"{cat.get('total_revenue', 0):.2f}"))
                    self.profit_table.setItem(row, 2, QTableWidgetItem(f"{cat.get('total_cost', 0):.2f}"))
                    profit = cat.get("total_profit", 0)
                    profit_item = QTableWidgetItem(f"{profit:.2f}")
                    if profit > 0:
                        profit_item.setForeground(Qt.GlobalColor.darkGreen)
                    else:
                        profit_item.setForeground(Qt.GlobalColor.red)
                    self.profit_table.setItem(row, 3, profit_item)

            elif report_type == "ملخص مالي":
                result = self.report_controller.get_financial_summary(from_date, to_date)
                summary = result.get("summary", {})

                summary_text = f"""
                💰 ملخص مالي
                الفترة: {from_date} إلى {to_date}
                إجمالي المبيعات: {summary.get('total_sales', 0):.2f}
                إجمالي الربح: {summary.get('total_profit', 0):.2f}
                قيمة المخزون: {summary.get('stock_value', 0):.2f}
                هامش الربح: {summary.get('profit_margin', 0):.2f}%
                """
                self.profit_summary_label.setText(summary_text)
                self.profit_table.setRowCount(0)

            else:
                result = self.report_controller.get_product_sales_report()
                products = result.get("products", [])

                summary_text = f"""
                💰 ملخص أرباح المنتجات
                عدد المنتجات: {len(products)}
                إجمالي الإيرادات: {result.get('summary', {}).get('total_revenue', 0):.2f}
                إجمالي الربح: {result.get('summary', {}).get('total_profit', 0):.2f}
                """
                self.profit_summary_label.setText(summary_text)

                self.profit_table.setRowCount(len(products[:20]))
                for row, prod in enumerate(products[:20]):
                    self.profit_table.setItem(row, 0, QTableWidgetItem(prod.get("product_name", "")))
                    self.profit_table.setItem(row, 1, QTableWidgetItem(f"{prod.get('total_revenue', 0):.2f}"))
                    self.profit_table.setItem(row, 2, QTableWidgetItem(f"{prod.get('total_cost', 0):.2f}"))
                    profit = prod.get("total_profit", 0)
                    profit_item = QTableWidgetItem(f"{profit:.2f}")
                    if profit > 0:
                        profit_item.setForeground(Qt.GlobalColor.darkGreen)
                    else:
                        profit_item.setForeground(Qt.GlobalColor.red)
                    self.profit_table.setItem(row, 3, profit_item)

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في توليد التقرير: {str(e)}")

    def _show_top_customers(self):
        """عرض أفضل العملاء"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    c.name,
                    c.phone,
                    COUNT(i.id) as purchase_count,
                    COALESCE(SUM(i.total_amount), 0) as total_spent,
                    COALESCE(SUM(i.profit), 0) as total_profit,
                    c.credit_balance,
                    COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN invoices i ON c.id = i.customer_id AND i.is_return = 0
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                WHERE c.is_active = 1
                GROUP BY c.id
                ORDER BY total_spent DESC
                LIMIT 20
            """)

            rows = cursor.fetchall()

            self.customers_summary_label.setText(f"🏆 أفضل 20 عميلاً (حسب المشتريات)")
            self.customers_table.setRowCount(len(rows))

            for row, customer in enumerate(rows):
                self.customers_table.setItem(row, 0, QTableWidgetItem(customer["name"]))
                self.customers_table.setItem(row, 1, QTableWidgetItem(customer["phone"] or "-"))
                self.customers_table.setItem(row, 2, QTableWidgetItem(str(customer["purchase_count"])))
                self.customers_table.setItem(row, 3, QTableWidgetItem(f"{customer['total_spent']:.2f}"))
                self.customers_table.setItem(row, 4, QTableWidgetItem(f"{customer['credit_balance']:.2f}"))
                self.customers_table.setItem(row, 5, QTableWidgetItem(str(customer["loyalty_points"])))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض العملاء: {str(e)}")

    def _show_credit_customers(self):
        """عرض العملاء ذوي الرصيد"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    c.name,
                    c.phone,
                    c.credit_balance,
                    COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                WHERE c.is_active = 1 AND c.credit_balance > 0
                ORDER BY c.credit_balance DESC
            """)

            rows = cursor.fetchall()

            self.customers_summary_label.setText(f"💰 عدد العملاء ذوي الرصيد: {len(rows)}")
            self.customers_table.setRowCount(len(rows))

            for row, customer in enumerate(rows):
                self.customers_table.setItem(row, 0, QTableWidgetItem(customer["name"]))
                self.customers_table.setItem(row, 1, QTableWidgetItem(customer["phone"] or "-"))
                self.customers_table.setItem(row, 2, QTableWidgetItem("0"))
                self.customers_table.setItem(row, 3, QTableWidgetItem("0.00"))
                self.customers_table.setItem(row, 4, QTableWidgetItem(f"{customer['credit_balance']:.2f}"))
                self.customers_table.setItem(row, 5, QTableWidgetItem(str(customer["loyalty_points"])))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض العملاء: {str(e)}")

    def _show_all_customers(self):
        """عرض جميع العملاء"""
        try:
            result = self.report_controller.get_customer_report()
            customers = result.get("customers", [])

            self.customers_summary_label.setText(
                f"👥 إجمالي العملاء: {result.get('summary', {}).get('total_customers', 0)}\n"
                f"إجمالي المشتريات: {result.get('summary', {}).get('total_purchases', 0):.2f}"
            )
            self.customers_table.setRowCount(len(customers))

            for row, customer in enumerate(customers):
                self.customers_table.setItem(row, 0, QTableWidgetItem(customer.get("name", "")))
                self.customers_table.setItem(row, 1, QTableWidgetItem(customer.get("phone", "-")))
                self.customers_table.setItem(row, 2, QTableWidgetItem(str(customer.get("invoice_count", 0))))
                self.customers_table.setItem(row, 3, QTableWidgetItem(f"{customer.get('total_purchases', 0):.2f}"))
                self.customers_table.setItem(row, 4, QTableWidgetItem(f"{customer.get('credit_balance', 0):.2f}"))
                self.customers_table.setItem(row, 5, QTableWidgetItem("0"))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في عرض العملاء: {str(e)}")

    def _generate_audit_report(self):
        """توليد تقرير سجل العمليات"""
        try:
            from_date = self.audit_from_date.date().toString("yyyy-MM-dd")
            to_date = self.audit_to_date.date().toString("yyyy-MM-dd")
            action = self.audit_action_combo.currentText()

            action_filter = None if action == "الكل" else action

            result = self.report_controller.get_audit_log_report(
                from_date=from_date,
                to_date=to_date,
                action=action_filter,
                limit=200
            )

            logs = result.get("logs", [])

            self.audit_table.setRowCount(len(logs))
            for row, log in enumerate(logs):
                self.audit_table.setItem(row, 0, QTableWidgetItem(log.get("timestamp", "")))
                self.audit_table.setItem(row, 1, QTableWidgetItem(log.get("user_name", "")))
                self.audit_table.setItem(row, 2, QTableWidgetItem(log.get("action", "")))
                self.audit_table.setItem(row, 3, QTableWidgetItem(log.get("details", "")))
                self.audit_table.setItem(row, 4, QTableWidgetItem(log.get("ip_address", "")))

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في توليد التقرير: {str(e)}")

    def _on_back(self):
        """العودة إلى لوحة التحكم"""
        self.back_to_dashboard.emit()