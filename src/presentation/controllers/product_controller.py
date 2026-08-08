import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from domain.models.product import Product
from infrastructure.db.product_repository import ProductRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from application.use_cases.add_stock import AddStockUseCase

logger = logging.getLogger(__name__)


class ProductController:
    """
    متحكم إدارة المنتجات
    يدير جميع العمليات المتعلقة بالمنتجات: الإضافة، التعديل، الحذف، البحث، إدارة المخزون، إلخ.
    """

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.product_repo = ProductRepository()
        self.inventory_repo = InventoryRepository()
        self.audit_repo = AuditLogRepository()
        self.add_stock_use_case = AddStockUseCase()

    def add_product(self, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        إضافة منتج جديد
        """
        try:
            # التحقق من الباركود
            barcode = product_data.get("barcode", "")
            if barcode:
                existing = self.product_repo.get_by_barcode(barcode)
                if existing:
                    return {"success": False, "message": "الباركود موجود مسبقاً"}

            product = Product(
                name=product_data.get("name", ""),
                category=product_data.get("category", "مواد غذائية"),
                barcode=barcode or self.product_repo.generate_barcode(),
                description=product_data.get("description", ""),
                base_unit=product_data.get("base_unit", "قطعة"),
                pack_size=product_data.get("pack_size", 1),
                uoms=product_data.get("uoms", {}),
                purchase_cost=product_data.get("purchase_cost", 0.0),
                pack_cost=product_data.get("pack_cost"),
                sell_price_unit=product_data.get("sell_price_unit", 0.0),
                sell_price_pack=product_data.get("sell_price_pack"),
                min_stock=product_data.get("min_stock", 0.0),
                current_stock=0.0,
                max_stock=product_data.get("max_stock"),
                is_active=product_data.get("is_active", True),
                is_pack_item=product_data.get("is_pack_item", False),
                expiry_days=product_data.get("expiry_days"),
                supplier=product_data.get("supplier", ""),
                notes=product_data.get("notes", ""),
                average_cost=product_data.get("purchase_cost", 0.0)
            )

            # تحديد هوية الصنف (pack item)
            if product_data.get("is_pack_item", False):
                product.is_pack_item = True
                product.pack_size = product_data.get("pack_size", 1)
                if product_data.get("pack_cost"):
                    product.pack_cost = product_data.get("pack_cost")

            product_id = self.product_repo.create(product)

            self.audit_repo.log_event(
                user_id=self.user_id,
                action="add_product",
                details=f"تم إضافة منتج جديد: {product.name} (ID: {product_id})"
            )

            return {
                "success": True,
                "message": "تم إضافة المنتج بنجاح",
                "product_id": product_id,
                "barcode": product.barcode
            }

        except Exception as e:
            logger.error(f"خطأ في إضافة المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_product(self, product_id: int, product_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        تحديث بيانات المنتج
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            # تحديث الحقول
            if "name" in product_data:
                product.name = product_data["name"]
            if "category" in product_data:
                product.category = product_data["category"]
            if "barcode" in product_data and product_data["barcode"]:
                existing = self.product_repo.get_by_barcode(product_data["barcode"])
                if existing and existing.id != product_id:
                    return {"success": False, "message": "الباركود موجود مسبقاً"}
                product.barcode = product_data["barcode"]
            if "description" in product_data:
                product.description = product_data["description"]
            if "base_unit" in product_data:
                product.base_unit = product_data["base_unit"]
            if "pack_size" in product_data:
                product.pack_size = product_data["pack_size"]
            if "uoms" in product_data:
                product.uoms = product_data["uoms"]
            if "purchase_cost" in product_data:
                product.purchase_cost = product_data["purchase_cost"]
            if "pack_cost" in product_data:
                product.pack_cost = product_data["pack_cost"]
            if "sell_price_unit" in product_data:
                product.sell_price_unit = product_data["sell_price_unit"]
            if "sell_price_pack" in product_data:
                product.sell_price_pack = product_data["sell_price_pack"]
            if "min_stock" in product_data:
                product.min_stock = product_data["min_stock"]
            if "max_stock" in product_data:
                product.max_stock = product_data["max_stock"]
            if "is_active" in product_data:
                product.is_active = product_data["is_active"]
            if "is_pack_item" in product_data:
                product.is_pack_item = product_data["is_pack_item"]
            if "expiry_days" in product_data:
                product.expiry_days = product_data["expiry_days"]
            if "supplier" in product_data:
                product.supplier = product_data["supplier"]
            if "notes" in product_data:
                product.notes = product_data["notes"]
            if "average_cost" in product_data:
                product.average_cost = product_data["average_cost"]

            self.product_repo.update(product)

            self.audit_repo.log_event(
                user_id=self.user_id,
                action="update_product",
                details=f"تم تحديث بيانات المنتج: {product.name} (ID: {product_id})"
            )

            return {"success": True, "message": "تم تحديث المنتج بنجاح"}

        except Exception as e:
            logger.error(f"خطأ في تحديث المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def delete_product(self, product_id: int) -> Dict[str, Any]:
        """
        حذف منتج (تعطيل فقط)
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            self.product_repo.deactivate(product_id)

            self.audit_repo.log_event(
                user_id=self.user_id,
                action="delete_product",
                details=f"تم تعطيل المنتج: {product.name} (ID: {product_id})"
            )

            return {"success": True, "message": "تم تعطيل المنتج بنجاح"}

        except Exception as e:
            logger.error(f"خطأ في حذف المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def delete_product_permanently(self, product_id: int) -> Dict[str, Any]:
        """
        حذف منتج نهائياً (يتطلب صلاحية عالية)
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            # التحقق من وجود حركات مخزون لهذا المنتج
            movements = self.inventory_repo.get_movements_by_product(product_id, limit=1)
            if movements:
                return {"success": False, "message": "لا يمكن الحذف النهائي للمنتج مع وجود حركات مخزون"}

            self.product_repo.delete_permanently(product_id)

            self.audit_repo.log_event(
                user_id=self.user_id,
                action="delete_product_permanent",
                details=f"تم حذف المنتج نهائياً: {product.name} (ID: {product_id})"
            )

            return {"success": True, "message": "تم حذف المنتج نهائياً"}

        except Exception as e:
            logger.error(f"خطأ في الحذف النهائي للمنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_product(self, product_id: int) -> Dict[str, Any]:
        """
        الحصول على بيانات منتج
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            return {
                "success": True,
                "product": product.to_dict()
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_product_by_barcode(self, barcode: str) -> Dict[str, Any]:
        """
        الحصول على منتج بواسطة الباركود
        """
        try:
            product = self.product_repo.get_by_barcode(barcode)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            return {
                "success": True,
                "product": product.to_dict()
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتج بالباركود: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def search_products(self, query: str, limit: int = 50) -> Dict[str, Any]:
        """
        البحث عن منتجات
        """
        try:
            if not query or len(query.strip()) < 2:
                return {"success": False, "message": "نص البحث قصير جداً"}

            products = self.product_repo.search(query)

            # تحديد عدد النتائج
            if len(products) > limit:
                products = products[:limit]

            return {
                "success": True,
                "count": len(products),
                "products": [p.to_dict() for p in products]
            }

        except Exception as e:
            logger.error(f"خطأ في البحث عن المنتجات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_all_products(
        self,
        page: int = 1,
        page_size: int = 50,
        active_only: bool = True,
        category: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        الحصول على جميع المنتجات مع دعم التصفح
        """
        try:
            offset = (page - 1) * page_size
            products = self.product_repo.get_all(
                limit=page_size,
                offset=offset,
                active_only=active_only,
                category=category
            )
            total_count = self.product_repo.count(active_only=active_only)

            # حساب عدد الصفحات
            total_pages = (total_count + page_size - 1) // page_size

            return {
                "success": True,
                "page": page,
                "page_size": page_size,
                "total_count": total_count,
                "total_pages": total_pages,
                "products": [p.to_dict() for p in products]
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتجات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_all_active_products(self) -> Dict[str, Any]:
        """
        الحصول على جميع المنتجات النشطة
        """
        try:
            products = self.product_repo.get_all_active()
            return {
                "success": True,
                "count": len(products),
                "products": [p.to_dict() for p in products]
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتجات النشطة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_low_stock_products(self) -> Dict[str, Any]:
        """
        الحصول على المنتجات منخفضة المخزون
        """
        try:
            products = self.product_repo.get_low_stock()
            return {
                "success": True,
                "count": len(products),
                "products": [p.to_dict() for p in products]
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتجات منخفضة المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_out_of_stock_products(self) -> Dict[str, Any]:
        """
        الحصول على المنتجات النافدة
        """
        try:
            products = self.product_repo.get_out_of_stock()
            return {
                "success": True,
                "count": len(products),
                "products": [p.to_dict() for p in products]
            }

        except Exception as e:
            logger.error(f"خطأ في جلب المنتجات النافدة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_categories(self) -> Dict[str, Any]:
        """
        الحصول على قائمة التصنيفات
        """
        try:
            categories = self.product_repo.get_categories()
            return {
                "success": True,
                "categories": categories
            }

        except Exception as e:
            logger.error(f"خطأ في جلب التصنيفات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def add_stock(self, product_id: int, quantity: float, unit_name: str,
                  purchase_cost: float, expiry_date: Optional[str] = None,
                  notes: str = "") -> Dict[str, Any]:
        """
        إضافة مخزون (شراء من المورد)
        """
        try:
            result = self.add_stock_use_case.execute(
                product_id=product_id,
                quantity=quantity,
                unit_name=unit_name,
                purchase_cost=purchase_cost,
                expiry_date=expiry_date,
                notes=notes,
                user_id=self.user_id
            )

            if result["success"]:
                self.audit_repo.log_event(
                    user_id=self.user_id,
                    action="add_stock",
                    details=result.get("message", "تم إضافة مخزون")
                )

            return result

        except Exception as e:
            logger.error(f"خطأ في إضافة المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_stock_manual(self, product_id: int, new_quantity: float) -> Dict[str, Any]:
        """
        تحديث المخزون يدوياً (جرد)
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            if new_quantity < 0:
                return {"success": False, "message": "الكمية لا يمكن أن تكون سالبة"}

            old_quantity = product.current_stock
            self.product_repo.update_stock(product_id, new_quantity)

            # تسجيل حركة الجرد
            movement_data = {
                "product_id": product_id,
                "user_id": self.user_id,
                "movement_type": "manual_adjustment",
                "quantity": new_quantity - old_quantity,
                "unit_display": product.base_unit,
                "quantity_display": new_quantity - old_quantity,
                "cost": 0.0,
                "notes": f"تعديل يدوي من {old_quantity} إلى {new_quantity}"
            }
            self.inventory_repo.log_movement(movement_data)

            self.audit_repo.log_event(
                user_id=self.user_id,
                action="update_stock",
                details=f"تم تحديث مخزون {product.name}: من {old_quantity} إلى {new_quantity}"
            )

            return {
                "success": True,
                "message": "تم تحديث المخزون بنجاح",
                "old_quantity": old_quantity,
                "new_quantity": new_quantity
            }

        except Exception as e:
            logger.error(f"خطأ في تحديث المخزون يدوياً: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def generate_barcode(self) -> Dict[str, Any]:
        """
        توليد باركود جديد
        """
        try:
            barcode = self.product_repo.generate_barcode()
            return {"success": True, "barcode": barcode}

        except Exception as e:
            logger.error(f"خطأ في توليد الباركود: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def is_barcode_unique(self, barcode: str) -> Dict[str, Any]:
        """
        التحقق من تفرد الباركود
        """
        try:
            unique = self.product_repo.is_barcode_unique(barcode)
            return {"success": True, "is_unique": unique}

        except Exception as e:
            logger.error(f"خطأ في التحقق من الباركود: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_stock_value(self) -> Dict[str, Any]:
        """
        الحصول على القيمة الإجمالية للمخزون
        """
        try:
            total_value = self.product_repo.get_total_stock_value()
            return {"success": True, "total_value": total_value}

        except Exception as e:
            logger.error(f"خطأ في جلب قيمة المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_product_movements(self, product_id: int, limit: int = 100) -> Dict[str, Any]:
        """
        الحصول على حركات المخزون لمنتج معين
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            movements = self.inventory_repo.get_movements_by_product(product_id, limit)
            return {
                "success": True,
                "product": product.to_dict(),
                "movements": movements,
                "count": len(movements)
            }

        except Exception as e:
            logger.error(f"خطأ في جلب حركات المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_product_profit_report(self, product_id: int) -> Dict[str, Any]:
        """
        الحصول على تقرير أرباح المنتج
        """
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            # جلب حركات البيع لهذا المنتج
            movements = self.inventory_repo.get_movements_by_product(
                product_id,
                movement_type="sale"
            )

            total_sold = 0.0
            total_revenue = 0.0
            total_cost = 0.0

            for move in movements:
                quantity = abs(move["quantity"])
                cost = move.get("cost", 0.0)
                # تقدير الإيراد من الكمية المباعة
                # (يمكن الحصول عليها من جدول sale_items بشكل أكثر دقة)
                revenue = quantity * product.sell_price_unit
                total_sold += quantity
                total_revenue += revenue
                total_cost += cost

            profit = total_revenue - total_cost
            profit_margin = (profit / total_revenue * 100) if total_revenue > 0 else 0

            return {
                "success": True,
                "product": product.to_dict(),
                "total_sold": total_sold,
                "total_revenue": total_revenue,
                "total_cost": total_cost,
                "profit": profit,
                "profit_margin": profit_margin
            }

        except Exception as e:
            logger.error(f"خطأ في جلب تقرير أرباح المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def import_products_csv(self, file_path: str) -> Dict[str, Any]:
        """
        استيراد منتجات من ملف CSV
        """
        try:
            import csv

            products_added = 0
            errors = []

            with open(file_path, 'r', encoding='utf-8') as f:
                reader = csv.DictReader(f)
                for row in reader:
                    try:
                        product_data = {
                            "name": row.get("name", "").strip(),
                            "category": row.get("category", "مواد غذائية").strip(),
                            "barcode": row.get("barcode", "").strip(),
                            "base_unit": row.get("base_unit", "قطعة").strip(),
                            "pack_size": int(row.get("pack_size", 1)),
                            "purchase_cost": float(row.get("purchase_cost", 0)),
                            "sell_price_unit": float(row.get("sell_price_unit", 0)),
                            "min_stock": float(row.get("min_stock", 0)),
                            "supplier": row.get("supplier", "").strip(),
                            "is_pack_item": row.get("is_pack_item", "false").lower() == "true"
                        }

                        if not product_data["name"]:
                            errors.append(f"اسم المنتج مطلوب: {row}")
                            continue

                        result = self.add_product(product_data)
                        if result["success"]:
                            products_added += 1
                        else:
                            errors.append(f"{product_data['name']}: {result['message']}")

                    except Exception as e:
                        errors.append(f"خطأ في الصف: {row} - {str(e)}")

            return {
                "success": True,
                "products_added": products_added,
                "errors": errors,
                "error_count": len(errors)
            }

        except Exception as e:
            logger.error(f"خطأ في استيراد المنتجات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}