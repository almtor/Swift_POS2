import logging
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime

# استيراد المستودعات (Repositories)
from infrastructure.db.invoice_repository import InvoiceRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from infrastructure.db.daily_stats_repository import DailyStatsRepository
from infrastructure.db.product_repository import ProductRepository

# استيراد النماذج (Models)
from domain.models.invoice import Invoice, SaleItem

# تهيئة نظام التسجيل (Logging)
logger = logging.getLogger(__name__)

class ProcessReturnUseCase:
    """
    حالة استخدام: معالجة الفواتير الراجعة (مرتجعات المبيعات)
    """

    def __init__(self):
        self.invoice_repo = InvoiceRepository()
        self.inventory_repo = InventoryRepository()
        self.audit_repo = AuditLogRepository()
        self.stats_repo = DailyStatsRepository()
        self.product_repo = ProductRepository()

    def execute(
        self,
        original_invoice_number: str,
        return_items: List[Dict[str, Any]],
        user_id: int,
        return_type: str = "cash",  # cash, credit, exchange
        notes: str = "",
        manager_override: bool = False
    ) -> Dict[str, Any]:
        """
        تنفيذ عملية الإرجاع.

        المعاملات (Parameters):
            original_invoice_number (str): رقم الفاتورة الأصلية.
            return_items (List[Dict]): قائمة المنتجات المرتجعة. كل عنصر يحتوي على:
                - sale_item_id (int): معرف عنصر البيع الأصلي في الفاتورة.
                - quantity_returned (float): الكمية المرتجعة (بوحدة البيع الأصلية).
                - unit_name (str): وحدة الإرجاع (مفرد أو صندوق أو كيلو).
            user_id (int): معرف المستخدم الذي يقوم بالإرجاع.
            return_type (str): نوع الإرجاع (نقدي، رصيد، استبدال).
            notes (str): ملاحظات إضافية.
            manager_override (bool): تجاوز صلاحية المدير (للإرجاع بعد المدة المسموحة).

        العوائد (Returns):
            Dict[str, Any]: يحتوي على نتيجة العملية وبيانات الإرجاع.
        """
        try:
            # ----------------------------------------------
            # 1. التحقق من صحة المدخلات
            # ----------------------------------------------
            if not return_items or len(return_items) == 0:
                return {"success": False, "message": "لم يتم تحديد أي منتجات للإرجاع."}

            # ----------------------------------------------
            # 2. جلب الفاتورة الأصلية من قاعدة البيانات
            # ----------------------------------------------
            original_invoice = self.invoice_repo.get_by_number(original_invoice_number)
            if not original_invoice:
                return {
                    "success": False,
                    "message": f"الفاتورة رقم {original_invoice_number} غير موجودة."
                }

            # التحقق من أن الفاتورة لم تُرجع سابقاً بالكامل
            if original_invoice.is_fully_returned:
                return {
                    "success": False,
                    "message": "هذه الفاتورة تم إرجاعها بالكامل مسبقاً."
                }

            # ----------------------------------------------
            # 3. جلب عناصر الفاتورة الأصلية
            # ----------------------------------------------
            original_items = self.invoice_repo.get_items_by_invoice_id(original_invoice.id)
            original_items_dict = {item.id: item for item in original_items}

            # ----------------------------------------------
            # 4. معالجة كل عنصر مرتجع
            # ----------------------------------------------
            processed_returns = []
            total_refund_amount = 0.0
            total_profit_reversed = 0.0
            total_quantity_base_returned = 0.0

            for return_item in return_items:
                sale_item_id = return_item.get("sale_item_id")
                quantity_returned_display = return_item.get("quantity_returned", 0.0)
                unit_name = return_item.get("unit_name", "قطعة")

                # التحقق من وجود عنصر البيع الأصلي
                if sale_item_id not in original_items_dict:
                    return {
                        "success": False,
                        "message": f"عنصر البيع برقم {sale_item_id} غير موجود في الفاتورة الأصلية."
                    }

                original_sale_item = original_items_dict[sale_item_id]

                # التحقق من أن الكمية المرتجعة لا تتجاوز الكمية المباعة
                if quantity_returned_display > original_sale_item.quantity_display:
                    return {
                        "success": False,
                        "message": f"الكمية المرتجعة ({quantity_returned_display} {unit_name}) "
                                   f"تتجاوز الكمية المباعة ({original_sale_item.quantity_display} {original_sale_item.unit_name}) "
                                   f"للمنتج {original_sale_item.product_name}."
                    }

                # التحقق من أن الكمية المرتجعة لا تتجاوز المتبقي غير المرتجع
                already_returned = self.invoice_repo.get_returned_quantity_for_item(sale_item_id)
                remaining_quantity = original_sale_item.quantity_display - already_returned
                if quantity_returned_display > remaining_quantity:
                    return {
                        "success": False,
                        "message": f"الكمية المتبقية للإرجاع للمنتج {original_sale_item.product_name} "
                                   f"هي {remaining_quantity} فقط."
                    }

                # حساب معامل التحويل للوحدة المرتجعة
                # نستعمل معامل التحويل المخزن في عنصر البيع الأصلي
                # لأننا نريد نفس الوحدة التي بيع بها
                if unit_name == original_sale_item.unit_name:
                    conversion_factor = original_sale_item.quantity_base / original_sale_item.quantity_display
                else:
                    # إذا أراد المستخدم إرجاع بوحدة مختلفة (مثلاً: اشترى صندوقاً ويرجع علباً مفردة)
                    # نأخذ معامل التحويل من المنتج نفسه
                    product = self.product_repo.get_by_id(original_sale_item.product_id)
                    conversion_factor = self._get_conversion_factor(product, unit_name)
                    if conversion_factor is None:
                        return {
                            "success": False,
                            "message": f"الوحدة '{unit_name}' غير مدعومة للمنتج '{product.name}'."
                        }

                # تحويل الكمية المرتجعة إلى الوحدة الأساسية
                quantity_returned_base = quantity_returned_display * conversion_factor

                # حساب المبلغ المسترد لهذا العنصر (بناءً على سعر البيع الأصلي)
                # نأخذ نسبة الكمية المرتجعة من إجمالي الكمية المباعة
                return_ratio = quantity_returned_display / original_sale_item.quantity_display
                refund_amount_item = original_sale_item.subtotal * return_ratio
                profit_reversed_item = original_sale_item.profit * return_ratio
                cost_reversed_item = original_sale_item.cost * return_ratio

                # إضافة إلى المجاميع الكلية
                total_refund_amount += refund_amount_item
                total_profit_reversed += profit_reversed_item
                total_quantity_base_returned += quantity_returned_base

                # تخزين البيانات المعالجة
                processed_returns.append({
                    "sale_item_id": sale_item_id,
                    "product_id": original_sale_item.product_id,
                    "product_name": original_sale_item.product_name,
                    "unit_name": unit_name,
                    "quantity_returned_display": quantity_returned_display,
                    "quantity_returned_base": quantity_returned_base,
                    "refund_amount": refund_amount_item,
                    "profit_reversed": profit_reversed_item,
                    "cost_reversed": cost_reversed_item,
                    "original_unit_cost": original_sale_item.unit_cost,
                    "conversion_factor": conversion_factor
                })

            # ----------------------------------------------
            # 5. التحقق من سياسة الإرجاع (عدد الأيام)
            # ----------------------------------------------
            if not manager_override:
                days_since_sale = (datetime.now() - original_invoice.date_time).days
                max_return_days = self._get_max_return_days()  # تأتي من الإعدادات، افتراضي 7
                if days_since_sale > max_return_days:
                    return {
                        "success": False,
                        "message": f"لا يمكن الإرجاع بعد {max_return_days} يوماً من تاريخ الشراء. "
                                   f"الفاتورة عمرها {days_since_sale} يوماً. يرجى استخدام صلاحية المدير."
                    }

            # ----------------------------------------------
            # 6. إنشاء رقم فاتورة إرجاع فريد
            # ----------------------------------------------
            today_str = datetime.now().strftime("%Y%m%d")
            last_return = self.invoice_repo.get_last_return_number()
            if last_return and last_return.startswith(f"R{today_str}"):
                seq = int(last_return[-4:]) + 1
            else:
                seq = 1
            return_invoice_number = f"R{today_str}{seq:04d}"  # R تعني Return

            # ----------------------------------------------
            # 7. تحديث المخزون (إعادة الكميات)
            # ----------------------------------------------
            for item in processed_returns:
                # جلب الكمية الحالية من المخزون
                current_stock = self.inventory_repo.get_current_quantity(item["product_id"])
                new_stock = current_stock + item["quantity_returned_base"]

                # تحديث المخزون (إضافة الكميات المرتجعة)
                self.inventory_repo.update_quantity(item["product_id"], new_stock)

                # تسجيل حركة المخزون (إضافة)
                self.inventory_repo.log_movement({
                    "product_id": item["product_id"],
                    "user_id": user_id,
                    "movement_type": "return",
                    "quantity": item["quantity_returned_base"],  # موجب للإضافة
                    "unit_display": item["unit_name"],
                    "quantity_display": item["quantity_returned_display"],
                    "cost": item["cost_reversed"],  # نعيد التكلفة التي دفعناها وقت البيع
                    "invoice_number": return_invoice_number,
                    "timestamp": datetime.now().isoformat()
                })

            # ----------------------------------------------
            # 8. تحديث إحصائيات اليوم (عكس المبيعات)
            # ----------------------------------------------
            self.stats_repo.update_daily_stats({
                "invoice_count": 0,  # لا نضيف فاتورة جديدة، بل نعدل المبيعات
                "total_sales": -total_refund_amount,  # سالب لتقليل المبيعات
                "total_profit": -total_profit_reversed,  # سالب لتقليل الربح
                "total_items": -total_quantity_base_returned,  # سالب لتقليل عدد القطع المباعة
                "cash_amount": -total_refund_amount if return_type == "cash" else 0,
                "card_amount": -total_refund_amount if return_type == "card" else 0
            })

            # ----------------------------------------------
            # 9. تحديث الفاتورة الأصلية (تسجيل الإرجاع)
            # ----------------------------------------------
            # تحديث حقل الإرجاع في الفاتورة الأصلية
            self.invoice_repo.mark_return_on_invoice(
                original_invoice.id,
                return_invoice_number,
                total_refund_amount
            )

            # تحديث كل عنصر بيع لتسجيل الكمية المرتجعة
            for item in processed_returns:
                self.invoice_repo.update_sale_item_return(
                    item["sale_item_id"],
                    item["quantity_returned_display"]
                )

            # ----------------------------------------------
            # 10. تسجيل فاتورة الإرجاع في قاعدة البيانات (كمرجع)
            # ----------------------------------------------
            return_invoice_data = {
                "number": return_invoice_number,
                "original_invoice_id": original_invoice.id,
                "original_invoice_number": original_invoice_number,
                "user_id": user_id,
                "customer_id": original_invoice.customer_id,
                "date_time": datetime.now(),
                "items": processed_returns,
                "total_refund": total_refund_amount,
                "return_type": return_type,
                "notes": notes,
                "is_manager_override": manager_override
            }
            return_invoice_id = self.invoice_repo.create_return_invoice(return_invoice_data)

            # ----------------------------------------------
            # 11. تسجيل الحدث في سجل التدقيق (Audit Log)
            # ----------------------------------------------
            audit_message = (
                f"المستخدم (ID: {user_id}) قام بعملية إرجاع. "
                f"الفاتورة الأصلية: {original_invoice_number}، "
                f"فاتورة الإرجاع: {return_invoice_number}، "
                f"المبلغ المسترد: {total_refund_amount:.2f}، "
                f"نوع الإرجاع: {return_type}، "
                f"عدد المنتجات المرتجعة: {len(processed_returns)}."
            )
            if manager_override:
                audit_message += " (تم باستخدام صلاحية المدير)"

            self.audit_repo.log_event(
                user_id=user_id,
                action="return",
                details=audit_message,
                ip_address="LOCAL"
            )

            # ----------------------------------------------
            # 12. إرجاع النتيجة الناجحة
            # ----------------------------------------------
            return {
                "success": True,
                "message": "تمت عملية الإرجاع بنجاح.",
                "data": {
                    "return_invoice_number": return_invoice_number,
                    "return_invoice_id": return_invoice_id,
                    "original_invoice_number": original_invoice_number,
                    "total_refund_amount": total_refund_amount,
                    "total_profit_reversed": total_profit_reversed,
                    "items": processed_returns,
                    "return_type": return_type,
                    "timestamp": datetime.now().isoformat()
                }
            }

        except Exception as e:
            logger.error(f"خطأ في معالجة الإرجاع: {str(e)}", exc_info=True)
            return {
                "success": False,
                "message": f"حدث خطأ داخلي أثناء معالجة الإرجاع: {str(e)}"
            }

    # ----------------------------------------------
    # دوال مساعدة (Helper Methods)
    # ----------------------------------------------
    def _get_max_return_days(self) -> int:
        """
        جلب عدد أيام الإرجاع المسموحة من الإعدادات.
        افتراضياً 7 أيام.
        """
        # TODO: جلب القيمة من جدول الإعدادات
        return 7

    def _get_conversion_factor(self, product, unit_name: str) -> Optional[float]:
        """
        حساب معامل التحويل من الوحدة التي يرجع بها المستخدم إلى الوحدة الأساسية.
        نفس الآلية المستخدمة في execute_sale.py و add_stock.py.
        """
        # 1. إذا كانت الوحدة هي نفسها الوحدة الأساسية
        if unit_name == product.base_unit:
            return 1.0

        # 2. البحث في قاموس الوحدات المدعومة (UoMs)
        if hasattr(product, 'uoms') and isinstance(product.uoms, dict):
            if unit_name in product.uoms:
                return float(product.uoms[unit_name])

        # 3. دعم الحالات الخاصة (صندوق، درزن، كرتون)
        if hasattr(product, 'pack_size') and product.pack_size > 1:
            if unit_name in ['صندوق', 'كرتون', 'بوكس', 'علبة كبيرة', 'طرد']:
                return float(product.pack_size)
            if unit_name == 'درزن' and product.pack_size == 12:
                return 12.0

        # 4. دعم الوحدات الوزنية والحجمية
        if product.base_unit == 'جرام' and unit_name == 'كيلو':
            return 1000.0
        if product.base_unit == 'لتر' and unit_name == 'طن':
            return 1000.0
        if product.base_unit == 'متر' and unit_name == 'لفة':
            return 10.0  # القيمة الافتراضية

        # إذا لم يتم العثور على تطابق
        return None