import logging
from typing import Dict, Any, Optional, List
from datetime import datetime, date, timedelta

from infrastructure.db.database_connection import DatabaseManager

logger = logging.getLogger(__name__)


class DailyStatsRepository:
    """مستودع إحصائيات اليوم"""

    @staticmethod
    def update_daily_stats(stats_data: Dict[str, Any]) -> bool:
        """
        تحديث إحصائيات اليوم (إضافة أو تعديل)

        stats_data يحتوي على:
            - invoice_count (int): عدد الفواتير
            - total_sales (float): إجمالي المبيعات
            - total_profit (float): إجمالي الربح
            - total_items (float): إجمالي القطع المباعة
            - cash_amount (float): المدفوعات النقدية
            - card_amount (float): المدفوعات البطاقية
            - return_count (int): عدد المرتجعات
            - return_amount (float): قيمة المرتجعات
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            today = datetime.now().strftime("%Y-%m-%d")

            cursor.execute("SELECT id FROM daily_stats WHERE date = ?", (today,))
            row = cursor.fetchone()

            if row:
                cursor.execute("""
                    UPDATE daily_stats
                    SET
                        invoice_count = invoice_count + ?,
                        total_sales = total_sales + ?,
                        total_profit = total_profit + ?,
                        total_items = total_items + ?,
                        cash_amount = cash_amount + ?,
                        card_amount = card_amount + ?,
                        return_count = return_count + ?,
                        return_amount = return_amount + ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE date = ?
                """, (
                    stats_data.get("invoice_count", 0),
                    stats_data.get("total_sales", 0.0),
                    stats_data.get("total_profit", 0.0),
                    stats_data.get("total_items", 0.0),
                    stats_data.get("cash_amount", 0.0),
                    stats_data.get("card_amount", 0.0),
                    stats_data.get("return_count", 0),
                    stats_data.get("return_amount", 0.0),
                    today
                ))
            else:
                cursor.execute("""
                    INSERT INTO daily_stats (
                        date, invoice_count, total_sales, total_profit,
                        total_items, cash_amount, card_amount,
                        return_count, return_amount
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    today,
                    stats_data.get("invoice_count", 0),
                    stats_data.get("total_sales", 0.0),
                    stats_data.get("total_profit", 0.0),
                    stats_data.get("total_items", 0.0),
                    stats_data.get("cash_amount", 0.0),
                    stats_data.get("card_amount", 0.0),
                    stats_data.get("return_count", 0),
                    stats_data.get("return_amount", 0.0)
                ))

            conn.commit()
            return True

        except Exception as e:
            logger.error(f"خطأ في تحديث إحصائيات اليوم: {str(e)}")
            return False

    @staticmethod
    def get_stats_for_date(date_str: str) -> Optional[Dict[str, Any]]:
        """الحصول على إحصائيات يوم معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("SELECT * FROM daily_stats WHERE date = ?", (date_str,))
            row = cursor.fetchone()

            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات اليوم: {str(e)}")
            return None

    @staticmethod
    def get_stats_for_period(from_date: str, to_date: str) -> List[Dict[str, Any]]:
        """الحصول على إحصائيات لفترة محددة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM daily_stats
                WHERE date BETWEEN ? AND ?
                ORDER BY date ASC
            """, (from_date, to_date))

            return [dict(row) for row in cursor.fetchall()]

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات الفترة: {str(e)}")
            return []

    @staticmethod
    def get_today_stats() -> Optional[Dict[str, Any]]:
        """الحصول على إحصائيات اليوم الحالي"""
        today = datetime.now().strftime("%Y-%m-%d")
        return DailyStatsRepository.get_stats_for_date(today)

    @staticmethod
    def get_weekly_stats() -> List[Dict[str, Any]]:
        """الحصول على إحصائيات الأسبوع الحالي (آخر 7 أيام)"""
        try:
            end_date = datetime.now()
            start_date = end_date - timedelta(days=7)

            from_date = start_date.strftime("%Y-%m-%d")
            to_date = end_date.strftime("%Y-%m-%d")

            return DailyStatsRepository.get_stats_for_period(from_date, to_date)

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات الأسبوع: {str(e)}")
            return []

    @staticmethod
    def get_monthly_stats(year: int, month: int) -> List[Dict[str, Any]]:
        """الحصول على إحصائيات شهر معين"""
        try:
            from_date = f"{year}-{month:02d}-01"
            if month == 12:
                to_date = f"{year+1}-01-01"
            else:
                to_date = f"{year}-{month+1:02d}-01"

            to_date_dt = datetime.strptime(to_date, "%Y-%m-%d") - timedelta(days=1)
            to_date = to_date_dt.strftime("%Y-%m-%d")

            return DailyStatsRepository.get_stats_for_period(from_date, to_date)

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات الشهر: {str(e)}")
            return []

    @staticmethod
    def get_summary_for_period(from_date: str, to_date: str) -> Dict[str, Any]:
        """الحصول على ملخص إحصائيات فترة محددة"""
        try:
            stats = DailyStatsRepository.get_stats_for_period(from_date, to_date)

            if not stats:
                return {
                    "total_days": 0,
                    "total_invoices": 0,
                    "total_sales": 0.0,
                    "total_profit": 0.0,
                    "total_items": 0.0,
                    "total_cash": 0.0,
                    "total_card": 0.0,
                    "total_returns": 0,
                    "total_return_amount": 0.0,
                    "avg_daily_sales": 0.0,
                    "avg_invoice_value": 0.0
                }

            total_days = len(stats)
            total_invoices = sum(s.get("invoice_count", 0) for s in stats)
            total_sales = sum(s.get("total_sales", 0.0) for s in stats)
            total_profit = sum(s.get("total_profit", 0.0) for s in stats)
            total_items = sum(s.get("total_items", 0.0) for s in stats)
            total_cash = sum(s.get("cash_amount", 0.0) for s in stats)
            total_card = sum(s.get("card_amount", 0.0) for s in stats)
            total_returns = sum(s.get("return_count", 0) for s in stats)
            total_return_amount = sum(s.get("return_amount", 0.0) for s in stats)

            return {
                "total_days": total_days,
                "total_invoices": total_invoices,
                "total_sales": total_sales,
                "total_profit": total_profit,
                "total_items": total_items,
                "total_cash": total_cash,
                "total_card": total_card,
                "total_returns": total_returns,
                "total_return_amount": total_return_amount,
                "avg_daily_sales": total_sales / total_days if total_days > 0 else 0,
                "avg_invoice_value": total_sales / total_invoices if total_invoices > 0 else 0,
                "profit_margin": (total_profit / total_sales * 100) if total_sales > 0 else 0
            }

        except Exception as e:
            logger.error(f"خطأ في جلب ملخص الفترة: {str(e)}")
            return {}

    @staticmethod
    def reset_day_stats(date_str: str) -> bool:
        """إعادة ضبط إحصائيات يوم معين (تصفير)"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                UPDATE daily_stats
                SET
                    invoice_count = 0,
                    total_sales = 0.0,
                    total_profit = 0.0,
                    total_items = 0.0,
                    cash_amount = 0.0,
                    card_amount = 0.0,
                    return_count = 0,
                    return_amount = 0.0,
                    updated_at = CURRENT_TIMESTAMP
                WHERE date = ?
            """, (date_str,))

            conn.commit()
            return cursor.rowcount > 0

        except Exception as e:
            logger.error(f"خطأ في إعادة ضبط إحصائيات اليوم: {str(e)}")
            return False

    @staticmethod
    def get_best_day(period: str = "month") -> Optional[Dict[str, Any]]:
        """الحصول على أفضل يوم من حيث المبيعات في فترة معينة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            if period == "week":
                from_date = (datetime.now() - timedelta(days=30)).strftime("%Y-%m-%d")
            elif period == "month":
                from_date = (datetime.now() - timedelta(days=90)).strftime("%Y-%m-%d")
            else:
                from_date = (datetime.now() - timedelta(days=365)).strftime("%Y-%m-%d")

            to_date = datetime.now().strftime("%Y-%m-%d")

            cursor.execute("""
                SELECT *
                FROM daily_stats
                WHERE date BETWEEN ? AND ?
                ORDER BY total_sales DESC
                LIMIT 1
            """, (from_date, to_date))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return None

        except Exception as e:
            logger.error(f"خطأ في جلب أفضل يوم: {str(e)}")
            return None

    @staticmethod
    def get_weekly_summary() -> Dict[str, Any]:
        """الحصول على ملخص الأسبوع الحالي"""
        today = datetime.now()
        start_of_week = today - timedelta(days=today.weekday())
        from_date = start_of_week.strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")

        return DailyStatsRepository.get_summary_for_period(from_date, to_date)

    @staticmethod
    def get_monthly_summary() -> Dict[str, Any]:
        """الحصول على ملخص الشهر الحالي"""
        today = datetime.now()
        from_date = today.replace(day=1).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")

        return DailyStatsRepository.get_summary_for_period(from_date, to_date)

    @staticmethod
    def get_yearly_summary() -> Dict[str, Any]:
        """الحصول على ملخص السنة الحالية"""
        today = datetime.now()
        from_date = today.replace(month=1, day=1).strftime("%Y-%m-%d")
        to_date = today.strftime("%Y-%m-%d")

        return DailyStatsRepository.get_summary_for_period(from_date, to_date)

    # ================== دوال المرتجعات (Returns) ==================

    @staticmethod
    def update_return_stats(stats_data: Dict[str, Any]) -> bool:
        """
        تحديث إحصائيات الإرجاع في اليوم
        """
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            today = datetime.now().strftime("%Y-%m-%d")

            cursor.execute("SELECT id FROM daily_stats WHERE date = ?", (today,))
            row = cursor.fetchone()

            if row:
                cursor.execute("""
                    UPDATE daily_stats
                    SET
                        return_count = return_count + ?,
                        return_amount = return_amount + ?,
                        updated_at = CURRENT_TIMESTAMP
                    WHERE date = ?
                """, (
                    stats_data.get("return_count", 0),
                    stats_data.get("return_amount", 0.0),
                    today
                ))
            else:
                cursor.execute("""
                    INSERT INTO daily_stats (
                        date, invoice_count, total_sales, total_profit,
                        total_items, cash_amount, card_amount,
                        return_count, return_amount
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    today,
                    0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    0.0,
                    stats_data.get("return_count", 0),
                    stats_data.get("return_amount", 0.0)
                ))

            conn.commit()
            return True

        except Exception as e:
            logger.error(f"خطأ في تحديث إحصائيات الإرجاع: {str(e)}")
            return False

    @staticmethod
    def get_return_stats_for_date(date_str: str) -> Dict[str, Any]:
        """الحصول على إحصائيات الإرجاع ليوم معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT return_count, return_amount
                FROM daily_stats
                WHERE date = ?
            """, (date_str,))

            row = cursor.fetchone()
            if row:
                return {
                    "return_count": row["return_count"],
                    "return_amount": row["return_amount"]
                }
            return {"return_count": 0, "return_amount": 0.0}

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات الإرجاع: {str(e)}")
            return {"return_count": 0, "return_amount": 0.0}

    @staticmethod
    def get_return_stats_for_period(from_date: str, to_date: str) -> Dict[str, Any]:
        """الحصول على إحصائيات الإرجاع لفترة محددة"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    COALESCE(SUM(return_count), 0) as total_returns,
                    COALESCE(SUM(return_amount), 0) as total_return_amount
                FROM daily_stats
                WHERE date BETWEEN ? AND ?
            """, (from_date, to_date))

            row = cursor.fetchone()
            if row:
                return {
                    "total_returns": row["total_returns"],
                    "total_return_amount": row["total_return_amount"]
                }
            return {"total_returns": 0, "total_return_amount": 0.0}

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات الإرجاع للفترة: {str(e)}")
            return {"total_returns": 0, "total_return_amount": 0.0}

    @staticmethod
    def get_net_stats_for_date(date_str: str) -> Dict[str, Any]:
        """الحصول على صافي الإحصائيات (المبيعات - المرتجعات) ليوم معين"""
        try:
            conn = DatabaseManager.get_connection()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT
                    invoice_count,
                    total_sales,
                    total_profit,
                    total_items,
                    cash_amount,
                    card_amount,
                    return_count,
                    return_amount,
                    (total_sales - return_amount) as net_sales,
                    (total_profit) as net_profit
                FROM daily_stats
                WHERE date = ?
            """, (date_str,))

            row = cursor.fetchone()
            if row:
                return dict(row)
            return {
                "invoice_count": 0,
                "total_sales": 0.0,
                "total_profit": 0.0,
                "total_items": 0.0,
                "cash_amount": 0.0,
                "card_amount": 0.0,
                "return_count": 0,
                "return_amount": 0.0,
                "net_sales": 0.0,
                "net_profit": 0.0
            }

        except Exception as e:
            logger.error(f"خطأ في جلب صافي الإحصائيات: {str(e)}")
            return {}

    @staticmethod
    def get_monthly_return_stats(year: int, month: int) -> Dict[str, Any]:
        """الحصول على إحصائيات الإرجاع لشهر معين"""
        try:
            from_date = f"{year}-{month:02d}-01"
            if month == 12:
                to_date = f"{year+1}-01-01"
            else:
                to_date = f"{year}-{month+1:02d}-01"

            to_date_dt = datetime.strptime(to_date, "%Y-%m-%d") - timedelta(days=1)
            to_date = to_date_dt.strftime("%Y-%m-%d")

            return DailyStatsRepository.get_return_stats_for_period(from_date, to_date)

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات الإرجاع الشهرية: {str(e)}")
            return {"total_returns": 0, "total_return_amount": 0.0}

    @staticmethod
    def get_yearly_return_stats(year: int) -> Dict[str, Any]:
        """الحصول على إحصائيات الإرجاع لسنة معينة"""
        try:
            from_date = f"{year}-01-01"
            to_date = f"{year}-12-31"

            return DailyStatsRepository.get_return_stats_for_period(from_date, to_date)

        except Exception as e:
            logger.error(f"خطأ في جلب إحصائيات الإرجاع السنوية: {str(e)}")
            return {"total_returns": 0, "total_return_amount": 0.0}