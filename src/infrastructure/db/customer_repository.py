import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from infrastructure.db.database_connection import DatabaseManager

logger = logging.getLogger(__name__)


class CustomerRepository:
    """مستودع العملاء"""

    @staticmethod
    def create_customer(
        name: str,
        phone: str = "",
        email: str = "",
        address: str = "",
        notes: str = "",
        credit_balance: float = 0.0
    ) -> int:
        """
        إنشاء عميل جديد

        المعاملات:
            name (str): اسم العميل
            phone (str): رقم الهاتف
            email (str): البريد الإلكتروني
            address (str): العنوان
            notes (str): ملاحظات
            credit_balance (float): الرصيد الدائن الافتتاحي

        العوائد:
            int: معرف العميل المضاف، أو 0 في حالة الفشل
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO customers (
                    name, phone, email, address, notes, credit_balance, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                name,
                phone,
                email,
                address,
                notes,
                credit_balance,
                1  # مفعل افتراضياً
            ))

            conn.commit()
            customer_id = cursor.lastrowid

            # إنشاء سجل نقاط الولاء
            cursor.execute("""
                INSERT INTO loyalty_points (customer_id, points)
                VALUES (?, ?)
            """, (customer_id, 0))

            conn.commit()
            return customer_id

        except Exception as e:
            logger.error(f"خطأ في إنشاء العميل: {str(e)}")
            return 0

    @staticmethod
    def get_by_id(customer_id: int) -> Optional[Dict[str, Any]]:
        """الحصول على عميل بواسطة المعرف"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT c.*, COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                WHERE c.id = ?
            """, (customer_id,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب العميل: {str(e)}")
            return None

    @staticmethod
    def get_by_phone(phone: str) -> Optional[Dict[str, Any]]:
        """الحصول على عميل بواسطة رقم الهاتف"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT c.*, COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                WHERE c.phone = ?
            """, (phone,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب العميل بالهاتف: {str(e)}")
            return None

    @staticmethod
    def get_by_email(email: str) -> Optional[Dict[str, Any]]:
        """الحصول على عميل بواسطة البريد الإلكتروني"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT c.*, COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                WHERE c.email = ?
            """, (email,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب العميل بالبريد: {str(e)}")
            return None

    @staticmethod
    def get_all_customers(
        limit: int = 100,
        offset: int = 0,
        active_only: bool = True
    ) -> List[Dict[str, Any]]:
        """الحصول على قائمة جميع العملاء"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = """
                SELECT c.*, COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
            """
            params = []

            if active_only:
                query += " WHERE c.is_active = 1"

            query += " ORDER BY c.name ASC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب العملاء: {str(e)}")
            return []

    @staticmethod
    def get_all_active_customers() -> List[Dict[str, Any]]:
        """الحصول على قائمة جميع العملاء النشطين"""
        return CustomerRepository.get_all_customers(limit=99999, active_only=True)

    @staticmethod
    def update_customer(
        customer_id: int,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        address: Optional[str] = None,
        notes: Optional[str] = None,
        credit_balance: Optional[float] = None,
        is_active: Optional[bool] = None
    ) -> bool:
        """
        تحديث بيانات العميل

        المعاملات:
            customer_id (int): معرف العميل
            name (str, optional): الاسم الجديد
            phone (str, optional): رقم الهاتف الجديد
            email (str, optional): البريد الإلكتروني الجديد
            address (str, optional): العنوان الجديد
            notes (str, optional): الملاحظات الجديدة
            credit_balance (float, optional): الرصيد الدائن الجديد
            is_active (bool, optional): حالة التفعيل

        العوائد:
            bool: نجاح أو فشل العملية
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            updates = []
            params = []

            if name is not None:
                updates.append("name = ?")
                params.append(name)

            if phone is not None:
                updates.append("phone = ?")
                params.append(phone)

            if email is not None:
                updates.append("email = ?")
                params.append(email)

            if address is not None:
                updates.append("address = ?")
                params.append(address)

            if notes is not None:
                updates.append("notes = ?")
                params.append(notes)

            if credit_balance is not None:
                updates.append("credit_balance = ?")
                params.append(credit_balance)

            if is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if is_active else 0)

            if not updates:
                logger.warning("لا توجد تحديثات للعميل")
                return False

            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(customer_id)

            query = f"UPDATE customers SET {', '.join(updates)} WHERE id = ?"

            cursor.execute(query, params)
            conn.commit()

            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في تحديث العميل: {str(e)}")
            return False

    @staticmethod
    def deactivate_customer(customer_id: int) -> bool:
        """تعطيل عميل (بدون حذف)"""
        return CustomerRepository.update_customer(customer_id, is_active=False)

    @staticmethod
    def activate_customer(customer_id: int) -> bool:
        """تفعيل عميل"""
        return CustomerRepository.update_customer(customer_id, is_active=True)

    @staticmethod
    def delete_customer(customer_id: int) -> bool:
        """حذف عميل نهائياً (استخدام بحذر)"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            # حذف نقاط الولاء أولاً
            cursor.execute("DELETE FROM loyalty_points WHERE customer_id = ?", (customer_id,))

            # حذف العميل
            cursor.execute("DELETE FROM customers WHERE id = ?", (customer_id,))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في حذف العميل: {str(e)}")
            return False

    @staticmethod
    def search_customers(query: str) -> List[Dict[str, Any]]:
        """البحث عن عملاء"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            search_term = f"%{query}%"

            cursor.execute("""
                SELECT c.*, COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                WHERE c.is_active = 1
                AND (c.name LIKE ? OR c.phone LIKE ? OR c.email LIKE ?)
                ORDER BY c.name ASC
                LIMIT 50
            """, (search_term, search_term, search_term))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في البحث عن العملاء: {str(e)}")
            return []

    @staticmethod
    def count_customers(active_only: bool = True) -> int:
        """جلب عدد العملاء"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            if active_only:
                cursor.execute("SELECT COUNT(*) FROM customers WHERE is_active = 1")
            else:
                cursor.execute("SELECT COUNT(*) FROM customers")

            return cursor.fetchone()[0]

        except Exception as e:
            logger.error(f"خطأ في جلب عدد العملاء: {str(e)}")
            return 0

    @staticmethod
    def update_credit_balance(customer_id: int, amount: float) -> bool:
        """
        تحديث الرصيد الدائن للعميل

        المعاملات:
            customer_id (int): معرف العميل
            amount (float): المبلغ المضاف (موجب) أو المسحوب (سالب)

        العوائد:
            bool: نجاح أو فشل العملية
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE customers
                SET credit_balance = credit_balance + ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (amount, customer_id))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في تحديث الرصيد الدائن: {str(e)}")
            return False

    @staticmethod
    def update_loyalty_points(customer_id: int, points: int) -> bool:
        """
        تحديث نقاط الولاء للعميل

        المعاملات:
            customer_id (int): معرف العميل
            points (int): عدد النقاط المضاف (موجب) أو المسحوب (سالب)

        العوائد:
            bool: نجاح أو فشل العملية
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE loyalty_points
                SET points = points + ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE customer_id = ?
            """, (points, customer_id))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في تحديث نقاط الولاء: {str(e)}")
            return False

    @staticmethod
    def get_loyalty_points(customer_id: int) -> int:
        """جلب نقاط الولاء للعميل"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT points FROM loyalty_points
                WHERE customer_id = ?
            """, (customer_id,))

            row = cursor.fetchone()
            if row:
                return row["points"]
            return 0

        except Exception as e:
            logger.error(f"خطأ في جلب نقاط الولاء: {str(e)}")
            return 0

    @staticmethod
    def get_customers_with_credit() -> List[Dict[str, Any]]:
        """الحصول على العملاء الذين لديهم رصيد دائن"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT c.*, COALESCE(lp.points, 0) as loyalty_points
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                WHERE c.is_active = 1 AND c.credit_balance > 0
                ORDER BY c.credit_balance DESC
            """)

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب العملاء ذوي الرصيد: {str(e)}")
            return []

    @staticmethod
    def get_customers_by_purchase_count(min_purchases: int = 1) -> List[Dict[str, Any]]:
        """الحصول على العملاء حسب عدد المشتريات"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    c.*,
                    COALESCE(lp.points, 0) as loyalty_points,
                    COUNT(i.id) as purchase_count,
                    COALESCE(SUM(i.total_amount), 0) as total_spent
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                LEFT JOIN invoices i ON c.id = i.customer_id AND i.is_return = 0
                WHERE c.is_active = 1
                GROUP BY c.id
                HAVING purchase_count >= ?
                ORDER BY total_spent DESC
            """, (min_purchases,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب العملاء حسب المشتريات: {str(e)}")
            return []

    @staticmethod
    def get_top_customers(limit: int = 10) -> List[Dict[str, Any]]:
        """الحصول على أفضل العملاء (الأكثر إنفاقاً)"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    c.*,
                    COALESCE(lp.points, 0) as loyalty_points,
                    COUNT(i.id) as purchase_count,
                    COALESCE(SUM(i.total_amount), 0) as total_spent,
                    COALESCE(SUM(i.profit), 0) as total_profit
                FROM customers c
                LEFT JOIN loyalty_points lp ON c.id = lp.customer_id
                LEFT JOIN invoices i ON c.id = i.customer_id AND i.is_return = 0
                WHERE c.is_active = 1
                GROUP BY c.id
                ORDER BY total_spent DESC
                LIMIT ?
            """, (limit,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب أفضل العملاء: {str(e)}")
            return []