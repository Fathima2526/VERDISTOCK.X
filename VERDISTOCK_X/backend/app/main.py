
import json
from datetime import date, datetime

from fastapi import FastAPI, Depends, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

from .database import Base, engine, get_db
from .models import (
    Product,
    Supplier,
    Mission,
    AgentActivity,
    Approval,
    AuditLog,
)
from .seed import seed_database
from .agents.workflow import run_supplier_crisis, AGENTS


# ============================================================
# APPLICATION
# ============================================================

app = FastAPI(
    title="VERDISTOCK X API",
    version="1.0.0",
    description="Autonomous Multi-Agent Inventory Intelligence System",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# STARTUP
# ============================================================

@app.on_event("startup")
def startup():
    Base.metadata.create_all(bind=engine)

    db = next(get_db())

    try:
        seed_database(db)
    finally:
        db.close()


# ============================================================
# HELPERS
# ============================================================

def parse_json(value, default=None):
    if default is None:
        default = {}

    if value is None or value == "":
        return default

    if isinstance(value, (dict, list)):
        return value

    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def product_response(product):
    return {
        "id": product.id,
        "sku": product.sku,
        "name": product.name,
        "category": product.category,
        "stock": product.stock,
        "reorder_point": product.reorder_point,
        "unit_cost": product.unit_cost,
        "daily_demand": product.daily_demand,
        "expiry_date": (
            product.expiry_date.isoformat()
            if product.expiry_date else None
        ),
    }


def supplier_response(supplier):
    return {
        "id": supplier.id,
        "name": supplier.name,
        "reliability": supplier.reliability,
        "lead_time_days": supplier.lead_time_days,
        "unit_price_factor": supplier.unit_price_factor,
        "status": supplier.status,
    }


def mission_response(mission):
    return {
        "id": mission.id,
        "title": mission.title,
        "status": mission.status,
        "summary": mission.summary,
        "created_at": mission.created_at,
    }


def approval_response(approval):
    return {
        "id": approval.id,
        "mission_id": approval.mission_id,
        "title": approval.title,
        "details": parse_json(approval.details, approval.details),
        "status": approval.status,
        "created_at": approval.created_at,
    }


def activity_response(activity):
    return {
        "id": activity.id,
        "mission_id": activity.mission_id,
        "agent": activity.agent,
        "task": activity.task,
        "status": activity.status,
        "input_data": parse_json(activity.input_data),
        "output_data": parse_json(activity.output_data),
        "handoff_to": activity.handoff_to,
        "started_at": activity.started_at,
        "completed_at": activity.completed_at,
        "message": activity.message,
        "created_at": activity.created_at,
    }


# ============================================================
# GENERAL
# ============================================================

@app.get("/")
def root():
    return {
        "success": True,
        "name": "VERDISTOCK X API",
        "status": "online",
        "version": "1.0.0",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# ============================================================
# DASHBOARD
# ============================================================

@app.get("/api/dashboard/overview")
def dashboard_overview(db: Session = Depends(get_db)):
    products = db.query(Product).all()
    suppliers = db.query(Supplier).all()
    missions = db.query(Mission).all()
    approvals = db.query(Approval).all()

    low_stock = [
        p for p in products
        if p.stock <= p.reorder_point
    ]

    pending_approvals = [
        a for a in approvals
        if a.status == "pending"
    ]

    active_missions = [
        m for m in missions
        if m.status in ("running", "awaiting_approval")
    ]

    return {
        "total_products": len(products),
        "total_stock": sum(p.stock for p in products),
        "total_suppliers": len(suppliers),
        "inventory_value": round(
            sum(p.stock * p.unit_cost for p in products), 2
        ),
        "low_stock_count": len(low_stock),
        "pending_approvals": len(pending_approvals),
        "total_missions": len(missions),
        "active_missions": len(active_missions),
        "products": [product_response(p) for p in products],
        "low_stock_products": [
            product_response(p) for p in low_stock
        ],
        "recent_missions": [
            mission_response(m)
            for m in sorted(
                missions,
                key=lambda item: item.created_at or datetime.min,
                reverse=True,
            )[:5]
        ],
    }


# ============================================================
# PRODUCTS
# ============================================================

@app.get("/api/products")
def get_products(db: Session = Depends(get_db)):
    return [
        product_response(p)
        for p in db.query(Product).order_by(Product.id).all()
    ]


@app.get("/api/products/{product_id}")
def get_product(product_id: int, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)

    if product is None:
        raise HTTPException(404, "Product not found")

    return product_response(product)


@app.post("/api/products")
def create_product(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    if not payload.get("sku") or not payload.get("name"):
        raise HTTPException(400, "SKU and product name are required")

    existing = db.query(Product).filter(
        Product.sku == payload["sku"]
    ).first()

    if existing:
        raise HTTPException(409, "SKU already exists")

    try:
        expiry = payload.get("expiry_date")

        product = Product(
            sku=payload["sku"],
            name=payload["name"],
            category=payload.get("category", "General"),
            stock=int(payload.get("stock", 0)),
            reorder_point=int(payload.get("reorder_point", 10)),
            unit_cost=float(payload.get("unit_cost", 0)),
            daily_demand=float(payload.get("daily_demand", 1)),
            expiry_date=date.fromisoformat(expiry) if expiry else None,
        )

        db.add(product)
        db.commit()
        db.refresh(product)

        return product_response(product)

    except (TypeError, ValueError) as error:
        db.rollback()
        raise HTTPException(400, str(error))


@app.put("/api/products/{product_id}")
def update_product(
    product_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if product is None:
        raise HTTPException(404, "Product not found")

    for field in [
        "sku",
        "name",
        "category",
        "stock",
        "reorder_point",
        "unit_cost",
        "daily_demand",
    ]:
        if field in payload:
            setattr(product, field, payload[field])

    if "expiry_date" in payload:
        try:
            product.expiry_date = (
                date.fromisoformat(payload["expiry_date"])
                if payload["expiry_date"] else None
            )
        except ValueError:
            raise HTTPException(400, "Invalid expiry date")

    try:
        db.commit()
        db.refresh(product)
        return product_response(product)

    except Exception:
        db.rollback()
        raise HTTPException(400, "Could not update product")


@app.delete("/api/products/{product_id}")
def delete_product(
    product_id: int,
    db: Session = Depends(get_db),
):
    product = db.get(Product, product_id)

    if product is None:
        raise HTTPException(404, "Product not found")

    db.delete(product)
    db.commit()

    return {
        "success": True,
        "message": "Product deleted successfully",
    }


# ============================================================
# SUPPLIERS
# ============================================================

@app.get("/api/suppliers")
def get_suppliers(db: Session = Depends(get_db)):
    return [
        supplier_response(s)
        for s in db.query(Supplier).order_by(Supplier.id).all()
    ]


@app.post("/api/suppliers")
def create_supplier(
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    if not payload.get("name"):
        raise HTTPException(400, "Supplier name is required")

    supplier = Supplier(
        name=payload["name"],
        reliability=float(payload.get("reliability", 0.9)),
        lead_time_days=int(payload.get("lead_time_days", 5)),
        unit_price_factor=float(payload.get("unit_price_factor", 1.0)),
        status=payload.get("status", "active"),
    )

    db.add(supplier)
    db.commit()
    db.refresh(supplier)

    return supplier_response(supplier)


@app.put("/api/suppliers/{supplier_id}")
def update_supplier(
    supplier_id: int,
    payload: dict = Body(...),
    db: Session = Depends(get_db),
):
    supplier = db.get(Supplier, supplier_id)

    if supplier is None:
        raise HTTPException(404, "Supplier not found")

    for field in [
        "name",
        "reliability",
        "lead_time_days",
        "unit_price_factor",
        "status",
    ]:
        if field in payload:
            setattr(supplier, field, payload[field])

    db.commit()
    db.refresh(supplier)

    return supplier_response(supplier)


@app.delete("/api/suppliers/{supplier_id}")
def delete_supplier(
    supplier_id: int,
    db: Session = Depends(get_db),
):
    supplier = db.get(Supplier, supplier_id)

    if supplier is None:
        raise HTTPException(404, "Supplier not found")

    db.delete(supplier)
    db.commit()

    return {
        "success": True,
        "message": "Supplier deleted successfully",
    }


# ============================================================
# MISSIONS
# ============================================================

@app.get("/api/missions")
def get_missions(db: Session = Depends(get_db)):
    missions = (
        db.query(Mission)
        .order_by(Mission.created_at.desc())
        .all()
    )

    return [mission_response(m) for m in missions]


@app.get("/api/missions/{mission_id}")
def get_mission(
    mission_id: int,
    db: Session = Depends(get_db),
):
    mission = db.get(Mission, mission_id)

    if mission is None:
        raise HTTPException(404, "Mission not found")

    activities = (
        db.query(AgentActivity)
        .filter(AgentActivity.mission_id == mission_id)
        .order_by(AgentActivity.id)
        .all()
    )

    result = mission_response(mission)
    result["activities"] = [
        activity_response(a) for a in activities
    ]

    return result


@app.post("/api/missions/supplier-crisis")
def create_supplier_crisis_mission(
    db: Session = Depends(get_db),
):
    try:
        mission, approval = run_supplier_crisis(db)

        return {
            "success": True,
            "message": (
                "Mission completed. Approval is waiting."
                if approval is not None
                else "Mission completed successfully."
            ),
            "mission": mission_response(mission),
            "approval": (
                approval_response(approval)
                if approval is not None else None
            ),
        }

    except Exception as error:
        db.rollback()
        print("SUPPLIER CRISIS ERROR:", repr(error))

        raise HTTPException(
            500,
            f"Mission execution failed: {str(error)}",
        )


# ============================================================
# APPROVALS
# ============================================================

@app.get("/api/approvals")
def get_approvals(db: Session = Depends(get_db)):
    approvals = (
        db.query(Approval)
        .order_by(Approval.created_at.desc())
        .all()
    )

    return [approval_response(a) for a in approvals]


@app.post("/api/approvals/{approval_id}/approve")
def approve_purchase_order(
    approval_id: int,
    db: Session = Depends(get_db),
):
    approval = db.get(Approval, approval_id)

    if approval is None:
        raise HTTPException(404, "Approval not found")

    if approval.status != "pending":
        raise HTTPException(400, "Approval is no longer pending")

    details = parse_json(approval.details)
    items = details.get("items", [])

    if not items:
        raise HTTPException(400, "No purchase items found in approval")

    try:
        validated_items = []
        stale_items = []

        # STEP 1: Validate all items before changing any stock.
        for item in items:
            product = db.get(Product, item.get("product_id"))

            if product is None:
                raise HTTPException(
                    404,
                    f"Product {item.get('product_id')} not found",
                )

            quantity = int(item.get("suggested_quantity", 0))
            expected_stock = int(
                item.get("current_stock", product.stock)
            )

            if quantity <= 0:
                raise HTTPException(
                    400,
                    "Invalid replenishment quantity",
                )

            if product.stock != expected_stock:
                stale_items.append({
                    "product_id": product.id,
                    "product_name": product.name,
                    "expected_stock": expected_stock,
                    "actual_stock": product.stock,
                })

            validated_items.append({
                "product": product,
                "quantity": quantity,
            })

        # STEP 2: Reject the entire approval if any item is outdated.
        if stale_items:
            approval.status = "rejected"

            mission = db.get(Mission, approval.mission_id)

            if mission is not None:
                mission.status = "rejected"

            db.add(
                AuditLog(
                    action="STALE_PURCHASE_ORDER_REJECTED",
                    details=json.dumps({
                        "approval_id": approval.id,
                        "mission_id": approval.mission_id,
                        "stale_items": stale_items,
                    }),
                )
            )

            db.commit()

            raise HTTPException(
                409,
                detail={
                    "message": (
                        "Purchase approval rejected because inventory "
                        "changed after the recommendation was generated."
                    ),
                    "stale_items": stale_items,
                    "next_action": (
                        "Run a new supplier crisis mission to generate "
                        "an updated recommendation."
                    ),
                },
            )

        # STEP 3: Apply inventory changes only after validation.
        for entry in validated_items:
            entry["product"].stock += entry["quantity"]

        # STEP 4: Update approval and mission status.
        approval.status = "approved"

        mission = db.get(Mission, approval.mission_id)

        if mission is not None:
            mission.status = "completed"

        # STEP 5: Record execution activity.
        db.add(
            AgentActivity(
                mission_id=approval.mission_id,
                agent="Autonomous Execution Agent",
                task="Execute approved replenishment order",
                status="completed",
                input_data=approval.details,
                output_data=json.dumps({
                    "approved": True,
                    "items_processed": len(validated_items),
                    "inventory_updated": True,
                }),
                message="Human approval received. Inventory updated.",
                started_at=datetime.utcnow(),
                completed_at=datetime.utcnow(),
            )
        )

        # STEP 6: Record audit log.
        db.add(
            AuditLog(
                action="PURCHASE_ORDER_APPROVED",
                details=json.dumps({
                    "approval_id": approval.id,
                    "mission_id": approval.mission_id,
                    "items": items,
                }, default=str),
            )
        )

        db.commit()
        db.refresh(approval)

        return {
            "success": True,
            "message": "Purchase order approved and inventory updated",
            "approval": approval_response(approval),
        }

    except HTTPException:
        db.rollback()
        raise

    except Exception as error:
        db.rollback()
        raise HTTPException(500, str(error))


@app.post("/api/approvals/{approval_id}/reject")
def reject_purchase_order(
    approval_id: int,
    db: Session = Depends(get_db),
):
    approval = db.get(Approval, approval_id)

    if approval is None:
        raise HTTPException(404, "Approval not found")

    if approval.status != "pending":
        raise HTTPException(400, "Approval is no longer pending")

    approval.status = "rejected"

    mission = db.get(Mission, approval.mission_id)

    if mission is not None:
        mission.status = "rejected"

    db.add(
        AuditLog(
            action="PURCHASE_ORDER_REJECTED",
            details=json.dumps({
                "approval_id": approval.id,
                "mission_id": approval.mission_id,
            }),
        )
    )

    db.commit()
    db.refresh(approval)

    return {
        "success": True,
        "message": "Purchase order rejected. Inventory was not changed.",
        "approval": approval_response(approval),
    }


# ============================================================
# RISKS
# ============================================================

@app.get("/api/risks")
def get_risks(db: Session = Depends(get_db)):
    products = db.query(Product).all()
    risks = []

    for product in products:
        stock = product.stock
        demand = max(float(product.daily_demand or 1), 0.1)
        coverage = round(stock / demand, 2)

        reasons = []

        if stock == 0:
            reasons.append("Product is out of stock")

        if stock <= product.reorder_point:
            reasons.append("Stock is below reorder point")

        if coverage <= 5:
            reasons.append("Low stock coverage")

        if reasons:
            risks.append({
                "product_id": product.id,
                "sku": product.sku,
                "product_name": product.name,
                "current_stock": stock,
                "reorder_point": product.reorder_point,
                "stock_coverage_days": coverage,
                "risk_level": (
                    "CRITICAL" if stock == 0
                    else "HIGH" if coverage <= 2
                    else "MEDIUM"
                ),
                "reasons": reasons,
            })

    return risks


# ============================================================
# AGENTS
# ============================================================

@app.get("/api/agents")
def get_agents(db: Session = Depends(get_db)):
    result = []

    for agent_name in AGENTS:
        latest = (
            db.query(AgentActivity)
            .filter(AgentActivity.agent == agent_name)
            .order_by(AgentActivity.created_at.desc())
            .first()
        )

        result.append({
            "name": agent_name,
            "status": latest.status if latest else "idle",
            "message": (
                latest.message
                if latest else "Waiting for mission execution."
            ),
            "mission_id": latest.mission_id if latest else None,
            "last_activity": latest.created_at if latest else None,
        })

    return result


@app.get("/api/agent-activity")
def get_agent_activity(db: Session = Depends(get_db)):
    activities = (
        db.query(AgentActivity)
        .order_by(AgentActivity.created_at.desc())
        .limit(100)
        .all()
    )

    return [activity_response(a) for a in activities]


# ============================================================
# SYSTEM STATUS
# ============================================================

@app.get("/api/system/status")
def system_status(db: Session = Depends(get_db)):
    return {
        "status": "online",
        "database": "connected",
        "total_products": db.query(Product).count(),
        "total_suppliers": db.query(Supplier).count(),
        "total_missions": db.query(Mission).count(),
        "total_agents": len(AGENTS),
        "agents": AGENTS,
        "timestamp": datetime.utcnow(),
    }


# ============================================================
# AUDIT LOGS
# ============================================================

@app.get("/api/audit-logs")
def get_audit_logs(db: Session = Depends(get_db)):
    logs = (
        db.query(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(100)
        .all()
    )

    return [
        {
            "id": log.id,
            "action": log.action,
            "details": parse_json(log.details, log.details),
            "created_at": log.created_at,
        }
        for log in logs
    ]
