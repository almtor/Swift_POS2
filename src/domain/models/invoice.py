from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional, Dict, Any
import json


@dataclass
class SaleItem:
    """
    نموذج عنصر البيع (منتج مفرد داخل الفاتورة)
    يحتوي على جميع المعلومات المتعلقة بمنتج تم بيعه أو إرجاعه.
    """
    product_id: int
    product_name: str = ""
    quantity: float = 1.0  # الكمية بوحدة البيع (مثل: 2 صندوق، 3 علب)
    unit_name: str = "قطعة"  # وحدة البيع (قطعة، صندوق، كيلو، متر)
    quantity_base: float = 1.0  # الكمية المحولة إلى الوحدة الأساسية (للتخزين)
    selling_price: float = 0.0  # سعر بيع الوحدة الواحدة (بوحدة البيع)
    unit_cost: float = 0.0  # تكلفة الوحدة الأساسية (لتحديد الربح)
    subtotal: float = 0.0  # الإجمالي الجزئي لهذا العنصر (الكمية × سعر البيع)
    cost: float = 0.0  # التكلفة الإجمالية لهذا العنصر (الكمية × التكلفة)
    profit: float = 0.0  # الربح لهذا العنصر (subtotal - cost)
    returned_quantity: float = 0.0  # الكمية المرتجعة من هذا العنصر
    conversion_factor: float = 1.0  # معامل التحويل من وحدة البيع إلى الوحدة الأساسية
    id: Optional[int] = None  # معرف فريد في قاعدة البيانات
    invoice_id: Optional[int] = None  # معرف الفاتورة التي ينتمي إليها

    def __post_init__(self):
        """حساب القيم المشتقة تلقائياً عند إنشاء الكائن"""
        # حساب معامل التحويل
        if self.quantity > 0 and self.quantity_base > 0:
            self.conversion_factor = self.quantity_base / self.quantity
        else:
            self.conversion_factor = 1.0

        # حساب الإجمالي الفرعي
        if self.subtotal == 0.0 and self.selling_price > 0:
            self.subtotal = self.quantity * self.selling_price

        # حساب التكلفة الإجمالية
        if self.cost == 0.0 and self.unit_cost > 0:
            self.cost = self.quantity_base * self.unit_cost

        # حساب الربح
        if self.profit == 0.0 and self.subtotal > 0 and self.cost > 0:
            self.profit = self.subtotal - self.cost

    def get_remaining_quantity(self) -> float:
        """
        حساب الكمية المتبقية غير المرتجعة لهذا العنصر.
        """
        return self.quantity - self.returned_quantity

    def is_fully_returned(self) -> bool:
        """
        التحقق مما إذا كان هذا العنصر قد تم إرجاعه بالكامل.
        """
        return self.returned_quantity >= self.quantity

    def to_dict(self) -> Dict[str, Any]:
        """
        تحويل الكائن إلى قاموس (للتخزين في قاعدة البيانات أو التحويل إلى JSON).
        """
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
        """
        إنشاء كائن SaleItem من قاموس (للقراءة من قاعدة البيانات).
        """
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


