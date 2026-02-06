"""
Pydantic Schemas for Request/Response Validation
"""
from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional, List
from enum import Enum


# ============ ENUMS ============

class PaymentMethodEnum(str, Enum):
    CASH = "Cash"
    CARD = "Card"
    UPI = "UPI"
    WALLET = "Wallet"


class BillStatusEnum(str, Enum):
    COMPLETED = "Completed"
    PENDING = "Pending"
    CANCELLED = "Cancelled"


# ============ PRODUCT SCHEMAS ============

class ProductBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    category: Optional[str] = None
    price: float = Field(..., gt=0)
    stock_quantity: int = Field(default=0, ge=0)
    barcode: Optional[str] = None
    gst_rate: float = Field(default=0.0, ge=0, le=100)
    description: Optional[str] = None
    image_url: Optional[str] = None
    is_active: bool = True


class ProductCreate(ProductBase):
    pass


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    category: Optional[str] = None
    price: Optional[float] = Field(None, gt=0)
    stock_quantity: Optional[int] = Field(None, ge=0)
    barcode: Optional[str] = None
    gst_rate: Optional[float] = Field(None, ge=0, le=100)
    description: Optional[str] = None
    image_url: Optional[str] = None
    is_active: Optional[bool] = None


class ProductResponse(ProductBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ============ CUSTOMER SCHEMAS ============

class CustomerBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    gst_number: Optional[str] = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    phone: Optional[str] = None
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    gst_number: Optional[str] = None


class CustomerResponse(CustomerBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


# ============ BILL ITEM SCHEMAS ============

class BillItemCreate(BaseModel):
    product_id: int
    quantity: int = Field(..., gt=0)
    price: Optional[float] = None  # Optional, will use product price if not provided


class BillItemResponse(BaseModel):
    id: int
    product_id: int
    product_name: str
    quantity: int
    price: float
    gst_rate: float
    gst_amount: float
    total: float
    
    class Config:
        from_attributes = True


# ============ BILL SCHEMAS ============

class BillCreate(BaseModel):
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    items: List[BillItemCreate]
    discount: float = Field(default=0.0, ge=0)
    payment_method: PaymentMethodEnum = PaymentMethodEnum.CASH
    notes: Optional[str] = None
    cashier_name: Optional[str] = None


class BillResponse(BaseModel):
    id: int
    bill_number: str
    customer_id: Optional[int] = None
    customer_name: Optional[str] = None
    subtotal: float
    gst_amount: float
    discount: float
    total_amount: float
    payment_method: str
    status: str
    notes: Optional[str] = None
    cashier_name: Optional[str] = None
    created_at: datetime
    updated_at: Optional[datetime] = None
    items: List[BillItemResponse] = []
    
    class Config:
        from_attributes = True


# ============ CATEGORY SCHEMAS ============

class CategoryBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: Optional[str] = None
    icon: Optional[str] = None


class CategoryCreate(CategoryBase):
    pass


class CategoryResponse(CategoryBase):
    id: int
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ CONTACT FORM SCHEMAS ============

class ContactFormCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    phone: Optional[str] = None
    message: str = Field(..., min_length=10)


class ContactFormResponse(ContactFormCreate):
    id: int
    is_read: bool
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ DEMO REQUEST SCHEMAS ============

class DemoRequestCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    email: EmailStr
    phone: str = Field(..., min_length=10, max_length=20)
    company_name: Optional[str] = None
    business_type: Optional[str] = None
    preferred_date: Optional[datetime] = None
    message: Optional[str] = None


class DemoRequestResponse(DemoRequestCreate):
    id: int
    status: str
    created_at: datetime
    
    class Config:
        from_attributes = True


# ============ DASHBOARD/STATISTICS SCHEMAS ============

class DashboardStats(BaseModel):
    """Dashboard statistics"""
    total_sales_today: float
    total_transactions_today: int
    total_products: int
    low_stock_count: int
    total_customers: int
    monthly_revenue: float


class SalesReport(BaseModel):
    """Sales report by date"""
    date: str
    total_sales: float
    transaction_count: int


class TopProduct(BaseModel):
    """Top selling products"""
    product_id: int
    product_name: str
    total_quantity_sold: int
    total_revenue: float


class InventoryAlert(BaseModel):
    """Low stock alerts"""
    product_id: int
    product_name: str
    current_stock: int
    category: Optional[str] = None