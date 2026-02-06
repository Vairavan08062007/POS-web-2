"""
FastAPI Application - Main Entry Point
POS Billing System Backend
"""
from fastapi import FastAPI, Depends, HTTPException, status, Query

from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, desc
from typing import List, Optional
from datetime import datetime, timedelta
import os
from dotenv import load_dotenv

from app.database import engine, Base, get_db
from app.models import (
    Product, Customer, Bill, BillItem, Category,
    ContactForm, DemoRequest, PaymentMethod, BillStatus
)
from app.schemas import (
    ProductCreate, ProductUpdate, ProductResponse,
    CustomerCreate, CustomerUpdate, CustomerResponse,
    BillCreate, BillResponse,
    CategoryCreate, CategoryResponse,
    ContactFormCreate, ContactFormResponse,
    DemoRequestCreate, DemoRequestResponse,
    DashboardStats, SalesReport, TopProduct, InventoryAlert
)

# Load environment variables
load_dotenv()

# Create all database tables
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title=os.getenv("APP_NAME", "POS Billing System Backend"),
    description="Complete Backend API for POS Billing System - Supports React Frontend",
    version="1.0.0",
    docs_url="/api/docs",
    redoc_url="/api/redoc"
)

# Configure CORS
CORS_ORIGINS = [
    os.getenv("FRONTEND_URL", "http://localhost:3000"),
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============ UTILITY FUNCTIONS ============

def generate_bill_number(db: Session) -> str:
    """Generate unique bill number: INV20240131-0001"""
    today = datetime.now()
    prefix = f"INV{today.strftime('%Y%m%d')}"
    
    # Count bills created today
    count = db.query(Bill).filter(
        func.date(Bill.created_at) == today.date()
    ).count()
    
    return f"{prefix}-{count + 1:04d}"


# ============ ROOT & HEALTH CHECK ============

@app.get("/")
def root():
    """
    API Root Endpoint
    Returns API information and available endpoints
    """
    return {
        "message": "POS Billing System Backend API",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/api/docs",
        "company": "NPM Tech Solutions, Vilangudi, Madurai",
        "endpoints": {
            "products": "/api/products",
            "customers": "/api/customers",
            "bills": "/api/bills",
            "categories": "/api/categories",
            "dashboard": "/api/dashboard/stats",
            "contact": "/api/contact",
            "demo": "/api/demo-request"
        }
    }


@app.get("/api/health")
def health_check(db: Session = Depends(get_db)):
    """
    Health Check Endpoint
    Verifies API and database connectivity
    """
    try:
        # Test database connection
        db.execute("SELECT 1")
        return {
            "status": "healthy",
            "database": "connected",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        return {
            "status": "unhealthy",
            "database": "disconnected",
            "error": str(e)
        }


# ============ PRODUCT ENDPOINTS ============

@app.post("/api/products", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def create_product(product: ProductCreate, db: Session = Depends(get_db)):
    """
    Create New Product
    
    Frontend Usage:
    - Add Product Form
    - Quick product entry in inventory management
    """
    # Check if barcode already exists
    if product.barcode:
        existing = db.query(Product).filter(Product.barcode == product.barcode).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product with barcode '{product.barcode}' already exists"
            )
    
    db_product = Product(**product.model_dump())
    db.add(db_product)
    db.commit()
    db.refresh(db_product)
    return db_product


@app.get("/api/products", response_model=List[ProductResponse])
def get_products(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = None,
    category: Optional[str] = None,
    is_active: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """
    Get All Products with Filtering
    
    Frontend Usage:
    - Product list display
    - Inventory management
    - Billing screen (product search/scan)
    - Product selection dropdowns
    
    Query Parameters:
    - skip: Pagination offset
    - limit: Max results per page
    - search: Search by name or barcode
    - category: Filter by category
    - is_active: Show only active/inactive products
    """
    query = db.query(Product)
    
    # Search filter
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (Product.name.ilike(search_filter)) |
            (Product.barcode.ilike(search_filter))
        )
    
    # Category filter
    if category:
        query = query.filter(Product.category == category)
    
    # Active status filter
    if is_active is not None:
        query = query.filter(Product.is_active == is_active)
    
    products = query.offset(skip).limit(limit).all()
    return products


@app.get("/api/products/{product_id}", response_model=ProductResponse)
def get_product(product_id: int, db: Session = Depends(get_db)):
    """
    Get Single Product by ID
    
    Frontend Usage:
    - Product details view
    - Edit product form
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )
    return product


@app.put("/api/products/{product_id}", response_model=ProductResponse)
def update_product(
    product_id: int,
    product_update: ProductUpdate,
    db: Session = Depends(get_db)
):
    """
    Update Product
    
    Frontend Usage:
    - Edit product form
    - Update stock quantities
    - Change product prices
    """
    db_product = db.query(Product).filter(Product.id == product_id).first()
    if not db_product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )
    
    # Check barcode uniqueness if updating
    if product_update.barcode and product_update.barcode != db_product.barcode:
        existing = db.query(Product).filter(Product.barcode == product_update.barcode).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Barcode '{product_update.barcode}' already exists"
            )
    
    # Update fields
    update_data = product_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_product, field, value)
    
    db.commit()
    db.refresh(db_product)
    return db_product


@app.delete("/api/products/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: Session = Depends(get_db)):
    """
    Delete Product
    
    Frontend Usage:
    - Delete product button
    """
    product = db.query(Product).filter(Product.id == product_id).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} not found"
        )
    
    db.delete(product)
    db.commit()
    return None


@app.get("/api/products/barcode/{barcode}", response_model=ProductResponse)
def get_product_by_barcode(barcode: str, db: Session = Depends(get_db)):
    """
    Get Product by Barcode
    
    Frontend Usage:
    - Barcode scanner in billing screen
    - Quick product lookup
    """
    product = db.query(Product).filter(Product.barcode == barcode).first()
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with barcode '{barcode}' not found"
        )
    return product


# ============ CUSTOMER ENDPOINTS ============

@app.post("/api/customers", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(customer: CustomerCreate, db: Session = Depends(get_db)):
    """
    Create New Customer
    
    Frontend Usage:
    - Add customer form
    - Quick customer registration
    """
    # Check if email already exists
    if customer.email:
        existing = db.query(Customer).filter(Customer.email == customer.email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Customer with email '{customer.email}' already exists"
            )
    
    # Check if GST number already exists
    if customer.gst_number:
        existing = db.query(Customer).filter(Customer.gst_number == customer.gst_number).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"GST number '{customer.gst_number}' already registered"
            )
    
    db_customer = Customer(**customer.model_dump())
    db.add(db_customer)
    db.commit()
    db.refresh(db_customer)
    return db_customer


@app.get("/api/customers", response_model=List[CustomerResponse])
def get_customers(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    search: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get All Customers with Search
    
    Frontend Usage:
    - Customer list display
    - Customer management
    - Billing screen (customer selection dropdown)
    """
    query = db.query(Customer)
    
    # Search filter
    if search:
        search_filter = f"%{search}%"
        query = query.filter(
            (Customer.name.ilike(search_filter)) |
            (Customer.email.ilike(search_filter)) |
            (Customer.phone.ilike(search_filter))
        )
    
    customers = query.offset(skip).limit(limit).all()
    return customers


@app.get("/api/customers/{customer_id}", response_model=CustomerResponse)
def get_customer(customer_id: int, db: Session = Depends(get_db)):
    """
    Get Single Customer by ID
    
    Frontend Usage:
    - Customer details view
    - Edit customer form
    """
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found"
        )
    return customer


@app.put("/api/customers/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: int,
    customer_update: CustomerUpdate,
    db: Session = Depends(get_db)
):
    """
    Update Customer
    
    Frontend Usage:
    - Edit customer form
    """
    db_customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not db_customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found"
        )
    
    # Check email uniqueness if updating
    if customer_update.email and customer_update.email != db_customer.email:
        existing = db.query(Customer).filter(Customer.email == customer_update.email).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Email '{customer_update.email}' already registered"
            )
    
    # Check GST number uniqueness if updating
    if customer_update.gst_number and customer_update.gst_number != db_customer.gst_number:
        existing = db.query(Customer).filter(Customer.gst_number == customer_update.gst_number).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"GST number '{customer_update.gst_number}' already registered"
            )
    
    # Update fields
    update_data = customer_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(db_customer, field, value)
    
    db.commit()
    db.refresh(db_customer)
    return db_customer


