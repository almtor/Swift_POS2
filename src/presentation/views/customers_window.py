import sys
import os
from typing import Optional, Dict, Any
from datetime import datetime

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QFrame, QTableWidget, QTableWidgetItem,
    QHeaderView, QMessageBox, QDialog, QFormLayout,
    QDialogButtonBox, QComboBox, QTextEdit, QDoubleSpinBox,
    QGroupBox, QScrollArea, QCheckBox, QSpacerItem, QSizePolicy
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon, QFont, QColor

# إضافة مسار المشروع
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if project_root not in sys.path:
    sys.path.insert(0, project_root)

from src.presentation.controllers.customer_controller import CustomerController
from src.infrastructure.db.database_connection import DatabaseManager
from src.presentation.styles import Styles, Colors


class CustomersWindow(QWidget):
    """
    نافذة إدارة العملاء - Dark Mode
    تعرض قائمة العملاء وتتيح إضافة وتعديل وحذف العملاء
    """

    back_to_dashboard = pyqtSignal()

    def __init__(self, user_id: int, username: str, user_role: str):
        super().__init__()

        self.user_id = user_id
        self.username = username
        self.user_role = user_role

        self.customer_controller = CustomerController(user_id)

        self.setWindowTitle("Swift POS - إدارة العملاء")
        self.setMinimumSize(1000, 600)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        # ====== تطبيق Dark Mode ======
        self.setStyleSheet(Styles.WINDOW)

        self._init_ui()
        self._refresh_customers()

    def _init_ui(self):
        """تهيئة واجهة المستخدم"""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(10, 10, 10, 10)
        main_layout.setSpacing(10)

        # شريط العنوان
        self._create_header(main_layout)

        # منطقة البحث
        self._create_search_section(main_layout)

        # جدول العملاء
        self._create_customers_table(main_layout)

        # شريط الحالة
        self._create_status_bar(main_layout)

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

        title_label = QLabel("👥 إدارة العملاء")
        title_label.setStyleSheet(f"color: {Colors.TEXT_PRIMARY}; font-size: 20px; font-weight: bold;")
        layout.addWidget(title_label)

        layout.addStretch()

        user_label = QLabel(f"👤 {self.username}")
        user_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 14px; margin: 0 10px;")
        layout.addWidget(user_label)

        parent_layout.addWidget(header_frame)

    def _create_search_section(self, parent_layout: QVBoxLayout):
        """إنشاء منطقة البحث والإجراءات السريعة"""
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
        self.search_edit.setPlaceholderText("🔍 بحث بالاسم أو رقم الهاتف...")
        self.search_edit.setStyleSheet(Styles.SEARCH)
        self.search_edit.textChanged.connect(self._on_search_changed)
        layout.addWidget(self.search_edit)

        # أزرار الإجراءات
        add_btn = QPushButton("➕ إضافة عميل")
        add_btn.setStyleSheet(Styles.BUTTON_SUCCESS)
        add_btn.clicked.connect(self._add_customer)
        layout.addWidget(add_btn)

        refresh_btn = QPushButton("🔄 تحديث")
        refresh_btn.setStyleSheet(Styles.BUTTON_PRIMARY)
        refresh_btn.clicked.connect(self._refresh_customers)
        layout.addWidget(refresh_btn)

        parent_layout.addWidget(search_frame)

    def _create_customers_table(self, parent_layout: QVBoxLayout):
        """إنشاء جدول العملاء"""
        table_frame = QFrame()
        table_frame.setStyleSheet(f"""
            QFrame {{
                background-color: {Colors.BG_CARD};
                border: 1px solid {Colors.BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
        """)

        layout = QVBoxLayout(table_frame)

        # عنوان الجدول
        title_label = QLabel("📋 قائمة العملاء")
        title_label.setStyleSheet(f"font-size: 16px; font-weight: bold; color: {Colors.TEXT_PRIMARY};")
        layout.addWidget(title_label)

        # جدول العملاء
        self.customers_table = QTableWidget()
        self.customers_table.setStyleSheet(Styles.TABLE_STRETCH)
        self.customers_table.verticalHeader().setDefaultSectionSize(55)
        self.customers_table.setColumnCount(8)
        self.customers_table.setHorizontalHeaderLabels([
            "المعرف", "الاسم", "الهاتف", "البريد", "العنوان", "الرصيد", "نقاط الولاء", "الإجراءات"
        ])
        self.customers_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.customers_table.verticalHeader().setVisible(False)
        self.customers_table.setAlternatingRowColors(True)
        self.customers_table.setMinimumHeight(300)
        layout.addWidget(self.customers_table)

        parent_layout.addWidget(table_frame)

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

        self.customers_count_label = QLabel("👥 عدد العملاء: 0")
        self.customers_count_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 13px;")
        layout.addWidget(self.customers_count_label)

        layout.addStretch()

        self.status_label = QLabel("✅ جاهز")
        self.status_label.setStyleSheet(f"color: {Colors.SUCCESS}; font-size: 13px;")
        layout.addWidget(self.status_label)

        parent_layout.addWidget(status_frame)

    def _refresh_customers(self, search_text: str = ""):
        """تحديث قائمة العملاء"""
        try:
            if search_text:
                result = self.customer_controller.search_customers(search_text)
            else:
                result = self.customer_controller.get_all_customers()

            if not result.get("success"):
                QMessageBox.warning(self, "تنبيه", result.get("message", "فشل في جلب العملاء"))
                return

            customers = result.get("customers", [])
            self.customers_table.setRowCount(len(customers))

            for row, customer in enumerate(customers):
                # المعرف
                id_item = QTableWidgetItem(str(customer.get("id", "")))
                id_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.customers_table.setItem(row, 0, id_item)

                # الاسم
                name_item = QTableWidgetItem(customer.get("name", ""))
                self.customers_table.setItem(row, 1, name_item)

                # الهاتف
                phone_item = QTableWidgetItem(customer.get("phone", ""))
                self.customers_table.setItem(row, 2, phone_item)

                # البريد
                email_item = QTableWidgetItem(customer.get("email", ""))
                self.customers_table.setItem(row, 3, email_item)

                # العنوان (مختصر)
                address = customer.get("address", "")
                if len(address) > 20:
                    address = address[:20] + "..."
                address_item = QTableWidgetItem(address)
                self.customers_table.setItem(row, 4, address_item)

                # الرصيد
                credit = customer.get("credit_balance", 0)
                credit_item = QTableWidgetItem(f"{credit:.2f}")
                credit_item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                if credit > 0:
                    credit_item.setForeground(QColor(0, 200, 0))
                elif credit < 0:
                    credit_item.setForeground(QColor(255, 0, 0))
                self.customers_table.setItem(row, 5, credit_item)

                # نقاط الولاء
                points = customer.get("loyalty_points", 0)
                points_item = QTableWidgetItem(str(points))
                points_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                if points > 0:
                    points_item.setForeground(QColor(52, 152, 219))
                self.customers_table.setItem(row, 6, points_item)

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
                edit_btn.clicked.connect(lambda _, r=row: self._edit_customer(r))
                actions_layout.addWidget(edit_btn)

                # زر حذف / تعطيل
                if customer.get("is_active", True):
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
                    deactivate_btn.clicked.connect(lambda _, r=row: self._deactivate_customer(r))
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
                    activate_btn.clicked.connect(lambda _, r=row: self._activate_customer(r))
                    actions_layout.addWidget(activate_btn)

                self.customers_table.setCellWidget(row, 7, actions_widget)

            # تحديث العدد
            self.customers_count_label.setText(f"👥 عدد العملاء: {len(customers)}")
            self.status_label.setText(f"✅ تم تحميل {len(customers)} عميل")

        except Exception as e:
            QMessageBox.critical(self, "خطأ", f"فشل في تحديث القائمة: {str(e)}")

    def _on_search_changed(self, text: str):
        """معالج تغيير نص البحث"""
        if len(text) >= 2:
            self._refresh_customers(text)
        elif len(text) == 0:
            self._refresh_customers()

    def _add_customer(self):
        """فتح نافذة إضافة عميل جديد"""
        dialog = CustomerDialog(self)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            result = self.customer_controller.add_customer(
                name=data["name"],
                phone=data["phone"],
                email=data["email"],
                address=data["address"],
                notes=data["notes"],
                credit_balance=data["credit_balance"]
            )
            if result["success"]:
                QMessageBox.information(self, "نجاح", "تم إضافة العميل بنجاح")
                self._refresh_customers()
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _edit_customer(self, row: int):
        """فتح نافذة تعديل عميل"""
        customer_id_item = self.customers_table.item(row, 0)
        if not customer_id_item:
            return

        customer_id = int(customer_id_item.text())
        result = self.customer_controller.get_customer(customer_id)

        if not result["success"]:
            QMessageBox.critical(self, "خطأ", result["message"])
            return

        customer = result["customer"]

        dialog = CustomerDialog(self, customer)
        if dialog.exec() == QDialog.DialogCode.Accepted:
            data = dialog.get_data()
            result = self.customer_controller.update_customer(
                customer_id=customer_id,
                name=data["name"],
                phone=data["phone"],
                email=data["email"],
                address=data["address"],
                notes=data["notes"],
                credit_balance=data["credit_balance"]
            )
            if result["success"]:
                QMessageBox.information(self, "نجاح", "تم تحديث العميل بنجاح")
                self._refresh_customers()
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _deactivate_customer(self, row: int):
        """تعطيل عميل"""
        customer_id_item = self.customers_table.item(row, 0)
        if not customer_id_item:
            return

        customer_id = int(customer_id_item.text())
        name_item = self.customers_table.item(row, 1)
        name = name_item.text() if name_item else ""

        reply = QMessageBox.question(
            self,
            "تأكيد التعطيل",
            f"هل أنت متأكد من تعطيل العميل '{name}'؟",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )

        if reply == QMessageBox.StandardButton.Yes:
            result = self.customer_controller.deactivate_customer(customer_id)
            if result["success"]:
                QMessageBox.information(self, "نجاح", "تم تعطيل العميل بنجاح")
                self._refresh_customers()
            else:
                QMessageBox.critical(self, "خطأ", result["message"])

    def _activate_customer(self, row: int):
        """تفعيل عميل"""
        customer_id_item = self.customers_table.item(row, 0)
        if not customer_id_item:
            return

        customer_id = int(customer_id_item.text())

        result = self.customer_controller.activate_customer(customer_id)
        if result["success"]:
            QMessageBox.information(self, "نجاح", "تم تفعيل العميل بنجاح")
            self._refresh_customers()
        else:
            QMessageBox.critical(self, "خطأ", result["message"])

    def _on_back(self):
        """العودة إلى لوحة التحكم"""
        self.back_to_dashboard.emit()


