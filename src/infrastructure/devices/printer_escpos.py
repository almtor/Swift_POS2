import logging
import time
from typing import Optional, Dict, Any, List, Union, BinaryIO
from enum import Enum
from io import BytesIO
import os

try:
    from escpos.printer import Usb, Serial, Network, File
    from escpos.exceptions import Error as EscposError
except ImportError:
    Usb = None
    Serial = None
    Network = None
    File = None
    EscposError = Exception

try:
    from PIL import Image, ImageDraw, ImageFont
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

try:
    import qrcode
    HAS_QRCODE = True
except ImportError:
    HAS_QRCODE = False

try:
    import barcode
    from barcode.writer import ImageWriter
    HAS_BARCODE = True
except ImportError:
    HAS_BARCODE = False

logger = logging.getLogger(__name__)


class PrinterConnectionType(Enum):
    USB = "usb"
    SERIAL = "serial"
    NETWORK = "network"
    FILE = "file"


class PrinterFontSize(Enum):
    SMALL = "small"
    MEDIUM = "medium"
    LARGE = "large"
    EXTRA_LARGE = "extra_large"


class PrinterAlign(Enum):
    LEFT = "left"
    CENTER = "center"
    RIGHT = "right"


class ReceiptPrinter:
    """
    فئة للتعامل مع طابعة الفواتير الحرارية (ESC/POS)
    """

    def __init__(
        self,
        connection_type: PrinterConnectionType = PrinterConnectionType.USB,
        vendor_id: Optional[int] = None,
        product_id: Optional[int] = None,
        port: Optional[str] = None,
        host: Optional[str] = None,
        timeout: int = 10,
        baudrate: int = 9600,
        bytesize: int = 8,
        parity: str = "N",
        stopbits: int = 1,
        **kwargs
    ):
        self.connection_type = connection_type
        self.vendor_id = vendor_id
        self.product_id = product_id
        self.port = port
        self.host = host
        self.timeout = timeout
        self.baudrate = baudrate
        self.bytesize = bytesize
        self.parity = parity
        self.stopbits = stopbits
        self.kwargs = kwargs

        self._printer = None
        self._is_connected = False
        self._initialized = False

        self.width = 48  # عرض العمود الافتراضي (48 حرفاً)
        self.profile = None

    def connect(self) -> bool:
        """تأسيس الاتصال بالطابعة"""
        try:
            if self.connection_type == PrinterConnectionType.USB:
                if Usb is None:
                    logger.error("مكتبة python-escpos غير مثبتة")
                    return False
                self._printer = Usb(
                    idVendor=self.vendor_id,
                    idProduct=self.product_id,
                    timeout=self.timeout,
                    **self.kwargs
                )

            elif self.connection_type == PrinterConnectionType.SERIAL:
                if Serial is None:
                    logger.error("مكتبة python-escpos غير مثبتة")
                    return False
                self._printer = Serial(
                    devfile=self.port,
                    baudrate=self.baudrate,
                    bytesize=self.bytesize,
                    parity=self._get_parity_char(),
                    stopbits=self.stopbits,
                    timeout=self.timeout,
                    **self.kwargs
                )

            elif self.connection_type == PrinterConnectionType.NETWORK:
                if Network is None:
                    logger.error("مكتبة python-escpos غير مثبتة")
                    return False
                self._printer = Network(
                    host=self.host,
                    port=self.kwargs.get('port', 9100),
                    timeout=self.timeout
                )

            elif self.connection_type == PrinterConnectionType.FILE:
                if File is None:
                    logger.error("مكتبة python-escpos غير مثبتة")
                    return False
                self._printer = File(
                    devfile=self.port,
                    **self.kwargs
                )

            else:
                logger.error(f"نوع الاتصال غير مدعوم: {self.connection_type}")
                return False

            self._is_connected = True
            self._initialized = True
            logger.info(f"تم الاتصال بالطابعة بنجاح عبر {self.connection_type.value}")
            return True

        except Exception as e:
            logger.error(f"فشل الاتصال بالطابعة: {str(e)}")
            self._is_connected = False
            return False

    def disconnect(self) -> None:
        """قطع الاتصال بالطابعة"""
        try:
            if self._printer:
                if hasattr(self._printer, 'close'):
                    self._printer.close()
                self._printer = None

            self._is_connected = False
            logger.info("تم قطع الاتصال بالطابعة")

        except Exception as e:
            logger.error(f"خطأ أثناء قطع الاتصال: {str(e)}")

    def is_connected(self) -> bool:
        """التحقق من حالة الاتصال بالطابعة"""
        return self._is_connected

    def _ensure_connected(self) -> bool:
        """التأكد من أن الطابعة متصلة"""
        if not self._is_connected:
            return self.connect()
        return True

    def _get_parity_char(self) -> str:
        """الحصول على رمز التكافؤ للاتصال التسلسلي"""
        parity_map = {
            'N': 'N',
            'E': 'E',
            'O': 'O',
            'M': 'M',
            'S': 'S'
        }
        return parity_map.get(self.parity.upper(), 'N')

    # ------------------------------
    # دوال الطباعة الأساسية
    # ------------------------------

    def print_text(self, text: str, align: PrinterAlign = PrinterAlign.LEFT) -> bool:
        """طباعة نص عادي"""
        if not self._ensure_connected():
            return False

        try:
            align_map = {
                PrinterAlign.LEFT: 'left',
                PrinterAlign.CENTER: 'center',
                PrinterAlign.RIGHT: 'right'
            }
            self._printer.set(align=align_map[align])
            self._printer.text(text + "\n")
            return True

        except Exception as e:
            logger.error(f"فشل طباعة النص: {str(e)}")
            return False

    def print_bold(self, text: str, align: PrinterAlign = PrinterAlign.LEFT) -> bool:
        """طباعة نص عريض"""
        if not self._ensure_connected():
            return False

        try:
            align_map = {
                PrinterAlign.LEFT: 'left',
                PrinterAlign.CENTER: 'center',
                PrinterAlign.RIGHT: 'right'
            }
            self._printer.set(align=align_map[align], bold=True)
            self._printer.text(text + "\n")
            self._printer.set(bold=False)
            return True

        except Exception as e:
            logger.error(f"فشل طباعة النص العريض: {str(e)}")
            return False

    def print_double_width(self, text: str, align: PrinterAlign = PrinterAlign.CENTER) -> bool:
        """طباعة نص بعرض مزدوج"""
        if not self._ensure_connected():
            return False

        try:
            align_map = {
                PrinterAlign.LEFT: 'left',
                PrinterAlign.CENTER: 'center',
                PrinterAlign.RIGHT: 'right'
            }
            self._printer.set(align=align_map[align], double_width=True, bold=True)
            self._printer.text(text + "\n")
            self._printer.set(double_width=False, bold=False)
            return True

        except Exception as e:
            logger.error(f"فشل طباعة النص بعرض مزدوج: {str(e)}")
            return False

    def print_header(self, text: str) -> bool:
        """طباعة رأسية (بخط عريض ومحاذاة للوسط)"""
        return self.print_double_width(text, PrinterAlign.CENTER)

    def print_separator(self, char: str = "-", length: int = 48) -> bool:
        """طباعة خط فاصل"""
        if not self._ensure_connected():
            return False

        try:
            self._printer.text(char * min(length, self.width) + "\n")
            return True

        except Exception as e:
            logger.error(f"فشل طباعة الفاصل: {str(e)}")
            return False

    def print_empty_line(self, count: int = 1) -> bool:
        """طباعة سطور فارغة"""
        if not self._ensure_connected():
            return False

        try:
            for _ in range(count):
                self._printer.text("\n")
            return True

        except Exception as e:
            logger.error(f"فشل طباعة السطور الفارغة: {str(e)}")
            return False

    def print_barcode(self, code: str, barcode_type: str = "CODE128", height: int = 100) -> bool:
        """
        طباعة باركود

        المعاملات:
            code (str): قيمة الباركود
            barcode_type (str): نوع الباركود (CODE128, EAN13, UPC-A, إلخ)
            height (int): ارتفاع الباركود
        """
        if not self._ensure_connected():
            return False

        try:
            self._printer.barcode(
                code=code,
                bc=barcode_type,
                height=height,
                width=2,
                pos='BELOW'
            )
            return True

        except Exception as e:
            logger.error(f"فشل طباعة الباركود: {str(e)}")
            return False

    def print_qr_code(self, data: str, size: int = 5, ec_level: str = 'H') -> bool:
        """
        طباعة رمز QR

        المعاملات:
            data (str): البيانات المراد تشفيرها
            size (int): حجم الرمز (1-10)
            ec_level (str): مستوى تصحيح الخطأ (L, M, Q, H)
        """
        if not self._ensure_connected():
            return False

        try:
            self._printer.qr(
                data=data,
                size=size,
                native=True,
                ec=ec_level
            )
            return True

        except Exception as e:
            logger.error(f"فشل طباعة رمز QR: {str(e)}")
            return False

    def print_image(self, image_path: str, width: int = 384) -> bool:
        """
        طباعة صورة (شعار المحل)

        المعاملات:
            image_path (str): مسار ملف الصورة
            width (int): عرض الصورة بالبكسل
        """
        if not self._ensure_connected():
            return False

        if not HAS_PIL:
            logger.error("مكتبة PIL غير مثبتة (مطلوبة لطباعة الصور)")
            return False

        try:
            if not os.path.exists(image_path):
                logger.error(f"ملف الصورة غير موجود: {image_path}")
                return False

            image = Image.open(image_path)

            # تحويل الصورة إلى تدرج رمادي لطباعة أحادية اللون
            if image.mode != 'L':
                image = image.convert('L')

            # تغيير الحجم ليتناسب مع عرض الطابعة
            aspect_ratio = image.height / image.width
            new_height = int(width * aspect_ratio)
            image = image.resize((width, new_height), Image.Resampling.LANCZOS)

            # طباعة الصورة
            self._printer.image(image)
            return True

        except Exception as e:
            logger.error(f"فشل طباعة الصورة: {str(e)}")
            return False

    def print_logo(self, logo_path: str, width: int = 384) -> bool:
        """طباعة شعار المحل في أعلى الإيصال"""
        return self.print_image(logo_path, width)

    def cut(self, full: bool = True) -> bool:
        """قص الورق"""
        if not self._ensure_connected():
            return False

        try:
            if full:
                self._printer.cut()
            else:
                self._printer.partial_cut()
            return True

        except Exception as e:
            logger.error(f"فشل قص الورق: {str(e)}")
            return False

    def open_cash_drawer(self, pin: int = 0) -> bool:
        """فتح الدرج النقدي"""
        if not self._ensure_connected():
            return False

        try:
            self._printer.cashdraw(pin=pin)
            return True

        except Exception as e:
            logger.error(f"فشل فتح الدرج النقدي: {str(e)}")
            return False

    def reset(self) -> bool:
        """إعادة ضبط الطابعة"""
        if not self._ensure_connected():
            return False

        try:
            self._printer.reset()
            return True

        except Exception as e:
            logger.error(f"فشل إعادة ضبط الطابعة: {str(e)}")
            return False

    def feed(self, lines: int = 1) -> bool:
        """إطعام الورق (تقديم)"""
        if not self._ensure_connected():
            return False

        try:
            for _ in range(lines):
                self._printer.text("\n")
            return True

        except Exception as e:
            logger.error(f"فشل إطعام الورق: {str(e)}")
            return False

    # ------------------------------
    # دوال تنسيق متقدمة
    # ------------------------------

    def print_table(
        self,
        columns: List[Dict[str, Any]],
        alignments: List[PrinterAlign] = None
    ) -> bool:
        """
        طباعة جدول مبسط

        المعاملات:
            columns (List[Dict]): قائمة الأعمدة، كل عمود يحتوي على text و width
            alignments (List[PrinterAlign]): محاذاة كل عمود
        """
        if not self._ensure_connected():
            return False

        try:
            if alignments is None:
                alignments = [PrinterAlign.LEFT] * len(columns)

            total_width = sum(col['width'] for col in columns)
            if total_width > self.width:
                logger.warning(f"عرض الجدول ({total_width}) يتجاوز عرض الطابعة ({self.width})")

            line = ""
            for i, col in enumerate(columns):
                text = col['text'][:col['width']]
                width = col['width']

                if alignments[i] == PrinterAlign.RIGHT:
                    line += text.rjust(width)
                elif alignments[i] == PrinterAlign.CENTER:
                    line += text.center(width)
                else:
                    line += text.ljust(width)

            self._printer.text(line + "\n")
            return True

        except Exception as e:
            logger.error(f"فشل طباعة الجدول: {str(e)}")
            return False

    # ------------------------------
    # طباعة إيصال كامل
    # ------------------------------

    def print_receipt(
        self,
        store_info: Dict[str, str],
        invoice_data: Dict[str, Any],
        items: List[Dict[str, Any]],
        totals: Dict[str, float],
        footer_message: Optional[str] = None,
        print_qr: bool = False
    ) -> bool:
        """
        طباعة إيصال مبيعات كامل

        المعاملات:
            store_info (Dict): معلومات المحل (name, phone, address, social)
            invoice_data (Dict): بيانات الفاتورة (number, date, cashier, customer)
            items (List[Dict]): قائمة المنتجات المباعة
            totals (Dict): المجاميع (subtotal, discount, tax, total, profit)
            footer_message (str): رسالة أسفل الإيصال
            print_qr (bool): طباعة رمز QR للفاتورة
        """
        if not self._ensure_connected():
            return False

        try:
            # رأس الإيصال
            self.print_header(store_info.get('name', 'المحل التجاري'))
            self.print_separator("=")

            # معلومات المحل
            if store_info.get('phone'):
                self.print_text(f"هاتف: {store_info['phone']}")
            if store_info.get('address'):
                self.print_text(f"العنوان: {store_info['address']}")

            self.print_empty_line(1)

            # معلومات الفاتورة
            self.print_text(f"الفاتورة: {invoice_data.get('number', '')}")
            self.print_text(f"التاريخ: {invoice_data.get('date', '')}")
            self.print_text(f"الكاشير: {invoice_data.get('cashier', '')}")
            if invoice_data.get('customer'):
                self.print_text(f"العميل: {invoice_data['customer']}")

            self.print_separator("-")

            # رأس المنتجات
            self.print_table([
                {'text': 'المنتج', 'width': 20},
                {'text': 'الكمية', 'width': 8},
                {'text': 'السعر', 'width': 10},
                {'text': 'الإجمالي', 'width': 10}
            ])

            self.print_separator("-")

            # المنتجات
            for item in items:
                name = item.get('name', '')[:20]
                qty = f"{item.get('quantity', 0)} {item.get('unit', '')}"
                price = f"{item.get('price', 0):.2f}"
                total = f"{item.get('total', 0):.2f}"

                self.print_table([
                    {'text': name, 'width': 20},
                    {'text': qty, 'width': 8},
                    {'text': price, 'width': 10},
                    {'text': total, 'width': 10}
                ])

            self.print_separator("=")

            # المجاميع
            if totals.get('subtotal', 0) > 0:
                self.print_table([
                    {'text': 'المجموع الفرعي:', 'width': 30},
                    {'text': f"{totals['subtotal']:.2f}", 'width': 18}
                ])

            if totals.get('discount', 0) > 0:
                self.print_table([
                    {'text': 'الخصم:', 'width': 30},
                    {'text': f"-{totals['discount']:.2f}", 'width': 18}
                ])

            if totals.get('tax', 0) > 0:
                self.print_table([
                    {'text': 'الضريبة:', 'width': 30},
                    {'text': f"{totals['tax']:.2f}", 'width': 18}
                ])

            self.print_bold("=" * self.width)
            self.print_table([
                {'text': 'الإجمالي:', 'width': 30},
                {'text': f"{totals['total']:.2f}", 'width': 18}
            ])

            if totals.get('payment_method'):
                self.print_text(f"طريقة الدفع: {totals['payment_method']}")

            self.print_empty_line(1)

            # طريقة الدفع والمبلغ المدفوع
            if totals.get('paid_amount', 0) > 0:
                self.print_table([
                    {'text': 'المدفوع:', 'width': 30},
                    {'text': f"{totals['paid_amount']:.2f}", 'width': 18}
                ])
                if totals.get('change_amount', 0) > 0:
                    self.print_table([
                        {'text': 'الباقي:', 'width': 30},
                        {'text': f"{totals['change_amount']:.2f}", 'width': 18}
                    ])

            self.print_separator("=")

            # رسالة المحل
            if footer_message:
                self.print_text(footer_message, PrinterAlign.CENTER)

            # شكراً
            self.print_text("شكراً لزيارتكم", PrinterAlign.CENTER)

            self.print_empty_line(1)

            # QR Code (إذا كان مطلوباً)
            if print_qr and invoice_data.get('number'):
                qr_data = f"INV:{invoice_data['number']}|TOTAL:{totals['total']:.2f}|DATE:{invoice_data.get('date', '')}"
                self.print_qr_code(qr_data)

            self.print_empty_line(2)
            self.cut()

            return True

        except Exception as e:
            logger.error(f"فشل طباعة الإيصال: {str(e)}")
            return False

    # ------------------------------
    # دوال إضافية
    # ------------------------------

    def get_status(self) -> Dict[str, Any]:
        """الحصول على حالة الطابعة"""
        status = {
            "connected": self._is_connected,
            "connection_type": self.connection_type.value,
            "vendor_id": self.vendor_id,
            "product_id": self.product_id,
            "port": self.port,
            "host": self.host,
            "width": self.width
        }
        return status

    def test_print(self) -> bool:
        """طباعة صفحة اختبار"""
        if not self._ensure_connected():
            return False

        try:
            self.print_header("اختبار الطابعة")
            self.print_separator("=")
            self.print_text("نوع الاتصال: " + self.connection_type.value)
            self.print_text(f"عرض الصفحة: {self.width}")
            self.print_text("جاري اختبار جميع الميزات...")
            self.print_empty_line(1)

            # اختبار الخطوط
            self.print_text("نص عادي")
            self.print_bold("نص عريض")
            self.print_double_width("نص عرض مزدوج")

            # اختبار الباركود
            self.print_text("\nاختبار الباركود:")
            self.print_barcode("1234567890", height=80)

            # اختبار QR
            self.print_text("\nاختبار رمز QR:")
            self.print_qr_code("Swift POS Test")

            self.print_separator("=")
            self.print_text("انتهى الاختبار بنجاح", PrinterAlign.CENTER)
            self.print_empty_line(2)
            self.cut()

            return True

        except Exception as e:
            logger.error(f"فشل اختبار الطابعة: {str(e)}")
            return False

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