@app.delete("/api/customers/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(customer_id: int, db: Session = Depends(get_db)):
    """
    Delete Customer
    
    Frontend Usage:
    - Delete customer button
    """
    customer = db.query(Customer).filter(Customer.id == customer_id).first()
    if not customer:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Customer with id {customer_id} not found"
        )
    
    db.delete(customer)
    db.commit()
    return None
# ============ BILL/INVOICE ENDPOINTS ============

@app.post("/api/bills", response_model=BillResponse, status_code=status.HTTP_201_CREATED)
def create_bill(bill: BillCreate, db: Session = Depends(get_db)):
    """
    Create New Bill/Invoice
    
    Frontend Usage:
    - Complete Payment button in billing screen
    - Process transaction and generate invoice
    
    This endpoint:
    1. Validates all products exist and have sufficient stock
    2. Calculates subtotal, GST, and total amounts
    3. Generates unique bill number
    4. Updates product stock quantities
    5. Creates bill and bill items records
    """
    if not bill.items:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Bill must contain at least one item"
        )
    
    # Calculate totals
    subtotal = 0.0
    total_gst = 0.0
    bill_items_list = []
    
    for item in bill.items:
        # Get product
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if not product:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Product with id {item.product_id} not found"
            )
        
        if not product.is_active:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Product '{product.name}' is not active"
            )
        
        # Check stock
        if product.stock_quantity < item.quantity:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Insufficient stock for '{product.name}'. Available: {product.stock_quantity}, Requested: {item.quantity}"
            )
        
        # Use provided price or product price
        price = item.price if item.price else product.price
        
        # Calculate amounts
        item_subtotal = price * item.quantity
        item_gst = (item_subtotal * product.gst_rate) / 100
        item_total = item_subtotal + item_gst
        
        subtotal += item_subtotal
        total_gst += item_gst
        
        # Create bill item
        bill_item = BillItem(
            product_id=product.id,
            product_name=product.name,
            quantity=item.quantity,
            price=price,
            gst_rate=product.gst_rate,
            gst_amount=item_gst,
            total=item_total
        )
        bill_items_list.append(bill_item)
        
        # Update product stock
        product.stock_quantity -= item.quantity
    
    # Calculate final total
    total_amount = subtotal + total_gst - bill.discount
    
    # Generate bill number
    bill_number = generate_bill_number(db)
    
    # Create bill
    db_bill = Bill(
        bill_number=bill_number,
        customer_id=bill.customer_id,
        customer_name=bill.customer_name,
        subtotal=subtotal,
        gst_amount=total_gst,
        discount=bill.discount,
        total_amount=total_amount,
        payment_method=bill.payment_method,
        notes=bill.notes,
        cashier_name=bill.cashier_name,
        items=bill_items_list
    )
    
    db.add(db_bill)
    db.commit()
    db.refresh(db_bill)
    
    return db_bill


