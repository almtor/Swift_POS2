import logging
from typing import List, Dict, Any, Optional

from infrastructure.db.user_repository import UserRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from domain.models.user import User

logger = logging.getLogger(__name__)


class UserController:
    """
    متحكم إدارة المستخدمين
    يدير جميع العمليات المتعلقة بالمستخدمين: الإضافة، التعديل، الحذف، البحث، الصلاحيات، إلخ.
    """

    def __init__(self, current_user_id: int):
        self.current_user_id = current_user_id
        self.user_repo = UserRepository()
        self.audit_repo = AuditLogRepository()

    def add_user(
        self,
        full_name: str,
        username: str,
        password: str,
        role: str = "cashier",
        permissions: Dict[str, Any] = None,
        notes: str = ""
    ) -> Dict[str, Any]:
        """
        إضافة مستخدم جديد

        المعاملات:
            full_name (str): الاسم الكامل
            username (str): اسم المستخدم
            password (str): كلمة المرور
            role (str): الدور (admin, inventory_manager, cashier)
            permissions (Dict): صلاحيات إضافية
            notes (str): ملاحظات

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # التحقق من وجود اسم مستخدم مكرر
            if self.user_repo.is_username_exists(username):
                return {"success": False, "message": "اسم المستخدم موجود مسبقاً"}

            # التحقق من صحة الدور
            valid_roles = ["admin", "inventory_manager", "cashier"]
            if role not in valid_roles:
                return {"success": False, "message": f"دور غير صحيح. الأدوار المتاحة: {', '.join(valid_roles)}"}

            # إنشاء المستخدم
            user_id = self.user_repo.create_user(
                full_name=full_name,
                username=username,
                password=password,
                role=role,
                permissions=permissions or {},
                notes=notes
            )

            if user_id == 0:
                return {"success": False, "message": "فشل في إضافة المستخدم"}

            # تسجيل الحدث في سجل التدقيق
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="add_user",
                details=f"تم إضافة مستخدم جديد: {username} (الدور: {role})"
            )

            return {
                "success": True,
                "message": "تم إضافة المستخدم بنجاح",
                "user_id": user_id
            }

        except Exception as e:
            logger.error(f"خطأ في إضافة المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_user(
        self,
        user_id: int,
        full_name: Optional[str] = None,
        role: Optional[str] = None,
        is_active: Optional[bool] = None,
        new_password: Optional[str] = None,
        permissions: Optional[Dict[str, Any]] = None,
        notes: Optional[str] = None
    ) -> Dict[str, Any]:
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
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب المستخدم للتأكد من وجوده
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            # التحقق من صحة الدور
            if role:
                valid_roles = ["admin", "inventory_manager", "cashier"]
                if role not in valid_roles:
                    return {"success": False, "message": f"دور غير صحيح. الأدوار المتاحة: {', '.join(valid_roles)}"}

            # منع المستخدم من تغيير صلاحياته بنفسه
            if user_id == self.current_user_id and is_active is not None and not is_active:
                return {"success": False, "message": "لا يمكن تعطيل حسابك الحالي"}

            # تحديث المستخدم
            success = self.user_repo.update_user(
                user_id=user_id,
                full_name=full_name,
                role=role,
                is_active=is_active,
                new_password=new_password,
                permissions=permissions,
                notes=notes
            )

            if not success:
                return {"success": False, "message": "فشل في تحديث المستخدم"}

            # تسجيل الحدث في سجل التدقيق
            username = user.get("username", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="update_user",
                details=f"تم تحديث بيانات المستخدم: {username}"
            )

            return {
                "success": True,
                "message": "تم تحديث المستخدم بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في تحديث المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_user(self, user_id: int) -> Dict[str, Any]:
        """
        الحصول على بيانات مستخدم

        المعاملات:
            user_id (int): معرف المستخدم

        العوائد:
            Dict[str, Any]: بيانات المستخدم أو رسالة خطأ
        """
        try:
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            return {
                "success": True,
                "user": dict(user)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_user_by_username(self, username: str) -> Dict[str, Any]:
        """
        الحصول على مستخدم بواسطة اسم المستخدم

        المعاملات:
            username (str): اسم المستخدم

        العوائد:
            Dict[str, Any]: بيانات المستخدم أو رسالة خطأ
        """
        try:
            user = self.user_repo.get_by_username(username)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            return {
                "success": True,
                "user": dict(user)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_all_users(
        self,
        limit: int = 100,
        offset: int = 0,
        active_only: bool = True
    ) -> Dict[str, Any]:
        """
        الحصول على قائمة جميع المستخدمين

        المعاملات:
            limit (int): عدد النتائج
            offset (int): الإزاحة
            active_only (bool): عرض النشطين فقط

        العوائد:
            Dict[str, Any]: قائمة المستخدمين أو رسالة خطأ
        """
        try:
            users = self.user_repo.get_all_users(limit=limit, offset=offset, active_only=active_only)
            total_count = self.user_repo.count_users(active_only=active_only)

            return {
                "success": True,
                "users": users,
                "count": len(users),
                "total_count": total_count
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدمين: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_all_active_users(self) -> Dict[str, Any]:
        """
        الحصول على قائمة جميع المستخدمين النشطين

        العوائد:
            Dict[str, Any]: قائمة المستخدمين أو رسالة خطأ
        """
        try:
            users = self.user_repo.get_all_active_users()
            return {
                "success": True,
                "users": users,
                "count": len(users)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدمين النشطين: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_users_by_role(self, role: str) -> Dict[str, Any]:
        """
        الحصول على قائمة المستخدمين حسب الدور

        المعاملات:
            role (str): الدور (admin, inventory_manager, cashier)

        العوائد:
            Dict[str, Any]: قائمة المستخدمين أو رسالة خطأ
        """
        try:
            valid_roles = ["admin", "inventory_manager", "cashier"]
            if role not in valid_roles:
                return {"success": False, "message": f"دور غير صحيح. الأدوار المتاحة: {', '.join(valid_roles)}"}

            users = self.user_repo.get_users_by_role(role)
            return {
                "success": True,
                "users": users,
                "count": len(users)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المستخدمين حسب الدور: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def deactivate_user(self, user_id: int) -> Dict[str, Any]:
        """
        تعطيل مستخدم

        المعاملات:
            user_id (int): معرف المستخدم

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب المستخدم للتأكد من وجوده
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            # منع تعطيل الحساب الحالي
            if user_id == self.current_user_id:
                return {"success": False, "message": "لا يمكن تعطيل حسابك الحالي"}

            # منع تعطيل الحساب الوحيد من نوع admin
            if user.get("role") == "admin":
                admins = self.user_repo.get_users_by_role("admin")
                active_admins = [a for a in admins if a.get("is_active", 1) == 1]
                if len(active_admins) <= 1:
                    return {"success": False, "message": "لا يمكن تعطيل المدير الوحيد في النظام"}

            success = self.user_repo.deactivate_user(user_id)

            if not success:
                return {"success": False, "message": "فشل في تعطيل المستخدم"}

            # تسجيل الحدث في سجل التدقيق
            username = user.get("username", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="deactivate_user",
                details=f"تم تعطيل المستخدم: {username}"
            )

            return {
                "success": True,
                "message": "تم تعطيل المستخدم بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في تعطيل المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def activate_user(self, user_id: int) -> Dict[str, Any]:
        """
        تفعيل مستخدم

        المعاملات:
            user_id (int): معرف المستخدم

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب المستخدم للتأكد من وجوده
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            success = self.user_repo.activate_user(user_id)

            if not success:
                return {"success": False, "message": "فشل في تفعيل المستخدم"}

            # تسجيل الحدث في سجل التدقيق
            username = user.get("username", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="activate_user",
                details=f"تم تفعيل المستخدم: {username}"
            )

            return {
                "success": True,
                "message": "تم تفعيل المستخدم بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في تفعيل المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def delete_user(self, user_id: int) -> Dict[str, Any]:
        """
        حذف مستخدم نهائياً (استخدام بحذر)

        المعاملات:
            user_id (int): معرف المستخدم

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب المستخدم للتأكد من وجوده
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            # منع حذف الحساب الحالي
            if user_id == self.current_user_id:
                return {"success": False, "message": "لا يمكن حذف حسابك الحالي"}

            # منع حذف الحساب الوحيد من نوع admin
            if user.get("role") == "admin":
                admins = self.user_repo.get_users_by_role("admin")
                active_admins = [a for a in admins if a.get("is_active", 1) == 1]
                if len(active_admins) <= 1:
                    return {"success": False, "message": "لا يمكن حذف المدير الوحيد في النظام"}

            success = self.user_repo.delete_user(user_id)

            if not success:
                return {"success": False, "message": "فشل في حذف المستخدم"}

            # تسجيل الحدث في سجل التدقيق
            username = user.get("username", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="delete_user",
                details=f"تم حذف المستخدم: {username}"
            )

            return {
                "success": True,
                "message": "تم حذف المستخدم بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في حذف المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def change_password(
        self,
        user_id: int,
        old_password: str,
        new_password: str
    ) -> Dict[str, Any]:
        """
        تغيير كلمة المرور

        المعاملات:
            user_id (int): معرف المستخدم
            old_password (str): كلمة المرور القديمة
            new_password (str): كلمة المرور الجديدة

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # التأكد من أن المستخدم موجود
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            # التحقق من أن المستخدم يحاول تغيير كلمة مروره هو أو لديه صلاحية
            if user_id != self.current_user_id:
                # يمكن إضافة صلاحية خاصة لتغيير كلمة مرور الآخرين
                return {"success": False, "message": "لا يمكنك تغيير كلمة مرور مستخدم آخر"}

            if len(new_password) < 6:
                return {"success": False, "message": "كلمة المرور يجب أن لا تقل عن 6 أحرف"}

            success = self.user_repo.change_password(user_id, old_password, new_password)

            if not success:
                return {"success": False, "message": "كلمة المرور القديمة غير صحيحة"}

            # تسجيل الحدث في سجل التدقيق
            username = user.get("username", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="change_password",
                details=f"تم تغيير كلمة مرور المستخدم: {username}"
            )

            return {
                "success": True,
                "message": "تم تغيير كلمة المرور بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في تغيير كلمة المرور: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def reset_password(self, user_id: int, new_password: str) -> Dict[str, Any]:
        """
        إعادة تعيين كلمة المرور (صلاحية مدير)

        المعاملات:
            user_id (int): معرف المستخدم
            new_password (str): كلمة المرور الجديدة

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب المستخدم للتأكد من وجوده
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            if len(new_password) < 6:
                return {"success": False, "message": "كلمة المرور يجب أن لا تقل عن 6 أحرف"}

            success = self.user_repo.reset_password(user_id, new_password)

            if not success:
                return {"success": False, "message": "فشل في إعادة تعيين كلمة المرور"}

            # تسجيل الحدث في سجل التدقيق
            username = user.get("username", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="reset_password",
                details=f"تم إعادة تعيين كلمة مرور المستخدم: {username}"
            )

            return {
                "success": True,
                "message": "تم إعادة تعيين كلمة المرور بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في إعادة تعيين كلمة المرور: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def search_users(self, query: str) -> Dict[str, Any]:
        """
        البحث عن مستخدمين

        المعاملات:
            query (str): نص البحث

        العوائد:
            Dict[str, Any]: قائمة المستخدمين أو رسالة خطأ
        """
        try:
            if not query or len(query.strip()) < 2:
                return {"success": False, "message": "نص البحث قصير جداً"}

            users = self.user_repo.search_users(query)

            return {
                "success": True,
                "users": users,
                "count": len(users)
            }

        except Exception as e:
            logger.error(f"خطأ في البحث عن المستخدمين: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_user_permissions(self, user_id: int) -> Dict[str, Any]:
        """
        الحصول على صلاحيات المستخدم

        المعاملات:
            user_id (int): معرف المستخدم

        العوائد:
            Dict[str, Any]: صلاحيات المستخدم أو رسالة خطأ
        """
        try:
            user = self.user_repo.get_by_id(user_id)
            if not user:
                return {"success": False, "message": "المستخدم غير موجود"}

            permissions = self.user_repo.get_user_permissions(user_id)

            # إذا كانت الصلاحيات فارغة، نعيد الصلاحيات الافتراضية حسب الدور
            if not permissions:
                permissions = self._get_default_permissions(user.get("role", "cashier"))

            return {
                "success": True,
                "permissions": permissions,
                "role": user.get("role", "cashier")
            }

        except Exception as e:
            logger.error(f"خطأ في جلب صلاحيات المستخدم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def _get_default_permissions(self, role: str) -> Dict[str, Any]:
        """
        الحصول على الصلاحيات الافتراضية حسب الدور

        المعاملات:
            role (str): الدور

        العوائد:
            Dict[str, Any]: الصلاحيات الافتراضية
        """
        if role == "admin":
            return {
                "all": True,
                "can_edit_price": True,
                "can_void_invoice": True,
                "can_return_without_invoice": True,
                "can_manage_users": True,
                "can_manage_settings": True,
                "can_view_reports": True,
                "can_manage_inventory": True,
                "max_discount_percentage": 100.0
            }
        elif role == "inventory_manager":
            return {
                "all": False,
                "can_edit_price": True,
                "can_void_invoice": False,
                "can_return_without_invoice": False,
                "can_manage_users": False,
                "can_manage_settings": False,
                "can_view_reports": True,
                "can_manage_inventory": True,
                "max_discount_percentage": 20.0
            }
        else:  # cashier
            return {
                "all": False,
                "can_edit_price": False,
                "can_void_invoice": False,
                "can_return_without_invoice": False,
                "can_manage_users": False,
                "can_manage_settings": False,
                "can_view_reports": False,
                "can_manage_inventory": False,
                "max_discount_percentage": 10.0
            }

    def check_permission(self, user_id: int, permission: str) -> bool:
        """
        التحقق من وجود صلاحية معينة للمستخدم

        المعاملات:
            user_id (int): معرف المستخدم
            permission (str): اسم الصلاحية

        العوائد:
            bool: True إذا كان المستخدم يمتلك الصلاحية
        """
        try:
            result = self.get_user_permissions(user_id)
            if not result.get("success"):
                return False

            permissions = result.get("permissions", {})

            # إذا كان المستخدم يمتلك الصلاحية all، فهذا يعني كل الصلاحيات
            if permissions.get("all", False):
                return True

            return permissions.get(permission, False)

        except Exception as e:
            logger.error(f"خطأ في التحقق من الصلاحية: {str(e)}")
            return False