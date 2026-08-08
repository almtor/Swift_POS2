import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from infrastructure.db.product_repository import ProductRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from application.use_cases.add_stock import AddStockUseCase
from domain.models.product import Product

logger = logging.getLogger(__name__)


class InventoryController:
    """
    متحكم إدارة المخزون
    يدير جميع العمليات المتعلقة بالمخزون: إضافة مخزون، جرد، حركات المخزون، تقارير، إلخ.
    """

    def __init__(self, current_user_id: int):
        self.current_user_id = current_user_id
        self.product_repo = ProductRepository()
        self.inventory_repo = InventoryRepository()
        self.audit_repo = AuditLogRepository()
        self.add_stock_use_case = AddStockUseCase()

    def add_stock(
        self,
        product_id: int,
        quantity: float,
        unit_name: str,
        purchase_cost: float,
        expiry_date: Optional[str] = None,
        notes: str = ""
    ) -> Dict[str, Any]:
        """
        إضافة مخزون (شراء من المورد)

        المعاملات:
            product_id (int): معرف المنتج
            quantity (float): الكمية المشتراة
            unit_name (str): وحدة الشراء (قطعة، صندوق، كيلو، إلخ)
            purchase_cost (float): سعر الشراء الإجمالي لهذه الكمية
            expiry_date (str, optional): تاريخ انتهاء الصلاحية
            notes (str, optional): ملاحظات

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # التحقق من صحة المدخلات
            if quantity <= 0:
                return {"success": False, "message": "الكمية يجب أن تكون أكبر من صفر"}

            if purchase_cost < 0:
                return {"success": False, "message": "سعر الشراء لا يمكن أن يكون سالباً"}

            # تنفيذ عملية إضافة المخزون
            result = self.add_stock_use_case.execute(
                product_id=product_id,
                quantity=quantity,
                unit_name=unit_name,
                purchase_cost=purchase_cost,
                expiry_date=expiry_date,
                notes=notes,
                user_id=self.current_user_id
            )

            if result["success"]:
                # تسجيل الحدث في سجل التدقيق
                product = self.product_repo.get_by_id(product_id)
                product_name = product.name if product else f"ID: {product_id}"

                self.audit_repo.log_event(
                    user_id=self.current_user_id,
                    action="add_stock",
                    details=(
                        f"تم إضافة {quantity} {unit_name} من المنتج '{product_name}' "
                        f"بتكلفة {purchase_cost:.2f}"
                    )
                )

            return result

        except Exception as e:
            logger.error(f"خطأ في إضافة المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def adjust_stock(
        self,
        product_id: int,
        new_quantity: float,
        reason: str = "جرد يدوي",
        notes: str = ""
    ) -> Dict[str, Any]:
        """
        تعديل المخزون يدوياً (جرد)

        المعاملات:
            product_id (int): معرف المنتج
            new_quantity (float): الكمية الجديدة
            reason (str): سبب التعديل
            notes (str): ملاحظات إضافية

        العوائد:
            Dict[str, Any]: نتيجة العملية
        """
        try:
            # التحقق من صحة المدخلات
            if new_quantity < 0:
                return {"success": False, "message": "الكمية لا يمكن أن تكون سالبة"}

            # جلب المنتج
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            old_quantity = product.current_stock

            # تحديث المخزون
            success = self.product_repo.update_stock(product_id, new_quantity)

            if not success:
                return {"success": False, "message": "فشل في تحديث المخزون"}

            # تسجيل حركة الجرد
            movement_data = {
                "product_id": product_id,
                "user_id": self.current_user_id,
                "movement_type": "manual_adjustment",
                "quantity": new_quantity - old_quantity,
                "unit_display": product.base_unit,
                "quantity_display": new_quantity - old_quantity,
                "cost": 0.0,
                "notes": f"{reason}: {notes}" if notes else reason
            }
            self.inventory_repo.log_movement(movement_data)

            # تسجيل الحدث في سجل التدقيق
            self.audit_repo.log_event(
                user_id=self.current_user_id,
                action="adjust_stock",
                details=(
                    f"تم تعديل مخزون المنتج '{product.name}' "
                    f"من {old_quantity} إلى {new_quantity} {product.base_unit} - السبب: {reason}"
                )
            )

            return {
                "success": True,
                "message": "تم تحديث المخزون بنجاح",
                "old_quantity": old_quantity,
                "new_quantity": new_quantity,
                "difference": new_quantity - old_quantity
            }

        except Exception as e:
            logger.error(f"خطأ في تعديل المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_current_stock(self, product_id: int) -> Dict[str, Any]:
        """
        الحصول على المخزون الحالي لمنتج

        المعاملات:
            product_id (int): معرف المنتج

        العوائد:
            Dict[str, Any]: بيانات المخزون أو رسالة خطأ
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            return {
                "success": True,
                "product_id": product_id,
                "product_name": product.name,
                "current_stock": product.current_stock,
                "base_unit": product.base_unit,
                "min_stock": product.min_stock,
                "max_stock": product.max_stock,
                "stock_value": product.current_stock * product.average_cost,
                "is_low_stock": product.is_low_stock(),
                "is_out_of_stock": product.is_out_of_stock()
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_product_movements(
        self,
        product_id: int,
        limit: int = 50,
        movement_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        الحصول على حركات المخزون لمنتج معين

        المعاملات:
            product_id (int): معرف المنتج
            limit (int): عدد النتائج
            movement_type (str, optional): نوع الحركة

        العوائد:
            Dict[str, Any]: قائمة الحركات أو رسالة خطأ
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            movements = self.inventory_repo.get_movements_by_product(
                product_id=product_id,
                limit=limit,
                movement_type=movement_type
            )

            # حساب إجمالي الكمية حسب نوع الحركة
            total_in = 0.0
            total_out = 0.0

            for move in movements:
                if move.get("quantity", 0) > 0:
                    total_in += move["quantity"]
                else:
                    total_out += abs(move["quantity"])

            return {
                "success": True,
                "product": product.to_dict(),
                "movements": movements,
                "count": len(movements),
                "summary": {
                    "total_in": total_in,
                    "total_out": total_out,
                    "net_change": total_in - total_out
                }
            }

        except Exception as e:
            logger.error(f"خطأ في جلب حركات المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_all_movements(
        self,
        limit: int = 100,
        offset: int = 0,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        movement_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        الحصول على جميع حركات المخزون

        المعاملات:
            limit (int): عدد النتائج
            offset (int): الإزاحة
            from_date (str, optional): تاريخ البداية
            to_date (str, optional): تاريخ النهاية
            movement_type (str, optional): نوع الحركة

        العوائد:
            Dict[str, Any]: قائمة الحركات أو رسالة خطأ
        """
        try:
            movements = self.inventory_repo.get_all_movements(
                limit=limit,
                offset=offset,
                from_date=from_date,
                to_date=to_date,
                movement_type=movement_type
            )

            # جلب أسماء المنتجات
            for move in movements:
                product = self.product_repo.get_by_id(move.get("product_id", 0))
                if product:
                    move["product_name"] = product.name

            total_count = self.inventory_repo.get_total_movements_count(
                from_date=from_date,
                to_date=to_date,
                movement_type=movement_type
            )

            summary = self.inventory_repo.get_movements_summary(
                from_date=from_date,
                to_date=to_date
            )

            return {
                "success": True,
                "movements": movements,
                "count": len(movements),
                "total_count": total_count,
                "summary": summary
            }

        except Exception as e:
            logger.error(f"خطأ في جلب حركات المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_low_stock_products(self) -> Dict[str, Any]:
        """
        الحصول على المنتجات منخفضة المخزون

        العوائد:
            Dict[str, Any]: قائمة المنتجات أو رسالة خطأ
        """
        try:
            products = self.product_repo.get_low_stock()

            return {
                "success": True,
                "products": [p.to_dict() for p in products],
                "count": len(products)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتجات منخفضة المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_out_of_stock_products(self) -> Dict[str, Any]:
        """
        الحصول على المنتجات النافدة

        العوائد:
            Dict[str, Any]: قائمة المنتجات أو رسالة خطأ
        """
        try:
            products = self.product_repo.get_out_of_stock()

            return {
                "success": True,
                "products": [p.to_dict() for p in products],
                "count": len(products)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتجات النافدة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_stock_value(self) -> Dict[str, Any]:
        """
        الحصول على القيمة الإجمالية للمخزون

        العوائد:
            Dict[str, Any]: قيمة المخزون أو رسالة خطأ
        """
        try:
            total_value = self.product_repo.get_total_stock_value()
            low_stock_count = self.product_repo.get_low_stock_count()
            out_of_stock_count = self.product_repo.get_out_of_stock_count()
            total_products = self.product_repo.count(active_only=True)

            return {
                "success": True,
                "total_value": total_value,
                "total_products": total_products,
                "low_stock_count": low_stock_count,
                "out_of_stock_count": out_of_stock_count,
                "avg_value_per_product": total_value / total_products if total_products > 0 else 0
            }

        except Exception as e:
            logger.error(f"خطأ في جلب قيمة المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_stock_by_category(self) -> Dict[str, Any]:
        """
        الحصول على توزيع المخزون حسب التصنيف

        العوائد:
            Dict[str, Any]: توزيع المخزون أو رسالة خطأ
        """
        try:
            # جلب جميع المنتجات النشطة
            products = self.product_repo.get_all_active()

            # تجميع حسب التصنيف
            categories = {}
            for p in products:
                category = p.category or "غير مصنف"
                if category not in categories:
                    categories[category] = {
                        "count": 0,
                        "total_quantity": 0.0,
                        "total_value": 0.0,
                        "low_stock_count": 0
                    }
                categories[category]["count"] += 1
                categories[category]["total_quantity"] += p.current_stock
                categories[category]["total_value"] += p.current_stock * p.average_cost
                if p.is_low_stock():
                    categories[category]["low_stock_count"] += 1

            return {
                "success": True,
                "categories": categories
            }

        except Exception as e:
            logger.error(f"خطأ في جلب توزيع المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_movement_summary(self, days: int = 30) -> Dict[str, Any]:
        """
        الحصول على ملخص حركات المخزون للأيام الماضية

        المعاملات:
            days (int): عدد الأيام الماضية

        العوائد:
            Dict[str, Any]: ملخص الحركات أو رسالة خطأ
        """
        try:
            from_date = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d")
            to_date = datetime.now().strftime("%Y-%m-%d")

            summary = self.inventory_repo.get_movements_summary(
                from_date=from_date,
                to_date=to_date
            )

            # إضافة معلومات إضافية
            total_in = summary.get("purchase", {}).get("total_quantity", 0) + \
                       summary.get("return", {}).get("total_quantity", 0)
            total_out = summary.get("sale", {}).get("total_quantity", 0)

            return {
                "success": True,
                "summary": summary,
                "total_in": total_in,
                "total_out": total_out,
                "net_change": total_in - total_out,
                "days": days
            }

        except Exception as e:
            logger.error(f"خطأ في جلب ملخص الحركات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_stock_report(self) -> Dict[str, Any]:
        """
        الحصول على تقرير المخزون الكامل

        العوائد:
            Dict[str, Any]: تقرير المخزون أو رسالة خطأ
        """
        try:
            products = self.product_repo.get_all(limit=99999, active_only=True)

            # حساب إحصائيات إضافية
            total_items = len(products)
            total_value = sum(p.current_stock * p.average_cost for p in products)
            low_stock = [p.to_dict() for p in products if p.is_low_stock()]
            out_of_stock = [p.to_dict() for p in products if p.is_out_of_stock()]

            return {
                "success": True,
                "summary": {
                    "total_products": total_items,
                    "total_value": total_value,
                    "low_stock_count": len(low_stock),
                    "out_of_stock_count": len(out_of_stock)
                },
                "low_stock_products": low_stock,
                "out_of_stock_products": out_of_stock,
                "all_products": [p.to_dict() for p in products]
            }

        except Exception as e:
            logger.error(f"خطأ في جلب تقرير المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def import_stock_from_csv(self, file_path: str) -> Dict[str, Any]:
        """
        استيراد مخزون من ملف CSV

        المعاملات:
            file_path (str): مسار ملف CSV

        العوائد:
            Dict[str, Any]: نتيجة عملية الاستيراد
        """
        try:
            import csv

            products_added = 0
            errors = []

            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        # قراءة البيانات
                        product_id = int(row.get("product_id", 0))
                        quantity = float(row.get("quantity", 0))
                        unit_name = row.get("unit", "قطعة")
                        cost = float(row.get("cost", 0))

                        if product_id <= 0:
                            errors.append(f"معرف المنتج غير صحيح: {row}")
                            continue

                        if quantity <= 0:
                            errors.append(f"الكمية غير صحيحة: {row}")
                            continue

                        # إضافة المخزون
                        result = self.add_stock(
                            product_id=product_id,
                            quantity=quantity,
                            unit_name=unit_name,
                            purchase_cost=cost,
                            notes=f"استيراد من CSV: {row.get('notes', '')}"
                        )

                        if result["success"]:
                            products_added += 1
                        else:
                            errors.append(f"المنتج {product_id}: {result['message']}")

                    except Exception as e:
                        errors.append(f"خطأ في الصف: {row} - {str(e)}")

            return {
                "success": True,
                "products_added": products_added,
                "errors": errors,
                "error_count": len(errors)
            }

        except Exception as e:
            logger.error(f"خطأ في استيراد المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def export_stock_to_csv(self, file_path: str) -> Dict[str, Any]:
        """
        تصدير المخزون إلى ملف CSV

        المعاملات:
            file_path (str): مسار ملف CSV

        العوائد:
            Dict[str, Any]: نتيجة عملية التصدير
        """
        try:
            import csv

            products = self.product_repo.get_all(limit=99999, active_only=True)

            with open(file_path, 'w', newline='', encoding='utf-8-sig') as f:
                writer = csv.writer(f)
                # كتابة الرأس
                writer.writerow([
                    "المعرف", "الاسم", "التصنيف", "الوحدة الأساسية",
                    "الكمية الحالية", "الحد الأدنى", "متوسط التكلفة",
                    "قيمة المخزون", "الحالة"
                ])

                # كتابة البيانات
                for p in products:
                    status = "جيد"
                    if p.is_out_of_stock():
                        status = "نافد"
                    elif p.is_low_stock():
                        status = "منخفض"

                    writer.writerow([
                        p.id,
                        p.name,
                        p.category,
                        p.base_unit,
                        p.current_stock,
                        p.min_stock,
                        p.average_cost,
                        p.current_stock * p.average_cost,
                        status
                    ])

            return {
                "success": True,
                "message": f"تم تصدير {len(products)} منتج إلى {file_path}",
                "count": len(products)
            }

        except Exception as e:
            logger.error(f"خطأ في تصدير المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}