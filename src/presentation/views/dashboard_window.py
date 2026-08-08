import sys
import os
from typing import Optional, Dict, Any
from datetime import datetime, timedelta

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFrame, QGridLayout, QTableWidget,
    QTableWidgetItem, QScrollArea, QHeaderView, QMessageBox,
    QSizePolicy, QSpacerItem, QApplication
)
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QColor, QIcon, QPixmap

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.presentation.controllers.report_controller import ReportController
from src.presentation.controllers.product_controller import ProductController
from src.infrastructure.db.database_connection import DatabaseManager
from src.presentation.styles import Styles, Colors


class DashboardWindow(QMainWindow):
    """
    نافذة لوحة التحكم الرئيسية - Dark Mode (مع دعم تغيير الحجم)
    """

    open_pos_signal = pyqtSignal()
    open_products_signal = pyqtSignal()
    open_inventory_signal = pyqtSignal()
    open_returns_signal = pyqtSignal()
    open_reports_signal = pyqtSignal()
    open_customers_signal = pyqtSignal()
    open_users_signal = pyqtSignal()
    open_settings_signal = pyqtSignal()
    open_backup_signal = pyqtSignal()
    logout_signal = pyqtSignal()

    def __init__(self, user_id: int, username: str, user_role: str):
        super().__init__()

        self.user_id = user_id
        self.username = username
        self.user_role = user_role

        self.report_controller = ReportController(user_id)
        self.product_controller = ProductController(user_id)

        self.setWindowTitle("Swift POS - لوحة التحكم")
        self.setMinimumSize(1024, 650)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        # ====== تطبيق Dark Mode ======
        self.setStyleSheet(Styles.WINDOW)

        self._init_ui()

        # تحديث البيانات كل 60 ثانية
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_data)
        self.timer.start(60000)

        self.refresh_data()

    def _init_ui(self):
        """تهيئة واجهة المستخدم - مع تخطيط مرن"""
        # ====== العنصر المركزي ======
        central_widget = QWidget()
        central_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCentralWidget(central_widget)

        # ====== التخطيط الرئيسي ======
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # ====== شريط العنوان ======
        self._create_header(main_layout)

        # ====== منطقة المحتوى (قابلة للتمرير) ======
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        content_widget = QWidget()
        content_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        content_layout = QVBoxLayout(content_widget)
        content_layout.setContentsMargins(5, 5, 5, 5)
        content_layout.setSpacing(15)

        # ====== إضافة الأقسام ======
        self._create_kpi_cards(content_layout)
        self._create_quick_actions(content_layout)
        self._create_chart_section(content_layout)
        self._create_bottom_section(content_layout)
        self._create_status_bar(content_layout)

        # ====== إضافة مسافة مرنة في النهاية ======
        content_layout.addStretch()

        scroll.setWidget(content_widget)
        main_layout.addWidget(scroll)

    def _create_header(self, parent_layout: QVBoxLayout):
        """شريط العنوان العلوي (ثابت)"""
        header_frame = QFrame()
        header_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_HEADER};
                border-radius: 10px;
                padding: 8px;
            }}
        """)
        header_frame.setFixedHeight(60)
        header_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        header_layout = QHBoxLayout(header_frame)
        header_layout.setContentsMargins(10, 5, 10, 5)

        logo_label = QLabel("🛒 Swift POS")
        logo_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 18px; font-weight: bold;")
        header_layout.addWidget(logo_label)

        header_layout.addStretch()

        today_label = QLabel(datetime.now().strftime("%A, %d %B %Y"))
        today_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 13px;")
        header_layout.addWidget(today_label)

        status_label = QLabel("🔴 Offline")
        status_label.setStyleSheet(f"color: {Colors.DANGER}; font-size: 13px; font-weight: bold; margin: 0 10px;")
        header_layout.addWidget(status_label)

        user_label = QLabel(f"👤 {self.username} ({self._get_role_name()})")
        user_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 13px;")
        header_layout.addWidget(user_label)

        logout_btn = QPushButton("🚪 خروج")
        logout_btn.setStyleSheet(Styles.BUTTON_DANGER)
        logout_btn.clicked.connect(self._on_logout)
        header_layout.addWidget(logout_btn)

        parent_layout.addWidget(header_frame)

    def _create_kpi_cards(self, parent_layout: QVBoxLayout):
        """بطاقات المؤشرات الأساسية (صف مرن)"""
        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(15)

        card_defs = [
            ("💰", "مبيعات اليوم", "0.00", Colors.SUCCESS, "card_sales"),
            ("🧾", "عدد الفواتير", "0", Colors.ACCENT, "card_invoices"),
            ("📦", "القطع المباعة", "0", Colors.WARNING, "card_items"),
            ("⚠️", "مخزون منخفض", "0", Colors.DANGER, "card_low_stock")
        ]

        self.cards = {}

        for icon, title, value, color, key in card_defs:
            card = self._create_kpi_card(icon, title, value, color, key)
            cards_layout.addWidget(card)
            self.cards[key] = card

        parent_layout.addLayout(cards_layout)

    def _create_kpi_card(self, icon: str, title: str, value: str, color: str, key: str) -> QFrame:
        """إنشاء بطاقة KPI واحدة - بتصميم متناسق"""
        card = QFrame()
        card.setObjectName(key)
        card.setStyleSheet(f"""
            QFrame#{key} {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)
        card.setMinimumHeight(90)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout = QHBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)

        icon_label = QLabel(icon)
        icon_label.setStyleSheet(f"""
            QLabel {{
                font-size: 32px;
                background-color: transparent;
                padding: 8px;
                min-width: 50px;
                min-height: 50px;
            }}
        """)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(icon_label)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(2)

        title_label = QLabel(title)
        title_label.setStyleSheet(f"font-size: 13px; color: {Colors.TEXT_SECONDARY}; background-color: transparent;")
        text_layout.addWidget(title_label)

        value_label = QLabel(value)
        value_label.setObjectName(f"{key}_value")
        value_label.setStyleSheet(f"""
            font-size: 26px; 
            font-weight: bold; 
            color: {Colors.TEXT_PRIMARY}; 
            background-color: transparent;
        """)
        text_layout.addWidget(value_label)

        layout.addLayout(text_layout)
        layout.addStretch()

        return card

    def _create_quick_actions(self, parent_layout: QVBoxLayout):
        """أزرار العمليات السريعة (صف مرن) - مع إضافة زر المرتجعات"""
        actions_frame = QFrame()
        actions_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        actions_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout = QHBoxLayout(actions_frame)
        layout.setSpacing(10)

        actions = [
            ("💰", "البيع السريع", self._open_pos, Colors.SUCCESS),
            ("📦", "إدارة المخزون", self._open_inventory, Colors.ACCENT),
            ("🔄", "المرتجعات", self._open_returns, Colors.WARNING),
            ("📊", "التقارير", self._open_reports, Colors.PURPLE),
            ("⚙️", "الإعدادات", self._open_settings, Colors.GRAY_400)
        ]

        for icon, text, callback, color in actions:
            btn = QPushButton(f"{icon} {text}")
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color};
                    color: {Colors.TEXT_PRIMARY};
                    border: none;
                    padding: 10px 15px;
                    border-radius: 8px;
                    font-size: 13px;
                    font-weight: bold;
                }}
                QPushButton:hover {{ opacity: 0.85; }}
            """)
            btn.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
            btn.clicked.connect(callback)
            layout.addWidget(btn)

        parent_layout.addWidget(actions_frame)

    def _create_chart_section(self, parent_layout: QVBoxLayout):
        """قسم المخطط البياني (مرن)"""
        chart_frame = QFrame()
        chart_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)
        chart_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(chart_frame)
        layout.setSpacing(8)

        title_label = QLabel("📈 مبيعات الأيام السبعة الماضية")
        title_label.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        layout.addWidget(title_label)

        self.chart_placeholder = QLabel("سيتم عرض المخطط البياني هنا")
        self.chart_placeholder.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.chart_placeholder.setStyleSheet(f"""
            background-color: {Colors.BG_DARKER};
            border-radius: 8px;
            padding: 20px;
            color: {Colors.TEXT_SECONDARY};
        """)
        self.chart_placeholder.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.chart_placeholder.setMinimumHeight(200)
        layout.addWidget(self.chart_placeholder)

        parent_layout.addWidget(chart_frame)

    def _create_bottom_section(self, parent_layout: QVBoxLayout):
        """الصف السفلي: آخر الفواتير + التنبيهات (مرن)"""
        bottom_layout = QHBoxLayout()
        bottom_layout.setSpacing(15)

        invoices_frame = self._create_invoices_section()
        bottom_layout.addWidget(invoices_frame, 2)

        alerts_frame = self._create_alerts_section()
        bottom_layout.addWidget(alerts_frame, 1)

        parent_layout.addLayout(bottom_layout)

    def _create_invoices_section(self) -> QFrame:
        """قسم آخر الفواتير - مع عرض كامل للنص"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(frame)
        layout.setSpacing(5)

        title_label = QLabel("📋 آخر الفواتير")
        title_label.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        layout.addWidget(title_label)

        self.invoices_table = QTableWidget()
        self.invoices_table.setColumnCount(5)
        self.invoices_table.setHorizontalHeaderLabels(["رقم الفاتورة", "التاريخ", "الكاشير", "المبلغ", "طباعة"])
        self.invoices_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.invoices_table.verticalHeader().setVisible(False)
        self.invoices_table.setAlternatingRowColors(True)
        self.invoices_table.verticalHeader().setDefaultSectionSize(45)
        self.invoices_table.setWordWrap(True)
        self.invoices_table.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.invoices_table.setMinimumHeight(150)

        self.invoices_table.setStyleSheet(f"""
            QTableWidget {{
                background-color: {Colors.BG_DARKER};
                gridline-color: {Colors.BORDER};
                border: none;
                border-radius: 8px;
                alternate-background-color: {Colors.BG_CARD};
            }}
            QTableWidget::item {{
                padding: 8px 10px;
                color: {Colors.TEXT_PRIMARY};
                border: none;
            }}
            QTableWidget::item:selected {{
                background-color: {Colors.ACCENT};
                color: {Colors.TEXT_PRIMARY};
            }}
            QHeaderView::section {{
                background-color: {Colors.BG_HEADER};
                color: {Colors.TEXT_PRIMARY};
                padding: 10px 8px;
                border: none;
                border-bottom: 2px solid {Colors.BORDER};
                font-weight: bold;
                font-size: 12px;
            }}
        """)
        layout.addWidget(self.invoices_table)

        return frame

    def _create_alerts_section(self) -> QFrame:
        """قسم تنبيهات المخزون - مع عرض كامل للنص"""
        frame = QFrame()
        frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 10px;
            }}
        """)
        frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        layout = QVBoxLayout(frame)
        layout.setSpacing(5)

        title_label = QLabel("⚠️ تنبيهات المخزون")
        title_label.setStyleSheet(f"font-size: 15px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        layout.addWidget(title_label)

        self.alerts_list = QTableWidget()
        self.alerts_list.setColumnCount(3)
        self.alerts_list.setHorizontalHeaderLabels(["المنتج", "المتبقي", "الحد الأدنى"])
        self.alerts_list.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.alerts_list.verticalHeader().setVisible(False)
        self.alerts_list.setAlternatingRowColors(True)
        self.alerts_list.verticalHeader().setDefaultSectionSize(45)
        self.alerts_list.setWordWrap(True)
        self.alerts_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.alerts_list.setMinimumHeight(150)

        self.alerts_list.setStyleSheet(f"""
            QTableWidget {{
                background-color: {Colors.BG_DARKER};
                gridline-color: {Colors.BORDER};
                border: none;
                border-radius: 8px;
                alternate-background-color: {Colors.BG_CARD};
            }}
            QTableWidget::item {{
                padding: 8px 10px;
                color: {Colors.TEXT_PRIMARY};
                border: none;
            }}
            QTableWidget::item:selected {{
                background-color: {Colors.ACCENT};
                color: {Colors.TEXT_PRIMARY};
            }}
            QHeaderView::section {{
                background-color: {Colors.BG_HEADER};
                color: {Colors.TEXT_PRIMARY};
                padding: 10px 8px;
                border: none;
                border-bottom: 2px solid {Colors.BORDER};
                font-weight: bold;
                font-size: 12px;
            }}
        """)
        layout.addWidget(self.alerts_list)

        return frame

    def _create_status_bar(self, parent_layout: QVBoxLayout):
        """شريط الحالة السفلي (ثابت)"""
        status_frame = QFrame()
        status_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_HEADER};
                border-radius: 10px;
                padding: 6px 14px;
                border: 1px solid {Colors.BORDER};
            }}
        """)
        status_frame.setFixedHeight(40)
        status_frame.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QHBoxLayout(status_frame)
        layout.setContentsMargins(8, 2, 8, 2)

        db_status = QLabel("🗄️ SQLite: متصل")
        db_status.setStyleSheet(f"color: {Colors.SUCCESS}; font-size: 11px;")
        layout.addWidget(db_status)

        layout.addStretch()

        self.backup_label = QLabel("💾 آخر نسخ احتياطي: -")
        self.backup_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 11px;")
        layout.addWidget(self.backup_label)

        layout.addStretch()

        self.disk_label = QLabel("💿 المساحة المتاحة: -")
        self.disk_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 11px;")
        layout.addWidget(self.disk_label)

        parent_layout.addWidget(status_frame)

    # ====== دوال التحديث ======

    def refresh_data(self):
        """تحديث جميع البيانات في لوحة التحكم"""
        try:
            self._update_kpi_cards()
            self._update_invoices_table()
            self._update_alerts_table()
            self._update_chart()
            self._update_status_bar()
        except Exception as e:
            print(f"خطأ في تحديث البيانات: {str(e)}")

    def _update_kpi_cards(self):
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            sales_data = self.report_controller.get_daily_sales_report(today)

            if sales_data.get("success"):
                summary = sales_data.get("summary", {})
                self._update_card_value("card_sales", f"{summary.get('total_sales', 0):.2f}")
                self._update_card_value("card_invoices", str(summary.get('invoice_count', 0)))
                self._update_card_value("card_items", str(summary.get('total_items', 0)))

            low_stock = self.product_controller.get_low_stock_products()
            if low_stock.get("success"):
                self._update_card_value("card_low_stock", str(low_stock.get("count", 0)))

        except Exception as e:
            print(f"خطأ في تحديث بطاقات KPI: {str(e)}")

    def _update_card_value(self, card_key: str, value: str):
        try:
            card = self.cards.get(card_key)
            if card:
                value_label = card.findChild(QLabel, f"{card_key}_value")
                if value_label:
                    value_label.setText(value)
        except Exception as e:
            print(f"خطأ في تحديث البطاقة {card_key}: {str(e)}")

    def _update_invoices_table(self):
        try:
            today = datetime.now().strftime("%Y-%m-%d")
            sales_data = self.report_controller.get_daily_sales_report(today)
            invoices = sales_data.get("invoices", [])

            self.invoices_table.setRowCount(len(invoices))

            for row, inv in enumerate(invoices):
                self.invoices_table.setItem(row, 0, QTableWidgetItem(inv.get("number", "")))
                date_str = inv.get("date_time", "")
                if date_str:
                    try:
                        dt = datetime.fromisoformat(date_str)
                        date_str = dt.strftime("%H:%M")
                    except:
                        pass
                self.invoices_table.setItem(row, 1, QTableWidgetItem(date_str))
                user_id = inv.get("user_id", 0)
                username = self._get_username(user_id)
                self.invoices_table.setItem(row, 2, QTableWidgetItem(username))
                amount = inv.get("total_amount", 0)
                amount_item = QTableWidgetItem(f"{amount:.2f}")
                amount_item.setTextAlignment(Qt.AlignmentFlag.AlignRight)
                self.invoices_table.setItem(row, 3, amount_item)
                print_btn = QPushButton("🖨️")
                print_btn.setFixedSize(28, 24)
                print_btn.setStyleSheet("""
                    QPushButton {
                        background-color: #3498db;
                        color: white;
                        border: none;
                        border-radius: 4px;
                    }
                    QPushButton:hover {
                        background-color: #2980b9;
                    }
                """)
                self.invoices_table.setCellWidget(row, 4, print_btn)

        except Exception as e:
            print(f"خطأ في تحديث جدول الفواتير: {str(e)}")

    def _update_alerts_table(self):
        try:
            result = self.product_controller.get_low_stock_products()
            products = result.get("products", [])

            self.alerts_list.setRowCount(len(products))

            for row, product in enumerate(products):
                self.alerts_list.setItem(row, 0, QTableWidgetItem(product.get("name", "")))
                self.alerts_list.setItem(row, 1, QTableWidgetItem(f"{product.get('current_stock', 0):.2f}"))
                self.alerts_list.setItem(row, 2, QTableWidgetItem(f"{product.get('min_stock', 0):.2f}"))

        except Exception as e:
            print(f"خطأ في تحديث جدول التنبيهات: {str(e)}")

    def _update_chart(self):
        try:
            import matplotlib
            matplotlib.use('Agg')
            import matplotlib.pyplot as plt
            from io import BytesIO
            from PyQt6.QtGui import QPixmap

            end_date = datetime.now()
            start_date = end_date - timedelta(days=6)
            from_date = start_date.strftime("%Y-%m-%d")
            to_date = end_date.strftime("%Y-%m-%d")

            report = self.report_controller.get_sales_report_by_period(from_date, to_date)

            days = []
            sales = []

            if report.get("success"):
                details = report.get("details", [])
                for item in sorted(details, key=lambda x: x.get("sale_date", "")):
                    days.append(item.get("sale_date", "")[5:])
                    sales.append(item.get("total_sales", 0))

            if not days:
                days = [f"{i+1}" for i in range(7)]
                sales = [0] * 7

            fig, ax = plt.subplots(figsize=(6, 2.5))
            ax.bar(days, sales, color='#3498db', edgecolor='#2980b9', linewidth=1)
            ax.set_ylabel('المبيعات', fontsize=9, color='#ecf0f1')
            ax.set_xlabel('التاريخ', fontsize=9, color='#ecf0f1')
            ax.tick_params(axis='both', labelsize=8, colors='#ecf0f1')
            ax.grid(axis='y', linestyle='--', alpha=0.3, color='#7f8c8d')
            ax.set_facecolor('#1a1a2e')
            fig.patch.set_facecolor('#1a1a2e')

            for i, v in enumerate(sales):
                if v > 0:
                    ax.text(i, v + max(sales)*0.02, f"{v:.0f}", ha='center', fontsize=7, color='#ecf0f1')

            plt.tight_layout()

            buf = BytesIO()
            fig.savefig(buf, format='png', dpi=100, bbox_inches='tight', facecolor='#1a1a2e')
            buf.seek(0)
            plt.close(fig)

            pixmap = QPixmap()
            pixmap.loadFromData(buf.getvalue())

            container_width = self.chart_placeholder.width()
            container_height = self.chart_placeholder.height()
            if container_width > 0 and container_height > 0:
                scaled_pixmap = pixmap.scaled(
                    container_width - 10,
                    container_height - 10,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation
                )
                self.chart_placeholder.setPixmap(scaled_pixmap)
            else:
                self.chart_placeholder.setPixmap(pixmap.scaled(600, 200, Qt.AspectRatioMode.KeepAspectRatio))

        except Exception as e:
            print(f"خطأ في تحديث المخطط البياني: {str(e)}")
            self.chart_placeholder.setText("📊 تعذر تحميل المخطط البياني")

    def _update_status_bar(self):
        try:
            self.backup_label.setText("💾 آخر نسخ احتياطي: اليوم")
            import shutil
            total, used, free = shutil.disk_usage("/")
            free_gb = free / (1024 ** 3)
            self.disk_label.setText(f"💿 المساحة المتاحة: {free_gb:.1f} GB")
        except Exception as e:
            print(f"خطأ في تحديث شريط الحالة: {str(e)}")

    def _get_username(self, user_id: int) -> str:
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT full_name FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return row["full_name"]
            return f"مستخدم {user_id}"
        except:
            return f"مستخدم {user_id}"

    def _get_role_name(self) -> str:
        role_map = {
            "admin": "مدير عام",
            "inventory_manager": "مدير مخزن",
            "cashier": "كاشير"
        }
        return role_map.get(self.user_role, "مستخدم")

    # ====== معالج تغيير حجم النافذة ======
    def resizeEvent(self, event):
        """إعادة رسم المخطط عند تغيير حجم النافذة"""
        super().resizeEvent(event)
        if hasattr(self, 'chart_placeholder'):
            QTimer.singleShot(100, self._update_chart)

    # ====== دوال التنقل ======

    def _open_pos(self):
        self.open_pos_signal.emit()

    def _open_inventory(self):
        self.open_inventory_signal.emit()

    def _open_returns(self):
        """فتح نافذة المرتجعات"""
        self.open_returns_signal.emit()

    def _open_reports(self):
        self.open_reports_signal.emit()

    def _open_settings(self):
        self.open_settings_signal.emit()

    def _open_customers(self):
        self.open_customers_signal.emit()

    def _open_users(self):
        self.open_users_signal.emit()

    def _open_backup(self):
        self.open_backup_signal.emit()

    def _open_products(self):
        self.open_products_signal.emit()

    def _on_logout(self):
        reply = QMessageBox.question(
            self,
            "تأكيد تسجيل الخروج",
            "هل أنت متأكد من رغبتك في تسجيل الخروج؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.logout_signal.emit()

    def closeEvent(self, event):
        self.timer.stop()
        event.accept()