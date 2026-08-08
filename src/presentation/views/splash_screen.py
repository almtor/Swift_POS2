import sys
import os
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QProgressBar, QFrame
)
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QPixmap, QPainter, QColor


class SplashScreen(QWidget):
    """
    واجهة ترحيب احترافية مع شريط تحميل (بدون استيراد styles.py)
    """
    def __init__(self):
        super().__init__()

        # إعدادات النافذة
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.Tool
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setFixedSize(450, 550)

        self._progress_value = 0

        self._init_ui()
        self._start_loading()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(10)

        # ====== تعريف الألوان محلياً (بدلاً من استيراد styles.py) ======
        BG_CARD = "#1e2a4a"
        BORDER = "#2a3a5a"
        TEXT_PRIMARY = "#ecf0f1"
        TEXT_SECONDARY = "#bdc3c7"
        TEXT_MUTED = "#7f8c8d"
        BG_DARKER = "#16213e"
        ACCENT = "#3498db"
        INFO = "#1abc9c"
        SUCCESS = "#2ecc71"
        DANGER = "#e74c3c"

        # البطاقة الرئيسية
        card = QFrame()
        card.setStyleSheet(f"""
            QFrame {{
                background-color: {BG_CARD};
                border-radius: 20px;
                border: 1px solid {BORDER};
            }}
        """)
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 35, 30, 35)
        card_layout.setSpacing(10)

        card_layout.addStretch()

        # الشعار
        logo_label = QLabel()
        logo_pixmap = QPixmap("assets/logo.png")
        if not logo_pixmap.isNull():
            logo_pixmap = logo_pixmap.scaled(
                120, 120,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            )
            logo_label.setPixmap(logo_pixmap)
        else:
            logo_label.setText("🛒")
            logo_label.setStyleSheet("font-size: 64px;")
        logo_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        card_layout.addWidget(logo_label)

        # اسم البرنامج
        title_label = QLabel("Swift POS")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title_label.setStyleSheet(f"""
            font-size: 28px;
            font-weight: bold;
            color: {TEXT_PRIMARY};
            letter-spacing: 2px;
        """)
        card_layout.addWidget(title_label)

        # الوصف
        subtitle_label = QLabel("نظام نقاط البيع الاحترافي")
        subtitle_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle_label.setStyleSheet(f"""
            font-size: 14px;
            color: {TEXT_SECONDARY};
            margin-bottom: 10px;
        """)
        card_layout.addWidget(subtitle_label)

        # الفاصل
        line = QFrame()
        line.setFrameShape(QFrame.Shape.HLine)
        line.setStyleSheet(f"background-color: {BORDER}; max-height: 1px; min-height: 1px; margin: 5px 20px;")
        card_layout.addWidget(line)

        # شريط التحميل
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: {BG_DARKER};
                border: 1px solid {BORDER};
                border-radius: 10px;
                height: 8px;
                margin: 8px 0px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1: 0, y1: 0, x2: 1, y2: 0,
                    stop: 0 {ACCENT},
                    stop: 0.5 {INFO},
                    stop: 1 {SUCCESS});
                border-radius: 10px;
            }}
        """)
        card_layout.addWidget(self.progress_bar)

        # حالة التحميل
        self.status_label = QLabel("🚀 جاري التحميل...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet(f"""
            font-size: 12px;
            color: {TEXT_MUTED};
            padding: 4px;
        """)
        card_layout.addWidget(self.status_label)

        # الإصدار
        version_label = QLabel("الإصدار 1.0.0")
        version_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        version_label.setStyleSheet(f"""
            font-size: 11px;
            color: {TEXT_MUTED};
            margin-top: 10px;
        """)
        card_layout.addWidget(version_label)

        card_layout.addStretch()
        main_layout.addWidget(card)

    def _start_loading(self):
        """بدء عملية التحميل (محاكاة)"""
        self._progress_value = 0
        self._update_loading()

    def _update_loading(self):
        """تحديث شريط التحميل تدريجياً"""
        self._progress_value += 2 + (self._progress_value * 0.2)

        if self._progress_value >= 100:
            self._progress_value = 100
            self.progress_bar.setValue(100)
            self.status_label.setText("✅ جاهز!")
            self.status_label.setStyleSheet(f"""
                font-size: 12px;
                color: #2ecc71;
                padding: 4px;
                font-weight: bold;
            """)
            return

        self.progress_bar.setValue(int(self._progress_value))

        if self._progress_value < 20:
            self.status_label.setText("🚀 تهيئة قاعدة البيانات...")
        elif self._progress_value < 40:
            self.status_label.setText("📂 تحميل الإعدادات...")
        elif self._progress_value < 60:
            self.status_label.setText("📦 جلب المنتجات...")
        elif self._progress_value < 80:
            self.status_label.setText("🖥️ تهيئة الأجهزة...")
        else:
            self.status_label.setText("⚡ جاهز للإطلاق...")

        QTimer.singleShot(80, self._update_loading)

    def paintEvent(self, event):
        """إضافة ظل حول النافذة"""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        shadow_size = 20
        rect = self.rect().adjusted(shadow_size, shadow_size, -shadow_size, -shadow_size)

        shadow_color = QColor(0, 0, 0, 50)
        for i in range(shadow_size, 0, -2):
            alpha = 10 + (shadow_size - i) * 2
            shadow_color.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(shadow_color)
            painter.drawRoundedRect(
                rect.adjusted(-i, -i, i, i),
                25, 25
            )

        super().paintEvent(event)