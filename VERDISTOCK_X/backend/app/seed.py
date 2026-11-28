from datetime import date, timedelta
from sqlalchemy.orm import Session
from .models import Product, Supplier

def seed_database(db: Session):
    if db.query(Product).count() == 0:
        db.add_all([
            Product(sku="VX-1001", name="Smart Sensor Unit", category="Electronics", stock=18, reorder_point=25, unit_cost=420, daily_demand=6),
            Product(sku="VX-1002", name="Control Module", category="Electronics", stock=32, reorder_point=20, unit_cost=850, daily_demand=3),
            Product(sku="VX-1003", name="Power Adapter", category="Accessories", stock=12, reorder_point=22, unit_cost=180, daily_demand=5),
            Product(sku="VX-1004", name="Industrial Cable", category="Components", stock=95, reorder_point=30, unit_cost=75, daily_demand=4),
            Product(sku="VX-1005", name="Packaging Kit", category="Packaging", stock=150, reorder_point=50, unit_cost=25, daily_demand=8),
        ])
    if db.query(Supplier).count() == 0:
        db.add_all([
            Supplier(name="Northstar Components", reliability=0.72, lead_time_days=9, unit_price_factor=1.0),
            Supplier(name="Apex Industrial Supply", reliability=0.94, lead_time_days=3, unit_price_factor=1.08),
            Supplier(name="BluePeak Wholesale", reliability=0.86, lead_time_days=5, unit_price_factor=0.97),
        ])
    db.commit()
