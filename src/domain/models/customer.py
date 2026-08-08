from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
from datetime import datetime


@dataclass
class Customer:
    """
    نموذج العميل
    يحتوي على جميع المعلومات المتعلقة بالعملاء
    """
    id: Optional[int] = None
    name: str = ""
    phone: str = ""
    email: str = ""
    address: str = ""
    notes: str = ""
    credit_balance: float = 0.0
    is_active: bool = True
    created_at: Optional[str] = None
    updated_at: Optional[str] = None

    # نقاط الولاء (يمكن إضافتها في جدول منفصل)
    loyalty_points: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone,
            "email": self.email,
            "address": self.address,
            "notes": self.notes,
            "credit_balance": self.credit_balance,
            "is_active": 1 if self.is_active else 0,
            "loyalty_points": self.loyalty_points,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Customer':
        return cls(
            id=data.get("id"),
            name=data.get("name", ""),
            phone=data.get("phone", ""),
            email=data.get("email", ""),
            address=data.get("address", ""),
            notes=data.get("notes", ""),
            credit_balance=data.get("credit_balance", 0.0),
            is_active=bool(data.get("is_active", 1)),
            loyalty_points=data.get("loyalty_points", 0),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )

    def __repr__(self) -> str:
        return f"Customer(id={self.id}, name='{self.name}', phone='{self.phone}')"