from typing import Dict, Any, Optional, Tuple
from dataclasses import dataclass

@dataclass
class DiscountResult:
    discount_amount: float
    new_subtotal: float
    requires_manager_override: bool
    applied_type: str
    applied_value: float

class DiscountService:
    MAX_DISCOUNT_PERCENTAGE = 10.0
    DEFAULT_RETURN_DAYS = 7

    @staticmethod
    def calculate_discount(subtotal: float, discount_type: str, discount_value: float) -> DiscountResult:
        if subtotal <= 0:
            return DiscountResult(0.0, subtotal, False, "none", 0.0)

        if discount_type == "percentage":
            discount_amount = (discount_value / 100.0) * subtotal
        elif discount_type == "fixed":
            discount_amount = min(discount_value, subtotal)
        else:
            return DiscountResult(0.0, subtotal, False, "none", 0.0)

        requires_override = False
        if discount_type == "percentage" and discount_value > DiscountService.MAX_DISCOUNT_PERCENTAGE:
            requires_override = True

        discount_amount = min(discount_amount, subtotal)
        new_subtotal = subtotal - discount_amount

        return DiscountResult(
            discount_amount=discount_amount,
            new_subtotal=new_subtotal,
            requires_manager_override=requires_override,
            applied_type=discount_type,
            applied_value=discount_value
        )

    @staticmethod
    def is_manager_override_required(discount_type: str, discount_value: float, subtotal: float) -> bool:
        if discount_type == "percentage":
            return discount_value > DiscountService.MAX_DISCOUNT_PERCENTAGE
        return False

    @staticmethod
    def get_max_discount_percentage() -> float:
        return DiscountService.MAX_DISCOUNT_PERCENTAGE

    @staticmethod
    def set_max_discount_percentage(value: float) -> None:
        DiscountService.MAX_DISCOUNT_PERCENTAGE = value