import sqlite3
import os
import logging
import threading
from typing import Optional, List, Dict, Any, Tuple

logger = logging.getLogger(__name__)


class DatabaseManager:
    _connections = {}  # thread_id -> connection
    _lock = threading.Lock()
    _db_path: str = "data/pos_system.db"
    _initialized = False

    @classmethod
    def get_connection(cls) -> sqlite3.Connection:
        """الحصول على اتصال بقاعدة البيانات مناسب للخيط الحالي"""
        thread_id = threading.get_ident()
        with cls._lock:
            if thread_id not in cls._connections:
                # إنشاء اتصال جديد لهذا الخيط
                cls._ensure_directory_exists()
                conn = sqlite3.connect(cls._db_path, check_same_thread=False)
                conn.row_factory = sqlite3.Row
                cls._enable_pragmas(conn)
                cls._initialize_database(conn)
                cls._connections[thread_id] = conn
                logger.debug(f"تم إنشاء اتصال جديد للخيط {thread_id}")
            return cls._connections[thread_id]

    @classmethod
    def _ensure_directory_exists(cls):
        directory = os.path.dirname(cls._db_path)
        if directory and not os.path.exists(directory):
            os.makedirs(directory)

    @classmethod
    def _enable_pragmas(cls, conn):
        conn.execute("PRAGMA foreign_keys = ON")
        conn.execute("PRAGMA journal_mode = WAL")
        conn.execute("PRAGMA synchronous = NORMAL")
        conn.execute("PRAGMA cache_size = -10000")
        conn.execute("PRAGMA temp_store = MEMORY")

    @classmethod
    def close_connection_for_thread(cls, thread_id: Optional[int] = None):
        """إغلاق اتصال خيط معين (أو الخيط الحالي)"""
        if thread_id is None:
            thread_id = threading.get_ident()
        with cls._lock:
            if thread_id in cls._connections:
                try:
                    cls._connections[thread_id].close()
                except Exception as e:
                    logger.error(f"خطأ في إغلاق الاتصال للخيط {thread_id}: {str(e)}")
                del cls._connections[thread_id]
                logger.debug(f"تم إغلاق اتصال الخيط {thread_id}")

    @classmethod
    def close_all_connections(cls):
        """إغلاق جميع الاتصالات (عند إنهاء البرنامج)"""
        with cls._lock:
            for tid, conn in list(cls._connections.items()):
                try:
                    conn.close()
                except Exception as e:
                    logger.error(f"خطأ في إغلاق الاتصال للخيط {tid}: {str(e)}")
            cls._connections.clear()

    @classmethod
    def _initialize_database(cls, conn):
        """إنشاء الجداول والإعدادات الافتراضية (للاتصال الجديد)"""
        cursor = conn.cursor()

        # ====== جدول المستخدمين ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'cashier',
                permissions TEXT DEFAULT '{}',
                is_active INTEGER DEFAULT 1,
                notes TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ====== جدول المنتجات ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'مواد غذائية',
                barcode TEXT UNIQUE,
                description TEXT,
                base_unit TEXT NOT NULL DEFAULT 'قطعة',
                pack_size INTEGER DEFAULT 1,
                uoms TEXT DEFAULT '{}',
                purchase_cost REAL DEFAULT 0.0,
                pack_cost REAL DEFAULT NULL,
                sell_price_unit REAL DEFAULT 0.0,
                sell_price_pack REAL DEFAULT NULL,
                average_cost REAL DEFAULT 0.0,
                min_stock REAL DEFAULT 0.0,
                current_stock REAL DEFAULT 0.0,
                max_stock REAL DEFAULT NULL,
                is_active INTEGER DEFAULT 1,
                is_pack_item INTEGER DEFAULT 0,
                expiry_days INTEGER DEFAULT NULL,
                supplier TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ====== جدول الفواتير ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                number TEXT NOT NULL UNIQUE,
                user_id INTEGER NOT NULL,
                customer_id INTEGER DEFAULT NULL,
                date_time TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                subtotal REAL DEFAULT 0.0,
                discount_amount REAL DEFAULT 0.0,
                tax_amount REAL DEFAULT 0.0,
                total_amount REAL DEFAULT 0.0,
                payment_method TEXT DEFAULT 'نقدي',
                notes TEXT DEFAULT '',
                profit REAL DEFAULT 0.0,
                is_return INTEGER DEFAULT 0,
                is_fully_returned INTEGER DEFAULT 0,
                original_invoice_number TEXT DEFAULT NULL,
                original_invoice_id INTEGER DEFAULT NULL,
                return_invoice_number TEXT DEFAULT NULL,
                return_type TEXT DEFAULT NULL,
                is_manager_override INTEGER DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ====== جدول عناصر الفواتير ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS sale_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                invoice_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity REAL DEFAULT 1.0,
                unit_name TEXT DEFAULT 'قطعة',
                quantity_base REAL DEFAULT 1.0,
                selling_price REAL DEFAULT 0.0,
                unit_cost REAL DEFAULT 0.0,
                subtotal REAL DEFAULT 0.0,
                cost REAL DEFAULT 0.0,
                profit REAL DEFAULT 0.0,
                returned_quantity REAL DEFAULT 0.0,
                conversion_factor REAL DEFAULT 1.0,
                FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)

        # ====== إضافة أعمدة جديدة للتوافق مع المرتجعات ======
        try:
            cursor.execute("ALTER TABLE sale_items ADD COLUMN returned_quantity REAL DEFAULT 0.0")
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("ALTER TABLE invoices ADD COLUMN is_fully_returned INTEGER DEFAULT 0")
        except sqlite3.OperationalError:
            pass

        try:
            cursor.execute("ALTER TABLE invoices ADD COLUMN return_invoice_number TEXT DEFAULT NULL")
        except sqlite3.OperationalError:
            pass

        # ====== جدول حركات المخزون ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS inventory_movements (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                movement_type TEXT NOT NULL,
                quantity REAL NOT NULL,
                unit_display TEXT DEFAULT '',
                quantity_display REAL DEFAULT 0.0,
                cost REAL DEFAULT 0.0,
                invoice_number TEXT DEFAULT NULL,
                expiry_date TEXT DEFAULT NULL,
                notes TEXT DEFAULT '',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (product_id) REFERENCES products(id),
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ====== جدول سجل التدقيق ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS audit_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                details TEXT DEFAULT '',
                ip_address TEXT DEFAULT '',
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ====== جدول إحصائيات اليوم ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS daily_stats (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date DATE NOT NULL UNIQUE,
                invoice_count INTEGER DEFAULT 0,
                total_sales REAL DEFAULT 0.0,
                total_profit REAL DEFAULT 0.0,
                total_items REAL DEFAULT 0.0,
                cash_amount REAL DEFAULT 0.0,
                card_amount REAL DEFAULT 0.0,
                return_count INTEGER DEFAULT 0,
                return_amount REAL DEFAULT 0.0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ====== جدول الإعدادات ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS settings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL UNIQUE,
                value TEXT NOT NULL,
                description TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ====== جدول الفواتير المعلقة ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pending_invoices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                data TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id)
            )
        """)

        # ====== جدول المرتجعات (جديد) ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS returns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                return_number TEXT NOT NULL UNIQUE,
                original_invoice_id INTEGER NOT NULL,
                original_invoice_number TEXT NOT NULL,
                user_id INTEGER NOT NULL,
                customer_id INTEGER DEFAULT NULL,
                return_type TEXT NOT NULL,
                total_refund REAL DEFAULT 0.0,
                notes TEXT DEFAULT '',
                is_manager_override INTEGER DEFAULT 0,
                return_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (original_invoice_id) REFERENCES invoices(id),
                FOREIGN KEY (user_id) REFERENCES users(id),
                FOREIGN KEY (customer_id) REFERENCES customers(id)
            )
        """)

        # ====== جدول عناصر المرتجعات (جديد) ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS return_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                return_id INTEGER NOT NULL,
                sale_item_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                quantity_returned REAL DEFAULT 0.0,
                unit_name TEXT DEFAULT 'قطعة',
                quantity_base_returned REAL DEFAULT 0.0,
                refund_amount REAL DEFAULT 0.0,
                FOREIGN KEY (return_id) REFERENCES returns(id) ON DELETE CASCADE,
                FOREIGN KEY (sale_item_id) REFERENCES sale_items(id),
                FOREIGN KEY (product_id) REFERENCES products(id)
            )
        """)

        # ====== جدول العملاء ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS customers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                phone TEXT DEFAULT '',
                email TEXT DEFAULT '',
                address TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                credit_balance REAL DEFAULT 0.0,
                is_active INTEGER DEFAULT 1,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ====== جدول نقاط الولاء ======
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS loyalty_points (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_id INTEGER NOT NULL,
                points INTEGER DEFAULT 0,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (customer_id) REFERENCES customers(id) ON DELETE CASCADE
            )
        """)

        # ====== إنشاء المستخدم الافتراضي ======
        cls._create_default_admin_user(cursor)

        # ====== إنشاء الإعدادات الافتراضية ======
        cls._create_default_settings(cursor)

        conn.commit()

    @classmethod
    def _create_default_admin_user(cls, cursor):
        cursor.execute("SELECT COUNT(*) FROM users WHERE username = 'admin'")
        if cursor.fetchone()[0] == 0:
            import hashlib
            password_hash = hashlib.sha256("admin123".encode()).hexdigest()
            cursor.execute("""
                INSERT INTO users (full_name, username, password_hash, role, permissions)
                VALUES (?, ?, ?, ?, ?)
            """, ("المدير العام", "admin", password_hash, "admin", '{"all": true}'))

    @classmethod
    def _create_default_settings(cls, cursor):
        default_settings = [
            ("store_name", "سوبرماركت الأمانة", "اسم المركز التجاري"),
            ("store_phone", "07701234567", "رقم الهاتف"),
            ("store_address", "بغداد, العراق", "العنوان"),
            ("store_social_instagram", "", "حساب إنستغرام"),
            ("store_social_facebook", "", "حساب فيسبوك"),
            ("store_footer_message", "شكراً لزيارتكم", "رسالة أسفل الإيصال"),
            ("default_tax_rate", "0.0", "نسبة الضريبة الافتراضية"),
            ("is_tax_inclusive", "0", "هل الضريبة مضمنة في السعر"),
            ("max_discount_percentage", "10.0", "الحد الأقصى للخصم بدون صلاحية مدير"),
            ("return_days_limit", "7", "عدد أيام الإرجاع المسموحة"),
            ("allow_negative_stock", "0", "السماح بالبيع بالسالب"),
            ("backup_path", "backups", "مسار النسخ الاحتياطي"),
            ("max_backup_count", "5", "الحد الأقصى لعدد النسخ الاحتياطية"),
            ("auto_backup_on_exit", "1", "النسخ التلقائي عند الإغلاق"),
            ("auto_print_receipt", "1", "طباعة الإيصال تلقائياً بعد الدفع"),
            ("clear_cart_after_payment", "1", "تفريغ السلة بعد الدفع"),
            ("default_payment_method", "نقدي", "وسيلة الدفع الافتراضية")
        ]

        for key, value, desc in default_settings:
            cursor.execute("""
                INSERT OR IGNORE INTO settings (key, value, description)
                VALUES (?, ?, ?)
            """, (key, value, desc))

    # ========== دوال مساعدة لتنفيذ الاستعلامات ==========

    @classmethod
    def execute_query(cls, query: str, params: Optional[tuple] = None) -> List[Dict[str, Any]]:
        conn = cls.get_connection()
        cursor = conn.cursor()
        try:
            if params is None:
                cursor.execute(query)
            else:
                cursor.execute(query, params)
            conn.commit()
            return [dict(row) for row in cursor.fetchall()]
        except sqlite3.Error as e:
            logger.error(f"SQL Error: {e}")
            logger.error(f"Query: {query}")
            conn.rollback()
            raise

    @classmethod
    def execute_one(cls, query: str, params: Optional[tuple] = None) -> Optional[Dict[str, Any]]:
        results = cls.execute_query(query, params)
        return results[0] if results else None

    @classmethod
    def execute_many(cls, query: str, params_list: List[tuple]) -> List[Dict[str, Any]]:
        conn = cls.get_connection()
        cursor = conn.cursor()
        try:
            cursor.executemany(query, params_list)
            conn.commit()
            if cursor.description:
                return [dict(row) for row in cursor.fetchall()]
            return []
        except sqlite3.Error as e:
            logger.error(f"SQL Error (executemany): {e}")
            conn.rollback()
            raise

    @classmethod
    def execute_scalar(cls, query: str, params: Optional[tuple] = None):
        conn = cls.get_connection()
        cursor = conn.cursor()
        try:
            if params:
                cursor.execute(query, params)
            else:
                cursor.execute(query)
            result = cursor.fetchone()
            conn.commit()
            return result[0] if result else None
        except sqlite3.Error as e:
            logger.error(f"SQL Error: {e}")
            conn.rollback()
            raise

    @classmethod
    def transaction(cls, queries_and_params: List[tuple]) -> bool:
        conn = cls.get_connection()
        cursor = conn.cursor()
        try:
            for query, params in queries_and_params:
                cursor.execute(query, params)
            conn.commit()
            return True
        except sqlite3.Error as e:
            logger.error(f"Transaction failed: {e}")
            conn.rollback()
            return False

    @classmethod
    def vacuum(cls) -> None:
        conn = cls.get_connection()
        conn.execute("VACUUM")
        conn.commit()

    @classmethod
    def get_last_insert_id(cls) -> int:
        return cls.execute_scalar("SELECT last_insert_rowid()")

    @classmethod
    def reset_database(cls) -> None:
        cls.close_all_connections()
        if os.path.exists(cls._db_path):
            os.remove(cls._db_path)
            logger.info(f"Database removed: {cls._db_path}")