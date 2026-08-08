"""
ملف مركزي لألوان وتنسيقات البرنامج - Dark Mode
"""


class Colors:
    """الألوان الأساسية والمحايدة - Dark Mode"""

    # الألوان الرئيسية
    PRIMARY = "#ecf0f1"          # أبيض مائل للرمادي (للنصوص الأساسية)
    SECONDARY = "#bdc3c7"        # رمادي فاتح
    ACCENT = "#3498db"           # أزرق فاتح (للأزرار والعناصر التفاعلية)
    ACCENT_DARK = "#2980b9"      # أزرق غامق (للـ hover)
    ACCENT_DARKER = "#1a6e9e"    # أزرق أغمق (للـ pressed)

    SUCCESS = "#2ecc71"          # أخضر (للنجاح والإضافة)
    SUCCESS_DARK = "#27ae60"     # أخضر غامق
    SUCCESS_DARKER = "#1e8449"   # أخضر أغمق

    DANGER = "#e74c3c"           # أحمر (للحذف والأخطاء)
    DANGER_DARK = "#c0392b"      # أحمر غامق

    WARNING = "#f39c12"          # برتقالي (للتحذيرات)
    WARNING_DARK = "#d35400"     # برتقالي غامق

    INFO = "#1abc9c"             # فيروزي (للمعلومات)
    INFO_DARK = "#16a085"        # فيروزي غامق

    PURPLE = "#9b59b6"           # بنفسجي
    PURPLE_DARK = "#8e44ad"      # بنفسجي غامق

    # ألوان Dark Mode
    BG_DARK = "#1a1a2e"          # خلفية رئيسية داكنة
    BG_DARKER = "#16213e"        # خلفية أغمق
    BG_CARD = "#1e2a4a"          # خلفية البطاقات
    BG_CARD_HOVER = "#2a3a6a"    # خلفية البطاقات عند المرور
    BG_INPUT = "#2a3a5a"         # خلفية حقول الإدخال
    BG_HEADER = "#0f3460"        # خلفية الهيدر
    BG_TABLE_ALT = "#1a2744"     # خلفية الصفوف البديلة في الجدول
    BG_SELECTED = "#3498db"      # خلفية العنصر المحدد

    # ألوان النصوص
    TEXT_PRIMARY = "#ecf0f1"     # النص الأساسي (أبيض)
    TEXT_SECONDARY = "#bdc3c7"   # النص الثانوي (رمادي فاتح)
    TEXT_MUTED = "#7f8c8d"       # النص الخافت
    TEXT_DARK = "#2c3e50"        # النص الغامق (للعناصر البيضاء)

    # ألوان الحدود
    BORDER = "#2a3a5a"           # حدود العناصر
    BORDER_FOCUS = "#3498db"     # حدود العناصر عند التركيز
    BORDER_LIGHT = "#3a4a6a"     # حدود فاتحة

    # ألوان البطاقات والأطر
    CARD_BG = BG_CARD
    CARD_BORDER = BORDER
    CARD_SHADOW = "0 4px 15px rgba(0,0,0,0.3)"

    # ألوان حقول الإدخال
    INPUT_BG = BG_INPUT
    INPUT_TEXT = TEXT_PRIMARY
    INPUT_BORDER = BORDER
    INPUT_FOCUS_BORDER = BORDER_FOCUS
    INPUT_PLACEHOLDER = TEXT_MUTED

    # ألوان الجداول
    TABLE_HEADER_BG = BG_HEADER
    TABLE_HEADER_TEXT = TEXT_PRIMARY
    TABLE_ROW_ALT = BG_TABLE_ALT
    TABLE_SELECTED = BG_SELECTED
    TABLE_SELECTED_TEXT = TEXT_PRIMARY

    # ألوان التبويبات
    TAB_SELECTED = BG_HEADER
    TAB_SELECTED_TEXT = TEXT_PRIMARY
    TAB_UNSELECTED = BG_CARD
    TAB_UNSELECTED_TEXT = TEXT_SECONDARY
    TAB_HOVER = BG_CARD_HOVER

    # ====== ألوان GRAY  ======
    GRAY_50 = "#fafbfc"
    GRAY_100 = "#f8f9fa"
    GRAY_200 = "#ecf0f1"
    GRAY_300 = "#bdc3c7"
    GRAY_400 = "#95a5a6"
    GRAY_500 = "#7f8c8d"
    GRAY_600 = "#5d6d7e"

