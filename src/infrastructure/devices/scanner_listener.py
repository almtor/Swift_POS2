import logging
import threading
import time
import queue
from typing import Optional, Callable, Dict, Any, List
from enum import Enum

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

try:
    from pynput import keyboard
    HAS_PYNPUT = True
except ImportError:
    HAS_PYNPUT = False

try:
    import hid
    HAS_HID = True
except ImportError:
    HAS_HID = False

logger = logging.getLogger(__name__)


class ScannerConnectionType(Enum):
    KEYBOARD = "keyboard"
    SERIAL = "serial"
    USB_HID = "usb_hid"
    BLUETOOTH = "bluetooth"


class BarcodeScanner:
    """
    فئة للتعامل مع قارئ الباركود
    تدعم: Keyboard Wedge, Serial, USB HID
    """

    def __init__(
        self,
        connection_type: ScannerConnectionType = ScannerConnectionType.KEYBOARD,
        port: Optional[str] = None,
        baudrate: int = 9600,
        timeout: float = 1.0,
        prefix: str = "",
        suffix: str = "\n",
        vendor_id: Optional[int] = None,
        product_id: Optional[int] = None,
        buffer_timeout: float = 0.1
    ):
        self.connection_type = connection_type
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.prefix = prefix
        self.suffix = suffix
        self.vendor_id = vendor_id
        self.product_id = product_id
        self.buffer_timeout = buffer_timeout

        self._is_running = False
        self._listener_thread = None
        self._buffer = ""
        self._last_key_time = 0
        self._callback: Optional[Callable[[str], None]] = None
        self._serial_connection = None
        self._hid_device = None
        self._keyboard_listener = None
        self._keyboard_controller = None
        self._event_queue = queue.Queue()
        self._stop_event = threading.Event()

        self._initialized = False

    def connect(self) -> bool:
        """تأسيس الاتصال بالقارئ"""
        try:
            if self.connection_type == ScannerConnectionType.KEYBOARD:
                if not HAS_PYNPUT:
                    logger.error("مكتبة pynput غير مثبتة (مطلوبة للاستماع للوحة المفاتيح)")
                    return False
                self._initialized = True
                logger.info("تم تهيئة قارئ الباركود (Keyboard Wedge)")
                return True

            elif self.connection_type == ScannerConnectionType.SERIAL:
                if serial is None:
                    logger.error("مكتبة pyserial غير مثبتة")
                    return False

                if self.port is None:
                    ports = self._find_serial_ports()
                    if not ports:
                        logger.error("لم يتم العثور على منافذ تسلسلية")
                        return False
                    self.port = ports[0]

                self._serial_connection = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    timeout=self.timeout
                )
                self._initialized = True
                logger.info(f"تم الاتصال بقارئ الباركود عبر {self.port}")
                return True

            elif self.connection_type == ScannerConnectionType.USB_HID:
                if not HAS_HID:
                    logger.error("مكتبة hid غير مثبتة")
                    return False

                if self.vendor_id is None or self.product_id is None:
                    device = self._find_hid_scanner()
                    if device is None:
                        logger.error("لم يتم العثور على قارئ HID")
                        return False
                    self.vendor_id = device['vendor_id']
                    self.product_id = device['product_id']

                self._hid_device = hid.Device(
                    vendor_id=self.vendor_id,
                    product_id=self.product_id
                )
                self._initialized = True
                logger.info(f"تم الاتصال بقارئ HID (VID:{self.vendor_id}, PID:{self.product_id})")
                return True

            elif self.connection_type == ScannerConnectionType.BLUETOOTH:
                # دعم Bluetooth عبر Serial (RFCOMM)
                if serial is None:
                    logger.error("مكتبة pyserial غير مثبتة")
                    return False

                if self.port is None:
                    logger.error("يجب تحديد منفذ Bluetooth (مثل: COM5)")
                    return False

                self._serial_connection = serial.Serial(
                    port=self.port,
                    baudrate=self.baudrate,
                    timeout=self.timeout
                )
                self._initialized = True
                logger.info(f"تم الاتصال بقارئ Bluetooth عبر {self.port}")
                return True

            else:
                logger.error(f"نوع الاتصال غير مدعوم: {self.connection_type}")
                return False

        except Exception as e:
            logger.error(f"فشل الاتصال بقارئ الباركود: {str(e)}")
            return False

    def disconnect(self) -> None:
        """قطع الاتصال بالقارئ"""
        self.stop()
        self._initialized = False

        try:
            if self._serial_connection and self._serial_connection.is_open:
                self._serial_connection.close()
                self._serial_connection = None

            if self._hid_device:
                self._hid_device.close()
                self._hid_device = None

            logger.info("تم قطع الاتصال بقارئ الباركود")

        except Exception as e:
            logger.error(f"خطأ أثناء قطع الاتصال: {str(e)}")

    def start(self, callback: Callable[[str], None]) -> bool:
        """بدء الاستماع للباركود"""
        if self._is_running:
            logger.warning("القارئ يعمل بالفعل")
            return True

        if not self._initialized:
            if not self.connect():
                return False

        self._callback = callback
        self._is_running = True
        self._stop_event.clear()

        self._listener_thread = threading.Thread(
            target=self._listen_loop,
            daemon=True,
            name="BarcodeScannerThread"
        )
        self._listener_thread.start()

        logger.info("بدأ الاستماع لقارئ الباركود")
        return True

    def stop(self) -> None:
        """إيقاف الاستماع"""
        self._is_running = False
        self._stop_event.set()

        if self._listener_thread and self._listener_thread.is_alive():
            self._listener_thread.join(timeout=2.0)

        if self._keyboard_listener:
            try:
                self._keyboard_listener.stop()
            except Exception:
                pass
            self._keyboard_listener = None

        self._callback = None
        self._buffer = ""
        logger.info("تم إيقاف الاستماع لقارئ الباركود")

    def is_running(self) -> bool:
        """التحقق من حالة الاستماع"""
        return self._is_running

    def _listen_loop(self) -> None:
        """حلقة الاستماع الرئيسية"""
        if self.connection_type == ScannerConnectionType.KEYBOARD:
            self._listen_keyboard()
        elif self.connection_type in [ScannerConnectionType.SERIAL, ScannerConnectionType.BLUETOOTH]:
            self._listen_serial()
        elif self.connection_type == ScannerConnectionType.USB_HID:
            self._listen_hid()

    def _listen_keyboard(self) -> None:
        """الاستماع للباركود عبر لوحة المفاتيح (Keyboard Wedge)"""
        if not HAS_PYNPUT:
            logger.error("مكتبة pynput غير مثبتة")
            return

        try:
            self._keyboard_listener = keyboard.Listener(
                on_press=self._on_key_press,
                on_release=self._on_key_release
            )
            self._keyboard_listener.start()
            self._keyboard_listener.join()

        except Exception as e:
            logger.error(f"خطأ في استماع لوحة المفاتيح: {str(e)}")

    def _on_key_press(self, key) -> None:
        """معالجة ضغط المفتاح"""
        try:
            current_time = time.time()

            # تجاهل المفاتيح إذا مر وقت طويل (لتمييز الباركود عن الكتابة العادية)
            if current_time - self._last_key_time > self.buffer_timeout * 2:
                self._buffer = ""

            self._last_key_time = current_time

            if hasattr(key, 'char') and key.char is not None:
                char = key.char
                self._buffer += char

            # التحقق من السابقة واللاحقة
            if self.prefix and self._buffer.startswith(self.prefix):
                self._buffer = self._buffer[len(self.prefix):]

            if self.suffix and self.suffix in self._buffer:
                barcode = self._buffer.split(self.suffix)[0]
                if barcode:
                    self._callback(barcode)
                self._buffer = ""

        except Exception as e:
            logger.error(f"خطأ في معالجة المفتاح: {str(e)}")

    def _on_key_release(self, key) -> None:
        """معالجة رفع المفتاح (يستخدم لالتقاط Enter)"""
        try:
            if key == keyboard.Key.enter:
                if self._buffer:
                    barcode = self._buffer
                    self._buffer = ""
                    self._callback(barcode)

            elif key == keyboard.Key.space:
                # بعض القارئات تستخدم Space كفاصل
                if self._buffer:
                    barcode = self._buffer
                    self._buffer = ""
                    self._callback(barcode)

        except Exception as e:
            logger.error(f"خطأ في معالجة رفع المفتاح: {str(e)}")

    def _listen_serial(self) -> None:
        """الاستماع للباركود عبر المنفذ التسلسلي"""
        if not self._serial_connection:
            logger.error("الاتصال التسلسلي غير مهيأ")
            return

        try:
            while self._is_running and not self._stop_event.is_set():
                if self._serial_connection.in_waiting > 0:
                    data = self._serial_connection.readline().decode('utf-8', errors='ignore').strip()
                    if data:
                        barcode = data
                        if self.prefix and barcode.startswith(self.prefix):
                            barcode = barcode[len(self.prefix):]
                        if self.suffix and barcode.endswith(self.suffix):
                            barcode = barcode[:-len(self.suffix)]
                        if barcode:
                            self._callback(barcode)
                else:
                    time.sleep(0.05)

        except Exception as e:
            logger.error(f"خطأ في الاستماع التسلسلي: {str(e)}")

    def _listen_hid(self) -> None:
        """الاستماع للباركود عبر USB HID"""
        if not self._hid_device:
            logger.error("جهاز HID غير مهيأ")
            return

        try:
            while self._is_running and not self._stop_event.is_set():
                try:
                    report = self._hid_device.read(64, timeout=100)
                    if report:
                        # فك تشفير تقرير HID (يعتمد على الجهاز)
                        # الطريقة المبسطة: تحويل إلى نص
                        barcode = self._decode_hid_report(report)
                        if barcode:
                            self._callback(barcode)
                except Exception as e:
                    logger.warning(f"خطأ في قراءة HID: {str(e)}")
                    time.sleep(0.05)

        except Exception as e:
            logger.error(f"خطأ في الاستماع HID: {str(e)}")

    def _decode_hid_report(self, report) -> str:
        """فك تشفير تقرير HID إلى نص"""
        # هذه دالة بسيطة، يمكن توسيعها حسب الحاجة
        try:
            # التحويل المباشر للبايتات إلى نص
            result = ''.join(chr(b) for b in report if 32 <= b <= 126)
            if self.prefix and result.startswith(self.prefix):
                result = result[len(self.prefix):]
            if self.suffix and result.endswith(self.suffix):
                result = result[:-len(self.suffix)]
            return result
        except Exception:
            return ""

    @staticmethod
    def _find_serial_ports() -> List[str]:
        """البحث عن المنافذ التسلسلية المتاحة"""
        if serial is None:
            return []
        try:
            return [port.device for port in serial.tools.list_ports.comports()]
        except Exception:
            return []

    @staticmethod
    def _find_hid_scanner() -> Optional[Dict[str, int]]:
        """البحث عن قارئ HID"""
        if not HAS_HID:
            return None

        try:
            for device in hid.enumerate():
                # البحث عن أجهزة تشبه قارئات الباركود
                product_string = device.get('product_string', '').lower()
                vendor_id = device.get('vendor_id')
                product_id = device.get('product_id')

                keywords = ['barcode', 'scanner', 'reader', 'scan', 'honeywell', 'symbol', 'motorola', 'zebra', 'datalogic']

                if any(kw in product_string for kw in keywords):
                    return {
                        'vendor_id': vendor_id,
                        'product_id': product_id,
                        'product_string': product_string
                    }

                # بعض القارئات تظهر كـ Keyboard HID
                if vendor_id and product_id:
                    if vendor_id in [0x0c2e, 0x05e0, 0x1a86]:  # أرقام مشهورة للقارئات
                        return {
                            'vendor_id': vendor_id,
                            'product_id': product_id,
                            'product_string': product_string
                        }

            return None

        except Exception as e:
            logger.error(f"خطأ في البحث عن قارئ HID: {str(e)}")
            return None

    def set_callback(self, callback: Callable[[str], None]) -> None:
        """تعيين دالة الاستدعاء"""
        self._callback = callback

    def get_status(self) -> Dict[str, Any]:
        """الحصول على حالة القارئ"""
        return {
            "connected": self._initialized,
            "running": self._is_running,
            "connection_type": self.connection_type.value,
            "port": self.port,
            "baudrate": self.baudrate,
            "vendor_id": self.vendor_id,
            "product_id": self.product_id,
            "prefix": self.prefix,
            "suffix": self.suffix,
            "buffer_timeout": self.buffer_timeout
        }

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


