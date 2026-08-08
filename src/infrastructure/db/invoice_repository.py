import json
import logging
from typing import List, Optional, Dict, Any
from datetime import datetime, date

from infrastructure.db.database_connection import DatabaseManager
from domain.models.invoice import Invoice, SaleItem

logger = logging.getLogger(__name__)


class InvoiceRepository:
    """مستودع الفواتير - يدير عمليات CRUD للفواتير وعناصرها"""

    @staticmethod
    def create(invoice: Invoice) -> int:
        """إنشاء فاتورة جديدة"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO invoices (
                number, user_id, customer_id, date_time,
                subtotal, discount_amount, tax_amount, total_amount,
                payment_method, notes, profit, is_return,
                is_fully_returned, original_invoice_number,
                original_invoice_id, return_invoice_number,
                return_type, is_manager_override
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            invoice.number,
            invoice.user_id,
            invoice.customer_id,
            invoice.date_time.isoformat() if invoice.date_time else datetime.now().isoformat(),
            invoice.subtotal,
            invoice.discount_amount,
            invoice.tax_amount,
            invoice.total_amount,
            invoice.payment_method,
            invoice.notes,
            invoice.profit,
            1 if invoice.is_return else 0,
            1 if invoice.is_fully_returned else 0,
            invoice.original_invoice_number,
            invoice.original_invoice_id,
            invoice.return_invoice_number,
            invoice.return_type,
            1 if invoice.is_manager_override else 0
        ))

        conn.commit()
        invoice_id = cursor.lastrowid

        for item in invoice.items:
            item.invoice_id = invoice_id
            InvoiceRepository.add_sale_item(item)

        return invoice_id

    @staticmethod
    def add_sale_item(item: SaleItem) -> int:
        """إضافة عنصر بيع إلى الفاتورة"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO sale_items (
                invoice_id, product_id, product_name,
                quantity, unit_name, quantity_base,
                selling_price, unit_cost, subtotal,
                cost, profit, returned_quantity,
                conversion_factor
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            item.invoice_id,
            item.product_id,
            item.product_name,
            item.quantity,
            item.unit_name,
            item.quantity_base,
            item.selling_price,
            item.unit_cost,
            item.subtotal,
            item.cost,
            item.profit,
            item.returned_quantity,
            item.conversion_factor
        ))

        conn.commit()
        item.id = cursor.lastrowid
        return item.id

    @staticmethod
    def get_by_id(invoice_id: int) -> Optional[Invoice]:
        """جلب فاتورة بواسطة المعرف"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,))
        row = cursor.fetchone()

        if not row:
            return None

        invoice = InvoiceRepository._row_to_invoice(row)
        invoice.items = InvoiceRepository.get_items_by_invoice_id(invoice_id)

        return invoice

    @staticmethod
    def get_by_number(number: str) -> Optional[Invoice]:
        """جلب فاتورة بواسطة الرقم"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM invoices WHERE number = ?", (number,))
        row = cursor.fetchone()

        if not row:
            return None

        invoice = InvoiceRepository._row_to_invoice(row)
        invoice.items = InvoiceRepository.get_items_by_invoice_id(invoice.id)

        return invoice

    @staticmethod
    def get_items_by_invoice_id(invoice_id: int) -> List[SaleItem]:
        """جلب عناصر فاتورة معينة"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("SELECT * FROM sale_items WHERE invoice_id = ?", (invoice_id,))
        rows = cursor.fetchall()

        items = []
        for row in rows:
            item = SaleItem(
                id=row["id"],
                invoice_id=row["invoice_id"],
                product_id=row["product_id"],
                product_name=row["product_name"],
                quantity=row["quantity"],
                unit_name=row["unit_name"],
                quantity_base=row["quantity_base"],
                selling_price=row["selling_price"],
                unit_cost=row["unit_cost"],
                subtotal=row["subtotal"],
                cost=row["cost"],
                profit=row["profit"],
                returned_quantity=row["returned_quantity"],
                conversion_factor=row["conversion_factor"]
            )
            items.append(item)

        return items

    @staticmethod
    def get_all(
            limit: int = 100,
            offset: int = 0,
            from_date: Optional[str] = None,
            to_date: Optional[str] = None
    ) -> List[Invoice]:
        """جلب جميع الفواتير مع ترقيم الصفحات"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM invoices WHERE is_return = 0"
        params = []

        if from_date:
            query += " AND date_time >= ?"
            params.append(from_date)
        if to_date:
            query += " AND date_time <= ?"
            params.append(to_date)

        query += " ORDER BY date_time DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()

        invoices = []
        for row in rows:
            invoice = InvoiceRepository._row_to_invoice(row)
            invoice.items = InvoiceRepository.get_items_by_invoice_id(invoice.id)
            invoices.append(invoice)

        return invoices

    @staticmethod
    def get_returns(
            limit: int = 100,
            offset: int = 0,
            from_date: Optional[str] = None,
            to_date: Optional[str] = None
    ) -> List[Invoice]:
        """جلب فواتير الإرجاع"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        query = "SELECT * FROM invoices WHERE is_return = 1"
        params = []

        if from_date:
            query += " AND date_time >= ?"
            params.append(from_date)
        if to_date:
            query += " AND date_time <= ?"
            params.append(to_date)

        query += " ORDER BY date_time DESC LIMIT ? OFFSET ?"
        params.extend([limit, offset])

        cursor.execute(query, params)
        rows = cursor.fetchall()

        invoices = []
        for row in rows:
            invoice = InvoiceRepository._row_to_invoice(row)
            invoice.items = InvoiceRepository.get_items_by_invoice_id(invoice.id)
            invoices.append(invoice)

        return invoices

    @staticmethod
    def get_by_customer_id(customer_id: int) -> List[Invoice]:
        """جلب فواتير عميل معين"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM invoices
            WHERE customer_id = ?
            ORDER BY date_time DESC
        """, (customer_id,))

        rows = cursor.fetchall()
        invoices = []

        for row in rows:
            invoice = InvoiceRepository._row_to_invoice(row)
            invoice.items = InvoiceRepository.get_items_by_invoice_id(invoice.id)
            invoices.append(invoice)

        return invoices

    @staticmethod
    def get_by_user_id(user_id: int) -> List[Invoice]:
        """جلب فواتير مستخدم معين"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT * FROM invoices
            WHERE user_id = ?
            ORDER BY date_time DESC
        """, (user_id,))

        rows = cursor.fetchall()
        invoices = []

        for row in rows:
            invoice = InvoiceRepository._row_to_invoice(row)
            invoice.items = InvoiceRepository.get_items_by_invoice_id(invoice.id)
            invoices.append(invoice)

        return invoices

    @staticmethod
    def update(invoice: Invoice) -> bool:
        """تحديث فاتورة"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            UPDATE invoices SET
                customer_id = ?,
                subtotal = ?,
                discount_amount = ?,
                tax_amount = ?,
                total_amount = ?,
                payment_method = ?,
                notes = ?,
                profit = ?,
                is_fully_returned = ?,
                return_invoice_number = ?
            WHERE id = ?
        """, (
            invoice.customer_id,
            invoice.subtotal,
            invoice.discount_amount,
            invoice.tax_amount,
            invoice.total_amount,
            invoice.payment_method,
            invoice.notes,
            invoice.profit,
            1 if invoice.is_fully_returned else 0,
            invoice.return_invoice_number,
            invoice.id
        ))

        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def get_last_invoice_number() -> Optional[str]:
        """جلب آخر رقم فاتورة"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT number FROM invoices
            WHERE is_return = 0
            ORDER BY id DESC LIMIT 1
        """)

        row = cursor.fetchone()
        if row:
            return row["number"]
        return None

    @staticmethod
    def get_last_return_number() -> Optional[str]:
        """جلب آخر رقم فاتورة إرجاع"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT number FROM invoices
            WHERE is_return = 1
            ORDER BY id DESC LIMIT 1
        """)

        row = cursor.fetchone()
        if row:
            return row["number"]
        return None

    @staticmethod
    def get_today_sales(date_str: str) -> Dict[str, float]:
        """جلب مبيعات اليوم"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) as invoice_count,
                COALESCE(SUM(total_amount), 0) as total_sales,
                COALESCE(SUM(profit), 0) as total_profit,
                COALESCE(SUM(subtotal), 0) as total_subtotal,
                COALESCE(SUM(CASE WHEN payment_method = 'نقدي' THEN total_amount ELSE 0 END), 0) as cash_amount,
                COALESCE(SUM(CASE WHEN payment_method = 'بطاقة' THEN total_amount ELSE 0 END), 0) as card_amount
            FROM invoices
            WHERE is_return = 0 AND DATE(date_time) = ?
        """, (date_str,))

        row = cursor.fetchone()
        if row:
            return dict(row)
        return {
            "invoice_count": 0,
            "total_sales": 0.0,
            "total_profit": 0.0,
            "total_subtotal": 0.0,
            "cash_amount": 0.0,
            "card_amount": 0.0
        }

    @staticmethod
    def get_today_returns(date_str: str) -> Dict[str, float]:
        """جلب مرتجعات اليوم"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                COUNT(*) as return_count,
                COALESCE(SUM(total_amount), 0) as return_amount,
                COALESCE(SUM(CASE WHEN return_type = 'cash' THEN total_amount ELSE 0 END), 0) as cash_return,
                COALESCE(SUM(CASE WHEN return_type = 'credit' THEN total_amount ELSE 0 END), 0) as credit_return
            FROM invoices
            WHERE is_return = 1 AND DATE(date_time) = ?
        """, (date_str,))

        row = cursor.fetchone()
        if row:
            return dict(row)
        return {
            "return_count": 0,
            "return_amount": 0.0,
            "cash_return": 0.0,
            "credit_return": 0.0
        }

    @staticmethod
    def get_sales_by_period(from_date: str, to_date: str) -> List[Dict[str, Any]]:
        """جلب المبيعات حسب الفترة"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                DATE(date_time) as sale_date,
                COUNT(*) as invoice_count,
                COALESCE(SUM(total_amount), 0) as total_sales,
                COALESCE(SUM(profit), 0) as total_profit,
                COALESCE(SUM(subtotal), 0) as total_subtotal
            FROM invoices
            WHERE is_return = 0 AND DATE(date_time) BETWEEN ? AND ?
            GROUP BY DATE(date_time)
            ORDER BY sale_date DESC
        """, (from_date, to_date))

        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def get_top_products(limit: int = 10) -> List[Dict[str, Any]]:
        """جلب أفضل المنتجات مبيعاً"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT
                si.product_id,
                si.product_name,
                SUM(si.quantity_base) as total_quantity,
                SUM(si.subtotal) as total_revenue,
                SUM(si.profit) as total_profit,
                COUNT(DISTINCT si.invoice_id) as invoice_count
            FROM sale_items si
            INNER JOIN invoices i ON si.invoice_id = i.id
            WHERE i.is_return = 0
            GROUP BY si.product_id, si.product_name
            ORDER BY total_revenue DESC
            LIMIT ?
        """, (limit,))

        return [dict(row) for row in cursor.fetchall()]

    @staticmethod
    def delete(invoice_id: int) -> bool:
        """حذف فاتورة"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        cursor.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
        conn.commit()
        return cursor.rowcount > 0

    @staticmethod
    def count(from_date: Optional[str] = None, to_date: Optional[str] = None) -> int:
        """جلب عدد الفواتير"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        query = "SELECT COUNT(*) FROM invoices WHERE is_return = 0"
        params = []

        if from_date:
            query += " AND date_time >= ?"
            params.append(from_date)
        if to_date:
            query += " AND date_time <= ?"
            params.append(to_date)

        cursor.execute(query, params)
        return cursor.fetchone()[0]

    @staticmethod
    def count_returns(from_date: Optional[str] = None, to_date: Optional[str] = None) -> int:
        """جلب عدد فواتير الإرجاع"""
        conn = DatabaseManager.get_connection()
        cursor = conn.cursor()

        query = "SELECT COUNT(*) FROM invoices WHERE is_return = 1"
        params = []

        if from_date:
            query += " AND date_time >= ?"
            params.append(from_date)
        if to_date:
            query += " AND date_time <= ?"
            params.append(to_date)

        cursor.execute(query, params)
        return cursor.fetchone()[0]

    # ================== دوال المرتجعات (Returns) ==================

    @staticmethod
    def get_returned_quantity_for_item(sale_item_id: int) -> float:
        """جلب الكمية المرتجعة لعنصر بيع معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT returned_quantity FROM sale_items
                WHERE id = ?
            """, (sale_item_id,))

            row = cursor.fetchone()
            if row:
                return row["returned_quantity"]
            return 0.0

        except Exception as e:
            logger.error(f"خطأ في جلب الكمية المرتجعة: {str(e)}")
            return 0.0

    @staticmethod
    def update_sale_item_return(sale_item_id: int, quantity_returned: float) -> bool:
        """تحديث الكمية المرتجعة لعنصر بيع"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE sale_items
                SET returned_quantity = returned_quantity + ?
                WHERE id = ?
            """, (quantity_returned, sale_item_id))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في تحديث الكمية المرتجعة: {str(e)}")
            return False

    @staticmethod
    def mark_return_on_invoice(
            invoice_id: int,
            return_invoice_number: str,
            return_amount: float,
            is_fully_returned: bool = False
    ) -> bool:
        """تحديث الفاتورة الأصلية بعد عملية الإرجاع"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE invoices
                SET 
                    return_invoice_number = ?,
                    is_fully_returned = ?
                WHERE id = ?
            """, (return_invoice_number, 1 if is_fully_returned else 0, invoice_id))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في تحديث الفاتورة بعد الإرجاع: {str(e)}")
            return False

    @staticmethod
    def get_return_history_by_invoice(invoice_number: str) -> List[Dict[str, Any]]:
        """جلب تاريخ الإرجاع لفاتورة معينة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT 
                    r.*,
                    u.full_name as user_name
                FROM returns r
                LEFT JOIN users u ON r.user_id = u.id
                WHERE r.original_invoice_number = ?
                ORDER BY r.return_date DESC
            """, (invoice_number,))

            returns = [dict(row) for row in cursor.fetchall()]

            for ret in returns:
                cursor.execute("""
                    SELECT * FROM return_items
                    WHERE return_id = ?
                """, (ret["id"],))
                ret["items"] = [dict(row) for row in cursor.fetchall()]

            return returns

        except Exception as e:
            logger.error(f"خطأ في جلب تاريخ الإرجاع للفاتورة: {str(e)}")
            return []

    @staticmethod
    def _row_to_invoice(row) -> Invoice:
        """تحويل الصف إلى كائن Invoice"""
        date_time = row["date_time"]
        if isinstance(date_time, str):
            date_time = datetime.fromisoformat(date_time)

        return Invoice(
            id=row["id"],
            number=row["number"],
            user_id=row["user_id"],
            customer_id=row["customer_id"],
            date_time=date_time,
            items=[],
            subtotal=row["subtotal"],
            discount_amount=row["discount_amount"],
            tax_amount=row["tax_amount"],
            total_amount=row["total_amount"],
            payment_method=row["payment_method"],
            notes=row["notes"] or "",
            profit=row["profit"],
            is_return=bool(row["is_return"]),
            is_fully_returned=bool(row["is_fully_returned"]),
            original_invoice_number=row["original_invoice_number"],
            original_invoice_id=row["original_invoice_id"],
            return_invoice_number=row["return_invoice_number"],
            return_type=row["return_type"],
            is_manager_override=bool(row["is_manager_override"])
        )