class Styles:
    """تنسيقات CSS العامة - Dark Mode"""

    # ================== تنسيق النافذة الرئيسية ==================
    WINDOW = f"""
        QWidget {{
            background-color: {Colors.BG_DARK};
            color: {Colors.TEXT_PRIMARY};
        }}
        QScrollArea {{
            background-color: {Colors.BG_DARK};
            border: none;
        }}
        QScrollBar:vertical {{
            background-color: {Colors.BG_CARD};
            width: 10px;
            border-radius: 5px;
        }}
        QScrollBar::handle:vertical {{
            background-color: {Colors.BORDER};
            border-radius: 5px;
            min-height: 20px;
        }}
        QScrollBar::handle:vertical:hover {{
            background-color: {Colors.BORDER_FOCUS};
        }}
        QScrollBar:horizontal {{
            background-color: {Colors.BG_CARD};
            height: 10px;
            border-radius: 5px;
        }}
        QScrollBar::handle:horizontal {{
            background-color: {Colors.BORDER};
            border-radius: 5px;
            min-width: 20px;
        }}
        QScrollBar::handle:horizontal:hover {{
            background-color: {Colors.BORDER_FOCUS};
        }}
    """

    # ================== تنسيق البطاقات والأطر ==================
    CARD = f"""
        QFrame {{
            background-color: {Colors.CARD_BG};
            border: 1px solid {Colors.CARD_BORDER};
            border-radius: 12px;
            padding: 15px;
        }}
    """

    CARD_NO_BORDER = f"""
        QFrame {{
            background-color: {Colors.CARD_BG};
            border-radius: 12px;
            padding: 15px;
        }}
    """

    # ================== تنسيق العناوين ==================
    TITLE = f"""
        QLabel {{
            color: {Colors.TEXT_PRIMARY};
            font-size: 18px;
            font-weight: bold;
        }}
    """

    SUBTITLE = f"""
        QLabel {{
            color: {Colors.TEXT_SECONDARY};
            font-size: 14px;
        }}
    """

    # ================== تنسيق حقول الإدخال ==================
    INPUT = f"""
        QLineEdit, QTextEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
            background-color: {Colors.INPUT_BG};
            color: {Colors.INPUT_TEXT};
            border: 1px solid {Colors.INPUT_BORDER};
            border-radius: 8px;
            padding: 10px 14px;
            font-size: 14px;
            font-family: 'Segoe UI', Tahoma, sans-serif;
        }}
        QLineEdit:focus, QTextEdit:focus, QComboBox:focus, 
        QSpinBox:focus, QDoubleSpinBox:focus {{
            border-color: {Colors.INPUT_FOCUS_BORDER};
            outline: none;
        }}
        QLineEdit::placeholder, QTextEdit::placeholder {{
            color: {Colors.INPUT_PLACEHOLDER};
        }}
        QComboBox::drop-down {{
            border: none;
            width: 25px;
        }}
        QComboBox::down-arrow {{
            image: none;
            border-left: 5px solid transparent;
            border-right: 5px solid transparent;
            border-top: 6px solid {Colors.TEXT_SECONDARY};
            margin-right: 8px;
        }}
        QSpinBox::up-button, QDoubleSpinBox::up-button,
        QSpinBox::down-button, QDoubleSpinBox::down-button {{
            background-color: {Colors.BG_CARD};
            border: none;
            width: 18px;
        }}
        QSpinBox::up-button:hover, QDoubleSpinBox::up-button:hover,
        QSpinBox::down-button:hover, QDoubleSpinBox::down-button:hover {{
            background-color: {Colors.BORDER};
        }}
    """

    # ================== تنسيق الأزرار ==================
    BUTTON_PRIMARY = f"""
        QPushButton {{
            background-color: {Colors.ACCENT};
            color: {Colors.TEXT_PRIMARY};
            border: none;
            border-radius: 8px;
            padding: 10px 24px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {Colors.ACCENT_DARK};
        }}
        QPushButton:pressed {{
            background-color: {Colors.ACCENT_DARKER};
        }}
        QPushButton:disabled {{
            background-color: {Colors.BG_CARD};
            color: {Colors.TEXT_MUTED};
        }}
    """

    BUTTON_SUCCESS = f"""
        QPushButton {{
            background-color: {Colors.SUCCESS};
            color: {Colors.TEXT_PRIMARY};
            border: none;
            border-radius: 8px;
            padding: 10px 24px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {Colors.SUCCESS_DARK};
        }}
        QPushButton:pressed {{
            background-color: {Colors.SUCCESS_DARKER};
        }}
    """

    BUTTON_DANGER = f"""
        QPushButton {{
            background-color: {Colors.DANGER};
            color: {Colors.TEXT_PRIMARY};
            border: none;
            border-radius: 8px;
            padding: 10px 24px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {Colors.DANGER_DARK};
        }}
        QPushButton:pressed {{
            background-color: #a93226;
        }}
    """

    BUTTON_WARNING = f"""
        QPushButton {{
            background-color: {Colors.WARNING};
            color: {Colors.TEXT_PRIMARY};
            border: none;
            border-radius: 8px;
            padding: 10px 24px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {Colors.WARNING_DARK};
        }}
        QPushButton:pressed {{
            background-color: #b7950b;
        }}
    """

    BUTTON_INFO = f"""
        QPushButton {{
            background-color: {Colors.INFO};
            color: {Colors.TEXT_PRIMARY};
            border: none;
            border-radius: 8px;
            padding: 10px 24px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {Colors.INFO_DARK};
        }}
        QPushButton:pressed {{
            background-color: #0e6f5c;
        }}
    """

    BUTTON_PURPLE = f"""
        QPushButton {{
            background-color: {Colors.PURPLE};
            color: {Colors.TEXT_PRIMARY};
            border: none;
            border-radius: 8px;
            padding: 10px 24px;
            font-size: 14px;
            font-weight: bold;
        }}
        QPushButton:hover {{
            background-color: {Colors.PURPLE_DARK};
        }}
        QPushButton:pressed {{
            background-color: #6c3483;
        }}
    """

    # ================== تنسيق الجداول ==================
    TABLE = f"""
        QTableWidget {{
            background-color: {Colors.BG_CARD};
            gridline-color: {Colors.BORDER};
            border: none;
            border-radius: 10px;
            alternate-background-color: {Colors.TABLE_ROW_ALT};
        }}
        QTableWidget::item {{
            padding: 12px 10px;
            color: {Colors.TEXT_PRIMARY};
            border: none;
        }}
        QTableWidget::item:selected {{
            background-color: {Colors.TABLE_SELECTED};
            color: {Colors.TABLE_SELECTED_TEXT};
        }}
        QTableWidget::item:hover {{
            background-color: {Colors.BG_CARD_HOVER};
        }}
        QHeaderView::section {{
            background-color: {Colors.TABLE_HEADER_BG};
            color: {Colors.TABLE_HEADER_TEXT};
            padding: 12px 10px;
            border: none;
            border-bottom: 2px solid {Colors.BORDER};
            font-weight: bold;
            font-size: 13px;
        }}
        QHeaderView {{
            background-color: {Colors.TABLE_HEADER_BG};
        }}
    """

    TABLE_STRETCH = f"""
        QTableWidget {{
            background-color: {Colors.BG_CARD};
            gridline-color: {Colors.BORDER};
            border: none;
            border-radius: 10px;
            alternate-background-color: {Colors.TABLE_ROW_ALT};
        }}
        QTableWidget::item {{
            padding: 15px 10px;
            color: {Colors.TEXT_PRIMARY};
            border: none;
        }}
        QTableWidget::item:selected {{
            background-color: {Colors.TABLE_SELECTED};
            color: {Colors.TABLE_SELECTED_TEXT};
        }}
        QTableWidget::item:hover {{
            background-color: {Colors.BG_CARD_HOVER};
        }}
        QHeaderView::section {{
            background-color: {Colors.TABLE_HEADER_BG};
            color: {Colors.TABLE_HEADER_TEXT};
            padding: 15px 10px;
            border: none;
            border-bottom: 2px solid {Colors.BORDER};
            font-weight: bold;
            font-size: 13px;
        }}
        QHeaderView {{
            background-color: {Colors.TABLE_HEADER_BG};
        }}
    """

    # ================== تنسيق التبويبات ==================
    TABS = f"""
        QTabWidget::pane {{
            background-color: {Colors.BG_CARD};
            border: 1px solid {Colors.BORDER};
            border-radius: 10px;
            padding: 8px;
        }}
        QTabBar::tab {{
            background-color: {Colors.TAB_UNSELECTED};
            color: {Colors.TAB_UNSELECTED_TEXT};
            padding: 10px 24px;
            margin: 3px;
            border-radius: 8px;
            font-weight: bold;
            font-size: 13px;
        }}
        QTabBar::tab:hover {{
            background-color: {Colors.TAB_HOVER};
        }}
        QTabBar::tab:selected {{
            background-color: {Colors.TAB_SELECTED};
            color: {Colors.TAB_SELECTED_TEXT};
        }}
    """

    # ================== تنسيق المجموعات (GroupBox) ==================
    GROUPBOX = f"""
        QGroupBox {{
            font-weight: bold;
            border: 1px solid {Colors.BORDER};
            border-radius: 10px;
            margin-top: 14px;
            padding: 12px 8px 8px 8px;
            color: {Colors.TEXT_PRIMARY};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: 12px;
            padding: 0 10px 0 10px;
            background-color: {Colors.BG_DARK};
            color: {Colors.TEXT_PRIMARY};
            font-weight: bold;
        }}
    """

    # ================== تنسيق التسميات (Labels) ==================
    LABEL = f"""
        QLabel {{
            color: {Colors.TEXT_PRIMARY};
            font-size: 14px;
        }}
    """

    LABEL_BOLD = f"""
        QLabel {{
            color: {Colors.TEXT_PRIMARY};
            font-size: 14px;
            font-weight: bold;
        }}
    """

    LABEL_MUTED = f"""
        QLabel {{
            color: {Colors.TEXT_MUTED};
            font-size: 12px;
        }}
    """

    # ================== تنسيق شريط الحالة ==================
    STATUSBAR = f"""
        QFrame {{
            background-color: {Colors.BG_HEADER};
            border-radius: 10px;
            padding: 8px 14px;
            border: 1px solid {Colors.BORDER};
        }}
        QLabel {{
            color: {Colors.TEXT_SECONDARY};
            font-size: 12px;
        }}
    """

    # ================== تنسيق حقول البحث ==================
    SEARCH = f"""
        QLineEdit {{
            background-color: {Colors.INPUT_BG};
            color: {Colors.INPUT_TEXT};
            border: 2px solid {Colors.INPUT_BORDER};
            border-radius: 20px;
            padding: 10px 18px;
            font-size: 14px;
        }}
        QLineEdit:focus {{
            border-color: {Colors.INPUT_FOCUS_BORDER};
        }}
        QLineEdit::placeholder {{
            color: {Colors.INPUT_PLACEHOLDER};
        }}
    """

    # ================== تنسيق الرسائل المنبثقة ==================
    MESSAGEBOX = f"""
        QMessageBox {{
            background-color: {Colors.BG_CARD};
        }}
        QMessageBox QLabel {{
            color: {Colors.TEXT_PRIMARY};
            font-size: 14px;
        }}
        QMessageBox QPushButton {{
            background-color: {Colors.ACCENT};
            color: {Colors.TEXT_PRIMARY};
            border: none;
            border-radius: 6px;
            padding: 8px 20px;
            font-weight: bold;
        }}
        QMessageBox QPushButton:hover {{
            background-color: {Colors.ACCENT_DARK};
        }}
    """

    # ================== تنسيق نافذة تسجيل الدخول ==================
    # ================== تنسيق نافذة تسجيل الدخول ==================
    # ================== تنسيق نافذة تسجيل الدخول ==================
    LOGIN = f"""
        QWidget {{
            background-color: {Colors.BG_DARKER};
        }}
        QFrame#login_card {{
            background-color: {Colors.BG_CARD};
            border-radius: 16px;
            border: 1px solid {Colors.BORDER};
        }}
        QLabel {{
            color: {Colors.TEXT_PRIMARY};
        }}
        QLabel#title_label {{
            font-size: 24px;
            font-weight: bold;
            color: {Colors.TEXT_PRIMARY};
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
            padding: 12px 16px;
            font-size: 15px;
            height: 46px;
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
            font-size: 16px;
            font-weight: bold;
            padding: 12px;
            border: none;
            border-radius: 8px;
            height: 46px;
        }}
        QPushButton#login_btn:hover {{
            background-color: {Colors.SUCCESS_DARK};
        }}
        QPushButton#login_btn:pressed {{
            background-color: {Colors.SUCCESS_DARKER};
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
            width: 50px;
            height: 46px;
        }}
        QPushButton#toggle_password_btn:hover {{
            color: {Colors.TEXT_PRIMARY};
        }}
        QFrame#line_separator {{
            background-color: {Colors.BORDER};
            max-height: 1px;
            min-height: 1px;
        }}
    """

    # ================== دالة لتطبيق التنسيقات على نافذة ==================
    @staticmethod
    def apply(window, custom_style: str = ""):
        """
        تطبيق التنسيقات الأساسية على نافذة مع إمكانية إضافة تنسيقات مخصصة

        المعاملات:
            window: النافذة المطلوب تطبيق التنسيق عليها
            custom_style: تنسيقات إضافية مخصصة (اختياري)
        """
        base_style = (
            Styles.WINDOW +
            Styles.INPUT +
            Styles.TABLE +
            Styles.TABS +
            Styles.GROUPBOX
        )
        if custom_style:
            base_style += custom_style
        window.setStyleSheet(base_style)