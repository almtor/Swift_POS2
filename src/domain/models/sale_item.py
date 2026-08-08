from dataclasses import dataclass
from typing import Optional, Dict, Any

@dataclass
class SaleItem:
    """
    نموذج عنصر البيع (منتج مفرد داخل الفاتورة)
    """
    product_id: int
    product_name: str = ""
    quantity: float = 1.0
    unit_name: str = "قطعة"
    quantity_base: float = 1.0
    selling_price: float = 0.0
    unit_cost: float = 0.0
    subtotal: float = 0.0
    cost: float = 0.0
    profit: float = 0.0
    returned_quantity: float = 0.0
    conversion_factor: float = 1.0
    id: Optional[int] = None
    invoice_id: Optional[int] = None

    def __post_init__(self):
        if self.quantity > 0 and self.quantity_base > 0:
            self.conversion_factor = self.quantity_base / self.quantity
        else:
            self.conversion_factor = 1.0

        if self.subtotal == 0.0 and self.selling_price > 0:
            self.subtotal = self.quantity * self.selling_price

        if self.cost == 0.0 and self.unit_cost > 0:
            self.cost = self.quantity_base * self.unit_cost

        if self.profit == 0.0 and self.subtotal > 0 and self.cost > 0:
            self.profit = self.subtotal - self.cost

    def get_remaining_quantity(self) -> float:
        return self.quantity - self.returned_quantity

    def is_fully_returned(self) -> bool:
        return self.returned_quantity >= self.quantity

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "invoice_id": self.invoice_id,
            "product_id": self.product_id,
            "product_name": self.product_name,
            "quantity": self.quantity,
            "unit_name": self.unit_name,
            "quantity_base": self.quantity_base,
            "selling_price": self.selling_price,
            "unit_cost": self.unit_cost,
            "subtotal": self.subtotal,
            "cost": self.cost,
            "profit": self.profit,
            "returned_quantity": self.returned_quantity,
            "conversion_factor": self.conversion_factor
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SaleItem':
        return cls(
            id=data.get("id"),
            invoice_id=data.get("invoice_id"),
            product_id=data.get("product_id"),
            product_name=data.get("product_name", ""),
            quantity=data.get("quantity", 1.0),
            unit_name=data.get("unit_name", "قطعة"),
            quantity_base=data.get("quantity_base", 1.0),
            selling_price=data.get("selling_price", 0.0),
            unit_cost=data.get("unit_cost", 0.0),
            subtotal=data.get("subtotal", 0.0),
            cost=data.get("cost", 0.0),
            profit=data.get("profit", 0.0),
            returned_quantity=data.get("returned_quantity", 0.0),
            conversion_factor=data.get("conversion_factor", 1.0)
        )

    def __repr__(self) -> str:
        return f"SaleItem(id={self.id}, product='{self.product_name}', qty={self.quantity} {self.unit_name})"