class CustomerDialog(QDialog):
    """نافذة إضافة/تعديل عميل - Dark Mode"""

    def __init__(self, parent=None, customer_data: Optional[Dict[str, Any]] = None):
        super().__init__(parent)

        self.customer_data = customer_data
        self.is_edit = customer_data is not None

        self.setWindowTitle("تعديل عميل" if self.is_edit else "إضافة عميل جديد")
        self.setFixedSize(450, 480)
        self.setWindowIcon(QIcon("assets/logo.ico"))

        # ====== تطبيق Dark Mode ======
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {Colors.BG_DARKER};
            }}
            QLabel {{
                color: {Colors.TEXT_PRIMARY};
            }}
            QLineEdit, QTextEdit, QComboBox, QDoubleSpinBox {{
                background-color: {Colors.INPUT_BG};
                color: {Colors.INPUT_TEXT};
                border: 1px solid {Colors.INPUT_BORDER};
                border-radius: 8px;
                padding: 10px 14px;
                font-size: 14px;
            }}
            QLineEdit:focus, QTextEdit:focus, QComboBox:focus, QDoubleSpinBox:focus {{
                border-color: {Colors.INPUT_FOCUS_BORDER};
            }}
            QLineEdit::placeholder, QTextEdit::placeholder {{
                color: {Colors.INPUT_PLACEHOLDER};
            }}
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
        self.name_edit.setPlaceholderText("اسم العميل")
        if self.is_edit:
            self.name_edit.setText(self.customer_data.get("name", ""))
        form.addRow("الاسم الكامل:", self.name_edit)

        # الهاتف
        self.phone_edit = QLineEdit()
        self.phone_edit.setPlaceholderText("رقم الهاتف")
        if self.is_edit:
            self.phone_edit.setText(self.customer_data.get("phone", ""))
        form.addRow("رقم الهاتف:", self.phone_edit)

        # البريد الإلكتروني
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("البريد الإلكتروني")
        if self.is_edit:
            self.email_edit.setText(self.customer_data.get("email", ""))
        form.addRow("البريد الإلكتروني:", self.email_edit)

        # العنوان
        self.address_edit = QLineEdit()
        self.address_edit.setPlaceholderText("العنوان")
        if self.is_edit:
            self.address_edit.setText(self.customer_data.get("address", ""))
        form.addRow("العنوان:", self.address_edit)

        # الملاحظات
        self.notes_edit = QTextEdit()
        self.notes_edit.setMaximumHeight(80)
        self.notes_edit.setPlaceholderText("ملاحظات إضافية (اختياري)")
        if self.is_edit:
            self.notes_edit.setText(self.customer_data.get("notes", ""))
        form.addRow("ملاحظات:", self.notes_edit)

        # الرصيد الدائن
        self.credit_edit = QDoubleSpinBox()
        self.credit_edit.setRange(-99999, 99999)
        self.credit_edit.setSingleStep(100)
        self.credit_edit.setPrefix("د.ع ")
        if self.is_edit:
            self.credit_edit.setValue(self.customer_data.get("credit_balance", 0))
        form.addRow("الرصيد الدائن:", self.credit_edit)

        scroll.setWidget(content)
        layout.addWidget(scroll)

        # أزرار التحكم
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

        # تعيين التركيز على حقل الاسم
        self.name_edit.setFocus()

    def _validate_and_accept(self):
        """التحقق من صحة البيانات ثم إغلاق النافذة"""
        name = self.name_edit.text().strip()
        if not name:
            QMessageBox.warning(self, "تنبيه", "الرجاء إدخال اسم العميل")
            self.name_edit.setFocus()
            return

        self.accept()

    def get_data(self) -> Dict[str, Any]:
        """جلب البيانات المدخلة"""
        return {
            "name": self.name_edit.text().strip(),
            "phone": self.phone_edit.text().strip(),
            "email": self.email_edit.text().strip(),
            "address": self.address_edit.text().strip(),
            "notes": self.notes_edit.toPlainText().strip(),
            "credit_balance": self.credit_edit.value()
        }