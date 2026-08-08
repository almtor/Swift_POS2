import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from infrastructure.db.database_connection import DatabaseManager

logger = logging.getLogger(__name__)


class AuditLogRepository:
    """مستودع سجل التدقيق (Audit Log)"""

    @staticmethod
    def log_event(
        user_id: int,
        action: str,
        details: str = "",
        ip_address: str = "LOCAL"
    ) -> int:
        """
        تسجيل حدث في سجل التدقيق

        المعاملات:
            user_id (int): معرف المستخدم
            action (str): نوع الإجراء (login, logout, sale, return, add_product, إلخ)
            details (str): تفاصيل الحدث
            ip_address (str): عنوان IP (افتراضي LOCAL للعمل دون اتصال)

        العوائد:
            int: معرف السجل المضاف
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO audit_logs (user_id, action, details, ip_address)
                VALUES (?, ?, ?, ?)
            """, (user_id, action, details, ip_address))

            conn.commit()
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"خطأ في تسجيل حدث التدقيق: {str(e)}")
            return 0

    @staticmethod
    def get_logs(
        limit: int = 100,
        offset: int = 0,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        user_id: Optional[int] = None,
        action: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        جلب سجلات التدقيق مع إمكانية التصفية

        المعاملات:
            limit (int): عدد السجلات المطلوبة
            offset (int): الإزاحة للصفحات
            from_date (str, optional): تاريخ البداية
            to_date (str, optional): تاريخ النهاية
            user_id (int, optional): معرف مستخدم محدد
            action (str, optional): نوع إجراء محدد

        العوائد:
            List[Dict[str, Any]]: قائمة بالسجلات
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = "SELECT * FROM audit_logs WHERE 1=1"
            params = []

            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)

            if action:
                query += " AND action = ?"
                params.append(action)

            if from_date:
                query += " AND timestamp >= ?"
                params.append(from_date)

            if to_date:
                query += " AND timestamp <= ?"
                params.append(to_date)

            query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            rows = cursor.fetchall()

            # جلب أسماء المستخدمين (لإضافة معلومات إضافية)
            logs = []
            for row in rows:
                log = dict(row)
                # جلب اسم المستخدم
                user_name = AuditLogRepository._get_username(log["user_id"])
                log["user_name"] = user_name
                logs.append(log)

            return logs

        except Exception as e:
            logger.error(f"خطأ في جلب سجلات التدقيق: {str(e)}")
            return []

    @staticmethod
    def get_logs_by_user(user_id: int, limit: int = 50) -> List[Dict[str, Any]]:
        """جلب سجلات التدقيق لمستخدم معين"""
        return AuditLogRepository.get_logs(
            limit=limit,
            user_id=user_id
        )

    @staticmethod
    def get_logs_by_action(action: str, limit: int = 50) -> List[Dict[str, Any]]:
        """جلب سجلات التدقيق لنوع إجراء معين"""
        return AuditLogRepository.get_logs(
            limit=limit,
            action=action
        )

    @staticmethod
    def get_logs_today() -> List[Dict[str, Any]]:
        """جلب سجلات التدقيق لليوم الحالي"""
        today = datetime.now().strftime("%Y-%m-%d")
        return AuditLogRepository.get_logs(
            limit=99999,
            from_date=f"{today} 00:00:00",
            to_date=f"{today} 23:59:59"
        )

    @staticmethod
    def get_logs_by_period(from_date: str, to_date: str) -> List[Dict[str, Any]]:
        """جلب سجلات التدقيق لفترة محددة"""
        return AuditLogRepository.get_logs(
            limit=99999,
            from_date=from_date,
            to_date=to_date
        )

    @staticmethod
    def get_last_login(user_id: int) -> Optional[Dict[str, Any]]:
        """جلب آخر حدث تسجيل دخول لمستخدم معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM audit_logs
                WHERE user_id = ? AND action = 'login'
                ORDER BY timestamp DESC
                LIMIT 1
            """, (user_id,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب آخر تسجيل دخول: {str(e)}")
            return None

    @staticmethod
    def get_last_logout(user_id: int) -> Optional[Dict[str, Any]]:
        """جلب آخر حدث تسجيل خروج لمستخدم معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM audit_logs
                WHERE user_id = ? AND action = 'logout'
                ORDER BY timestamp DESC
                LIMIT 1
            """, (user_id,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب آخر تسجيل خروج: {str(e)}")
            return None

    @staticmethod
    def get_actions_summary(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, int]:
        """
        جلب ملخص الإجراءات (عدد مرات حدوث كل إجراء)

        العوائد:
            Dict[str, int]: قاموس يحتوي على اسم الإجراء وعدد مرات حدوثه
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = """
                SELECT action, COUNT(*) as count
                FROM audit_logs
                WHERE 1=1
            """
            params = []

            if from_date:
                query += " AND timestamp >= ?"
                params.append(from_date)

            if to_date:
                query += " AND timestamp <= ?"
                params.append(to_date)

            query += " GROUP BY action ORDER BY count DESC"

            cursor.execute(query, params)
            rows = cursor.fetchall()

            return {row["action"]: row["count"] for row in rows}

        except Exception as e:
            logger.error(f"خطأ في جلب ملخص الإجراءات: {str(e)}")
            return {}

    @staticmethod
    def get_user_activity_summary(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        جلب ملخص نشاط المستخدمين (عدد الإجراءات لكل مستخدم)

        العوائد:
            List[Dict[str, Any]]: قائمة تحتوي على user_id, user_name, action_count
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = """
                SELECT
                    user_id,
                    COUNT(*) as action_count
                FROM audit_logs
                WHERE 1=1
            """
            params = []

            if from_date:
                query += " AND timestamp >= ?"
                params.append(from_date)

            if to_date:
                query += " AND timestamp <= ?"
                params.append(to_date)

            query += " GROUP BY user_id ORDER BY action_count DESC"

            cursor.execute(query, params)
            rows = cursor.fetchall()

            result = []
            for row in rows:
                user_id = row["user_id"]
                user_name = AuditLogRepository._get_username(user_id)
                result.append({
                    "user_id": user_id,
                    "user_name": user_name,
                    "action_count": row["action_count"]
                })

            return result

        except Exception as e:
            logger.error(f"خطأ في جلب ملخص نشاط المستخدمين: {str(e)}")
            return []

    @staticmethod
    def delete_old_logs(days: int = 30) -> bool:
        """
        حذف سجلات التدقيق الأقدم من عدد محدد من الأيام

        المعاملات:
            days (int): عدد الأيام للاحتفاظ بالسجلات (افتراضي 30)

        العوائد:
            bool: نجاح أو فشل العملية
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cutoff_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")

            cursor.execute("""
                DELETE FROM audit_logs
                WHERE timestamp < ?
            """, (cutoff_date,))

            conn.commit()
            deleted_count = cursor.rowcount
            logger.info(f"تم حذف {deleted_count} سجل تدقيق أقدم من {days} يوماً")
            return True

        except Exception as e:
            logger.error(f"خطأ في حذف السجلات القديمة: {str(e)}")
            return False

    @staticmethod
    def count_logs(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        user_id: Optional[int] = None,
        action: Optional[str] = None
    ) -> int:
        """جلب عدد سجلات التدقيق"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = "SELECT COUNT(*) FROM audit_logs WHERE 1=1"
            params = []

            if user_id:
                query += " AND user_id = ?"
                params.append(user_id)

            if action:
                query += " AND action = ?"
                params.append(action)

            if from_date:
                query += " AND timestamp >= ?"
                params.append(from_date)

            if to_date:
                query += " AND timestamp <= ?"
                params.append(to_date)

            cursor.execute(query, params)
            return cursor.fetchone()[0]

        except Exception as e:
            logger.error(f"خطأ في جلب عدد السجلات: {str(e)}")
            return 0

    @staticmethod
    def clear_all_logs() -> bool:
        """حذف جميع سجلات التدقيق (استخدام بحذر)"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            reply = input("هل أنت متأكد من حذف جميع سجلات التدقيق؟ (نعم/لا): ")
            if reply.lower() != "نعم":
                return False

            cursor.execute("DELETE FROM audit_logs")
            conn.commit()
            logger.warning("تم حذف جميع سجلات التدقيق")
            return True

        except Exception as e:
            logger.error(f"خطأ في حذف جميع السجلات: {str(e)}")
            return False

    @staticmethod
    def _get_username(user_id: int) -> str:
        """جلب اسم المستخدم من المعرف (مساعدة)"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT full_name FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return row["full_name"]
            return f"مستخدم {user_id}"
        except Exception:
            return f"مستخدم {user_id}"