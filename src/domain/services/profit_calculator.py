from typing import List, Optional, Dict, Any
from dataclasses import dataclass

from domain.models.sale_item import SaleItem
from domain.models.invoice import Invoice
from domain.models.product import Product


@dataclass
class ProfitSummary:
    total_revenue: float = 0.0
    total_cost: float = 0.0
    total_profit: float = 0.0
    profit_margin_percentage: float = 0.0
    markup_percentage: float = 0.0
    item_count: int = 0
    items_profit: Dict[int, float] = None

    def __post_init__(self):
        if self.items_profit is None:
            self.items_profit = {}


class ProfitCalculator:
    @staticmethod
    def calculate_item_profit(item: SaleItem) -> float:
        if item.subtotal > 0 and item.cost >= 0:
            return item.subtotal - item.cost
        return 0.0

    @staticmethod
    def calculate_item_profit_from_product(
        product: Product,
        quantity: float,
        unit_name: str,
        selling_price: float
    ) -> Dict[str, float]:
        conversion_factor = product.get_conversion_factor(unit_name)
        if conversion_factor is None:
            conversion_factor = 1.0

        quantity_base = quantity * conversion_factor
        unit_cost = product.get_unit_cost(unit_name)
        total_cost = quantity_base * unit_cost
        total_revenue = quantity * selling_price
        profit = total_revenue - total_cost

        return {
            "total_revenue": total_revenue,
            "total_cost": total_cost,
            "profit": profit,
            "quantity_base": quantity_base,
            "unit_cost": unit_cost,
            "profit_margin": ProfitCalculator.calculate_margin(total_revenue, total_cost),
            "markup": ProfitCalculator.calculate_markup(total_revenue, total_cost)
        }

    @staticmethod
    def calculate_invoice_profit(invoice: Invoice) -> float:
        total_profit = 0.0
        for item in invoice.items:
            total_profit += ProfitCalculator.calculate_item_profit(item)
        return total_profit

    @staticmethod
    def calculate_total_revenue(items: List[SaleItem]) -> float:
        return sum(item.subtotal for item in items)

    @staticmethod
    def calculate_total_cost(items: List[SaleItem]) -> float:
        return sum(item.cost for item in items)

    @staticmethod
    def calculate_invoice_summary(invoice: Invoice) -> ProfitSummary:
        summary = ProfitSummary()
        summary.item_count = len(invoice.items)

        for item in invoice.items:
            profit = ProfitCalculator.calculate_item_profit(item)
            summary.total_revenue += item.subtotal
            summary.total_cost += item.cost
            summary.total_profit += profit
            if item.id:
                summary.items_profit[item.id] = profit

        if summary.total_revenue > 0:
            summary.profit_margin_percentage = ProfitCalculator.calculate_margin(
                summary.total_revenue,
                summary.total_cost
            )
            summary.markup_percentage = ProfitCalculator.calculate_markup(
                summary.total_revenue,
                summary.total_cost
            )

        return summary

    @staticmethod
    def calculate_margin(revenue: float, cost: float) -> float:
        if revenue <= 0:
            return 0.0
        profit = revenue - cost
        return (profit / revenue) * 100.0

    @staticmethod
    def calculate_markup(revenue: float, cost: float) -> float:
        if cost <= 0:
            return 0.0
        profit = revenue - cost
        return (profit / cost) * 100.0

    @staticmethod
    def calculate_total_profit_for_items(items: List[SaleItem]) -> float:
        return sum(ProfitCalculator.calculate_item_profit(item) for item in items)

    @staticmethod
    def calculate_weighted_average_cost(
        current_quantity: float,
        current_average_cost: float,
        new_quantity: float,
        new_cost: float
    ) -> float:
        if current_quantity < 0 or new_quantity <= 0 or new_cost < 0:
            return current_average_cost

        total_current_cost = current_quantity * current_average_cost
        total_new_cost = new_quantity * new_cost
        total_quantity = current_quantity + new_quantity

        if total_quantity <= 0:
            return 0.0

        return (total_current_cost + total_new_cost) / total_quantity

    @staticmethod
    def calculate_break_even_quantity(
        fixed_costs: float,
        selling_price_per_unit: float,
        cost_per_unit: float
    ) -> float:
        if selling_price_per_unit <= cost_per_unit:
            return float('inf')
        return fixed_costs / (selling_price_per_unit - cost_per_unit)

    @staticmethod
    def calculate_profit_by_category(items: List[SaleItem]) -> Dict[str, float]:
        category_profit = {}
        for item in items:
            category = getattr(item, 'category', 'غير مصنف')
            if category not in category_profit:
                category_profit[category] = 0.0
            category_profit[category] += ProfitCalculator.calculate_item_profit(item)
        return category_profit

    @staticmethod
    def calculate_profit_by_product(items: List[SaleItem]) -> Dict[int, float]:
        product_profit = {}
        for item in items:
            product_id = item.product_id
            if product_id not in product_profit:
                product_profit[product_id] = 0.0
            product_profit[product_id] += ProfitCalculator.calculate_item_profit(item)
        return product_profit