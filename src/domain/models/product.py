from dataclasses import dataclass, field
from typing import Optional, Dict, Any, List
import json


@dataclass
class Product:
    """
    نموذج المنتج (السلعة)
    يحتوي على جميع المعلومات المتعلقة بمنتج معروض للبيع في المحل.
    """
    # ------------------------------
    # الخصائص الأساسية (Basic Info)
    # ------------------------------
    id: Optional[int] = None  # معرف فريد في قاعدة البيانات
    name: str = ""  # اسم المنتج (مثل: عصير راني برتقال)
    category: str = "مواد غذائية"  # التصنيف (مواد غذائية، مشروبات، العاب، إلخ)
    barcode: str = ""  # الباركود (رقم فريد للمنتج)
    description: str = ""  # وصف إضافي للمنتج

    # ------------------------------
    # نظام الوحدات (Units of Measurement)
    # ------------------------------
    base_unit: str = "قطعة"  # الوحدة الأساسية للتخزين (قطعة، جرام، لتر، متر)
    pack_size: int = 1  # عدد القطع داخل الصندوق/الكرتون (افتراضي 1 للمفرد)
    uoms: Dict[str, float] = field(default_factory=dict)  # قاموس الوحدات المدعومة ومعاملات التحويل
    # مثال: {"قطعة": 1, "صندوق": 24, "درزن": 12}

    # ------------------------------
    # الأسعار والتكاليف (Pricing & Costs)
    # ------------------------------
    purchase_cost: float = 0.0  # سعر شراء القطعة الواحدة (أو متوسط التكلفة)
    pack_cost: Optional[float] = None  # سعر شراء الصندوق كاملاً (إن وجد)
    sell_price_unit: float = 0.0  # سعر بيع المفرد (القطعة الواحدة)
    sell_price_pack: Optional[float] = None  # سعر بيع الجملة (الصندوق كاملاً)
    average_cost: float = 0.0  # متوسط التكلفة المرجح (يتحدث تلقائياً مع كل عملية شراء)

    # ------------------------------
    # إدارة المخزون (Inventory Management)
    # ------------------------------
    min_stock: float = 0.0  # الحد الأدنى للمخزون (تنبيه عند الوصول إليه)
    current_stock: float = 0.0  # الكمية الحالية في المخزون (بالوحدة الأساسية)
    max_stock: Optional[float] = None  # الحد الأقصى للمخزون (اختياري)

    # ------------------------------
    # معلومات إضافية (Metadata)
    # ------------------------------
    is_active: bool = True  # هل المنتج مفعل أم لا (يمكن إخفاء المنتجات غير النشطة)
    is_pack_item: bool = False  # هل هذا المنتج يُشترى على شكل صندوق/كرتون؟
    expiry_days: Optional[int] = None  # عدد أيام الصلاحية (إن وجد)
    supplier: str = ""  # اسم المورد (اختياري)
    notes: str = ""  # ملاحظات إضافية
    created_at: Optional[str] = None  # تاريخ الإضافة
    updated_at: Optional[str] = None  # تاريخ آخر تحديث

    def __post_init__(self):
        """
        تهيئة القيم الافتراضية ومعاملات التحويل عند إنشاء الكائن.
        """
        # إذا كان المنتج يدعم الجملة (pack) و pack_size غير معرف، نضبطه افتراضياً
        if self.is_pack_item and self.pack_size <= 1:
            self.pack_size = 24  # القيمة الافتراضية إذا لم يحدد المستخدم

        # بناء قاموس الوحدات (UoMs) إذا لم يكن موجوداً
        if not self.uoms:
            self._init_default_uoms()

        # حساب average_cost إذا كان purchase_cost موجوداً و average_cost غير معرف
        if self.purchase_cost > 0 and self.average_cost == 0:
            self.average_cost = self.purchase_cost

    def _init_default_uoms(self):
        """
        إنشاء قاموس الوحدات الافتراضي بناءً على نوع المنتج.
        """
        # الوحدة الأساسية دائماً موجودة بمعامل 1
        self.uoms[self.base_unit] = 1.0

        # إضافة وحدات إضافية بناءً على type
        if self.is_pack_item and self.pack_size > 1:
            # إذا كان المنتج يدعم الجملة
            self.uoms["صندوق"] = float(self.pack_size)
            self.uoms["كرتون"] = float(self.pack_size)
            self.uoms["بوكس"] = float(self.pack_size)

            # إضافة الدرزن إذا كان مقاس الصندوق 12 أو 24
            if self.pack_size % 12 == 0:
                self.uoms["درزن"] = float(self.pack_size / 12)

        # دعم الوحدات الوزنية
        if self.base_unit == "جرام":
            self.uoms["كيلو"] = 1000.0
        elif self.base_unit == "لتر":
            self.uoms["طن"] = 1000.0
        elif self.base_unit == "متر":
            self.uoms["لفة"] = 10.0  # القيمة الافتراضية للفة

    # ----------------------------------------------
    # دوال مساعدة للوحدات (UoM Helpers)
    # ----------------------------------------------
    def get_conversion_factor(self, unit_name: str) -> Optional[float]:
        """
        حساب معامل التحويل من الوحدة المحددة إلى الوحدة الأساسية.

        المعاملات:
            unit_name (str): اسم الوحدة (مثل: 'صندوق', 'كيلو', 'قطعة')

        العوائد:
            Optional[float]: معامل التحويل إلى الوحدة الأساسية، أو None إذا كانت الوحدة غير مدعومة.
        """
        # إذا كانت الوحدة هي نفسها الوحدة الأساسية
        if unit_name == self.base_unit:
            return 1.0

        # البحث في قاموس الوحدات
        if unit_name in self.uoms:
            return float(self.uoms[unit_name])

        # محاولة دعم المرادفات
        synonyms = {
            "صندوق": ["كرتون", "بوكس", "علبة كبيرة", "طرد", "box", "carton"],
            "درزن": ["دزينة", "dozen"],
            "كيلو": ["كيلوغرام", "kg", "kilo"],
            "جرام": ["غم", "g"],
            "لتر": ["ل", "L", "litre"],
            "طن": ["ton", "t"],
            "متر": ["m", "meter"],
            "لفة": ["رول", "roll"]
        }

        for standard_unit, aliases in synonyms.items():
            if unit_name in aliases:
                # البحث عن الوحدة القياسية في القاموس
                if standard_unit in self.uoms:
                    return float(self.uoms[standard_unit])
                # إذا كانت الوحدة القياسية هي نفسها الأساسية
                if standard_unit == self.base_unit:
                    return 1.0

        # إذا لم يتم العثور على تطابق
        return None

    def get_selling_price(self, unit_name: str) -> float:
        """
        الحصول على سعر البيع المناسب بناءً على وحدة البيع.

        المعاملات:
            unit_name (str): اسم الوحدة (مثل: 'صندوق', 'قطعة')

        العوائد:
            float: سعر البيع لهذه الوحدة
        """
        # إذا كانت الوحدة هي الوحدة الأساسية أو "قطعة"
        if unit_name == self.base_unit:
            return self.sell_price_unit

        # إذا كانت وحدة الجملة (صندوق، كرتون)
        if unit_name in ["صندوق", "كرتون", "بوكس", "علبة كبيرة", "طرد"]:
            if self.sell_price_pack is not None:
                return self.sell_price_pack
            # إذا لم يكن هناك سعر جملة محدد، نحسبه من سعر المفرد × عدد القطع
            return self.sell_price_unit * self.pack_size

        # إذا كانت وحدة أخرى (مثل درزن)
        if unit_name == "درزن":
            # إذا كان هناك سعر جملة محدد، نأخذ نسبة منه
            if self.sell_price_pack is not None:
                # عدد الدرزن في الصندوق
                dozens_per_pack = self.pack_size / 12
                return self.sell_price_pack / dozens_per_pack
            # وإلا نحسب من سعر المفرد
            return self.sell_price_unit * 12

        # إذا كانت وحدة كيلو للوحدات الوزنية
        if unit_name == "كيلو" and self.base_unit == "جرام":
            return self.sell_price_unit * 1000

        # إذا كانت وحدة طن للوحدات الحجمية
        if unit_name == "طن" and self.base_unit == "لتر":
            return self.sell_price_unit * 1000

        # إذا كانت وحدة لفة للمتر
        if unit_name == "لفة" and self.base_unit == "متر":
            return self.sell_price_unit * 10

        # إذا لم يتم العثور على سعر محدد، نستخدم سعر الوحدة الأساسية
        return self.sell_price_unit

    def get_unit_cost(self, unit_name: str) -> float:
        """
        الحصول على تكلفة الوحدة (للحسابات المحاسبية).

        المعاملات:
            unit_name (str): اسم الوحدة

        العوائد:
            float: تكلفة الوحدة
        """
        conversion_factor = self.get_conversion_factor(unit_name)
        if conversion_factor is None:
            return self.average_cost

        # التكلفة = التكلفة الأساسية × معامل التحويل
        return self.average_cost * conversion_factor

    def calculate_profit_margin(self, unit_name: str) -> float:
        """
        حساب هامش الربح للمنتج عند بيعه بوحدة معينة.

        المعاملات:
            unit_name (str): اسم الوحدة

        العوائد:
            float: هامش الربح كنسبة مئوية (مثال: 20 تعني 20%)
        """
        selling_price = self.get_selling_price(unit_name)
        unit_cost = self.get_unit_cost(unit_name)

        if selling_price <= 0 or unit_cost <= 0:
            return 0.0

        profit = selling_price - unit_cost
        return (profit / selling_price) * 100

    # ----------------------------------------------
    # دوال إدارة المخزون (Stock Management)
    # ----------------------------------------------
    def is_low_stock(self) -> bool:
        """
        التحقق مما إذا كان المخزون منخفضاً (أقل من الحد الأدنى).
        """
        return self.current_stock <= self.min_stock

    def is_out_of_stock(self) -> bool:
        """
        التحقق مما إذا كان المخزون فارغاً.
        """
        return self.current_stock <= 0

    def add_stock(self, quantity: float, unit_name: str) -> None:
        """
        إضافة كمية إلى المخزون (تُستخدم عند الشراء من المورد).

        المعاملات:
            quantity (float): الكمية المضافة (بوحدة البيع)
            unit_name (str): وحدة الكمية المضافة
        """
        conversion_factor = self.get_conversion_factor(unit_name)
        if conversion_factor is None:
            raise ValueError(f"الوحدة '{unit_name}' غير مدعومة لهذا المنتج.")

        quantity_in_base = quantity * conversion_factor
        self.current_stock += quantity_in_base

    def deduct_stock(self, quantity: float, unit_name: str) -> bool:
        """
        خصم كمية من المخزون (تُستخدم عند البيع).

        المعاملات:
            quantity (float): الكمية المباعة (بوحدة البيع)
            unit_name (str): وحدة الكمية المباعة

        العوائد:
            bool: True إذا تم الخصم بنجاح، False إذا كان المخزون غير كافٍ.
        """
        conversion_factor = self.get_conversion_factor(unit_name)
        if conversion_factor is None:
            raise ValueError(f"الوحدة '{unit_name}' غير مدعومة لهذا المنتج.")

        quantity_in_base = quantity * conversion_factor

        if self.current_stock < quantity_in_base:
            return False  # المخزون غير كافٍ

        self.current_stock -= quantity_in_base
        return True

    def update_average_cost(self, new_purchase_quantity: float, new_purchase_cost: float) -> None:
        """
        تحديث متوسط التكلفة المرجح بعد عملية شراء جديدة.

        المعاملات:
            new_purchase_quantity (float): الكمية المشتراة (بالوحدة الأساسية)
            new_purchase_cost (float): التكلفة الإجمالية للكمية المشتراة
        """
        if new_purchase_quantity <= 0 or new_purchase_cost <= 0:
            return

        # حساب التكلفة الإجمالية الحالية
        total_current_cost = self.current_stock * self.average_cost

        # حساب التكلفة الإجمالية الجديدة
        total_new_cost = total_current_cost + new_purchase_cost

        # حساب الكمية الإجمالية الجديدة
        total_quantity = self.current_stock + new_purchase_quantity

        # تحديث متوسط التكلفة
        if total_quantity > 0:
            self.average_cost = total_new_cost / total_quantity
        else:
            self.average_cost = 0.0

    # ----------------------------------------------
    # دوال التسلسل (Serialization)
    # ----------------------------------------------
    def to_dict(self) -> Dict[str, Any]:
        """
        تحويل الكائن إلى قاموس (للتخزين في قاعدة البيانات أو التحويل إلى JSON).
        """
        return {
            "id": self.id,
            "name": self.name,
            "category": self.category,
            "barcode": self.barcode,
            "description": self.description,
            "base_unit": self.base_unit,
            "pack_size": self.pack_size,
            "uoms": json.dumps(self.uoms, ensure_ascii=False),  # تحويل القاموس إلى JSON للتخزين
            "purchase_cost": self.purchase_cost,
            "pack_cost": self.pack_cost,
            "sell_price_unit": self.sell_price_unit,
            "sell_price_pack": self.sell_price_pack,
            "average_cost": self.average_cost,
            "min_stock": self.min_stock,
            "current_stock": self.current_stock,
            "max_stock": self.max_stock,
            "is_active": self.is_active,
            "is_pack_item": self.is_pack_item,
            "expiry_days": self.expiry_days,
            "supplier": self.supplier,
            "notes": self.notes,
            "created_at": self.created_at,
            "updated_at": self.updated_at
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Product':
        """
        إنشاء كائن Product من قاموس (للقراءة من قاعدة البيانات).
        """
        # معالجة uoms إذا كانت موجودة كـ JSON string
        uoms = data.get("uoms", {})
        if isinstance(uoms, str):
            try:
                uoms = json.loads(uoms)
            except json.JSONDecodeError:
                uoms = {}

        return cls(
            id=data.get("id"),
            name=data.get("name", ""),
            category=data.get("category", "مواد غذائية"),
            barcode=data.get("barcode", ""),
            description=data.get("description", ""),
            base_unit=data.get("base_unit", "قطعة"),
            pack_size=data.get("pack_size", 1),
            uoms=uoms,
            purchase_cost=data.get("purchase_cost", 0.0),
            pack_cost=data.get("pack_cost"),
            sell_price_unit=data.get("sell_price_unit", 0.0),
            sell_price_pack=data.get("sell_price_pack"),
            average_cost=data.get("average_cost", 0.0),
            min_stock=data.get("min_stock", 0.0),
            current_stock=data.get("current_stock", 0.0),
            max_stock=data.get("max_stock"),
            is_active=data.get("is_active", True),
            is_pack_item=data.get("is_pack_item", False),
            expiry_days=data.get("expiry_days"),
            supplier=data.get("supplier", ""),
            notes=data.get("notes", ""),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at")
        )

    def to_json(self) -> str:
        """
        تحويل الكائن إلى JSON (للتصدير أو التخزين).
        """
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_json(cls, json_str: str) -> 'Product':
        """
        إنشاء كائن Product من JSON.
        """
        data = json.loads(json_str)
        return cls.from_dict(data)

    def __repr__(self) -> str:
        return f"Product(id={self.id}, name='{self.name}', stock={self.current_stock} {self.base_unit})"