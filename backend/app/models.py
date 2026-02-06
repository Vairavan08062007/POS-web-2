"""
Database Models for POS Billing System
Defines all tables using SQLAlchemy ORM
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey, Boolean, Text, Enum as SQLEnum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base
import enum


class PaymentMethod(str, enum.Enum):
    """Payment method enum"""
    CASH = "Cash"
    CARD = "Card"
    UPI = "UPI"
    WALLET = "Wallet"


class BillStatus(str, enum.Enum):
    """Bill status enum"""
    COMPLETED = "Completed"
    PENDING = "Pending"
    CANCELLED = "Cancelled"


# ============ PRODUCTS TABLE ============

class Product(Base):
    """
    Products/Inventory Table
    Stores all products available for billing
    """
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    category = Column(String(100), nullable=True, index=True)
    price = Column(Float, nullable=False)
    stock_quantity = Column(Integer, default=0, nullable=False)
    barcode = Column(String(100), unique=True, nullable=True, index=True)
    gst_rate = Column(Float, default=0.0)  # GST percentage (0, 5, 12, 18, 28)
    description = Column(Text, nullable=True)
    image_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    bill_items = relationship("BillItem", back_populates="product")
    
    def __repr__(self):
        return f"<Product(id={self.id}, name={self.name}, price={self.price})>"


# ============ CUSTOMERS TABLE ============

class Customer(Base):
    """
    Customers Table
    Stores customer information for billing and records
    """
    __tablename__ = "customers"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False, index=True)
    email = Column(String(100), unique=True, nullable=True, index=True)
    phone = Column(String(20), nullable=True, index=True)
    address = Column(Text, nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    pincode = Column(String(10), nullable=True)
    gst_number = Column(String(20), unique=True, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    bills = relationship("Bill", back_populates="customer")
    
    def __repr__(self):
        return f"<Customer(id={self.id}, name={self.name}, phone={self.phone})>"


# ============ BILLS TABLE ============

class Bill(Base):
    """
    Bills/Invoices Table
    Stores all billing transactions
    """
    __tablename__ = "bills"
    
    id = Column(Integer, primary_key=True, index=True)
    bill_number = Column(String(50), unique=True, nullable=False, index=True)
    
    # Customer Information
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=True)
    customer_name = Column(String(200), nullable=True)  # For walk-in customers
    
    # Amounts
    subtotal = Column(Float, nullable=False)
    gst_amount = Column(Float, default=0.0)
    discount = Column(Float, default=0.0)
    total_amount = Column(Float, nullable=False)
    
    # Payment Details
    payment_method = Column(SQLEnum(PaymentMethod), default=PaymentMethod.CASH)
    status = Column(SQLEnum(BillStatus), default=BillStatus.COMPLETED)
    
    # Additional Info
    notes = Column(Text, nullable=True)
    cashier_name = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    customer = relationship("Customer", back_populates="bills")
    items = relationship("BillItem", back_populates="bill", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Bill(id={self.id}, bill_number={self.bill_number}, total={self.total_amount})>"


# ============ BILL ITEMS TABLE ============

class BillItem(Base):
    """
    Bill Items Table
    Stores individual line items for each bill
    """
    __tablename__ = "bill_items"
    
    id = Column(Integer, primary_key=True, index=True)
    bill_id = Column(Integer, ForeignKey("bills.id"), nullable=False)
    product_id = Column(Integer, ForeignKey("products.id"), nullable=False)
    
    # Product details at time of sale
    product_name = Column(String(200), nullable=False)
    quantity = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)  # Price per unit at time of sale
    gst_rate = Column(Float, default=0.0)
    gst_amount = Column(Float, default=0.0)
    total = Column(Float, nullable=False)
    
    # Relationships
    bill = relationship("Bill", back_populates="items")
    product = relationship("Product", back_populates="bill_items")
    
    def __repr__(self):
        return f"<BillItem(id={self.id}, product={self.product_name}, qty={self.quantity})>"


# ============ CATEGORIES TABLE ============

class Category(Base):
    """
    Product Categories Table
    Stores product categories for organization
    """
    __tablename__ = "categories"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    icon = Column(String(50), nullable=True)  # Emoji or icon class
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<Category(id={self.id}, name={self.name})>"


# ============ CONTACT FORM TABLE (for landing page) ============

class ContactForm(Base):
    """
    Contact Form Submissions
    Stores contact form submissions from landing page
    """
    __tablename__ = "contact_forms"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=True)
    message = Column(Text, nullable=False)
    is_read = Column(Boolean, default=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<ContactForm(id={self.id}, name={self.name}, email={self.email})>"


# ============ DEMO REQUESTS TABLE (for landing page) ============

class DemoRequest(Base):
    """
    Demo Requests
    Stores demo booking requests from landing page
    """
    __tablename__ = "demo_requests"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(100), nullable=False)
    phone = Column(String(20), nullable=False)
    company_name = Column(String(200), nullable=True)
    business_type = Column(String(100), nullable=True)
    preferred_date = Column(DateTime, nullable=True)
    message = Column(Text, nullable=True)
    status = Column(String(20), default="Pending")  # Pending, Scheduled, Completed, Cancelled
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<DemoRequest(id={self.id}, name={self.name}, company={self.company_name})>"