class ScannerManager:
    """مدير قارئ الباركود - واجهة موحدة للتعامل مع القارئ"""

    _scanner: Optional[BarcodeScanner] = None
    _callback: Optional[Callable[[str], None]] = None

    @classmethod
    def get_scanner(cls) -> Optional[BarcodeScanner]:
        """الحصول على كائن القارئ"""
        return cls._scanner

    @classmethod
    def initialize(
        cls,
        connection_type: ScannerConnectionType = ScannerConnectionType.KEYBOARD,
        port: Optional[str] = None,
        baudrate: int = 9600,
        prefix: str = "",
        suffix: str = "\n",
        vendor_id: Optional[int] = None,
        product_id: Optional[int] = None,
        **kwargs
    ) -> bool:
        """تهيئة مدير القارئ"""
        try:
            cls._scanner = BarcodeScanner(
                connection_type=connection_type,
                port=port,
                baudrate=baudrate,
                prefix=prefix,
                suffix=suffix,
                vendor_id=vendor_id,
                product_id=product_id,
                **kwargs
            )
            return cls._scanner.connect()
        except Exception as e:
            logger.error(f"فشل تهيئة مدير القارئ: {str(e)}")
            cls._scanner = None
            return False

    @classmethod
    def start(cls, callback: Callable[[str], None]) -> bool:
        """بدء الاستماع للباركود"""
        cls._callback = callback
        if cls._scanner is None:
            logger.error("القارئ غير مهيأ")
            return False
        return cls._scanner.start(callback)

    @classmethod
    def stop(cls) -> None:
        """إيقاف الاستماع للباركود"""
        if cls._scanner:
            cls._scanner.stop()
        cls._callback = None

    @classmethod
    def close(cls) -> None:
        """إغلاق الاتصال بالقارئ"""
        if cls._scanner:
            cls._scanner.disconnect()
            cls._scanner = None
        cls._callback = None

    @classmethod
    def is_running(cls) -> bool:
        """التحقق من حالة الاستماع"""
        if cls._scanner:
            return cls._scanner.is_running()
        return False

    @classmethod
    def is_connected(cls) -> bool:
        """التحقق من الاتصال بالقارئ"""
        if cls._scanner:
            return cls._scanner._initialized
        return False

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        """الحصول على حالة القارئ"""
        if cls._scanner:
            return cls._scanner.get_status()
        return {"connected": False, "message": "القارئ غير مهيأ"}

    @classmethod
    def set_prefix(cls, prefix: str) -> None:
        """تعيين البادئة للباركود"""
        if cls._scanner:
            cls._scanner.prefix = prefix

    @classmethod
    def set_suffix(cls, suffix: str) -> None:
        """تعيين اللاحقة للباركود"""
        if cls._scanner:
            cls._scanner.suffix = suffix

    @classmethod
    def test(cls) -> bool:
        """اختبار القارئ (محاكاة قراءة باركود)"""
        if cls._callback:
            # محاكاة قراءة باركود
            cls._callback("1234567890")
            return True
        return False


# دالة مساعدة للاستخدام السريع في واجهة المستخدم
def get_scanner_callback(callback: Callable[[str], None]) -> bool:
    """
    دالة مساعدة لبدء القارئ مع دالة استدعاء

    المعاملات:
        callback (Callable): دالة تستقبل الباركود المقروء

    العوائد:
        bool: نجاح بدء القارئ
    """
    if ScannerManager._scanner is None:
        if not ScannerManager.initialize():
            return False
    return ScannerManager.start(callback)