from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from datetime import datetime
import hashlib
import secrets

@dataclass
class User:
    """
    نموذج المستخدم
    يمثل مستخدم النظام (كاشير، مدير مخزن، أدمن)
    """
    id: Optional[int] = None
    username: str = ""
    full_name: str = ""
    password_hash: str = ""
    role: str = "cashier"  # cashier, inventory_manager, admin
    is_active: bool = True
    email: str = ""
    phone: str = ""
    notes: str = ""
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    last_login: Optional[str] = None
    last_logout: Optional[str] = None
    session_token: Optional[str] = None
    permissions: List[str] = None

    def __post_init__(self):
        if self.permissions is None:
            self.permissions = self._get_default_permissions()

        if self.created_at is None:
            self.created_at = datetime.now().isoformat()

    def _get_default_permissions(self) -> List[str]:
        """الحصول على الصلاحيات الافتراضية بناءً على الدور"""
        permissions_map = {
            "cashier": [
                "sale_create",
                "sale_view",
                "return_create_within_period",
                "product_search",
                "customer_view",
                "customer_add",
                "print_receipt",
                "view_dashboard"
            ],
            "inventory_manager": [
                "sale_create",
                "sale_view",
                "return_create_within_period",
                "return_create_override",
                "product_search",
                "product_add",
                "product_edit",
                "product_view",
                "stock_add",
                "stock_adjust",
                "stock_view",
                "customer_view",
                "customer_add",
                "customer_edit",
                "print_receipt",
                "view_dashboard",
                "view_reports",
                "print_x_report",
                "backup_create"
            ],
            "admin": [
                "sale_create",
                "sale_view",
                "sale_void",
                "return_create_within_period",
                "return_create_override",
                "return_without_invoice",
                "product_search",
                "product_add",
                "product_edit",
                "product_delete",
                "product_view",
                "stock_add",
                "stock_adjust",
                "stock_view",
                "customer_view",
                "customer_add",
                "customer_edit",
                "customer_delete",
                "print_receipt",
                "view_dashboard",
                "view_reports",
                "print_x_report",
                "print_z_report",
                "backup_create",
                "backup_restore",
                "settings_view",
                "settings_edit",
                "user_view",
                "user_add",
                "user_edit",
                "user_delete",
                "cash_drawer_open",
                "view_audit_log",
                "all_permissions"
            ]
        }
        return permissions_map.get(self.role, [])

    def has_permission(self, permission: str) -> bool:
        """التحقق مما إذا كان المستخدم يمتلك صلاحية معينة"""
        if "all_permissions" in self.permissions:
            return True
        return permission in self.permissions

    def is_admin(self) -> bool:
        """التحقق مما إذا كان المستخدم أدمن"""
        return self.role == "admin"

    def is_inventory_manager(self) -> bool:
        """التحقق مما إذا كان المستخدم مدير مخزن"""
        return self.role in ["inventory_manager", "admin"]

    def is_cashier(self) -> bool:
        """التحقق مما إذا كان المستخدم كاشير"""
        return self.role == "cashier"

    def set_password(self, password: str) -> None:
        """تشفير كلمة المرور وحفظها"""
        salt = secrets.token_hex(16)
        self.password_hash = self._hash_password(password, salt)

    def verify_password(self, password: str) -> bool:
        """التحقق من كلمة المرور"""
        if not self.password_hash:
            return False
        try:
            salt = self.password_hash[:32]
            expected_hash = self._hash_password(password, salt)
            return self.password_hash == expected_hash
        except Exception:
            return False

    def _hash_password(self, password: str, salt: str) -> str:
        """تشفير كلمة المرور باستخدام PBKDF2"""
        return salt + hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000
        ).hex()

    def generate_session_token(self) -> str:
        """توليد رمز جلسة جديد"""
        self.session_token = secrets.token_hex(32)
        return self.session_token

    def clear_session(self) -> None:
        """مسح رمز الجلسة (تسجيل الخروج)"""
        self.session_token = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "username": self.username,
            "full_name": self.full_name,
            "password_hash": self.password_hash,
            "role": self.role,
            "is_active": self.is_active,
            "email": self.email,
            "phone": self.phone,
            "notes": self.notes,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_login": self.last_login,
            "last_logout": self.last_logout,
            "session_token": self.session_token,
            "permissions": ",".join(self.permissions) if self.permissions else ""
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        permissions = data.get("permissions", [])
        if isinstance(permissions, str):
            permissions = permissions.split(",") if permissions else []

        return cls(
            id=data.get("id"),
            username=data.get("username", ""),
            full_name=data.get("full_name", ""),
            password_hash=data.get("password_hash", ""),
            role=data.get("role", "cashier"),
            is_active=data.get("is_active", True),
            email=data.get("email", ""),
            phone=data.get("phone", ""),
            notes=data.get("notes", ""),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            last_login=data.get("last_login"),
            last_logout=data.get("last_logout"),
            session_token=data.get("session_token"),
            permissions=permissions
        )

    def __repr__(self) -> str:
        return f"User(id={self.id}, username='{self.username}', role='{self.role}')"