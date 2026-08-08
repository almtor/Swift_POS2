import logging
import hashlib
from typing import List, Dict, Any, Optional
from datetime import datetime

from infrastructure.db.database_connection import DatabaseManager

logger = logging.getLogger(__name__)


class UserRepository:
    """مستودع المستخدمين"""

    @staticmethod
    def create_user(
        full_name: str,
        username: str,
        password: str,
        role: str = "cashier",
        permissions: Dict[str, Any] = None,
        notes: str = ""
    ) -> int:
        """
        إنشاء مستخدم جديد

        المعاملات:
            full_name (str): الاسم الكامل
            username (str): اسم المستخدم (فريد)
            password (str): كلمة المرور (نص عادي، سيتم تشفيرها)
            role (str): الدور (admin, inventory_manager, cashier)
            permissions (Dict): صلاحيات إضافية (اختياري)
            notes (str): ملاحظات

        العوائد:
            int: معرف المستخدم المضاف، أو 0 في حالة الفشل
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            # التحقق من عدم وجود اسم مستخدم مكرر
            cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
            if cursor.fetchone():
                logger.warning(f"اسم المستخدم '{username}' موجود مسبقاً")
                return 0

            # تشفير كلمة المرور
            password_hash = hashlib.sha256(password.encode()).hexdigest()

            # تحويل الصلاحيات إلى JSON
            import json
            permissions_json = json.dumps(permissions or {})

            cursor.execute("""
                INSERT INTO users (
                    full_name, username, password_hash, role,
                    permissions, notes, is_active
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                full_name,
                username,
                password_hash,
                role,
                permissions_json,
                notes,
                1  # مفعل افتراضياً
            ))

            conn.commit()
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"خطأ في إنشاء المستخدم: {str(e)}")
            return 0

    @staticmethod
    def get_by_id(user_id: int) -> Optional[Dict[str, Any]]:
        """الحصول على مستخدم بواسطة المعرف"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()

            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدم: {str(e)}")
            return None

    @staticmethod
    def get_by_username(username: str) -> Optional[Dict[str, Any]]:
        """الحصول على مستخدم بواسطة اسم المستخدم"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM users WHERE username = ?", (username,))
            row = cursor.fetchone()

            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدم باسم المستخدم: {str(e)}")
            return None

    @staticmethod
    def authenticate(username: str, password: str) -> Optional[Dict[str, Any]]:
        """
        التحقق من صحة المستخدم

        المعاملات:
            username (str): اسم المستخدم
            password (str): كلمة المرور (نص عادي)

        العوائد:
            Optional[Dict[str, Any]]: بيانات المستخدم إذا كان صحيحاً، وإلا None
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            password_hash = hashlib.sha256(password.encode()).hexdigest()

            cursor.execute("""
                SELECT * FROM users
                WHERE username = ? AND password_hash = ? AND is_active = 1
            """, (username, password_hash))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في التحقق من المستخدم: {str(e)}")
            return None

    @staticmethod
    def get_all_users(
        limit: int = 100,
        offset: int = 0,
        active_only: bool = True
    ) -> List[Dict[str, Any]]:
        """الحصول على قائمة جميع المستخدمين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = "SELECT * FROM users"
            params = []

            if active_only:
                query += " WHERE is_active = 1"

            query += " ORDER BY id ASC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدمين: {str(e)}")
            return []

    @staticmethod
    def get_all_active_users() -> List[Dict[str, Any]]:
        """الحصول على قائمة جميع المستخدمين النشطين"""
        return UserRepository.get_all_users(limit=99999, active_only=True)

    @staticmethod
    def update_user(
        user_id: int,
        full_name: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        new_password: Optional[str] = None,
        permissions: Optional[Dict[str, Any]] = None,
        notes: Optional[str] = None
    ) -> bool:
        """
        تحديث بيانات المستخدم

        المعاملات:
            user_id (int): معرف المستخدم
            full_name (str, optional): الاسم الجديد
            role (str, optional): الدور الجديد
            is_active (bool, optional): حالة التفعيل
            new_password (str, optional): كلمة المرور الجديدة
            permissions (Dict, optional): الصلاحيات الجديدة
            notes (str, optional): الملاحظات الجديدة

        العوائد:
            bool: نجاح أو فشل العملية
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            # بناء استعلام التحديث
            updates = []
            params = []

            if full_name is not None:
                updates.append("full_name = ?")
                params.append(full_name)

            if role is not None:
                updates.append("role = ?")
                params.append(role)

            if is_active is not None:
                updates.append("is_active = ?")
                params.append(1 if is_active else 0)

            if new_password is not None and new_password:
                password_hash = hashlib.sha256(new_password.encode()).hexdigest()
                updates.append("password_hash = ?")
                params.append(password_hash)

            if permissions is not None:
                import json
                permissions_json = json.dumps(permissions)
                updates.append("permissions = ?")
                params.append(permissions_json)

            if notes is not None:
                updates.append("notes = ?")
                params.append(notes)

            if not updates:
                logger.warning("لا توجد تحديثات للمستخدم")
                return False

            updates.append("updated_at = CURRENT_TIMESTAMP")
            params.append(user_id)

            query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"

            cursor.execute(query, params)
            conn.commit()

            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في تحديث المستخدم: {str(e)}")
            return False

    @staticmethod
    def deactivate_user(user_id: int) -> bool:
        """تعطيل مستخدم (بدون حذف)"""
        return UserRepository.update_user(user_id, is_active=False)

    @staticmethod
    def activate_user(user_id: int) -> bool:
        """تفعيل مستخدم"""
        return UserRepository.update_user(user_id, is_active=True)

    @staticmethod
    def delete_user(user_id: int) -> bool:
        """حذف مستخدم نهائياً (استخدام بحذر)"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
            conn.commit()

            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في حذف المستخدم: {str(e)}")
            return False

    @staticmethod
    def change_password(user_id: int, old_password: str, new_password: str) -> bool:
        """
        تغيير كلمة المرور بعد التحقق من القديمة

        المعاملات:
            user_id (int): معرف المستخدم
            old_password (str): كلمة المرور القديمة
            new_password (str): كلمة المرور الجديدة

        العوائد:
            bool: نجاح أو فشل العملية
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            # التحقق من كلمة المرور القديمة
            old_hash = hashlib.sha256(old_password.encode()).hexdigest()

            cursor.execute("""
                SELECT id FROM users
                WHERE id = ? AND password_hash = ?
            """, (user_id, old_hash))

            if not cursor.fetchone():
                logger.warning("كلمة المرور القديمة غير صحيحة")
                return False

            # تحديث كلمة المرور
            new_hash = hashlib.sha256(new_password.encode()).hexdigest()

            cursor.execute("""
                UPDATE users
                SET password_hash = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_hash, user_id))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في تغيير كلمة المرور: {str(e)}")
            return False

    @staticmethod
    def reset_password(user_id: int, new_password: str) -> bool:
        """
        إعادة تعيين كلمة المرور (بدون التحقق من القديمة)

        المعاملات:
            user_id (int): معرف المستخدم
            new_password (str): كلمة المرور الجديدة

        العوائد:
            bool: نجاح أو فشل العملية
        """
        return UserRepository.update_user(user_id, new_password=new_password)

    @staticmethod
    def get_users_by_role(role: str) -> List[Dict[str, Any]]:
        """الحصول على قائمة المستخدمين حسب الدور"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM users
                WHERE role = ? AND is_active = 1
                ORDER BY full_name ASC
            """, (role,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدمين حسب الدور: {str(e)}")
            return []

    @staticmethod
    def get_cashiers() -> List[Dict[str, Any]]:
        """الحصول على قائمة الكاشير"""
        return UserRepository.get_users_by_role("cashier")

    @staticmethod
    def get_managers() -> List[Dict[str, Any]]:
        """الحصول على قائمة المديرين"""
        return UserRepository.get_users_by_role("inventory_manager")

    @staticmethod
    def get_admins() -> List[Dict[str, Any]]:
        """الحصول على قائمة المديرين العامين"""
        return UserRepository.get_users_by_role("admin")

    @staticmethod
    def count_users(active_only: bool = True) -> int:
        """جلب عدد المستخدمين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            if active_only:
                cursor.execute("SELECT COUNT(*) FROM users WHERE is_active = 1")
            else:
                cursor.execute("SELECT COUNT(*) FROM users")

            return cursor.fetchone()[0]

        except Exception as e:
            logger.error(f"خطأ في جلب عدد المستخدمين: {str(e)}")
            return 0

    @staticmethod
    def search_users(query: str) -> List[Dict[str, Any]]:
        """البحث عن مستخدمين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            search_term = f"%{query}%"

            cursor.execute("""
                SELECT * FROM users
                WHERE full_name LIKE ? OR username LIKE ?
                AND is_active = 1
                ORDER BY full_name ASC
                LIMIT 50
            """, (search_term, search_term))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في البحث عن المستخدمين: {str(e)}")
            return []

    @staticmethod
    def is_username_exists(username: str) -> bool:
        """التحقق من وجود اسم مستخدم"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT id FROM users WHERE username = ?", (username,))
            return cursor.fetchone() is not None

        except Exception as e:
            logger.error(f"خطأ في التحقق من اسم المستخدم: {str(e)}")
            return False

    @staticmethod
    def get_user_permissions(user_id: int) -> Dict[str, Any]:
        """الحصول على صلاحيات المستخدم"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT permissions FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()

            if row and row["permissions"]:
                import json
                try:
                    return json.loads(row["permissions"])
                except json.JSONDecodeError:
                    return {}
            return {}

        except Exception as e:
            logger.error(f"خطأ في جلب صلاحيات المستخدم: {str(e)}")
            return {}