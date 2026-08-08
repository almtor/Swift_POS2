import logging
import time
from typing import Optional, Dict, Any
from enum import Enum

try:
    import serial
    import serial.tools.list_ports
except ImportError:
    serial = None

try:
    from escpos.printer import Usb, Serial, Network, File
    from escpos.exceptions import Error as EscposError
except ImportError:
    Usb = None
    Serial = None
    Network = None
    File = None
    EscposError = Exception

logger = logging.getLogger(__name__)


class CashDrawerConnectionType(Enum):
    USB = "usb"
    SERIAL = "serial"
    NETWORK = "network"
    FILE = "file"
    PRINTER = "printer"


class CashDrawer:
    _instance = None

    def __new__(cls, *args, **kwargs):
        if cls._instance is None:
            cls._instance = super(CashDrawer, cls).__new__(cls)
        return cls._instance

    def __init__(
        self,
        connection_type: CashDrawerConnectionType = CashDrawerConnectionType.USB,
        vendor_id: Optional[int] = None,
        product_id: Optional[int] = None,
        port: Optional[str] = None,
        host: Optional[str] = None,
        timeout: int = 1,
        baudrate: int = 9600,
        bytesize: int = 8,
        parity: str = "N",
        stopbits: int = 1,
        pin: int = 0,
        pulse_duration: int = 200,
        **kwargs
    ):
        if hasattr(self, '_initialized') and self._initialized:
            return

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
        self.pin = pin
        self.pulse_duration = pulse_duration
        self.kwargs = kwargs

        self._printer = None
        self._serial_connection = None
        self._is_connected = False
        self._initialized = True

    def connect(self) -> bool:
        """تأسيس الاتصال بالدرج النقدي"""
        try:
            if self.connection_type == CashDrawerConnectionType.USB:
                if Usb is None:
                    logger.error("مكتبة python-escpos غير مثبتة")
                    return False
                self._printer = Usb(
                    idVendor=self.vendor_id,
                    idProduct=self.product_id,
                    timeout=self.timeout,
                    **self.kwargs
                )
                self._is_connected = True

            elif self.connection_type == CashDrawerConnectionType.SERIAL:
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
                    bytesize=self.bytesize,
                    parity=self._get_parity(),
                    stopbits=self.stopbits,
                    timeout=self.timeout
                )
                self._is_connected = True

            elif self.connection_type == CashDrawerConnectionType.NETWORK:
                if Network is None:
                    logger.error("مكتبة python-escpos غير مثبتة")
                    return False
                self._printer = Network(
                    host=self.host,
                    port=self.kwargs.get('port', 9100),
                    timeout=self.timeout
                )
                self._is_connected = True

            elif self.connection_type == CashDrawerConnectionType.FILE:
                if File is None:
                    logger.error("مكتبة python-escpos غير مثبتة")
                    return False
                self._printer = File(devfile=self.port, **self.kwargs)
                self._is_connected = True

            else:
                logger.error(f"نوع الاتصال غير مدعوم: {self.connection_type}")
                return False

            logger.info(f"تم الاتصال بالدرج النقدي بنجاح عبر {self.connection_type.value}")
            return True

        except Exception as e:
            logger.error(f"فشل الاتصال بالدرج النقدي: {str(e)}")
            self._is_connected = False
            return False

    def disconnect(self) -> None:
        """قطع الاتصال بالدرج النقدي"""
        try:
            if self._printer:
                if hasattr(self._printer, 'close'):
                    self._printer.close()
                self._printer = None

            if self._serial_connection and self._serial_connection.is_open:
                self._serial_connection.close()
                self._serial_connection = None

            self._is_connected = False
            logger.info("تم قطع الاتصال بالدرج النقدي")

        except Exception as e:
            logger.error(f"خطأ أثناء قطع الاتصال: {str(e)}")

    def open(self, pin: Optional[int] = None, pulse_duration: Optional[int] = None) -> bool:
        """
        فتح الدرج النقدي

        المعاملات:
            pin (int, optional): رقم الدبوس (0 أو 1)
            pulse_duration (int, optional): مدة النبضة بالمللي ثانية
        """
        if not self._is_connected:
            if not self.connect():
                logger.error("لا يمكن فتح الدرج: لم يتم الاتصال")
                return False

        pin = pin if pin is not None else self.pin
        pulse_duration = pulse_duration if pulse_duration is not None else self.pulse_duration

        try:
            if self._printer is not None:
                # استخدام python-escpos
                self._printer.cashdraw(pin=pin)
                logger.info(f"تم فتح الدرج النقدي (pin={pin})")
                return True

            elif self._serial_connection is not None and self._serial_connection.is_open:
                # استخدام ESC/POS مباشرة عبر pyserial
                return self._open_via_serial(pin, pulse_duration)

            else:
                logger.error("لا يوجد اتصال نشط بالدرج")
                return False

        except Exception as e:
            logger.error(f"فشل فتح الدرج النقدي: {str(e)}")
            return False

    def _open_via_serial(self, pin: int, pulse_duration: int) -> bool:
        """فتح الدرج عبر الاتصال التسلسلي المباشر"""
        try:
            # أمر ESC/POS لفتح الدرج: ESC p m t1 t2
            # m = pin (0 أو 1)
            # t1 = مدة النبضة (وحدات 2ms)
            # t2 = مدة التوقف (وحدات 2ms)
            t1 = max(1, min(255, pulse_duration // 2))
            t2 = max(1, min(255, pulse_duration // 2))

            command = bytes([0x1B, 0x70, pin, t1, t2])
            self._serial_connection.write(command)
            self._serial_connection.flush()

            logger.info(f"تم فتح الدرج النقدي عبر التسلسلي (pin={pin})")
            return True

        except Exception as e:
            logger.error(f"فشل فتح الدرج عبر التسلسلي: {str(e)}")
            return False

    def is_connected(self) -> bool:
        """التحقق من حالة الاتصال"""
        if self._serial_connection:
            return self._serial_connection.is_open
        return self._is_connected

    def get_status(self) -> Dict[str, Any]:
        """الحصول على حالة الدرج النقدي"""
        status = {
            "connected": self.is_connected(),
            "connection_type": self.connection_type.value,
            "port": self.port,
            "vendor_id": self.vendor_id,
            "product_id": self.product_id,
            "host": self.host,
            "pin": self.pin,
            "pulse_duration": self.pulse_duration
        }
        return status

    @staticmethod
    def _find_serial_ports() -> list:
        """البحث عن المنافذ التسلسلية المتاحة"""
        if serial is None:
            return []

        ports = []
        try:
            for port in serial.tools.list_ports.comports():
                ports.append(port.device)
            return ports
        except Exception as e:
            logger.error(f"خطأ في البحث عن المنافذ التسلسلية: {str(e)}")
            return []

    def _get_parity(self):
        """تحويل رمز التكافؤ إلى كائن serial.PARITY"""
        if serial is None:
            return None
        parity_map = {
            'N': serial.PARITY_NONE,
            'E': serial.PARITY_EVEN,
            'O': serial.PARITY_ODD,
            'M': serial.PARITY_MARK,
            'S': serial.PARITY_SPACE
        }
        return parity_map.get(self.parity.upper(), serial.PARITY_NONE)

    def __enter__(self):
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.disconnect()


class CashDrawerManager:
    """مدير الدرج النقدي - واجهة موحدة للتعامل مع الدرج"""

    _drawer: Optional[CashDrawer] = None

    @classmethod
    def get_drawer(cls) -> Optional[CashDrawer]:
        """الحصول على كائن الدرج النقدي"""
        return cls._drawer

    @classmethod
    def initialize(
        cls,
        connection_type: CashDrawerConnectionType = CashDrawerConnectionType.USB,
        vendor_id: Optional[int] = None,
        product_id: Optional[int] = None,
        port: Optional[str] = None,
        host: Optional[str] = None,
        **kwargs
    ) -> bool:
        """تهيئة مدير الدرج النقدي"""
        try:
            cls._drawer = CashDrawer(
                connection_type=connection_type,
                vendor_id=vendor_id,
                product_id=product_id,
                port=port,
                host=host,
                **kwargs
            )
            return cls._drawer.connect()
        except Exception as e:
            logger.error(f"فشل تهيئة مدير الدرج النقدي: {str(e)}")
            cls._drawer = None
            return False

    @classmethod
    def open_drawer(cls, pin: int = 0, pulse_duration: int = 200) -> bool:
        """فتح الدرج النقدي"""
        if cls._drawer is None:
            logger.error("الدرج النقدي غير مهيأ")
            return False
        return cls._drawer.open(pin=pin, pulse_duration=pulse_duration)

    @classmethod
    def close(cls) -> None:
        """إغلاق الاتصال بالدرج"""
        if cls._drawer:
            cls._drawer.disconnect()
            cls._drawer = None

    @classmethod
    def get_status(cls) -> Dict[str, Any]:
        """الحصول على حالة الدرج النقدي"""
        if cls._drawer:
            return cls._drawer.get_status()
        return {"connected": False, "message": "الدرج غير مهيأ"}

    @classmethod
    def is_connected(cls) -> bool:
        """التحقق من الاتصال بالدرج"""
        if cls._drawer:
            return cls._drawer.is_connected()
        return False