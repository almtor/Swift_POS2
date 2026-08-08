import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from infrastructure.db.database_connection import DatabaseManager

logger = logging.getLogger(__name__)


class ReturnRepository:
    """مستودع معالجة المرتجعات (Returns)"""

    @staticmethod
    def create_return(return_data: Dict[str, Any]) -> int:
        """
        إنشاء سجل إرجاع جديد في قاعدة البيانات

        return_data يحتوي على:
            - return_number (str): رقم فاتورة الإرجاع
            - original_invoice_id (int): معرف الفاتورة الأصلية
            - original_invoice_number (str): رقم الفاتورة الأصلية
            - user_id (int): معرف المستخدم
            - customer_id (int, optional): معرف العميل
            - return_type (str): نوع الإرجاع (cash, credit, exchange)
            - total_refund (float): المبلغ المسترد
            - notes (str): ملاحظات
            - is_manager_override (bool): هل تم باستخدام صلاحية المدير
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO returns (
                    return_number, original_invoice_id, original_invoice_number,
                    user_id, customer_id, return_type, total_refund,
                    notes, is_manager_override
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                return_data.get("return_number"),
                return_data.get("original_invoice_id"),
                return_data.get("original_invoice_number"),
                return_data.get("user_id"),
                return_data.get("customer_id"),
                return_data.get("return_type", "cash"),
                return_data.get("total_refund", 0.0),
                return_data.get("notes", ""),
                1 if return_data.get("is_manager_override", False) else 0
            ))

            conn.commit()
            return_id = cursor.lastrowid

            # تسجيل عناصر الإرجاع
            items = return_data.get("items", [])
            for item in items:
                ReturnRepository.add_return_item(return_id, item)

            return return_id

        except Exception as e:
            logger.error(f"خطأ في إنشاء سجل الإرجاع: {str(e)}")
            return 0

    @staticmethod
    def add_return_item(return_id: int, item_data: Dict[str, Any]) -> int:
        """
        إضافة عنصر إلى فاتورة الإرجاع

        item_data يحتوي على:
            - sale_item_id (int): معرف عنصر البيع الأصلي
            - product_id (int): معرف المنتج
            - product_name (str): اسم المنتج
            - quantity_returned (float): الكمية المرتجعة
            - unit_name (str): وحدة الإرجاع
            - quantity_base_returned (float): الكمية بالوحدة الأساسية
            - refund_amount (float): المبلغ المسترد لهذا العنصر
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO return_items (
                    return_id, sale_item_id, product_id, product_name,
                    quantity_returned, unit_name, quantity_base_returned,
                    refund_amount
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                return_id,
                item_data.get("sale_item_id"),
                item_data.get("product_id"),
                item_data.get("product_name", ""),
                item_data.get("quantity_returned", 0.0),
                item_data.get("unit_name", "قطعة"),
                item_data.get("quantity_base_returned", 0.0),
                item_data.get("refund_amount", 0.0)
            ))

            conn.commit()
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"خطأ في إضافة عنصر الإرجاع: {str(e)}")
            return 0

    @staticmethod
    def get_return_by_id(return_id: int) -> Optional[Dict[str, Any]]:
        """جلب سجل إرجاع بواسطة المعرف"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM returns WHERE id = ?
            """, (return_id,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب سجل الإرجاع: {str(e)}")
            return None

    @staticmethod
    def get_return_by_number(return_number: str) -> Optional[Dict[str, Any]]:
        """جلب سجل إرجاع بواسطة رقم الفاتورة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM returns WHERE return_number = ?
            """, (return_number,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب سجل الإرجاع: {str(e)}")
            return None

    @staticmethod
    def get_return_items(return_id: int) -> List[Dict[str, Any]]:
        """جلب عناصر فاتورة الإرجاع"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM return_items WHERE return_id = ?
            """, (return_id,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب عناصر الإرجاع: {str(e)}")
            return []

    @staticmethod
    def get_returns_by_invoice(original_invoice_id: int) -> List[Dict[str, Any]]:
        """جلب جميع عمليات الإرجاع المرتبطة بفاتورة معينة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM returns
                WHERE original_invoice_id = ?
                ORDER BY return_date DESC
            """, (original_invoice_id,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب عمليات الإرجاع للفاتورة: {str(e)}")
            return []

    @staticmethod
    def get_returns_by_date(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """جلب عمليات الإرجاع حسب التاريخ"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = "SELECT * FROM returns WHERE 1=1"
            params = []

            if from_date:
                query += " AND return_date >= ?"
                params.append(from_date)

            if to_date:
                query += " AND return_date <= ?"
                params.append(to_date)

            query += " ORDER BY return_date DESC"

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب عمليات الإرجاع حسب التاريخ: {str(e)}")
            return []

    @staticmethod
    def get_all_returns(limit: int = 100, offset: int = 0) -> List[Dict[str, Any]]:
        """جلب جميع عمليات الإرجاع مع ترقيم الصفحات"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM returns
                ORDER BY return_date DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب جميع عمليات الإرجاع: {str(e)}")
            return []

    @staticmethod
    def count_returns(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> int:
        """جلب عدد عمليات الإرجاع"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = "SELECT COUNT(*) FROM returns WHERE 1=1"
            params = []

            if from_date:
                query += " AND return_date >= ?"
                params.append(from_date)

            if to_date:
                query += " AND return_date <= ?"
                params.append(to_date)

            cursor.execute(query, params)
            return cursor.fetchone()[0]

        except Exception as e:
            logger.error(f"خطأ في جلب عدد عمليات الإرجاع: {str(e)}")
            return 0

    @staticmethod
    def get_total_refund_by_date(date_str: str) -> float:
        """جلب إجمالي المبالغ المستردة في يوم معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT COALESCE(SUM(total_refund), 0) as total_refund
                FROM returns
                WHERE DATE(return_date) = ?
            """, (date_str,))

            row = cursor.fetchone()
            if row:
                return row["total_refund"]
            return 0.0

        except Exception as e:
            logger.error(f"خطأ في جلب إجمالي المبالغ المستردة: {str(e)}")
            return 0.0

    @staticmethod
    def get_returns_summary(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """جلب ملخص عمليات الإرجاع"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = """
                SELECT
                    COUNT(*) as total_returns,
                    COALESCE(SUM(total_refund), 0) as total_refund,
                    COALESCE(SUM(CASE WHEN return_type = 'cash' THEN total_refund ELSE 0 END), 0) as cash_refund,
                    COALESCE(SUM(CASE WHEN return_type = 'credit' THEN total_refund ELSE 0 END), 0) as credit_refund,
                    COALESCE(SUM(CASE WHEN return_type = 'exchange' THEN total_refund ELSE 0 END), 0) as exchange_refund,
                    COALESCE(SUM(CASE WHEN is_manager_override = 1 THEN 1 ELSE 0 END), 0) as manager_overrides
                FROM returns
                WHERE 1=1
            """
            params = []

            if from_date:
                query += " AND return_date >= ?"
                params.append(from_date)

            if to_date:
                query += " AND return_date <= ?"
                params.append(to_date)

            cursor.execute(query, params)
            row = cursor.fetchone()

            if row:
                return dict(row)
            return {}

        except Exception as e:
            logger.error(f"خطأ في جلب ملخص عمليات الإرجاع: {str(e)}")
            return {}

    @staticmethod
    def delete_return(return_id: int) -> bool:
        """حذف سجل إرجاع (استخدام بحذر)"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            # حذف عناصر الإرجاع أولاً (CASCADE سيتعامل معها، لكن للتأكيد)
            cursor.execute("DELETE FROM return_items WHERE return_id = ?", (return_id,))
            cursor.execute("DELETE FROM returns WHERE id = ?", (return_id,))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في حذف سجل الإرجاع: {str(e)}")
            return False

    @staticmethod
    def generate_return_number() -> str:
        """توليد رقم فاتورة إرجاع جديد"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            today = datetime.now().strftime("%Y%m%d")
            prefix = f"R{today}"

            cursor.execute("""
                SELECT return_number FROM returns
                WHERE return_number LIKE ?
                ORDER BY return_number DESC LIMIT 1
            """, (f"{prefix}%",))

            row = cursor.fetchone()

            if row:
                last_number = row["return_number"]
                # استخراج الرقم التسلسلي (آخر 4 خانات)
                seq = int(last_number[-4:]) + 1
            else:
                seq = 1

            return f"{prefix}{seq:04d}"

        except Exception as e:
            logger.error(f"خطأ في توليد رقم فاتورة الإرجاع: {str(e)}")
            # توليد رقم عشوائي في حال الخطأ
            import random
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            random_num = random.randint(100, 999)
            return f"R{timestamp}{random_num}"