class PrinterManager:
    """مدير الطابعة - واجهة موحدة للتعامل مع الطابعة الحرارية"""

    _printer: Optional[ReceiptPrinter] = None

    @classmethod
    def get_printer(cls) -> Optional[ReceiptPrinter]:
        """الحصول على كائن الطابعة"""
        return cls._printer

    @classmethod
    def initialize(
        cls,
        connection_type: PrinterConnectionType = PrinterConnectionType.USB,
        vendor_id: Optional[int] = None,
        product_id: Optional[int] = None,
        port: Optional[str] = None,
        host: Optional[str] = None,
        **kwargs
    ) -> bool:
        """تهيئة مدير الطابعة"""
        try:
            cls._printer = ReceiptPrinter(
                connection_type=connection_type,
                vendor_id=vendor_id,
                product_id=product_id,
                port=port,
                host=host,
                **kwargs
            )
            return cls._printer.connect()
        except Exception as e:
            logger.error(f"فشل تهيئة مدير الطابعة: {str(e)}")
            cls._printer = None
            return False

    @classmethod
    def print_receipt(cls, **kwargs) -> bool:
        """طباعة إيصال"""
        if cls._printer is None:
            logger.error("الطابعة غير مهيأة")
            return False
        return cls._printer.print_receipt(**kwargs)

    @classmethod
    def print_text(cls, text: str, align: PrinterAlign = PrinterAlign.LEFT) -> bool:
        """طباعة نص"""
        if cls._printer is None:
            logger.error("الطابعة غير مهيأة")
            return False
        return cls._printer.print_text(text, align)

    @classmethod
    def print_barcode(cls, code: str, **kwargs) -> bool:
        """طباعة باركود"""
        if cls._printer is None:
            logger.error("الطابعة غير مهيأة")
            return False
        return cls._printer.print_barcode(code, **kwargs)

    @classmethod
    def print_qr_code(cls, data: str, **kwargs) -> bool:
        """طباعة رمز QR"""
        if cls._printer is None:
            logger.error("الطابعة غير مهيأة")
            return False
        return cls._printer.print_qr_code(data, **kwargs)

    @classmethod
    def cut(cls, full: bool = True) -> bool:
        """قص الورق"""
        if cls._printer is None:
            logger.error("الطابعة غير مهيأة")
            return False
        return cls._printer.cut(full)

    @classmethod
    def open_cash_drawer(cls, pin: int = 0) -> bool:
        """فتح الدرج النقدي"""
        if cls._printer is None:
            logger.error("الطابعة غير مهيأة")
            return False
        return cls._printer.open_cash_drawer(pin)

    @classmethod
    def close(cls) -> None:
        """إغلاق الاتصال بالطابعة"""
        if cls._printer:
            cls._printer.disconnect()
            cls._printer = None

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        """الحصول على حالة الطابعة"""
        if cls._printer:
            return cls._printer.get_status()
        return {"connected": False, "message": "الطابعة غير مهيأة"}

    @classmethod
    def is_connected(cls) -> bool:
        """التحقق من الاتصال بالطابعة"""
        if cls._printer:
            return cls._printer.is_connected()
        return False

    @classmethod
    def test_print(cls) -> bool:
        """طباعة صفحة اختبار"""
        if cls._printer is None:
            logger.error("الطابعة غير مهيأة")
            return False
        return cls._printer.test_print()