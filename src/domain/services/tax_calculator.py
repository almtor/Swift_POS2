from typing import Dict, Any, Optional, List
from dataclasses import dataclass


@dataclass
class TaxResult:
    total_subtotal: float = 0.0
    total_taxable_amount: float = 0.0
    total_tax_amount: float = 0.0
    tax_rate: float = 0.0
    is_tax_inclusive: bool = False
    items_tax: Dict[int, float] = None

    def __post_init__(self):
        if self.items_tax is None:
            self.items_tax = {}


@dataclass
class TaxRule:
    name: str
    rate: float
    is_default: bool = False
    applies_to_category: Optional[str] = None
    applies_to_product_id: Optional[int] = None
    is_active: bool = True

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "rate": self.rate,
            "is_default": self.is_default,
            "applies_to_category": self.applies_to_category,
            "applies_to_product_id": self.applies_to_product_id,
            "is_active": self.is_active
        }


class TaxCalculator:
    DEFAULT_TAX_RATE = 0.0
    IS_TAX_INCLUSIVE = False

    _tax_rules: List[TaxRule] = []

    @classmethod
    def set_default_tax_rate(cls, rate: float) -> None:
        cls.DEFAULT_TAX_RATE = rate

    @classmethod
    def set_tax_inclusive(cls, inclusive: bool) -> None:
        cls.IS_TAX_INCLUSIVE = inclusive

    @classmethod
    def add_tax_rule(cls, rule: TaxRule) -> None:
        cls._tax_rules.append(rule)

    @classmethod
    def remove_tax_rule(cls, name: str) -> bool:
        for i, rule in enumerate(cls._tax_rules):
            if rule.name == name:
                cls._tax_rules.pop(i)
                return True
        return False

    @classmethod
    def get_tax_rules(cls) -> List[TaxRule]:
        return cls._tax_rules.copy()

    @classmethod
    def clear_tax_rules(cls) -> None:
        cls._tax_rules.clear()

    @staticmethod
    def calculate_tax_amount(
            subtotal: float,
            tax_rate: Optional[float] = None,
            is_tax_inclusive: Optional[bool] = None
    ) -> Dict[str, float]:
        if tax_rate is None:
            tax_rate = TaxCalculator.DEFAULT_TAX_RATE

        if is_tax_inclusive is None:
            is_tax_inclusive = TaxCalculator.IS_TAX_INCLUSIVE

        if tax_rate <= 0 or subtotal <= 0:
            return {
                "tax_amount": 0.0,
                "taxable_amount": subtotal,
                "total_amount": subtotal
            }

        if is_tax_inclusive:
            tax_amount = subtotal - (subtotal / (1 + (tax_rate / 100.0)))
            taxable_amount = subtotal - tax_amount
        else:
            tax_amount = subtotal * (tax_rate / 100.0)
            taxable_amount = subtotal

        total_amount = subtotal + (0 if is_tax_inclusive else tax_amount)

        return {
            "tax_amount": tax_amount,
            "taxable_amount": taxable_amount,
            "total_amount": total_amount
        }

    @staticmethod
    def calculate_tax_for_items(
            items_subtotals: List[float],
            tax_rates: Optional[List[float]] = None,
            is_tax_inclusive: Optional[bool] = None
    ) -> TaxResult:
        if is_tax_inclusive is None:
            is_tax_inclusive = TaxCalculator.IS_TAX_INCLUSIVE

        total_subtotal = sum(items_subtotals)
        result = TaxResult(
            total_subtotal=total_subtotal,
            is_tax_inclusive=is_tax_inclusive
        )

        if tax_rates is None:
            tax_rates = [TaxCalculator.DEFAULT_TAX_RATE] * len(items_subtotals)

        total_tax = 0.0
        total_taxable = 0.0

        for i, subtotal in enumerate(items_subtotals):
            rate = tax_rates[i] if i < len(tax_rates) else TaxCalculator.DEFAULT_TAX_RATE

            tax_calc = TaxCalculator.calculate_tax_amount(subtotal, rate, is_tax_inclusive)

            total_tax += tax_calc["tax_amount"]
            total_taxable += tax_calc["taxable_amount"]

            if result.items_tax is not None:
                result.items_tax[i] = tax_calc["tax_amount"]

        result.total_tax_amount = total_tax
        result.total_taxable_amount = total_taxable

        if total_subtotal > 0:
            result.tax_rate = (total_tax / total_subtotal) * 100

        return result

    @staticmethod
    def calculate_tax_from_invoice_items(items: List[Dict[str, Any]]) -> TaxResult:
        subtotals = []
        tax_rates = []

        for item in items:
            subtotals.append(item.get("subtotal", 0.0))
            tax_rate = item.get("tax_rate", TaxCalculator.DEFAULT_TAX_RATE)
            if tax_rate is None:
                tax_rate = TaxCalculator.DEFAULT_TAX_RATE
            tax_rates.append(tax_rate)

        return TaxCalculator.calculate_tax_for_items(
            subtotals,
            tax_rates,
            TaxCalculator.IS_TAX_INCLUSIVE
        )

    @staticmethod
    def get_tax_rate_for_product(product_id: int, category: str = "") -> float:
        for rule in TaxCalculator._tax_rules:
            if not rule.is_active:
                continue

            if rule.applies_to_product_id is not None and rule.applies_to_product_id == product_id:
                return rule.rate

            if rule.applies_to_category is not None and rule.applies_to_category == category:
                return rule.rate

            if rule.is_default:
                return rule.rate

        return TaxCalculator.DEFAULT_TAX_RATE

    @staticmethod
    def calculate_reverse_tax(total_amount: float, tax_rate: float) -> Dict[str, float]:
        if tax_rate <= 0:
            return {
                "subtotal": total_amount,
                "tax_amount": 0.0,
                "taxable_amount": total_amount
            }

        taxable_amount = total_amount / (1 + (tax_rate / 100.0))
        tax_amount = total_amount - taxable_amount

        return {
            "subtotal": total_amount,
            "taxable_amount": taxable_amount,
            "tax_amount": tax_amount
        }

    @staticmethod
    def calculate_tax_total(tax_dicts: List[Dict[str, float]]) -> Dict[str, float]:
        if not tax_dicts:
            return {
                "total_subtotal": 0.0,
                "total_taxable": 0.0,
                "total_tax": 0.0,
                "total_amount": 0.0
            }

        total_subtotal = 0.0
        total_taxable = 0.0
        total_tax = 0.0

        for tax_dict in tax_dicts:
            total_subtotal += tax_dict.get("subtotal", 0.0)
            total_taxable += tax_dict.get("taxable_amount", 0.0)
            total_tax += tax_dict.get("tax_amount", 0.0)

        return {
            "total_subtotal": total_subtotal,
            "total_taxable": total_taxable,
            "total_tax": total_tax,
            "total_amount": total_subtotal + total_tax
        }

    @staticmethod
    def format_tax_amount(amount: float, decimals: int = 2) -> str:
        return f"{amount:.{decimals}f}"

    @staticmethod
    def get_tax_summary(tax_results: List[TaxResult]) -> Dict[str, float]:
        total_subtotal = 0.0
        total_taxable = 0.0
        total_tax = 0.0
        total_amount = 0.0
        weighted_tax_rate = 0.0

        for result in tax_results:
            total_subtotal += result.total_subtotal
            total_taxable += result.total_taxable_amount
            total_tax += result.total_tax_amount
            total_amount += result.total_subtotal + result.total_tax_amount

        if total_subtotal > 0:
            weighted_tax_rate = (total_tax / total_subtotal) * 100

        return {
            "total_subtotal": total_subtotal,
            "total_taxable_amount": total_taxable,
            "total_tax_amount": total_tax,
            "total_amount": total_amount,
            "weighted_tax_rate": weighted_tax_rate
        }