@dataclass
class Invoice:
    """
    نموذج الفاتورة (الرأس)
    يحتوي على جميع المعلومات المتعلقة بفاتورة مبيعات أو فاتورة إرجاع.
    """
    number: str  # رقم الفاتورة (مثل: 202507260001)
    user_id: int  # معرف المستخدم الذي أتم البيع
    customer_id: Optional[int] = None  # معرف العميل (إن وجد)
    date_time: datetime = field(default_factory=datetime.now)  # تاريخ ووقت الفاتورة
    items: List[SaleItem] = field(default_factory=list)  # قائمة عناصر البيع
    subtotal: float = 0.0  # المجموع الفرعي (قبل الخصم والضريبة)
    discount_amount: float = 0.0  # قيمة الخصم
    tax_amount: float = 0.0  # قيمة الضريبة
    total_amount: float = 0.0  # الإجمالي النهائي (بعد الخصم والضريبة)
    payment_method: str = "نقدي"  # وسيلة الدفع (نقدي، بطاقة، محفظة، شيك)
    notes: str = ""  # ملاحظات على الفاتورة
    profit: float = 0.0  # إجمالي الربح لهذه الفاتورة
    is_return: bool = False  # هل هذه فاتورة إرجاع؟
    is_fully_returned: bool = False  # هل تم إرجاع هذه الفاتورة بالكامل؟
    original_invoice_number: Optional[str] = None  # رقم الفاتورة الأصلية (في حالة الإرجاع)
    original_invoice_id: Optional[int] = None  # معرف الفاتورة الأصلية
    return_invoice_number: Optional[str] = None  # رقم فاتورة الإرجاع المرتبطة
    return_type: Optional[str] = None  # نوع الإرجاع (cash, credit, exchange)
    is_manager_override: bool = False  # هل تم الإرجاع باستخدام صلاحية المدير؟
    id: Optional[int] = None  # معرف فريد في قاعدة البيانات

    def __post_init__(self):
        """حساب القيم المشتقة تلقائياً عند إنشاء الكائن"""
        # حساب الإجمالي النهائي إذا لم يكن محسوباً مسبقاً
        if self.total_amount == 0.0 and self.subtotal > 0:
            self.total_amount = self.subtotal - self.discount_amount + self.tax_amount

        # حساب الربح الإجمالي من العناصر إذا لم يكن محدداً
        if self.profit == 0.0 and self.items:
            self.profit = sum(item.profit for item in self.items)

    def add_item(self, item: SaleItem) -> None:
        """
        إضافة عنصر إلى الفاتورة وتحديث المجاميع تلقائياً.
        """
        self.items.append(item)
        self._recalculate_totals()

    def remove_item(self, item_id: int) -> bool:
        """
        حذف عنصر من الفاتورة وتحديث المجاميع تلقائياً.
        """
        for i, item in enumerate(self.items):
            if item.id == item_id:
                self.items.pop(i)
                self._recalculate_totals()
                return True
        return False

    def _recalculate_totals(self) -> None:
        """
        إعادة حساب جميع المجاميع بناءً على قائمة العناصر الحالية.
        """
        self.subtotal = sum(item.subtotal for item in self.items)
        self.profit = sum(item.profit for item in self.items)
        # إعادة حساب الإجمالي النهائي مع الحفاظ على الخصم والضريبة الحاليين
        self.total_amount = self.subtotal - self.discount_amount + self.tax_amount

    def get_item_by_id(self, item_id: int) -> Optional[SaleItem]:
        """
        البحث عن عنصر في الفاتورة باستخدام معرفه.
        """
        for item in self.items:
            if item.id == item_id:
                return item
        return None

    def get_item_by_product_id(self, product_id: int) -> Optional[SaleItem]:
        """
        البحث عن عنصر في الفاتورة باستخدام معرف المنتج.
        """
        for item in self.items:
            if item.product_id == product_id:
                return item
        return None

    def get_total_quantity(self) -> float:
        """
        حساب إجمالي عدد القطع المباعة في هذه الفاتورة.
        """
        return sum(item.quantity for item in self.items)

    def get_total_base_quantity(self) -> float:
        """
        حساب إجمالي الكمية بالوحدة الأساسية المباعة في هذه الفاتورة.
        """
        return sum(item.quantity_base for item in self.items)

    def is_fully_returned(self) -> bool:
        """
        التحقق مما إذا كانت جميع عناصر هذه الفاتورة قد تم إرجاعها بالكامل.
        """
        if not self.items:
            return False
        return all(item.is_fully_returned() for item in self.items)

    def to_dict(self) -> Dict[str, Any]:
        """
        تحويل الكائن إلى قاموس (للتخزين في قاعدة البيانات أو التحويل إلى JSON).
        """
        return {
            "id": self.id,
            "number": self.number,
            "user_id": self.user_id,
            "customer_id": self.customer_id,
            "date_time": self.date_time.isoformat() if self.date_time else None,
            "items": [item.to_dict() for item in self.items],
            "subtotal": self.subtotal,
            "discount_amount": self.discount_amount,
            "tax_amount": self.tax_amount,
            "total_amount": self.total_amount,
            "payment_method": self.payment_method,
            "notes": self.notes,
            "profit": self.profit,
            "is_return": self.is_return,
            "is_fully_returned": self.is_fully_returned,
            "original_invoice_number": self.original_invoice_number,
            "original_invoice_id": self.original_invoice_id,
            "return_invoice_number": self.return_invoice_number,
            "return_type": self.return_type,
            "is_manager_override": self.is_manager_override
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Invoice':
        """
        إنشاء كائن Invoice من قاموس (للقراءة من قاعدة البيانات).
        """
        # معالجة التاريخ
        date_time = data.get("date_time")
        if isinstance(date_time, str):
            date_time = datetime.fromisoformat(date_time)
        elif date_time is None:
            date_time = datetime.now()

        # معالجة العناصر
        items_data = data.get("items", [])
        items = [SaleItem.from_dict(item) for item in items_data]

        return cls(
            id=data.get("id"),
            number=data.get("number", ""),
            user_id=data.get("user_id", 0),
            customer_id=data.get("customer_id"),
            date_time=date_time,
            items=items,
            subtotal=data.get("subtotal", 0.0),
            discount_amount=data.get("discount_amount", 0.0),
            tax_amount=data.get("tax_amount", 0.0),
            total_amount=data.get("total_amount", 0.0),
            payment_method=data.get("payment_method", "نقدي"),
            notes=data.get("notes", ""),
            profit=data.get("profit", 0.0),
            is_return=data.get("is_return", False),
            is_fully_returned=data.get("is_fully_returned", False),
            original_invoice_number=data.get("original_invoice_number"),
            original_invoice_id=data.get("original_invoice_id"),
            return_invoice_number=data.get("return_invoice_number"),
            return_type=data.get("return_type"),
            is_manager_override=data.get("is_manager_override", False)
        )

    def to_json(self) -> str:
        """
        تحويل الكائن إلى JSON (للتصدير أو التخزين).
        """
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> 'Invoice':
        """
        إنشاء كائن Invoice من JSON.
        """
        data = json.loads(json_str)
        return cls.from_dict(data)

    def __repr__(self) -> str:
        return f"Invoice(id={self.id}, number='{self.number}', total={self.total_amount}, items={len(self.items)})"