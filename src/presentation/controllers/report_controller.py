import json
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta, date

from infrastructure.db.invoice_repository import InvoiceRepository
from infrastructure.db.product_repository import ProductRepository
from infrastructure.db.inventory_repository import InventoryRepository
from infrastructure.db.daily_stats_repository import DailyStatsRepository
from infrastructure.db.audit_log_repository import AuditLogRepository

logger = logging.getLogger(__name__)


class ReportController:
    """
    متحكم التقارير والإحصائيات
    يوفر جميع التقارير اللازمة لإدارة المحل: المبيعات، الأرباح، المخزون، الأداء، إلخ.
    """

    def __init__(self, user_id: int):
        self.user_id = user_id
        self.invoice_repo = InvoiceRepository()
        self.product_repo = ProductRepository()
        self.inventory_repo = InventoryRepository()
        self.stats_repo = DailyStatsRepository()
        self.audit_repo = AuditLogRepository()

    # ------------------------------
    # تقارير المبيعات
    # ------------------------------

    def get_daily_sales_report(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        """
        تقرير المبيعات اليومية
        """
        try:
            if date_str is None:
                date_str = datetime.now().strftime("%Y-%m-%d")

            sales = self.invoice_repo.get_today_sales(date_str)
            returns = self.invoice_repo.get_today_returns(date_str)

            invoices = self.invoice_repo.get_all(
                limit=99999,
                from_date=f"{date_str} 00:00:00",
                to_date=f"{date_str} 23:59:59"
            )

            payment_methods = {}
            for inv in invoices:
                method = inv.payment_method
                if method not in payment_methods:
                    payment_methods[method] = 0
                payment_methods[method] += 1

            total_invoices = len(invoices)
            avg_invoice = sales.get("total_sales", 0) / total_invoices if total_invoices > 0 else 0

            return {
                "success": True,
                "date": date_str,
                "summary": {
                    "invoice_count": sales.get("invoice_count", 0),
                    "total_sales": sales.get("total_sales", 0),
                    "total_profit": sales.get("total_profit", 0),
                    "cash_amount": sales.get("cash_amount", 0),
                    "card_amount": sales.get("card_amount", 0),
                    "return_count": returns.get("return_count", 0),
                    "return_amount": returns.get("return_amount", 0),
                    "net_sales": sales.get("total_sales", 0) - returns.get("return_amount", 0),
                    "net_profit": sales.get("total_profit", 0),
                    "avg_invoice_value": avg_invoice,
                    "payment_methods": payment_methods
                },
                "invoices": [inv.to_dict() for inv in invoices[:20]]
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير المبيعات اليومية: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_sales_report_by_period(
        self,
        from_date: str,
        to_date: str,
        group_by: str = "day"
    ) -> Dict[str, Any]:
        """
        تقرير المبيعات لفترة محددة
        """
        try:
            sales_data = self.invoice_repo.get_sales_by_period(from_date, to_date)

            total_sales = sum(item["total_sales"] for item in sales_data)
            total_profit = sum(item["total_profit"] for item in sales_data)
            total_invoices = sum(item["invoice_count"] for item in sales_data)

            return {
                "success": True,
                "from_date": from_date,
                "to_date": to_date,
                "summary": {
                    "total_sales": total_sales,
                    "total_profit": total_profit,
                    "total_invoices": total_invoices,
                    "avg_daily_sales": total_sales / len(sales_data) if sales_data else 0
                },
                "details": sales_data
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير المبيعات للفترة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_sales_report_by_month(self, year: int, month: int) -> Dict[str, Any]:
        """
        تقرير المبيعات الشهري
        """
        try:
            from_date = f"{year}-{month:02d}-01"
            if month == 12:
                to_date = f"{year+1}-01-01"
            else:
                to_date = f"{year}-{month+1:02d}-01"

            to_date_dt = datetime.strptime(to_date, "%Y-%m-%d") - timedelta(days=1)
            to_date = to_date_dt.strftime("%Y-%m-%d")

            return self.get_sales_report_by_period(from_date, to_date, group_by="day")

        except Exception as e:
            logger.error(f"خطأ في تقرير المبيعات الشهري: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_sales_report_by_week(self, year: int, week: int) -> Dict[str, Any]:
        """
        تقرير المبيعات الأسبوعي
        """
        try:
            first_day_of_year = datetime(year, 1, 1)
            days_to_add = (week - 1) * 7 - first_day_of_year.weekday()
            start_date = first_day_of_year + timedelta(days=days_to_add)
            end_date = start_date + timedelta(days=6)

            from_date = start_date.strftime("%Y-%m-%d")
            to_date = end_date.strftime("%Y-%m-%d")

            return self.get_sales_report_by_period(from_date, to_date, group_by="day")

        except Exception as e:
            logger.error(f"خطأ في تقرير المبيعات الأسبوعي: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_sales_report_by_cashier(
        self,
        from_date: str,
        to_date: str,
        cashier_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        تقرير أداء الكاشير
        """
        try:
            invoices = self.invoice_repo.get_all(
                limit=99999,
                from_date=f"{from_date} 00:00:00",
                to_date=f"{to_date} 23:59:59"
            )

            cashiers = {}
            for inv in invoices:
                user_id = inv.user_id
                if cashier_id and user_id != cashier_id:
                    continue

                if user_id not in cashiers:
                    cashiers[user_id] = {
                        "user_id": user_id,
                        "invoice_count": 0,
                        "total_sales": 0.0,
                        "total_profit": 0.0,
                        "avg_invoice": 0.0,
                        "returns_count": 0,
                        "returns_amount": 0.0
                    }

                cashiers[user_id]["invoice_count"] += 1
                cashiers[user_id]["total_sales"] += inv.total_amount
                cashiers[user_id]["total_profit"] += inv.profit

            for user_id, data in cashiers.items():
                if data["invoice_count"] > 0:
                    data["avg_invoice"] = data["total_sales"] / data["invoice_count"]

            from infrastructure.db.database_connection import DatabaseManager
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            for user_id in cashiers:
                cursor.execute("SELECT full_name FROM users WHERE id = ?", (user_id,))
                row = cursor.fetchone()
                if row:
                    cashiers[user_id]["cashier_name"] = row["full_name"]
            conn.close()

            return {
                "success": True,
                "from_date": from_date,
                "to_date": to_date,
                "cashiers": list(cashiers.values()),
                "total_cashiers": len(cashiers)
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير أداء الكاشير: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    # ------------------------------
    # تقارير المنتجات
    # ------------------------------

    def get_top_products_report(self, limit: int = 10) -> Dict[str, Any]:
        """
        تقرير أفضل المنتجات مبيعاً
        """
        try:
            top_products = self.invoice_repo.get_top_products(limit)
            total_revenue = sum(p["total_revenue"] for p in top_products)

            return {
                "success": True,
                "top_products": top_products,
                "total_revenue": total_revenue
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير أفضل المنتجات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_product_sales_report(
        self,
        product_id: Optional[int] = None,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        تقرير مبيعات المنتجات (تم نقل الاستعلام المباشر إلى مستودع الفواتير InvoiceRepository)
        """
        try:
            products = self.invoice_repo.get_product_sales_report_data(
                product_id=product_id,
                from_date=from_date,
                to_date=to_date
            )

            return {
                "success": True,
                "count": len(products),
                "products": products,
                "summary": {
                    "total_revenue": sum(p.get("total_revenue", 0) for p in products),
                    "total_profit": sum(p.get("total_profit", 0) for p in products),
                    "total_quantity": sum(p.get("total_quantity", 0) for p in products)
                }
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير مبيعات المنتجات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_profit_report_by_category(self) -> Dict[str, Any]:
        """
        تقرير الأرباح حسب التصنيف (تم نقل الاستعلام المباشر إلى مستودع الفواتير InvoiceRepository)
        """
        try:
            categories = self.invoice_repo.get_profit_by_category_data()

            return {
                "success": True,
                "categories": categories,
                "total": {
                    "revenue": sum(c.get("total_revenue", 0) for c in categories),
                    "cost": sum(c.get("total_cost", 0) for c in categories),
                    "profit": sum(c.get("total_profit", 0) for c in categories)
                }
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير الأرباح حسب التصنيف: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    # ------------------------------
    # تقارير المخزون
    # ------------------------------

    def get_inventory_report(self) -> Dict[str, Any]:
        """
        تقرير المخزون الكامل
        """
        try:
            products = self.product_repo.get_all(limit=99999, active_only=True)

            total_items = len(products)
            total_value = sum(p.current_stock * p.average_cost for p in products)
            low_stock_count = sum(1 for p in products if p.is_low_stock())
            out_of_stock_count = sum(1 for p in products if p.is_out_of_stock())

            categories = {}
            for p in products:
                if p.category not in categories:
                    categories[p.category] = {
                        "count": 0,
                        "total_value": 0.0,
                        "total_quantity": 0.0
                    }
                categories[p.category]["count"] += 1
                categories[p.category]["total_value"] += p.current_stock * p.average_cost
                categories[p.category]["total_quantity"] += p.current_stock

            return {
                "success": True,
                "summary": {
                    "total_products": total_items,
                    "total_value": total_value,
                    "low_stock_count": low_stock_count,
                    "out_of_stock_count": out_of_stock_count,
                    "avg_stock_value": total_value / total_items if total_items > 0 else 0
                },
                "categories": categories,
                "products": [p.to_dict() for p in products[:20]]
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_inventory_movements_report(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        product_id: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        تقرير حركات المخزون
        """
        try:
            movements = self.inventory_repo.get_all_movements(
                limit=99999,
                from_date=from_date,
                to_date=to_date,
                product_id=product_id
            )

            summary = {
                "purchase": {"count": 0, "total_quantity": 0.0},
                "sale": {"count": 0, "total_quantity": 0.0},
                "return": {"count": 0, "total_quantity": 0.0},
                "manual_adjustment": {"count": 0, "total_quantity": 0.0}
            }

            for move in movements:
                move_type = move.get("movement_type", "unknown")
                if move_type in summary:
                    summary[move_type]["count"] += 1
                    summary[move_type]["total_quantity"] += abs(move.get("quantity", 0))

            return {
                "success": True,
                "count": len(movements),
                "movements": movements[:50],
                "summary": summary
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير حركات المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_low_stock_report(self) -> Dict[str, Any]:
        """
        تقرير المنتجات منخفضة المخزون
        """
        try:
            products = self.product_repo.get_low_stock()

            return {
                "success": True,
                "count": len(products),
                "products": [p.to_dict() for p in products],
                "message": f"يوجد {len(products)} منتج منخفض المخزون"
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير المنتجات منخفضة المخزون: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_out_of_stock_report(self) -> Dict[str, Any]:
        """
        تقرير المنتجات النافدة
        """
        try:
            products = self.product_repo.get_out_of_stock()

            return {
                "success": True,
                "count": len(products),
                "products": [p.to_dict() for p in products],
                "message": f"يوجد {len(products)} منتج نافد"
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير المنتجات النافدة: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    # ------------------------------
    # تقارير العملاء
    # ------------------------------

    def get_customer_report(self, customer_id: Optional[int] = None) -> Dict[str, Any]:
        """
        تقرير العملاء (تم توجيهه للاستعانة بمستودع أو جلب آمن عبر قاعدة البيانات)
        """
        try:
            from infrastructure.db.database_connection import DatabaseManager
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            query = """
                SELECT
                    c.id,
                    c.name,
                    c.phone,
                    c.email,
                    c.address,
                    c.credit_balance,
                    c.created_at,
                    COUNT(i.id) as invoice_count,
                    COALESCE(SUM(i.total_amount), 0) as total_purchases,
                    COALESCE(SUM(i.profit), 0) as total_profit
                FROM customers c
                LEFT JOIN invoices i ON c.id = i.customer_id AND i.is_return = 0
            """

            params = []
            if customer_id:
                query += " WHERE c.id = ?"
                params.append(customer_id)

            query += """
                GROUP BY c.id, c.name, c.phone, c.email, c.address, c.credit_balance, c.created_at
                ORDER BY total_purchases DESC
            """

            cursor.execute(query, params)
            rows = cursor.fetchall()
            customers = [dict(row) for row in rows]
            conn.close()

            return {
                "success": True,
                "count": len(customers),
                "customers": customers,
                "summary": {
                    "total_customers": len(customers),
                    "total_purchases": sum(c["total_purchases"] for c in customers)
                }
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير العملاء: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    # ------------------------------
    # تقارير الإرجاعات
    # ------------------------------

    def get_returns_report(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        تقرير الفواتير المرتجعة
        """
        try:
            returns = self.invoice_repo.get_returns(
                limit=99999,
                from_date=from_date,
                to_date=to_date
            )

            total_returns = len(returns)
            total_amount = sum(inv.total_amount for inv in returns)

            return {
                "success": True,
                "count": total_returns,
                "returns": [inv.to_dict() for inv in returns[:50]],
                "summary": {
                    "total_returns": total_returns,
                    "total_amount": total_amount,
                    "avg_return": total_amount / total_returns if total_returns > 0 else 0
                }
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير الإرجاعات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    # ------------------------------
    # تقارير اليومية (Z-Report)
    # ------------------------------

    def get_z_report(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        """
        تقرير الختام اليومي (Z-Report)
        هذا التقرير يصفّر الإحصائيات اليومية بعد طباعته
        """
        try:
            if date_str is None:
                date_str = datetime.now().strftime("%Y-%m-%d")

            stats = self.stats_repo.get_stats_for_date(date_str)
            if not stats:
                stats = {
                    "invoice_count": 0,
                    "total_sales": 0,
                    "total_profit": 0,
                    "total_items": 0,
                    "cash_amount": 0,
                    "card_amount": 0,
                    "return_count": 0,
                    "return_amount": 0
                }

            returns = self.invoice_repo.get_today_returns(date_str)

            net_sales = stats.get("total_sales", 0) - returns.get("return_amount", 0)
            net_profit = stats.get("total_profit", 0)

            cashiers_report = self.get_sales_report_by_cashier(
                from_date=f"{date_str} 00:00:00",
                to_date=f"{date_str} 23:59:59"
            )

            return {
                "success": True,
                "date": date_str,
                "summary": {
                    "invoice_count": stats.get("invoice_count", 0),
                    "total_sales": stats.get("total_sales", 0),
                    "net_sales": net_sales,
                    "total_profit": stats.get("total_profit", 0),
                    "net_profit": net_profit,
                    "cash_amount": stats.get("cash_amount", 0),
                    "card_amount": stats.get("card_amount", 0),
                    "return_count": returns.get("return_count", 0),
                    "return_amount": returns.get("return_amount", 0),
                    "avg_invoice": net_sales / stats.get("invoice_count", 1) if stats.get("invoice_count", 0) > 0 else 0
                },
                "cashiers": cashiers_report.get("cashiers", [])
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير الختام اليومي: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    def get_x_report(self, date_str: Optional[str] = None) -> Dict[str, Any]:
        """
        تقرير الأداء الجزئي (X-Report)
        نفس محتوى Z-Report لكن لا يصفّر الإحصائيات
        """
        return self.get_z_report(date_str)

    # ------------------------------
    # تقارير سجل العمليات
    # ------------------------------

    def get_audit_log_report(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None,
        user_id: Optional[int] = None,
        action: Optional[str] = None,
        limit: int = 100
    ) -> Dict[str, Any]:
        """
        تقرير سجل العمليات (Audit Log)
        """
        try:
            logs = self.audit_repo.get_logs(
                limit=limit,
                from_date=from_date,
                to_date=to_date,
                user_id=user_id,
                action=action
            )

            return {
                "success": True,
                "count": len(logs),
                "logs": logs,
                "filter": {
                    "from_date": from_date,
                    "to_date": to_date,
                    "user_id": user_id,
                    "action": action
                }
            }

        except Exception as e:
            logger.error(f"خطأ في تقرير سجل العمليات: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}

    # ------------------------------
    # تقارير الأداء المالية
    # ------------------------------

    def get_financial_summary(
        self,
        from_date: Optional[str] = None,
        to_date: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        ملخص مالي شامل
        """
        try:
            sales_data = self.invoice_repo.get_sales_by_period(
                from_date or datetime.now().strftime("%Y-%m-01"),
                to_date or datetime.now().strftime("%Y-%m-%d")
            )

            total_sales = sum(item["total_sales"] for item in sales_data)
            total_profit = sum(item["total_profit"] for item in sales_data)

            if from_date and to_date:
                returns = self.invoice_repo.get_returns(
                    limit=99999,
                    from_date=from_date,
                    to_date=to_date
                )
                total_returns = sum(inv.total_amount for inv in returns)
            else:
                total_returns = 0

            stock_value = self.product_repo.get_total_stock_value()

            return {
                "success": True,
                "from_date": from_date,
                "to_date": to_date,
                "summary": {
                    "total_sales": total_sales,
                    "total_profit": total_profit,
                    "total_returns": total_returns,
                    "net_sales": total_sales - total_returns,
                    "stock_value": stock_value,
                    "profit_margin": (total_profit / total_sales * 100) if total_sales > 0 else 0,
                    "days_in_period": len(sales_data)
                }
            }

        except Exception as e:
            logger.error(f"خطأ في الملخص المالي: {str(e)}")
            return {"success": False, "message": f"خطأ: {str(e)}"}