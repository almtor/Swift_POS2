import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from infrastructure.db.return_repository import ReturnRepository
from infrastructure.db.invoice_repository import InvoiceRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.daily_stats_repository import DailyStatsRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from infrastructure.db.product_repository import ProductRepository

logger = logging.getLogger(__name__)


class ReturnController:
    """
    متحكم المرتجعات (Returns Controller)
    يدير جميع العمليات المتعلقة بإرجاع المنتجات
    """

    def __init__(self, current_user_id: int):
        self.current_user_id = current_user_id
        self.return_repo = ReturnRepository()
        self.invoice_repo = InvoiceRepository()
        self.inventory_repo = InventoryRepository()
        self.stats_repo = DailyStatsRepository()
        self.audit_repo = AuditLogRepository()
        self.product_repo = ProductRepository()
        self.max_return_days = 7  # يمكن جلبها من الإعدادات

    def get_invoice_for_return(self, invoice_number: str) -> Dict[str, Any]:
        """
        جلب بيانات الفاتورة لعرضها في شاشة الإرجاع
        """
        try:
            # جلب الفاتورة
            invoice = self.invoice_repo.get_by_number(invoice_number)
            if not invoice:
                return {"success": False, "message": "الفاتورة غير موجودة"}

            # التحقق من أن الفاتورة غير مرتجعة بالكامل
            if invoice.is_fully_returned:
                return {"success": False, "message": "هذه الفاتورة تم إرجاعها بالكامل مسبقاً"}

            # جلب عناصر الفاتورة
            items = self.invoice_repo.get_items_by_invoice_id(invoice.id)

            # جلب الكميات المرتجعة لكل عنصر
            for item in items:
                returned_qty = self.invoice_repo.get_returned_quantity_for_item(item.id)
                item.returned_quantity = returned_qty
                item.remaining_quantity = item.quantity - returned_qty

            # حساب إجمالي الكميات المرتجعة
            total_returned_quantity = sum(item.returned_quantity for item in items)
            is_fully_returned = total_returned_quantity >= sum(item.quantity for item in items)

            return {
                "success": True,
                "invoice": invoice.to_dict(),
                "items": [item.to_dict() for item in items],
                "is_fully_returned": is_fully_returned,
                "total_returned_quantity": total_returned_quantity,
                "can_return": not is_fully_returned
            }

        except Exception as e:
            logger.error(f"خطأ في جلب الفاتورة للإرجاع: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def process_return(
        self,
        original_invoice_number: str,
        return_items: List[Dict[str, Any]],
        return_type: str = "cash",
        notes: str = "",
        manager_override: bool = False
    ) -> Dict[str, Any]:
        """
        معالجة عملية الإرجاع

        المعاملات:
            original_invoice_number (str): رقم الفاتورة الأصلية
            return_items (List[Dict]): قائمة المنتجات المرتجعة
                - sale_item_id (int): معرف عنصر البيع
                - quantity_returned (float): الكمية المرتجعة
                - unit_name (str): وحدة الإرجاع (قطعة، صندوق، درزن)
            return_type (str): نوع الإرجاع (cash, credit, exchange)
            notes (str): ملاحظات
            manager_override (bool): تجاوز صلاحية المدير
        """
        try:
            # 1. التحقق من صحة المدخلات
            if not return_items or len(return_items) == 0:
                return {"success": False, "message": "لم يتم تحديد أي منتجات للإرجاع"}

            # 2. جلب الفاتورة الأصلية
            invoice = self.invoice_repo.get_by_number(original_invoice_number)
            if not invoice:
                return {"success": False, "message": "الفاتورة غير موجودة"}

            # 3. التحقق من الإرجاع الكامل
            if invoice.is_fully_returned:
                return {"success": False, "message": "هذه الفاتورة تم إرجاعها بالكامل مسبقاً"}

            # 4. التحقق من صلاحية الإرجاع (عدد الأيام)
            if not manager_override:
                days_since_sale = (datetime.now() - invoice.date_time).days
                if days_since_sale > self.max_return_days:
                    return {
                        "success": False,
                        "message": f"لا يمكن الإرجاع بعد {self.max_return_days} يوماً من تاريخ الشراء. "
                                   f"الفاتورة عمرها {days_since_sale} يوماً. يرجى استخدام صلاحية المدير."
                    }

            # 5. جلب عناصر الفاتورة الأصلية
            original_items = self.invoice_repo.get_items_by_invoice_id(invoice.id)
            original_items_dict = {item.id: item for item in original_items}

            # 6. معالجة العناصر المرتجعة
            processed_items = []
            total_refund = 0.0
            total_base_quantity_returned = 0.0

            for return_item in return_items:
                sale_item_id = return_item.get("sale_item_id")
                quantity_returned = return_item.get("quantity_returned", 0.0)
                unit_name = return_item.get("unit_name", "قطعة")

                # التحقق من وجود عنصر البيع الأصلي
                if sale_item_id not in original_items_dict:
                    return {
                        "success": False,
                        "message": f"عنصر البيع برقم {sale_item_id} غير موجود في الفاتورة الأصلية"
                    }

                original_sale_item = original_items_dict[sale_item_id]

                # التحقق من الكمية المرتجعة
                if quantity_returned <= 0:
                    return {
                        "success": False,
                        "message": f"الكمية المرتجعة للمنتج '{original_sale_item.product_name}' يجب أن تكون أكبر من صفر"
                    }

                # التحقق من أن الكمية لا تتجاوز المتبقي
                already_returned = self.invoice_repo.get_returned_quantity_for_item(sale_item_id)
                remaining_quantity = original_sale_item.quantity - already_returned

                if quantity_returned > remaining_quantity:
                    return {
                        "success": False,
                        "message": f"الكمية المتبقية للإرجاع للمنتج '{original_sale_item.product_name}' "
                                   f"هي {remaining_quantity} فقط"
                    }

                # حساب معامل التحويل للوحدة المرتجعة
                if unit_name == original_sale_item.unit_name:
                    conversion_factor = original_sale_item.quantity_base / original_sale_item.quantity
                else:
                    # جلب المنتج للحصول على معامل التحويل
                    product = self.product_repo.get_by_id(original_sale_item.product_id)
                    if product:
                        conversion_factor = self._get_conversion_factor(product, unit_name)
                        if conversion_factor is None:
                            return {
                                "success": False,
                                "message": f"الوحدة '{unit_name}' غير مدعومة للمنتج '{product.name}'"
                            }
                    else:
                        conversion_factor = 1.0

                # تحويل الكمية المرتجعة إلى الوحدة الأساسية
                quantity_base_returned = quantity_returned * conversion_factor

                # حساب المبلغ المسترد
                return_ratio = quantity_returned / original_sale_item.quantity
                refund_amount = original_sale_item.subtotal * return_ratio

                # إضافة إلى المجاميع الكلية
                total_refund += refund_amount
                total_base_quantity_returned += quantity_base_returned

                # تخزين البيانات المعالجة
                processed_items.append({
                    "sale_item_id": sale_item_id,
                    "product_id": original_sale_item.product_id,
                    "product_name": original_sale_item.product_name,
                    "quantity_returned": quantity_returned,
                    "unit_name": unit_name,
                    "quantity_base_returned": quantity_base_returned,
                    "refund_amount": refund_amount,
                    "conversion_factor": conversion_factor
                })

            # 7. توليد رقم فاتورة الإرجاع
            return_number = self.return_repo.generate_return_number()

            # 8. إنشاء سجل الإرجاع
            return_data = {
                "return_number": return_number,
                "original_invoice_id": invoice.id,
                "original_invoice_number": original_invoice_number,
                "user_id": self.current_user_id,
                "customer_id": invoice.customer_id,
                "return_type": return_type,
                "total_refund": total_refund,
                "notes": notes,
                "is_manager_override": manager_override,
                "items": processed_items
            }

            return_id = self.return_repo.create_return(return_data)

            if not return_id:
                return {"success": False, "message": "فشل في حفظ سجل الإرجاع"}

            # 9. تحديث المخزون (إعادة الكميات)
            for item in processed_items:
                # جلب المنتج
                product = self.product_repo.get_by_id(item["product_id"])
                if product:
                    # تحديث المخزون
                    current_stock = self.inventory_repo.get_current_quantity(item["product_id"])
                    new_stock = current_stock + item["quantity_base_returned"]
                    self.inventory_repo.update_quantity(item["product_id"], new_stock)

                    # تسجيل حركة المخزون
                    self.inventory_repo.log_movement({
                        "product_id": item["product_id"],
                        "user_id": self.current_user_id,
                        "movement_type": "return",
                        "quantity": item["quantity_base_returned"],
                        "unit_display": item["unit_name"],
                        "quantity_display": item["quantity_returned"],
                        "cost": item["refund_amount"],
                        "invoice_number": return_number,
                        "notes": f"إرجاع من فاتورة {original_invoice_number}"
                    })

            # 10. تحديث عناصر البيع (تسجيل الكمية المرتجعة)
            for item in processed_items:
                self.invoice_repo.update_sale_item_return(
                    item["sale_item_id"],
                    item["quantity_returned"]
                )

            # 11. تحديث الفاتورة الأصلية
            # التحقق مما إذا كانت الفاتورة مرتجعة بالكامل
            all_items = self.invoice_repo.get_items_by_invoice_id(invoice.id)
            all_returned = True
            for item in all_items:
                returned_qty = self.invoice_repo.get_returned_quantity_for_item(item.id)
                if returned_qty < item.quantity:
                    all_returned = False
                    break

            self.invoice_repo.mark_return_on_invoice(
                invoice.id,
                return_number,
                total_refund,
                is_fully_returned=all_returned
            )

            # 12. تحديث إحصائيات اليوم (عكس المبيعات)
            today = datetime.now().strftime("%Y-%m-%d")
            self.stats_repo.update_daily_stats({
                "total_sales": -total_refund,
                "total_profit": -total_refund,
                "cash_amount": -total_refund if return_type == "cash" else 0,
                "card_amount": -total_refund if return_type == "card" else 0,
                "return_count": 1,
                "return_amount": total_refund
            })

            # 13. تسجيل الحدث في سجل التدقيق
            audit_message = (
                f"المستخدم (ID: {self.current_user_id}) قام بعملية إرجاع. "
                f"الفاتورة الأصلية: {original_invoice_number}، "
                f"فاتورة الإرجاع: {return_number}، "
                f"المبلغ المسترد: {total_refund:.2f}، "
                f"نوع الإرجاع: {return_type}، "
                f"عدد المنتجات المرتجعة: {len(processed_items)}"
            )
            if manager_override:
                audit_message += " (تم باستخدام صلاحية المدير)"

            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="return",
                details=audit_message,
                ip_address="LOCAL"
            )

            # 14. إرجاع النتيجة
            return {
                "success": True,
                "message": "تمت عملية الإرجاع بنجاح",
                "data": {
                    "return_number": return_number,
                    "return_id": return_id,
                    "original_invoice_number": original_invoice_number,
                    "total_refund": total_refund,
                    "return_type": return_type,
                    "items": processed_items,
                    "is_fully_returned": all_returned
                }
            }

        except Exception as e:
            logger.error(f"خطأ في معالجة الإرجاع: {str(e)}", exc_info=True)
            return {"success": False, "message": f"حدث خطأ داخلي أثناء معالجة الإرجاع: {str(e)}"}

    def get_return_history(
        self,
        limit: int = 50,
        offset: int = 0,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        جلب تاريخ عمليات الإرجاع
        """
        try:
            returns = self.return_repo.get_all_returns(limit=limit, offset=offset)
            total_count = self.return_repo.count_returns(from_date=from_date, to_date=to_date)

            for ret in returns:
                ret["items"] = self.return_repo.get_return_items(ret["id"])
                user = self._get_user_name(ret["user_id"])
                ret["user_name"] = user

            return {
                "success": True,
                "returns": returns,
                "count": len(returns),
                "total_count": total_count
            }

        except Exception as e:
            logger.error(f"خطأ في جلب تاريخ الإرجاع: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_return_summary(self, date: Optional[str] = None) -> Dict[str, Any]:
        """
        جلب ملخص عمليات الإرجاع ليوم معين
        """
        try:
            if date is None:
                date = datetime.now().strftime("%Y-%m-%d")

            returns = self.return_repo.get_returns_by_date(
                from_date=f"{date} 00:00:00",
                to_date=f"{date} 23:59:59"
            )

            total_refund = sum(ret["total_refund"] for ret in returns)
            total_returns = len(returns)
            cash_refund = sum(ret["total_refund"] for ret in returns if ret["return_type"] == "cash")
            credit_refund = sum(ret["total_refund"] for ret in returns if ret["return_type"] == "credit")
            exchange_refund = sum(ret["total_refund"] for ret in returns if ret["return_type"] == "exchange")
            manager_overrides = sum(1 for ret in returns if ret["is_manager_override"])

            return {
                "success": True,
                "date": date,
                "summary": {
                    "total_returns": total_returns,
                    "total_refund": total_refund,
                    "cash_refund": cash_refund,
                    "credit_refund": credit_refund,
                    "exchange_refund": exchange_refund,
                    "manager_overrides": manager_overrides,
                    "average_refund": total_refund / total_returns if total_returns > 0 else 0
                },
                "returns": returns[:20]
            }

        except Exception as e:
            logger.error(f"خطأ في جلب ملخص الإرجاع: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def void_return(self, return_number: str, reason: str = "") -> Dict[str, Any]:
        """
        إلغاء عملية إرجاع (صلاحية مدير)
        """
        try:
            return_record = self.return_repo.get_return_by_number(return_number)
            if not return_record:
                return {"success": False, "message": "عملية الإرجاع غير موجودة"}

            return_items = self.return_repo.get_return_items(return_record["id"])

            for item in return_items:
                current_stock = self.inventory_repo.get_current_quantity(item["product_id"])
                new_stock = current_stock - item["quantity_base_returned"]
                self.inventory_repo.update_quantity(item["product_id"], new_stock)

                self.inventory_repo.log_movement({
                    "product_id": item["product_id"],
                    "user_id": self.current_user_id,
                    "movement_type": "return_void",
                    "quantity": -item["quantity_base_returned"],
                    "unit_display": item["unit_name"],
                    "quantity_display": item["quantity_returned"],
                    "cost": item["refund_amount"],
                    "invoice_number": return_number,
                    "notes": f"إلغاء إرجاع: {reason or 'غير محدد'}"
                })

            self.return_repo.delete_return(return_record["id"])

            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="void_return",
                details=f"تم إلغاء عملية الإرجاع رقم {return_number}، السبب: {reason or 'غير محدد'}"
            )

            return {"success": True, "message": "تم إلغاء عملية الإرجاع بنجاح"}

        except Exception as e:
            logger.error(f"خطأ في إلغاء عملية الإرجاع: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def _get_conversion_factor(self, product, unit_name: str) -> Optional[float]:
        """حساب معامل التحويل من الوحدة المحددة إلى الوحدة الأساسية"""
        base_unit = product.base_unit

        if unit_name == base_unit or unit_name == "قطعة":
            return 1.0
        elif unit_name == "صندوق":
            return product.pack_size or 1
        elif unit_name == "درزن":
            return 12.0
        elif unit_name == "كيلو" and base_unit == "جرام":
            return 1000.0
        elif unit_name == "طن" and base_unit == "لتر":
            return 1000.0
        elif unit_name == "لفة" and base_unit == "متر":
            return 10.0

        if hasattr(product, 'uoms') and product.uoms:
            if unit_name in product.uoms:
                return product.uoms[unit_name]

        return None

    def _get_user_name(self, user_id: int) -> str:
        """الحصول على اسم المستخدم"""
        try:
            from infrastructure.db.database_connection import DatabaseManager
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT full_name FROM users WHERE id = ?", (user_id,))
            row = cursor.fetchone()
            if row:
                return row["full_name"]
            return f"مستخدم {user_id}"
        except:
            return f"مستخدم {user_id}"