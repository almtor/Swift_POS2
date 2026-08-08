import logging
import uuid
from typing import List, Dict, Any, Optional
from datetime import datetime

# استيراد المستودعات (Repositories)
from infrastructure.db.product_repository import ProductRepository
from infrastructure.db.invoice_repository import InvoiceRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from infrastructure.db.daily_stats_repository import DailyStatsRepository

# استيراد النماذج (Models)
from domain.models.product import Product
from domain.models.invoice import Invoice, SaleItem

# تهيئة نظام التسجيل (Logging)
logger = logging.getLogger(__name__)

class ExecuteSaleUseCase:
    """
    حالة استخدام: تنفيذ عملية بيع (إتمام الفاتورة)
    """

    def __init__(self):
        self.product_repo = ProductRepository()
        self.invoice_repo = InvoiceRepository()
        self.inventory_repo = InventoryRepository()
        self.audit_repo = AuditLogRepository()
        self.stats_repo = DailyStatsRepository()

    def execute(
        self,
        cart_items: List[Dict[str, Any]],
        user_id: int,
        customer_id: Optional[int] = None,
        payment_method: str = "نقدي",
        discount_type: str = "percentage",  # 'percentage' or 'fixed'
        discount_value: float = 0.0,
        tax_rate: float = 0.0,
        notes: str = "",
        allow_negative_stock: bool = False
    ) -> Dict[str, Any]:
        """
        تنفيذ عملية البيع.

        المعاملات (Parameters):
            cart_items (List[Dict]): قائمة المنتجات في السلة. كل عنصر يحتوي على:
                - product_id (int)
                - quantity (float): الكمية المباعة
                - unit_name (str): وحدة البيع (قطعة، صندوق، كيلو)
                - selling_price (float): سعر البيع (قد يكون معدلاً يدوياً)
            user_id (int): معرف الكاشير الذي يقوم بالبيع.
            customer_id (int, optional): معرف العميل (إن وجد).
            payment_method (str): وسيلة الدفع (نقدي، بطاقة، محفظة).
            discount_type (str): نوع الخصم.
            discount_value (float): قيمة الخصم.
            tax_rate (float): نسبة الضريبة.
            notes (str): ملاحظات على الفاتورة.
            allow_negative_stock (bool): السماح بالبيع بالسالب أم لا.

        العوائد (Returns):
            Dict[str, Any]: يحتوي على نتيجة العملية وبيانات الفاتورة.
        """
        try:
            # ----------------------------------------------
            # 1. التحقق من صحة المدخلات
            # ----------------------------------------------
            if not cart_items or len(cart_items) == 0:
                return {"success": False, "message": "السلة فارغة. لا يمكن إتمام البيع."}

            # ----------------------------------------------
            # 2. معالجة كل منتج في السلة (حساب الكميات والتكاليف)
            # ----------------------------------------------
            processed_items = []
            subtotal = 0.0
            total_cost = 0.0  # التكلفة الإجمالية (لحساب الربح)

            for item in cart_items:
                product_id = item.get("product_id")
                quantity = item.get("quantity", 1.0)
                unit_name = item.get("unit_name", "قطعة")
                selling_price = item.get("selling_price", 0.0)

                # جلب المنتج من قاعدة البيانات
                product = self.product_repo.get_by_id(product_id)
                if not product:
                    return {
                        "success": False,
                        "message": f"المنتج برقم {product_id} غير موجود."
                    }

                # حساب معامل التحويل إلى الوحدة الأساسية
                conversion_factor = self._get_conversion_factor(product, unit_name)
                if conversion_factor is None:
                    return {
                        "success": False,
                        "message": f"الوحدة '{unit_name}' غير مدعومة للمنتج '{product.name}'."
                    }

                # تحويل الكمية إلى الوحدة الأساسية (للخصم من المخزون)
                quantity_in_base = quantity * conversion_factor

                # التحقق من المخزون (إذا لم يكن البيع بالسالب مسموحاً)
                current_stock = self.inventory_repo.get_current_quantity(product_id)
                if not allow_negative_stock and current_stock < quantity_in_base:
                    return {
                        "success": False,
                        "message": f"المخزون غير كافٍ للمنتج '{product.name}'. "
                                   f"المتاح: {current_stock} {product.base_unit}، المطلوب: {quantity_in_base}."
                    }

                # حساب التكلفة (COGS - Cost of Goods Sold)
                # نأخذ متوسط التكلفة المخزّن في المنتج (الذي تم تحديثه عند الشراء)
                unit_cost = product.average_cost or 0.0
                item_cost = quantity_in_base * unit_cost

                # حساب إجمالي سعر البيع لهذا المنتج (السعر × الكمية بوحدة البيع)
                # ملاحظة: quantity هي الكمية بوحدة البيع (مثل 2 صندوق)، وليس الوحدة الأساسية
                item_subtotal = quantity * selling_price

                # إضافة إلى المجاميع الكلية
                subtotal += item_subtotal
                total_cost += item_cost

                # تخزين البيانات المعالجة
                processed_items.append({
                    "product_id": product_id,
                    "product_name": product.name,
                    "base_unit": product.base_unit,
                    "unit_name": unit_name,
                    "quantity_display": quantity,
                    "quantity_base": quantity_in_base,
                    "selling_price": selling_price,
                    "unit_cost": unit_cost,
                    "item_subtotal": item_subtotal,
                    "item_cost": item_cost,
                    "conversion_factor": conversion_factor
                })

            # ----------------------------------------------
            # 3. حساب الخصم والضريبة والإجمالي
            # ----------------------------------------------
            # حساب قيمة الخصم
            if discount_type == "percentage":
                discount_amount = (discount_value / 100.0) * subtotal
            else:  # fixed
                discount_amount = discount_value

            # التأكد من أن الخصم لا يتجاوز المجموع
            discount_amount = min(discount_amount, subtotal)

            # حساب المجموع بعد الخصم
            subtotal_after_discount = subtotal - discount_amount

            # حساب الضريبة
            tax_amount = (tax_rate / 100.0) * subtotal_after_discount

            # الإجمالي النهائي
            total_amount = subtotal_after_discount + tax_amount

            # حساب إجمالي الربح
            total_profit = subtotal_after_discount - total_cost

            # ----------------------------------------------
            # 4. إنشاء رقم فاتورة فريد (Invoice Number)
            # ----------------------------------------------
            # رقم فاتورة يتكون من: تاريخ اليوم + رقم تسلسلي
            today_str = datetime.now().strftime("%Y%m%d")
            last_invoice = self.invoice_repo.get_last_invoice_number()
            if last_invoice and last_invoice.startswith(today_str):
                seq = int(last_invoice[-4:]) + 1
            else:
                seq = 1
            invoice_number = f"{today_str}{seq:04d}"

            # ----------------------------------------------
            # 5. إنشاء كائن الفاتورة (Invoice)
            # ----------------------------------------------
            invoice = Invoice(
                number=invoice_number,
                user_id=user_id,
                customer_id=customer_id,
                date_time=datetime.now(),
                items=[],
                subtotal=subtotal,
                discount_amount=discount_amount,
                tax_amount=tax_amount,
                total_amount=total_amount,
                payment_method=payment_method,
                notes=notes,
                profit=total_profit
            )

            # ----------------------------------------------
            # 6. حفظ الفاتورة في قاعدة البيانات
            # ----------------------------------------------
            invoice_id = self.invoice_repo.create(invoice)

            # ----------------------------------------------
            # 7. حفظ تفاصيل الفاتورة (Sale Items) وتحديث المخزون
            # ----------------------------------------------
            for item in processed_items:
                # إنشاء كائن SaleItem
                sale_item = SaleItem(
                    invoice_id=invoice_id,
                    product_id=item["product_id"],
                    quantity=item["quantity_display"],
                    unit_name=item["unit_name"],
                    quantity_base=item["quantity_base"],
                    selling_price=item["selling_price"],
                    unit_cost=item["unit_cost"],
                    subtotal=item["item_subtotal"],
                    cost=item["item_cost"],
                    profit=item["item_subtotal"] - item["item_cost"]
                )
                self.invoice_repo.add_sale_item(sale_item)

                # تحديث المخزون (خصم الكمية)
                current_stock = self.inventory_repo.get_current_quantity(item["product_id"])
                new_stock = current_stock - item["quantity_base"]
                self.inventory_repo.update_quantity(item["product_id"], new_stock)

                # تسجيل حركة المخزون (صرف)
                self.inventory_repo.log_movement({
                    "product_id": item["product_id"],
                    "user_id": user_id,
                    "movement_type": "sale",
                    "quantity": -item["quantity_base"],  # سالب للصرف
                    "unit_display": item["unit_name"],
                    "quantity_display": item["quantity_display"],
                    "cost": item["item_cost"],
                    "invoice_number": invoice_number,
                    "timestamp": datetime.now().isoformat()
                })

            # ----------------------------------------------
            # 8. تحديث إحصائيات اليوم (Daily Stats)
            # ----------------------------------------------
            self.stats_repo.update_daily_stats({
                "invoice_count": 1,
                "total_sales": total_amount,
                "total_profit": total_profit,
                "total_items": sum(item["quantity_base"] for item in processed_items),
                "cash_amount": total_amount if payment_method == "نقدي" else 0,
                "card_amount": total_amount if payment_method == "بطاقة" else 0
            })

            # ----------------------------------------------
            # 9. تسجيل الحدث في سجل التدقيق (Audit Log)
            # ----------------------------------------------
            audit_message = (
                f"المستخدم (ID: {user_id}) أتم عملية بيع. "
                f"الفاتورة رقم: {invoice_number}، المبلغ الإجمالي: {total_amount:.2f}، "
                f"الربح: {total_profit:.2f}، عدد المنتجات: {len(processed_items)}، "
                f"طريقة الدفع: {payment_method}."
            )
            self.audit_repo.log_event(
                user_id=user_id,
                action="sale",
                details=audit_message,
                ip_address="LOCAL"
            )

            # ----------------------------------------------
            # 10. إرجاع النتيجة الناجحة
            # ----------------------------------------------
            return {
                "success": True,
                "message": "تم إتمام البيع بنجاح.",
                "data": {
                    "invoice_number": invoice_number,
                    "invoice_id": invoice_id,
                    "subtotal": subtotal,
                    "discount_amount": discount_amount,
                    "tax_amount": tax_amount,
                    "total_amount": total_amount,
                    "total_profit": total_profit,
                    "items": processed_items,
                    "payment_method": payment_method,
                    "timestamp": datetime.now().isoformat()
                }
            }

        except Exception as e:
            logger.error(f"خطأ في تنفيذ البيع: {str(e)}", exc_info=True)
            return {
                "success": False,
                "message": f"حدث خطأ داخلي أثناء إتمام البيع: {str(e)}"
            }

    # ----------------------------------------------
    # دوال مساعدة (Helper Methods)
    # ----------------------------------------------
    def _get_conversion_factor(self, product: Product, unit_name: str) -> Optional[float]:
        """
        حساب معامل التحويل من وحدة البيع إلى الوحدة الأساسية.
        نفس الآلية الموجودة في add_stock.py.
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