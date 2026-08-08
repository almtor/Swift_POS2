import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from domain.models.product import Product
from domain.models.invoice import Invoice, SaleItem
from infrastructure.db.product_repository import ProductRepository
from infrastructure.db.invoice_repository import InvoiceRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.daily_stats_repository import DailyStatsRepository
from infrastructure.db.audit_log_repository import AuditLogRepository
from application.use_cases.execute_sale import ExecuteSaleUseCase
from application.use_cases.add_stock import AddStockUseCase
from infrastructure.db.database_connection import DatabaseManager

logger = logging.getLogger(__name__)


class POSController:
    """
    متحكم شاشة البيع السريع (Point of Sale)
    يدير السلة، إضافة المنتجات، الخصومات، الدفع، تعليق الفواتير، وغيرها.
    """

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.cart_items: List[Dict[str, Any]] = []
        self.customer_id: Optional[int] = None
        self.discount_type: str = "percentage"
        self.discount_value: float = 0.0
        self.notes: str = ""
        self.payment_method: str = "نقدي"
        self.tax_rate: float = 0.0

        self.product_repo = ProductRepository()
        self.invoice_repo = InvoiceRepository()
        self.inventory_repo = InventoryRepository()
        self.stats_repo = DailyStatsRepository()
        self.audit_repo = AuditLogRepository()
        self.execute_sale_use_case = ExecuteSaleUseCase()

    def add_product(self, product_id: int, quantity: float = 1.0, unit_name: str = "قطعة") -> Dict[str, Any]:
        """إضافة منتج إلى السلة"""
        try:
            product = self.product_repo.get_by_id(product_id)
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            if not product.is_active:
                return {"success": False, "message": "المنتج غير مفعل"}

            # التحقق من المخزون
            conversion_factor = product.get_conversion_factor(unit_name)
            if conversion_factor is None:
                return {"success": False, "message": f"الوحدة '{unit_name}' غير مدعومة"}

            required_base_qty = quantity * conversion_factor
            if product.current_stock < required_base_qty:
                return {
                    "success": False,
                    "message": f"المخزون غير كافٍ. المتاح: {product.current_stock} {product.base_unit}"
                }

            # التحقق من وجود المنتج في السلة بنفس الوحدة
            for item in self.cart_items:
                if item["product_id"] == product_id and item["unit_name"] == unit_name:
                    item["quantity"] += quantity
                    item["subtotal"] = item["quantity"] * item["selling_price"]
                    self._recalculate_cart()
                    return {"success": True, "message": "تم تحديث الكمية", "cart": self.cart_items}

            # إضافة منتج جديد
            selling_price = product.get_selling_price(unit_name)
            item = {
                "product_id": product.id,
                "product_name": product.name,
                "quantity": quantity,
                "unit_name": unit_name,
                "selling_price": selling_price,
                "subtotal": quantity * selling_price,
                "conversion_factor": conversion_factor,
                "base_unit": product.base_unit,
                "unit_cost": product.average_cost,
                "tax_rate": 0.0,
                "is_pack_item": product.is_pack_item,
                "pack_size": product.pack_size
            }
            self.cart_items.append(item)
            self._recalculate_cart()
            return {"success": True, "message": "تمت الإضافة", "cart": self.cart_items}

        except Exception as e:
            logger.error(f"خطأ في إضافة المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def remove_product(self, item_index: int) -> Dict[str, Any]:
        """حذف منتج من السلة"""
        try:
            if 0 <= item_index < len(self.cart_items):
                removed = self.cart_items.pop(item_index)
                self._recalculate_cart()
                return {"success": True, "message": "تم الحذف", "cart": self.cart_items}
            return {"success": False, "message": "المؤشر غير صحيح"}
        except Exception as e:
            logger.error(f"خطأ في حذف المنتج: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_quantity(self, item_index: int, new_quantity: float) -> Dict[str, Any]:
        """تحديث كمية منتج في السلة"""
        try:
            if not (0 <= item_index < len(self.cart_items)):
                return {"success": False, "message": "المؤشر غير صحيح"}

            if new_quantity <= 0:
                return self.remove_product(item_index)

            item = self.cart_items[item_index]
            product = self.product_repo.get_by_id(item["product_id"])
            if not product:
                return {"success": False, "message": "المنتج غير موجود"}

            conversion_factor = item["conversion_factor"]
            required_base_qty = new_quantity * conversion_factor
            if product.current_stock < required_base_qty:
                return {
                    "success": False,
                    "message": f"المخزون غير كافٍ. المتاح: {product.current_stock} {product.base_unit}"
                }

            item["quantity"] = new_quantity
            item["subtotal"] = new_quantity * item["selling_price"]
            self._recalculate_cart()
            return {"success": True, "message": "تم التحديث", "cart": self.cart_items}

        except Exception as e:
            logger.error(f"خطأ في تحديث الكمية: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def update_selling_price(self, item_index: int, new_price: float) -> Dict[str, Any]:
        """تحديث سعر البيع (يتطلب صلاحية)"""
        try:
            if not (0 <= item_index < len(self.cart_items)):
                return {"success": False, "message": "المؤشر غير صحيح"}

            if new_price <= 0:
                return {"success": False, "message": "السعر يجب أن يكون أكبر من صفر"}

            item = self.cart_items[item_index]
            item["selling_price"] = new_price
            item["subtotal"] = item["quantity"] * new_price
            self._recalculate_cart()
            return {"success": True, "message": "تم تحديث السعر", "cart": self.cart_items}

        except Exception as e:
            logger.error(f"خطأ في تحديث السعر: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def set_discount(self, discount_type: str, discount_value: float) -> Dict[str, Any]:
        """تطبيق خصم على الفاتورة"""
        try:
            if discount_type not in ["percentage", "fixed"]:
                return {"success": False, "message": "نوع الخصم غير صحيح"}

            if discount_value < 0:
                return {"success": False, "message": "قيمة الخصم يجب أن تكون موجبة"}

            subtotal = self.get_subtotal()
            if discount_type == "percentage" and discount_value > 100:
                return {"success": False, "message": "نسبة الخصم لا تتجاوز 100%"}

            if discount_type == "fixed" and discount_value > subtotal:
                return {"success": False, "message": "قيمة الخصم تتجاوز المجموع"}

            self.discount_type = discount_type
            self.discount_value = discount_value
            self._recalculate_cart()
            return {"success": True, "message": "تم تطبيق الخصم", "discount": self.get_discount_amount()}

        except Exception as e:
            logger.error(f"خطأ في تطبيق الخصم: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def set_tax(self, tax_rate: float) -> Dict[str, Any]:
        """تعيين نسبة الضريبة"""
        try:
            if tax_rate < 0:
                return {"success": False, "message": "نسبة الضريبة يجب أن تكون موجبة"}

            self.tax_rate = tax_rate
            self._recalculate_cart()
            return {"success": True, "message": "تم تحديث الضريبة"}

        except Exception as e:
            logger.error(f"خطأ في تحديث الضريبة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def set_payment_method(self, method: str) -> Dict[str, Any]:
        """تعيين وسيلة الدفع"""
        valid_methods = ["نقدي", "بطاقة", "محفظة", "تحويل", "شيك"]
        if method not in valid_methods:
            return {"success": False, "message": "وسيلة دفع غير مدعومة"}
        self.payment_method = method
        return {"success": True, "message": f"تم تغيير وسيلة الدفع إلى {method}"}

    def set_customer(self, customer_id: int) -> Dict[str, Any]:
        """تعيين العميل للفاتورة"""
        self.customer_id = customer_id
        return {"success": True, "message": "تم تعيين العميل"}

    def set_notes(self, notes: str) -> Dict[str, Any]:
        """تعيين ملاحظات على الفاتورة"""
        self.notes = notes
        return {"success": True, "message": "تم تحديث الملاحظات"}

    def get_cart(self) -> List[Dict[str, Any]]:
        """الحصول على السلة الحالية"""
        return self.cart_items

    def get_subtotal(self) -> float:
        """حساب المجموع الفرعي"""
        return sum(item["subtotal"] for item in self.cart_items)

    def get_discount_amount(self) -> float:
        """حساب قيمة الخصم"""
        subtotal = self.get_subtotal()
        if self.discount_type == "percentage":
            return subtotal * (self.discount_value / 100.0)
        return min(self.discount_value, subtotal)

    def get_tax_amount(self) -> float:
        """حساب قيمة الضريبة"""
        subtotal_after_discount = self.get_subtotal() - self.get_discount_amount()
        return subtotal_after_discount * (self.tax_rate / 100.0)

    def get_total(self) -> float:
        """حساب الإجمالي النهائي"""
        return self.get_subtotal() - self.get_discount_amount() + self.get_tax_amount()

    def get_profit_estimate(self) -> float:
        """تقدير الربح (دون خصم الضريبة)"""
        total_cost = 0.0
        for item in self.cart_items:
            cost = item.get("unit_cost", 0.0) * item["quantity"] * item["conversion_factor"]
            total_cost += cost
        return self.get_subtotal() - total_cost

    def clear_cart(self) -> None:
        """تفريغ السلة بالكامل وإعادة تهيئة الحالات لمنع التضارب"""
        self.cart_items.clear()
        self.discount_type = "percentage"
        self.discount_value = 0.0
        self.tax_rate = 0.0
        self.customer_id = None
        self.notes = ""
        self.payment_method = "نقدي"

    def get_cart_summary(self) -> Dict[str, Any]:
        """الحصول على ملخص السلة"""
        return {
            "subtotal": self.get_subtotal(),
            "discount_amount": self.get_discount_amount(),
            "discount_type": self.discount_type,
            "discount_value": self.discount_value,
            "tax_amount": self.get_tax_amount(),
            "tax_rate": self.tax_rate,
            "total": self.get_total(),
            "profit_estimate": self.get_profit_estimate(),
            "items_count": len(self.cart_items),
            "total_quantity": sum(item["quantity"] for item in self.cart_items)
        }

    def _recalculate_cart(self) -> None:
        """إعادة حساب السلة والتحقق من الأسعار والبيانات محلياً عبر قاعدة البيانات"""
        conn = self._get_db_connection()
        try:
            cursor = conn.cursor()
            for item in self.cart_items:
                cursor.execute("SELECT selling_price, average_cost FROM products WHERE id = ?", (item["product_id"],))
                row = cursor.fetchone()
                if row:
                    # يمكن تحديث التكلفة أو الأسعار ديناميكياً إذا لزم الأمر لضمان دقة العمليات
                    item["unit_cost"] = row["average_cost"] if "average_cost" in row.keys() else item.get("unit_cost", 0.0)
        except Exception as e:
            logger.error(f"خطأ أثناء إعادة حساب السلة من قاعدة البيانات: {str(e)}")
        finally:
            conn.close()

    def checkout(self) -> Dict[str, Any]:
        """إتمام عملية البيع"""
        if not self.cart_items:
            return {"success": False, "message": "السلة فارغة"}

        cart_items = []
        for item in self.cart_items:
            cart_items.append({
                "product_id": item["product_id"],
                "quantity": item["quantity"],
                "unit_name": item["unit_name"],
                "selling_price": item["selling_price"]
            })

        result = self.execute_sale_use_case.execute(
            cart_items=cart_items,
            user_id=self.user_id,
            customer_id=self.customer_id,
            payment_method=self.payment_method,
            discount_type=self.discount_type,
            discount_value=self.discount_value,
            tax_rate=self.tax_rate,
            notes=self.notes,
            allow_negative_stock=False
        )

        if result["success"]:
            self.clear_cart()
        return result

    def hold_invoice(self) -> Dict[str, Any]:
        """تعليق الفاتورة الحالية"""
        if not self.cart_items:
            return {"success": False, "message": "السلة فارغة"}

        try:
            data = {
                "cart_items": self.cart_items,
                "customer_id": self.customer_id,
                "discount_type": self.discount_type,
                "discount_value": self.discount_value,
                "tax_rate": self.tax_rate,
                "payment_method": self.payment_method,
                "notes": self.notes,
                "user_id": self.user_id,
                "timestamp": datetime.now().isoformat()
            }
            conn = self._get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO pending_invoices (user_id, data)
                VALUES (?, ?)
            """, (self.user_id, json.dumps(data, ensure_ascii=False)))
            conn.commit()
            invoice_id = cursor.lastrowid

            self.clear_cart()
            return {"success": True, "message": "تم تعليق الفاتورة", "pending_id": invoice_id}

        except Exception as e:
            logger.error(f"خطأ في تعليق الفاتورة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}
        finally:
            if 'conn' in locals() and conn:
                conn.close()

    def restore_held_invoice(self, pending_id: int) -> Dict[str, Any]:
        """استدعاء فاتورة معلقة"""
        conn = None
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT data FROM pending_invoices WHERE id = ?", (pending_id,))
            row = cursor.fetchone()
            if not row:
                return {"success": False, "message": "الفاتورة المعلقة غير موجودة"}

            data = json.loads(row["data"])
            self.cart_items = data["cart_items"]
            self.customer_id = data.get("customer_id")
            self.discount_type = data.get("discount_type", "percentage")
            self.discount_value = data.get("discount_value", 0.0)
            self.tax_rate = data.get("tax_rate", 0.0)
            self.payment_method = data.get("payment_method", "نقدي")
            self.notes = data.get("notes", "")

            cursor.execute("DELETE FROM pending_invoices WHERE id = ?", (pending_id,))
            conn.commit()

            return {"success": True, "message": "تم استدعاء الفاتورة", "cart": self.cart_items}

        except Exception as e:
            logger.error(f"خطأ في استدعاء الفاتورة المعلقة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}
        finally:
            if conn:
                conn.close()

    def get_pending_invoices(self) -> List[Dict[str, Any]]:
        """الحصول على قائمة الفواتير المعلقة للمستخدم الحالي"""
        conn = None
        try:
            conn = self._get_db_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT id, data, created_at
                FROM pending_invoices
                WHERE user_id = ?
                ORDER BY created_at DESC
            """, (self.user_id,))
            rows = cursor.fetchall()
            result = []
            for row in rows:
                data = json.loads(row["data"])
                result.append({
                    "id": row["id"],
                    "created_at": row["created_at"],
                    "items_count": len(data.get("cart_items", [])),
                    "total": sum(item["subtotal"] for item in data.get("cart_items", []))
                })
            return result

        except Exception as e:
            logger.error(f"خطأ في جلب الفواتير المعلقة: {str(e)}")
            return []
        finally:
            if conn:
                conn.close()

    def delete_pending_invoice(self, pending_id: int) -> Dict[str, Any]:
        """حذف فاتورة معلقة"""
        conn = None
        try:
            conn = self.get_db_connection() if hasattr(self, 'get_db_connection') else self._get_db_connection()
            cursor = conn.cursor()
            cursor.execute("DELETE FROM pending_invoices WHERE id = ? AND user_id = ?",
                          (pending_id, self.user_id))
            conn.commit()
            if cursor.rowcount > 0:
                return {"success": True, "message": "تم الحذف"}
            return {"success": False, "message": "الفاتورة غير موجودة"}

        except Exception as e:
            logger.error(f"خطأ في حذف الفاتورة المعلقة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}
        finally:
            if conn:
                conn.close()

    def void_invoice(self, invoice_number: str, reason: str = "") -> Dict[str, Any]:
        """إلغاء فاتورة مطبوعة (يتطلب صلاحية)"""
        try:
            invoice = self.invoice_repo.get_by_number(invoice_number)
            if not invoice:
                return {"success": False, "message": "الفاتورة غير موجودة"}

            if invoice.is_return:
                return {"success": False, "message": "لا يمكن إلغاء فاتورة إرجاع"}

            if invoice.is_fully_returned:
                return {"success": False, "message": "الفاتورة مرتجعة بالكامل"}

            items = self.invoice_repo.get_items_by_invoice_id(invoice.id)

            for item in items:
                product = self.product_repo.get_by_id(item.product_id)
                if product:
                    new_stock = product.current_stock + item.quantity_base
                    self.product_repo.update_stock(item.product_id, new_stock)

            self.invoice_repo.delete(invoice.id)

            self.audit_repo.log_event(
                user_id=self.user_id,
                action="void_invoice",
                details=f"تم إلغاء الفاتورة رقم {invoice_number}، السبب: {reason or 'غير محدد'}"
            )

            return {"success": True, "message": "تم إلغاء الفاتورة"}

        except Exception as e:
            logger.error(f"خطأ في إلغاء الفاتورة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def _get_db_connection(self):
        """الحصول على اتصال قاعدة البيانات (من DatabaseManager)"""
        return DatabaseManager.get_connection()