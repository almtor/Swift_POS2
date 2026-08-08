import json
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime

from infrastructure.db.database_connection import DatabaseManager
from domain.models.product import Product

logger = logging.getLogger(__name__)


class ProductRepository:
    @staticmethod
    def create(product: Product) -> int:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        uoms_json = json.dumps(product.uoms, ensure_ascii=False)

        cursor.execute("""
            INSERT INTO products (
                name, category, barcode, description,
                base_unit, pack_size, uoms,
                purchase_cost, pack_cost, sell_price_unit, sell_price_pack,
                average_cost, min_stock, current_stock, max_stock,
                is_active, is_pack_item, expiry_days, supplier, notes
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            product.name,
            product.category,
            product.barcode,
            product.description,
            product.base_unit,
            product.pack_size,
            uoms_json,
            product.purchase_cost,
            product.pack_cost,
            product.sell_price_unit,
            product.sell_price_pack,
            product.average_cost,
            product.min_stock,
            product.current_stock,
            product.max_stock,
            1 if product.is_active else 0,
            1 if product.is_pack_item else 0,
            product.expiry_days,
            product.supplier,
            product.notes
        ))

        conn.commit()
        product.id = cursor.lastrowid

        # تحديث الوقت
        ProductRepository.update_timestamps(product.id, created=True)

        return product.id

    @staticmethod
    def get_by_id(product_id: int) -> Optional[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        row = cursor.fetchone()

        if not row:
            return None

        return ProductRepository._row_to_product(row)

    @staticmethod
    def get_by_barcode(barcode: str) -> Optional[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM products WHERE barcode = ?", (barcode,))
        row = cursor.fetchone()

        if not row:
            return None

        return ProductRepository._row_to_product(row)

    @staticmethod
    def get_by_name(name: str, exact_match: bool = False) -> List[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        if exact_match:
            query = "SELECT * FROM products WHERE name = ?"
            params = (name,)
        else:
            query = "SELECT * FROM products WHERE name LIKE ?"
            params = (f"%{name}%",)

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [ProductRepository._row_to_product(row) for row in rows]

    @staticmethod
    def get_all(
        limit: int = 100,
        offset: int = 0,
        active_only: bool = True,
        category: Optional[str] = None
    ) -> List[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM products"
        params = []
        conditions = []

        if active_only:
            conditions.append("is_active = 1")

        if category:
            conditions.append("category = ?")
            params.append(category)

        if conditions:
            query += " WHERE " + " AND ".join(conditions)

        query += " ORDER BY name ASC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()

        return [ProductRepository._row_to_product(row) for row in rows]

    @staticmethod
    def get_all_active() -> List[Product]:
        return ProductRepository.get_all(limit=99999, active_only=True)

    @staticmethod
    def get_low_stock() -> List[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM products
            WHERE is_active = 1 AND current_stock <= min_stock AND min_stock > 0
            ORDER BY current_stock ASC
        """)

        rows = cursor.fetchall()
        return [ProductRepository._row_to_product(row) for row in rows]

    @staticmethod
    def get_out_of_stock() -> List[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM products
            WHERE is_active = 1 AND current_stock <= 0
            ORDER BY name ASC
        """)

        rows = cursor.fetchall()
        return [ProductRepository._row_to_product(row) for row in rows]

    @staticmethod
    def get_by_category(category: str) -> List[Product]:
        return ProductRepository.get_all(category=category, active_only=True)

    @staticmethod
    def get_categories() -> List[str]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT DISTINCT category FROM products
            WHERE is_active = 1
            ORDER BY category ASC
        """)

        rows = cursor.fetchall()
        return [row["category"] for row in rows]

    @staticmethod
    def update(product: Product) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        uoms_json = json.dumps(product.uoms, ensure_ascii=False)

        cursor.execute("""
            UPDATE products SET
                name = ?,
                category = ?,
                barcode = ?,
                description = ?,
                base_unit = ?,
                pack_size = ?,
                uoms = ?,
                purchase_cost = ?,
                pack_cost = ?,
                sell_price_unit = ?,
                sell_price_pack = ?,
                average_cost = ?,
                min_stock = ?,
                current_stock = ?,
                max_stock = ?,
                is_active = ?,
                is_pack_item = ?,
                expiry_days = ?,
                supplier = ?,
                notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (
            product.name,
            product.category,
            product.barcode,
            product.description,
            product.base_unit,
            product.pack_size,
            uoms_json,
            product.purchase_cost,
            product.pack_cost,
            product.sell_price_unit,
            product.sell_price_pack,
            product.average_cost,
            product.min_stock,
            product.current_stock,
            product.max_stock,
            1 if product.is_active else 0,
            1 if product.is_pack_item else 0,
            product.expiry_days,
            product.supplier,
            product.notes,
            product.id
        ))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def update_stock(product_id: int, quantity: float) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE products
            SET current_stock = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (quantity, product_id))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def update_stock_and_cost(product_id: int, quantity: float, average_cost: float) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE products
            SET current_stock = ?,
                average_cost = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (quantity, average_cost, product_id))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def update_price(product_id: int, sell_price_unit: float, sell_price_pack: Optional[float] = None) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        if sell_price_pack is not None:
            cursor.execute("""
                UPDATE products
                SET sell_price_unit = ?,
                    sell_price_pack = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (sell_price_unit, sell_price_pack, product_id))
        else:
            cursor.execute("""
                UPDATE products
                SET sell_price_unit = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (sell_price_unit, product_id))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def update_purchase_cost(product_id: int, purchase_cost: float, pack_cost: Optional[float] = None) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        if pack_cost is not None:
            cursor.execute("""
                UPDATE products
                SET purchase_cost = ?,
                    pack_cost = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (purchase_cost, pack_cost, product_id))
        else:
            cursor.execute("""
                UPDATE products
                SET purchase_cost = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (purchase_cost, product_id))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def delete(product_id: int) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def delete_permanently(product_id: int) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM products WHERE id = ?", (product_id,))
        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def deactivate(product_id: int) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE products
            SET is_active = 0,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (product_id,))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def activate(product_id: int) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE products
            SET is_active = 1,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?
        """, (product_id,))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def search(query: str) -> List[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        search_term = f"%{query}%"

        cursor.execute("""
            SELECT * FROM products
            WHERE is_active = 1
            AND (
                name LIKE ? OR
                barcode LIKE ? OR
                category LIKE ? OR
                supplier LIKE ?
            )
            ORDER BY name ASC
            LIMIT 50
        """, (search_term, search_term, search_term, search_term))

        rows = cursor.fetchall()
        return [ProductRepository._row_to_product(row) for row in rows]

    @staticmethod
    def search_by_barcode_or_name(query: str) -> List[Product]:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        search_term = f"%{query}%"

        cursor.execute("""
            SELECT * FROM products
            WHERE is_active = 1
            AND (name LIKE ? OR barcode LIKE ?)
            ORDER BY name ASC
            LIMIT 50
        """, (search_term, search_term))

        rows = cursor.fetchall()
        return [ProductRepository._row_to_product(row) for row in rows]

    @staticmethod
    def generate_barcode() -> str:
        import random
        import time

        timestamp = str(int(time.time() * 1000))[-8:]
        random_part = str(random.randint(100, 999))
        barcode = timestamp + random_part

        return barcode

    @staticmethod
    def is_barcode_unique(barcode: str) -> bool:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT COUNT(*) FROM products WHERE barcode = ?", (barcode,))
        count = cursor.fetchone()[0]

        return count == 0

    @staticmethod
    def count(active_only: bool = True) -> int:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        if active_only:
            cursor.execute("SELECT COUNT(*) FROM products WHERE is_active = 1")
        else:
            cursor.execute("SELECT COUNT(*) FROM products")

        return cursor.fetchone()[0]

    @staticmethod
    def count_by_category(category: str) -> int:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM products
            WHERE is_active = 1 AND category = ?
        """, (category,))

        return cursor.fetchone()[0]

    @staticmethod
    def get_total_stock_value() -> float:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COALESCE(SUM(current_stock * average_cost), 0)
            FROM products
            WHERE is_active = 1
        """)

        return cursor.fetchone()[0]

    @staticmethod
    def get_low_stock_count() -> int:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM products
            WHERE is_active = 1 AND current_stock <= min_stock AND min_stock > 0
        """)

        return cursor.fetchone()[0]

    @staticmethod
    def get_out_of_stock_count() -> int:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM products
            WHERE is_active = 1 AND current_stock <= 0
        """)

        return cursor.fetchone()[0]

    @staticmethod
    def update_timestamps(product_id: int, created: bool = False) -> None:
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        if created:
            cursor.execute("""
                UPDATE products
                SET created_at = CURRENT_TIMESTAMP,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (product_id,))
        else:
            cursor.execute("""
                UPDATE products
                SET updated_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (product_id,))

        conn.commit()

    @staticmethod
    def _row_to_product(row) -> Product:
        uoms = {}
        if row["uoms"]:
            try:
                uoms = json.loads(row["uoms"])
            except json.JSONDecodeError:
                uoms = {}

        return Product(
            id=row["id"],
            name=row["name"],
            category=row["category"],
            barcode=row["barcode"],
            description=row["description"] or "",
            base_unit=row["base_unit"],
            pack_size=row["pack_size"],
            uoms=uoms,
            purchase_cost=row["purchase_cost"],
            pack_cost=row["pack_cost"],
            sell_price_unit=row["sell_price_unit"],
            sell_price_pack=row["sell_price_pack"],
            average_cost=row["average_cost"],
            min_stock=row["min_stock"],
            current_stock=row["current_stock"],
            max_stock=row["max_stock"],
            is_active=bool(row["is_active"]),
            is_pack_item=bool(row["is_pack_item"]),
            expiry_days=row["expiry_days"],
            supplier=row["supplier"] or "",
            notes=row["notes"] or "",
            created_at=row["created_at"],
            updated_at=row["updated_at"]
        )