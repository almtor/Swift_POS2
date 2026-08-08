import logging
from typing import List, Dict, Any, Optional

from infrastructure.db.customer_repository import CustomerRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from domain.models.customer import Customer

logger = logging.getLogger(__name__)


class CustomerController:
    """
    متحكم إدارة العملاء
    يدير جميع العمليات المتعلقة بالعملاء: الإضافة، التعديل، الحذف، البحث، الرصيد، نقاط الولاء، إلخ.
    """

    def __init__(self, current_user_id: int):
        self.current_user_id = current_user_id
        self.customer_repo = CustomerRepository()
        self.audit_repo = AuditLogRepository()

    def add_customer(
        self,
        name: str,
        phone: str = "",
        email: str = "",
        address: str = "",
        notes: str = "",
        credit_balance: float = 0.0
    ) -> Dict[str, Any]:
        """
        إضافة عميل جديد

        المعاملات:
            name (str): اسم العميل
            phone (str): رقم الهاتف
            email (str): البريد الإلكتروني
            address (str): العنوان
            notes (str): ملاحظات
            credit_balance (float): الرصيد الدائن الافتتاحي

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # التحقق من صحة البيانات
            if not name or len(name.strip()) < 2:
                return {"success": False, "message": "الاسم يجب أن لا يقل عن حرفين"}

            # إذا كان رقم الهاتف موجوداً، التحقق من عدم تكراره
            if phone:
                existing = self.customer_repo.get_by_phone(phone)
                if existing:
                    return {"success": False, "message": f"رقم الهاتف '{phone}' موجود مسبقاً"}

            # إضافة العميل
            customer_id = self.customer_repo.create_customer(
                name=name.strip(),
                phone=phone.strip(),
                email=email.strip(),
                address=address.strip(),
                notes=notes.strip(),
                credit_balance=credit_balance
            )

            if customer_id == 0:
                return {"success": False, "message": "فشل في إضافة العميل"}

            # تسجيل الحدث في سجل التدقيق
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="add_customer",
                details=f"تم إضافة عميل جديد: {name} (رقم الهاتف: {phone or 'غير محدد'})"
            )

            return {
                "success": True,
                "message": "تم إضافة العميل بنجاح",
                "customer_id": customer_id
            }

        except Exception as e:
            logger.error(f"خطأ في إضافة العميل: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_customer(
        self,
        customer_id: int,
        name: Optional[str] = None,
        phone: Optional[str] = None,
        email: Optional[str] = None,
        address: Optional[str] = None,
        notes: Optional[str] = None,
        credit_balance: Optional[float] = None,
        is_active: Optional[bool] = None
    ) -> Dict[str, Any]:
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
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب العميل للتأكد من وجوده
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            # إذا كان رقم الهاتف يتغير، التحقق من عدم تكراره
            if phone and phone != customer.get("phone"):
                existing = self.customer_repo.get_by_phone(phone)
                if existing and existing.get("id") != customer_id:
                    return {"success": False, "message": f"رقم الهاتف '{phone}' موجود مسبقاً"}

            # التحقق من صحة الاسم
            if name is not None and len(name.strip()) < 2:
                return {"success": False, "message": "الاسم يجب أن لا يقل عن حرفين"}

            # تحديث العميل
            success = self.customer_repo.update_customer(
                customer_id=customer_id,
                name=name.strip() if name else None,
                phone=phone.strip() if phone else None,
                email=email.strip() if email else None,
                address=address.strip() if address else None,
                notes=notes.strip() if notes else None,
                credit_balance=credit_balance,
                is_active=is_active
            )

            if not success:
                return {"success": False, "message": "فشل في تحديث العميل"}

            # تسجيل الحدث في سجل التدقيق
            customer_name = customer.get("name", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="update_customer",
                details=f"تم تحديث بيانات العميل: {customer_name}"
            )

            return {
                "success": True,
                "message": "تم تحديث العميل بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في تحديث العميل: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_customer(self, customer_id: int) -> Dict[str, Any]:
        """
        الحصول على بيانات عميل

        المعاملات:
            customer_id (int): معرف العميل

        العوائد:
            Dict[str, Any]: بيانات العميل أو رسالة خطأ
        """
        try:
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            return {
                "success": True,
                "customer": dict(customer)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب العميل: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_customer_by_phone(self, phone: str) -> Dict[str, Any]:
        """
        الحصول على عميل بواسطة رقم الهاتف

        المعاملات:
            phone (str): رقم الهاتف

        العوائد:
            Dict[str, Any]: بيانات العميل أو رسالة خطأ
        """
        try:
            if not phone:
                return {"success": False, "message": "رقم الهاتف مطلوب"}

            customer = self.customer_repo.get_by_phone(phone)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            return {
                "success": True,
                "customer": dict(customer)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب العميل بالهاتف: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_customer_by_email(self, email: str) -> Dict[str, Any]:
        """
        الحصول على عميل بواسطة البريد الإلكتروني

        المعاملات:
            email (str): البريد الإلكتروني

        العوائد:
            Dict[str, Any]: بيانات العميل أو رسالة خطأ
        """
        try:
            if not email:
                return {"success": False, "message": "البريد الإلكتروني مطلوب"}

            customer = self.customer_repo.get_by_email(email)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            return {
                "success": True,
                "customer": dict(customer)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب العميل بالبريد: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_all_customers(
        self,
        limit: int = 100,
        offset: int = 0,
        active_only: bool = True
    ) -> Dict[str, Any]:
        """
        الحصول على قائمة جميع العملاء

        المعاملات:
            limit (int): عدد النتائج
            offset (int): الإزاحة
            active_only (bool): عرض النشطين فقط

        العوائد:
            Dict[str, Any]: قائمة العملاء أو رسالة خطأ
        """
        try:
            customers = self.customer_repo.get_all_customers(
                limit=limit,
                offset=offset,
                active_only=active_only
            )
            total_count = self.customer_repo.count_customers(active_only=active_only)

            return {
                "success": True,
                "customers": customers,
                "count": len(customers),
                "total_count": total_count
            }

        except Exception as e:
            logger.error(f"خطأ في جلب العملاء: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_all_active_customers(self) -> Dict[str, Any]:
        """
        الحصول على قائمة جميع العملاء النشطين

        العوائد:
            Dict[str, Any]: قائمة العملاء أو رسالة خطأ
        """
        try:
            customers = self.customer_repo.get_all_active_customers()
            return {
                "success": True,
                "customers": customers,
                "count": len(customers)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب العملاء النشطين: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def search_customers(self, query: str) -> Dict[str, Any]:
        """
        البحث عن عملاء

        المعاملات:
            query (str): نص البحث

        العوائد:
            Dict[str, Any]: قائمة العملاء أو رسالة خطأ
        """
        try:
            if not query or len(query.strip()) < 2:
                return {"success": False, "message": "نص البحث قصير جداً"}

            customers = self.customer_repo.search_customers(query.strip())

            return {
                "success": True,
                "customers": customers,
                "count": len(customers)
            }

        except Exception as e:
            logger.error(f"خطأ في البحث عن العملاء: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def deactivate_customer(self, customer_id: int) -> Dict[str, Any]:
        """
        تعطيل عميل

        المعاملات:
            customer_id (int): معرف العميل

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب العميل للتأكد من وجوده
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            if not customer.get("is_active", True):
                return {"success": False, "message": "العميل معطل بالفعل"}

            success = self.customer_repo.deactivate_customer(customer_id)

            if not success:
                return {"success": False, "message": "فشل في تعطيل العميل"}

            # تسجيل الحدث في سجل التدقيق
            customer_name = customer.get("name", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="deactivate_customer",
                details=f"تم تعطيل العميل: {customer_name}"
            )

            return {
                "success": True,
                "message": "تم تعطيل العميل بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في تعطيل العميل: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def activate_customer(self, customer_id: int) -> Dict[str, Any]:
        """
        تفعيل عميل

        المعاملات:
            customer_id (int): معرف العميل

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب العميل للتأكد من وجوده
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            if customer.get("is_active", True):
                return {"success": False, "message": "العميل مفعل بالفعل"}

            success = self.customer_repo.activate_customer(customer_id)

            if not success:
                return {"success": False, "message": "فشل في تفعيل العميل"}

            # تسجيل الحدث في سجل التدقيق
            customer_name = customer.get("name", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="activate_customer",
                details=f"تم تفعيل العميل: {customer_name}"
            )

            return {
                "success": True,
                "message": "تم تفعيل العميل بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في تفعيل العميل: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def delete_customer(self, customer_id: int) -> Dict[str, Any]:
        """
        حذف عميل نهائياً (استخدام بحذر)

        المعاملات:
            customer_id (int): معرف العميل

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب العميل للتأكد من وجوده
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            # التحقق من وجود فواتير مرتبطة بالعميل
            # يمكن إضافة هذا التحقق إذا كان مطلوباً

            success = self.customer_repo.delete_customer(customer_id)

            if not success:
                return {"success": False, "message": "فشل في حذف العميل"}

            # تسجيل الحدث في سجل التدقيق
            customer_name = customer.get("name", "")
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="delete_customer",
                details=f"تم حذف العميل: {customer_name}"
            )

            return {
                "success": True,
                "message": "تم حذف العميل بنجاح"
            }

        except Exception as e:
            logger.error(f"خطأ في حذف العميل: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_credit_balance(self, customer_id: int, amount: float) -> Dict[str, Any]:
        """
        تحديث الرصيد الدائن للعميل

        المعاملات:
            customer_id (int): معرف العميل
            amount (float): المبلغ المضاف (موجب) أو المسحوب (سالب)

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب العميل للتأكد من وجوده
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            # التحقق من أن الرصيد لا يصبح سالباً (إذا كان مطلوباً)
            current_balance = customer.get("credit_balance", 0)
            new_balance = current_balance + amount
            if new_balance < 0:
                return {"success": False, "message": "الرصيد لا يمكن أن يكون سالباً"}

            success = self.customer_repo.update_credit_balance(customer_id, amount)

            if not success:
                return {"success": False, "message": "فشل في تحديث الرصيد"}

            # تسجيل الحدث في سجل التدقيق
            customer_name = customer.get("name", "")
            action_type = "إضافة" if amount > 0 else "خصم"
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="update_credit",
                details=f"{action_type} مبلغ {abs(amount):.2f} من رصيد العميل: {customer_name}"
            )

            return {
                "success": True,
                "message": "تم تحديث الرصيد بنجاح",
                "new_balance": new_balance
            }

        except Exception as e:
            logger.error(f"خطأ في تحديث الرصيد: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_loyalty_points(self, customer_id: int, points: int) -> Dict[str, Any]:
        """
        تحديث نقاط الولاء للعميل

        المعاملات:
            customer_id (int): معرف العميل
            points (int): عدد النقاط المضاف (موجب) أو المسحوب (سالب)

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # جلب العميل للتأكد من وجوده
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            # التحقق من أن النقاط لا تصبح سالبة
            current_points = self.customer_repo.get_loyalty_points(customer_id)
            new_points = current_points + points
            if new_points < 0:
                return {"success": False, "message": "نقاط الولاء لا يمكن أن تكون سالبة"}

            success = self.customer_repo.update_loyalty_points(customer_id, points)

            if not success:
                return {"success": False, "message": "فشل في تحديث نقاط الولاء"}

            # تسجيل الحدث في سجل التدقيق
            customer_name = customer.get("name", "")
            action_type = "إضافة" if points > 0 else "خصم"
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="update_loyalty",
                details=f"{action_type} {abs(points)} نقطة ولاء للعميل: {customer_name}"
            )

            return {
                "success": True,
                "message": "تم تحديث نقاط الولاء بنجاح",
                "new_points": new_points
            }

        except Exception as e:
            logger.error(f"خطأ في تحديث نقاط الولاء: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_loyalty_points(self, customer_id: int) -> Dict[str, Any]:
        """
        الحصول على نقاط الولاء للعميل

        المعاملات:
            customer_id (int): معرف العميل

        العوائد:
            Dict[str, Any]: نقاط الولاء أو رسالة خطأ
        """
        try:
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            points = self.customer_repo.get_loyalty_points(customer_id)

            return {
                "success": True,
                "points": points,
                "customer_id": customer_id,
                "customer_name": customer.get("name", "")
            }

        except Exception as e:
            logger.error(f"خطأ في جلب نقاط الولاء: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_customers_with_credit(self) -> Dict[str, Any]:
        """
        الحصول على العملاء الذين لديهم رصيد دائن

        العوائد:
            Dict[str, Any]: قائمة العملاء أو رسالة خطأ
        """
        try:
            customers = self.customer_repo.get_customers_with_credit()

            return {
                "success": True,
                "customers": customers,
                "count": len(customers),
                "total_credit": sum(c.get("credit_balance", 0) for c in customers)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب العملاء ذوي الرصيد: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_top_customers(self, limit: int = 10) -> Dict[str, Any]:
        """
        الحصول على أفضل العملاء (الأكثر إنفاقاً)

        المعاملات:
            limit (int): عدد النتائج

        العوائد:
            Dict[str, Any]: قائمة العملاء أو رسالة خطأ
        """
        try:
            customers = self.customer_repo.get_top_customers(limit)

            return {
                "success": True,
                "customers": customers,
                "count": len(customers),
                "total_spent": sum(c.get("total_spent", 0) for c in customers)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب أفضل العملاء: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_customers_by_purchase_count(self, min_purchases: int = 1) -> Dict[str, Any]:
        """
        الحصول على العملاء حسب عدد المشتريات

        المعاملات:
            min_purchases (int): الحد الأدنى لعدد المشتريات

        العوائد:
            Dict[str, Any]: قائمة العملاء أو رسالة خطأ
        """
        try:
            customers = self.customer_repo.get_customers_by_purchase_count(min_purchases)

            return {
                "success": True,
                "customers": customers,
                "count": len(customers)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب العملاء حسب المشتريات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_customer_purchase_history(self, customer_id: int) -> Dict[str, Any]:
        """
        الحصول على تاريخ مشتريات العميل

        المعاملات:
            customer_id (int): معرف العميل

        العوائد:
            Dict[str, Any]: تاريخ المشتريات أو رسالة خطأ
        """
        try:
            customer = self.customer_repo.get_by_id(customer_id)
            if not customer:
                return {"success": False, "message": "العميل غير موجود"}

            # جلب فواتير العميل
            from infrastructure.db.invoice_repository import InvoiceRepository
            invoice_repo = InvoiceRepository()
            invoices = invoice_repo.get_by_customer_id(customer_id)

            total_purchases = sum(inv.total_amount for inv in invoices)
            total_items = sum(len(inv.items) for inv in invoices)
            total_profit = sum(inv.profit for inv in invoices)

            return {
                "success": True,
                "customer": dict(customer),
                "invoices": [inv.to_dict() for inv in invoices[:20]],  # آخر 20 فاتورة
                "total_invoices": len(invoices),
                "total_purchases": total_purchases,
                "total_items": total_items,
                "total_profit": total_profit
            }

        except Exception as e:
            logger.error(f"خطأ في جلب تاريخ المشتريات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}