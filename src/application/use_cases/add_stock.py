import logging
from typing import Dict, Any, Optional
from datetime import datetime

from infrastructure.db.product_repository import ProductRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from domain.models.product import Product

logger = logging.getLogger(__name__)


class AddStockUseCase:
    """
    حالة استخدام: إضافة مخزون جديد (شراء من المورد)
    """

    def __init__(self):
        self.product_repo = ProductRepository()
        self.inventory_repo = InventoryRepository()
        self.audit_repo = AuditLogRepository()

    def execute(
        self,
        product_id: int,
        quantity: float,
        unit_name: str,
        purchase_cost: float,
        expiry_date: Optional[str] = None,
        notes: str = "",
        user_id: int = 1
    ) -> Dict[str, Any]:
        """
        تنفيذ عملية إضافة المخزون.
        """
        try:
            # ----------------------------------------------
            # 1. التحقق من صحة المدخلات
            # ----------------------------------------------
            if quantity <= 0:
                return {"success": False, "message": "الكمية يجب أن تكون أكبر من صفر."}

            if purchase_cost < 0:
                return {"success": False, "message": "سعر الشراء لا يمكن أن يكون سالباً."}

            # ----------------------------------------------
            # 2. جلب بيانات المنتج من قاعدة البيانات
            # ----------------------------------------------
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": f"المنتج برقم {product_id} غير موجود."}

            # ----------------------------------------------
            # 3. حساب معامل التحويل إلى الوحدة الأساسية
            # ----------------------------------------------
            conversion_factor = self._get_conversion_factor(product, unit_name)

            if conversion_factor is None:
                return {
                    "success": False,
                    "message": f"الوحدة '{unit_name}' غير مدعومة لهذا المنتج."
                }

            # ----------------------------------------------
            # 4. تحويل الكمية إلى الوحدة الأساسية
            # ----------------------------------------------
            quantity_in_base = quantity * conversion_factor

            # ----------------------------------------------
            # 5. حساب سعر القطعة الواحدة
            # ----------------------------------------------
            if unit_name == product.base_unit:
                new_unit_cost = purchase_cost
            else:
                new_unit_cost = purchase_cost / quantity_in_base

            # ----------------------------------------------
            # 6. تحديث المنتج (السعر والتكلفة)
            # ----------------------------------------------
            # ✅ الطريقة الصحيحة: جلب المنتج، تعديله، ثم تحديثه
            product.purchase_cost = new_unit_cost
            product.pack_cost = purchase_cost if conversion_factor > 1 else None
            product.average_cost = new_unit_cost
            self.product_repo.update(product)  # ← تمرير كائن Product واحد

            # ----------------------------------------------
            # 7. تحديث المخزون
            # ----------------------------------------------
            current_stock = self.inventory_repo.get_current_quantity(product_id)
            new_stock_quantity = current_stock + quantity_in_base
            self.inventory_repo.update_quantity(product_id, new_stock_quantity)

            # ----------------------------------------------
            # 8. تسجيل حركة المخزون
            # ----------------------------------------------
            movement_data = {
                "product_id": product_id,
                "user_id": user_id,
                "movement_type": "purchase",
                "quantity": quantity_in_base,
                "unit_display": unit_name,
                "quantity_display": quantity,
                "cost": purchase_cost,
                "expiry_date": expiry_date,
                "notes": notes
            }
            self.inventory_repo.log_movement(movement_data)

            # ----------------------------------------------
            # 9. تسجيل الحدث في سجل التدقيق
            # ----------------------------------------------
            audit_message = (
                f"المستخدم (ID: {user_id}) أضاف كمية ({quantity} {unit_name}) "
                f"من المنتج '{product.name}' (ID: {product_id}) إلى المخزون. "
                f"الكمية المضافة بالوحدة الأساسية: {quantity_in_base}، بسعر شراء: {purchase_cost}."
            )
            self.audit_repo.log_event(
                user_id=user_id,
                action="add_stock",
                details=audit_message,
                ip_address="LOCAL"
            )

            # ----------------------------------------------
            # 10. إرجاع النتيجة الناجحة
            # ----------------------------------------------
            return {
                "success": True,
                "message": "تمت إضافة المخزون بنجاح.",
                "data": {
                    "product_id": product_id,
                    "product_name": product.name,
                    "quantity_added_display": f"{quantity} {unit_name}",
                    "quantity_added_base": quantity_in_base,
                    "new_stock_balance": new_stock_quantity,
                    "unit_cost_updated": new_unit_cost
                }
            }

        except Exception as e:
            logger.error(f"خطأ في إضافة المخزون: {str(e)}", exc_info=True)
            return {
                "success": False,
                "message": f"حدث خطأ داخلي أثناء إضافة المخزون: {str(e)}"
            }

    # ----------------------------------------------
    # دوال مساعدة
    # ----------------------------------------------
    def _get_conversion_factor(self, product: Product, unit_name: str) -> Optional[float]:
        """
        حساب معامل التحويل من الوحدة المحددة إلى الوحدة الأساسية.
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
            return 10.0

        return None