@app.get("/api/bills", response_model=List[BillResponse])
def get_bills(
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    customer_id: Optional[int] = None,
    status: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get All Bills with Filters
    
    Frontend Usage:
    - Transaction history
    - Sales reports
    - Invoice list
    
    Query Parameters:
    - start_date: Filter bills from this date (ISO format)
    - end_date: Filter bills until this date
    - customer_id: Filter bills for specific customer
    - status: Filter by bill status (Completed, Pending, Cancelled)
    """
    query = db.query(Bill)
    
    # Date range filter
    if start_date:
        try:
            start = datetime.fromisoformat(start_date)
            query = query.filter(Bill.created_at >= start)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid start_date format. Use ISO format (YYYY-MM-DD)"
            )
    
    if end_date:
        try:
            end = datetime.fromisoformat(end_date)
            query = query.filter(Bill.created_at <= end)
        except ValueError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid end_date format. Use ISO format (YYYY-MM-DD)"
            )
    
    # Customer filter
    if customer_id:
        query = query.filter(Bill.customer_id == customer_id)
    
    # Status filter
    if status:
        query = query.filter(Bill.status == status)
    
    bills = query.order_by(desc(Bill.created_at)).offset(skip).limit(limit).all()
    return bills


@app.get("/api/bills/{bill_id}", response_model=BillResponse)
def get_bill(bill_id: int, db: Session = Depends(get_db)):
    """
    Get Single Bill by ID
    
    Frontend Usage:
    - Invoice details view
    - Print invoice
    - Email invoice
    """
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bill with id {bill_id} not found"
        )
    return bill


@app.get("/api/bills/number/{bill_number}", response_model=BillResponse)
def get_bill_by_number(bill_number: str, db: Session = Depends(get_db)):
    """
    Get Bill by Bill Number
    
    Frontend Usage:
    - Search invoice by bill number
    """
    bill = db.query(Bill).filter(Bill.bill_number == bill_number).first()
    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bill with number '{bill_number}' not found"
        )
    return bill


@app.delete("/api/bills/{bill_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_bill(bill_id: int, db: Session = Depends(get_db)):
    """
    Delete/Cancel Bill
    
    Frontend Usage:
    - Cancel transaction
    - Delete bill (restores product stock)
    """
    bill = db.query(Bill).filter(Bill.id == bill_id).first()
    if not bill:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Bill with id {bill_id} not found"
        )
    
    # Restore product stock
    for item in bill.items:
        product = db.query(Product).filter(Product.id == item.product_id).first()
        if product:
            product.stock_quantity += item.quantity
    
    # Mark as cancelled instead of deleting (better for records)
    bill.status = BillStatus.CANCELLED
    db.commit()
    
    return None


# ============ CATEGORY ENDPOINTS ============

@app.post("/api/categories", response_model=CategoryResponse, status_code=status.HTTP_201_CREATED)
def create_category(category: CategoryCreate, db: Session = Depends(get_db)):
    """
    Create New Category
    
    Frontend Usage:
    - Add category form
    """
    # Check if category already exists
    existing = db.query(Category).filter(Category.name == category.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Category '{category.name}' already exists"
        )
    
    db_category = Category(**category.model_dump())
    db.add(db_category)
    db.commit()
    db.refresh(db_category)
    return db_category


@app.get("/api/categories", response_model=List[CategoryResponse])
def get_categories(db: Session = Depends(get_db)):
    """
    Get All Categories
    
    Frontend Usage:
    - Category dropdown in product forms
    - Category filter in product list
    - Target businesses section on landing page
    """
    categories = db.query(Category).all()
    return categories


@app.delete("/api/categories/{category_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_category(category_id: int, db: Session = Depends(get_db)):
    """
    Delete Category
    
    Frontend Usage:
    - Delete category button
    """
    category = db.query(Category).filter(Category.id == category_id).first()
    if not category:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Category with id {category_id} not found"
        )
    
    db.delete(category)
    db.commit()
    return None


# ============ DASHBOARD & STATISTICS ENDPOINTS ============

@app.get("/api/dashboard/stats", response_model=DashboardStats)
def get_dashboard_stats(db: Session = Depends(get_db)):
    """
    Get Dashboard Statistics
    
    Frontend Usage:
    - Dashboard stat cards
    - Trust indicators on landing page
    - Analytics overview
    """
    today = datetime.now().date()
    month_start = datetime.now().replace(day=1).date()
    
    # Today's sales
    today_sales = db.query(func.sum(Bill.total_amount)).filter(
        and_(
            func.date(Bill.created_at) == today,
            Bill.status == BillStatus.COMPLETED
        )
    ).scalar() or 0.0
    
    # Today's transactions
    today_transactions = db.query(Bill).filter(
        and_(
            func.date(Bill.created_at) == today,
            Bill.status == BillStatus.COMPLETED
        )
    ).count()
    
    # Total products
    total_products = db.query(Product).filter(Product.is_active == True).count()
    
    # Low stock products (stock <= 10)
    low_stock_count = db.query(Product).filter(
        and_(
            Product.stock_quantity <= 10,
            Product.is_active == True
        )
    ).count()
    
    # Total customers
    total_customers = db.query(Customer).count()
    
    # Monthly revenue
    monthly_revenue = db.query(func.sum(Bill.total_amount)).filter(
        and_(
            func.date(Bill.created_at) >= month_start,
            Bill.status == BillStatus.COMPLETED
        )
    ).scalar() or 0.0
    
    return {
        "total_sales_today": round(today_sales, 2),
        "total_transactions_today": today_transactions,
        "total_products": total_products,
        "low_stock_count": low_stock_count,
        "total_customers": total_customers,
        "monthly_revenue": round(monthly_revenue, 2)
    }


@app.get("/api/reports/sales", response_model=List[SalesReport])
def get_sales_report(
    days: int = Query(7, ge=1, le=365, description="Number of days for the report"),
    db: Session = Depends(get_db)
):
    """
    Get Sales Report by Date
    
    Frontend Usage:
    - Sales chart/graph
    - Reports dashboard
    """
    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)
    
    # Query sales grouped by date
    sales_data = db.query(
        func.date(Bill.created_at).label('date'),
        func.sum(Bill.total_amount).label('total_sales'),
        func.count(Bill.id).label('transaction_count')
    ).filter(
        and_(
            Bill.created_at >= start_date,
            Bill.status == BillStatus.COMPLETED
        )
    ).group_by(
        func.date(Bill.created_at)
    ).order_by(
        func.date(Bill.created_at)
    ).all()
    
    return [
        {
            "date": str(row.date),
            "total_sales": round(float(row.total_sales or 0), 2),
            "transaction_count": row.transaction_count
        }
        for row in sales_data
    ]


@app.get("/api/reports/top-products", response_model=List[TopProduct])
def get_top_products(
    limit: int = Query(10, ge=1, le=50),
    days: int = Query(30, ge=1, le=365),
    db: Session = Depends(get_db)
):
    """
    Get Top Selling Products
    
    Frontend Usage:
    - Best sellers display
    - Product performance analytics
    """
    start_date = datetime.now() - timedelta(days=days)
    
    # Query top products
    top_products = db.query(
        BillItem.product_id,
        BillItem.product_name,
        func.sum(BillItem.quantity).label('total_quantity'),
        func.sum(BillItem.total).label('total_revenue')
    ).join(
        Bill, BillItem.bill_id == Bill.id
    ).filter(
        and_(
            Bill.created_at >= start_date,
            Bill.status == BillStatus.COMPLETED
        )
    ).group_by(
        BillItem.product_id,
        BillItem.product_name
    ).order_by(
        desc('total_revenue')
    ).limit(limit).all()
    
    return [
        {
            "product_id": row.product_id,
            "product_name": row.product_name,
            "total_quantity_sold": int(row.total_quantity),
            "total_revenue": round(float(row.total_revenue), 2)
        }
        for row in top_products
    ]


@app.get("/api/inventory/alerts", response_model=List[InventoryAlert])
def get_inventory_alerts(
    threshold: int = Query(10, ge=0, le=100),
    db: Session = Depends(get_db)
):
    """
    Get Low Stock Alerts
    
    Frontend Usage:
    - Inventory alerts
    - Dashboard notifications
    - Stock management
    """
    products = db.query(Product).filter(
        and_(
            Product.stock_quantity <= threshold,
            Product.is_active == True
        )
    ).all()
    
    return [
        {
            "product_id": p.id,
            "product_name": p.name,
            "current_stock": p.stock_quantity,
            "category": p.category
        }
        for p in products
    ]


# ============ LANDING PAGE ENDPOINTS ============

@app.post("/api/contact", response_model=ContactFormResponse, status_code=status.HTTP_201_CREATED)
def submit_contact_form(contact: ContactFormCreate, db: Session = Depends(get_db)):
    """
    Submit Contact Form
    
    Frontend Usage:
    - Contact section form on landing page
    - Footer contact form
    """
    db_contact = ContactForm(**contact.model_dump())
    db.add(db_contact)
    db.commit()
    db.refresh(db_contact)
    return db_contact


@app.get("/api/contact", response_model=List[ContactFormResponse])
def get_contact_forms(
    skip: int = 0,
    limit: int = 100,
    is_read: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """
    Get Contact Form Submissions
    
    Frontend Usage:
    - Admin panel to view contact submissions
    """
    query = db.query(ContactForm)
    
    if is_read is not None:
        query = query.filter(ContactForm.is_read == is_read)
    
    contacts = query.order_by(desc(ContactForm.created_at)).offset(skip).limit(limit).all()
    return contacts


@app.post("/api/demo-request", response_model=DemoRequestResponse, status_code=status.HTTP_201_CREATED)
def submit_demo_request(demo: DemoRequestCreate, db: Session = Depends(get_db)):
    """
    Submit Demo Request
    
    Frontend Usage:
    - "Book Demo" buttons on landing page
    - "Start Free Trial" forms
    """
    db_demo = DemoRequest(**demo.model_dump())
    db.add(db_demo)
    db.commit()
    db.refresh(db_demo)
    return db_demo


@app.get("/api/demo-requests", response_model=List[DemoRequestResponse])
def get_demo_requests(
    skip: int = 0,
    limit: int = 100,
    status_filter: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """
    Get Demo Requests
    
    Frontend Usage:
    - Admin panel to manage demo requests
    """
    query = db.query(DemoRequest)
    
    if status_filter:
        query = query.filter(DemoRequest.status == status_filter)
    
    requests = query.order_by(desc(DemoRequest.created_at)).offset(skip).limit(limit).all()
    return requests