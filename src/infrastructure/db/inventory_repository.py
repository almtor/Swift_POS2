import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from infrastructure.db.database_connection import DatabaseManager

logger = logging.getLogger(__name__)


class InventoryRepository:
    """مستودع حركات المخزون"""

    @staticmethod
    def get_current_quantity(product_id: int) -> float:
        """الحصول على الكمية الحالية للمنتج في المخزون"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            cursor.execute("SELECT current_stock FROM products WHERE id = ?", (product_id,))
            row = cursor.fetchone()
            if row:
                return row["current_stock"]
            return 0.0
        except Exception as e:
            logger.error(f"خطأ في جلب كمية المنتج: {str(e)}")
            return 0.0

    @staticmethod
    def update_quantity(product_id: int, new_quantity: float) -> bool:
        """تحديث كمية المنتج في المخزون"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE products
                SET current_stock = ?, updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (new_quantity, product_id))
            conn.commit()
            return cursor.rowcount > 0
        except Exception as e:
            logger.error(f"خطأ في تحديث كمية المنتج: {str(e)}")
            return False

    @staticmethod
    def log_movement(movement_data: Dict[str, Any]) -> int:
        """
        تسجيل حركة مخزون جديدة

        movement_data يحتوي على:
            - product_id (int): معرف المنتج
            - user_id (int): معرف المستخدم
            - movement_type (str): نوع الحركة (purchase, sale, return, manual_adjustment)
            - quantity (float): الكمية (موجبة للإضافة، سالبة للخصم)
            - unit_display (str): الوحدة المعروضة للمستخدم
            - quantity_display (float): الكمية المعروضة للمستخدم
            - cost (float): التكلفة الإجمالية للحركة
            - invoice_number (str, optional): رقم الفاتورة (إن وجد)
            - expiry_date (str, optional): تاريخ انتهاء الصلاحية
            - notes (str, optional): ملاحظات
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                INSERT INTO inventory_movements (
                    product_id, user_id, movement_type, quantity,
                    unit_display, quantity_display, cost,
                    invoice_number, expiry_date, notes
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                movement_data.get("product_id"),
                movement_data.get("user_id", 1),
                movement_data.get("movement_type", "manual_adjustment"),
                movement_data.get("quantity", 0.0),
                movement_data.get("unit_display", ""),
                movement_data.get("quantity_display", 0.0),
                movement_data.get("cost", 0.0),
                movement_data.get("invoice_number"),
                movement_data.get("expiry_date"),
                movement_data.get("notes", "")
            ))

            conn.commit()
            return cursor.lastrowid

        except Exception as e:
            logger.error(f"خطأ في تسجيل حركة المخزون: {str(e)}")
            return 0

    @staticmethod
    def get_movements_by_product(
        product_id: int,
        limit: int = 100,
        movement_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """جلب حركات المخزون لمنتج معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = """
                SELECT * FROM inventory_movements
                WHERE product_id = ?
            """
            params = [product_id]

            if movement_type:
                query += " AND movement_type = ?"
                params.append(movement_type)

            query += " ORDER BY timestamp DESC LIMIT ?"
            params.append(limit)

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب حركات المنتج: {str(e)}")
            return []

    @staticmethod
    def get_all_movements(
        limit: int = 100,
        offset: int = 0,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        product_id: Optional[int] = None,
        movement_type: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """جلب جميع حركات المخزون مع إمكانية التصفية"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = "SELECT * FROM inventory_movements WHERE 1=1"
            params = []

            if product_id:
                query += " AND product_id = ?"
                params.append(product_id)

            if movement_type:
                query += " AND movement_type = ?"
                params.append(movement_type)

            if from_date:
                query += " AND timestamp >= ?"
                params.append(from_date)

            if to_date:
                query += " AND timestamp <= ?"
                params.append(to_date)

            query += " ORDER BY timestamp DESC LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب حركات المخزون: {str(e)}")
            return []

    @staticmethod
    def get_movements_summary(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """جلب ملخص حركات المخزون لفترة معينة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = """
                SELECT
                    movement_type,
                    COUNT(*) as count,
                    COALESCE(SUM(quantity), 0) as total_quantity,
                    COALESCE(SUM(cost), 0) as total_cost
                FROM inventory_movements
                WHERE 1=1
            """
            params = []

            if from_date:
                query += " AND timestamp >= ?"
                params.append(from_date)

            if to_date:
                query += " AND timestamp <= ?"
                params.append(to_date)

            query += " GROUP BY movement_type"

            cursor.execute(query, params)
            rows = cursor.fetchall()

            summary = {
                "purchase": {"count": 0, "total_quantity": 0.0, "total_cost": 0.0},
                "sale": {"count": 0, "total_quantity": 0.0, "total_cost": 0.0},
                "return": {"count": 0, "total_quantity": 0.0, "total_cost": 0.0},
                "manual_adjustment": {"count": 0, "total_quantity": 0.0, "total_cost": 0.0}
            }

            for row in rows:
                movement_type = row["movement_type"]
                if movement_type in summary:
                    summary[movement_type]["count"] = row["count"]
                    summary[movement_type]["total_quantity"] = row["total_quantity"]
                    summary[movement_type]["total_cost"] = row["total_cost"]

            return summary

        except Exception as e:
            logger.error(f"خطأ في جلب ملخص الحركات: {str(e)}")
            return {}

    @staticmethod
    def get_total_movements_count(
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        movement_type: Optional[str] = None
    ) -> int:
        """جلب عدد حركات المخزون الكلي"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = "SELECT COUNT(*) FROM inventory_movements WHERE 1=1"
            params = []

            if movement_type:
                query += " AND movement_type = ?"
                params.append(movement_type)

            if from_date:
                query += " AND timestamp >= ?"
                params.append(from_date)

            if to_date:
                query += " AND timestamp <= ?"
                params.append(to_date)

            cursor.execute(query, params)
            return cursor.fetchone()[0]

        except Exception as e:
            logger.error(f"خطأ في جلب عدد الحركات: {str(e)}")
            return 0

    @staticmethod
    def get_stock_value_by_product(product_id: int) -> float:
        """جلب قيمة المخزون الحالية لمنتج معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT current_stock * average_cost as stock_value
                FROM products
                WHERE id = ?
            """, (product_id,))

            row = cursor.fetchone()
            if row and row["stock_value"]:
                return row["stock_value"]
            return 0.0

        except Exception as e:
            logger.error(f"خطأ في جلب قيمة المخزون للمنتج: {str(e)}")
            return 0.0

    @staticmethod
    def get_movements_by_invoice(invoice_number: str) -> List[Dict[str, Any]]:
        """جلب حركات المخزون المرتبطة بفاتورة معينة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM inventory_movements
                WHERE invoice_number = ?
                ORDER BY timestamp ASC
            """, (invoice_number,))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب حركات الفاتورة: {str(e)}")
            return []

    @staticmethod
    def get_last_movement(product_id: int) -> Optional[Dict[str, Any]]:
        """جلب آخر حركة مخزون لمنتج معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM inventory_movements
                WHERE product_id = ?
                ORDER BY timestamp DESC
                LIMIT 1
            """, (product_id,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب آخر حركة: {str(e)}")
            return None