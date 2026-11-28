
import json
from datetime import datetime

from sqlalchemy.orm import Session

from ..models import (
    Product,
    Supplier,
    Mission,
    AgentActivity,
    Approval,
    AuditLog,
)


# ============================================================
# SEVEN SPECIALIST AGENTS
# ============================================================

AGENTS = [
    "Central Orchestrator",
    "Demand Intelligence Agent",
    "Risk Detection Agent",
    "Supplier Intelligence Agent",
    "Inventory Optimization Agent",
    "Autonomous Execution Agent",
    "Verification & Learning Agent",
]


# ============================================================
# HELPER FUNCTIONS
# ============================================================

def to_json(data):
    return json.dumps(data, default=str)


def safe_number(value, default=0.0):
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def safe_integer(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def product_data(product):
    return {
        "id": product.id,
        "sku": product.sku,
        "name": product.name,
        "category": product.category,
        "stock": product.stock,
        "reorder_point": product.reorder_point,
        "unit_cost": product.unit_cost,
        "daily_demand": product.daily_demand,
        "expiry_date": product.expiry_date,
    }


def supplier_data(supplier):
    return {
        "id": supplier.id,
        "name": supplier.name,
        "reliability": supplier.reliability,
        "lead_time_days": supplier.lead_time_days,
        "unit_price_factor": supplier.unit_price_factor,
        "status": supplier.status,
    }


def save_activity(
    db,
    mission_id,
    agent,
    task,
    input_data,
    output_data,
    message,
    handoff_to=None,
):
    now = datetime.utcnow()

    activity = AgentActivity(
        mission_id=mission_id,
        agent=agent,
        task=task,
        status="completed",
        input_data=to_json(input_data),
        output_data=to_json(output_data),
        handoff_to=handoff_to,
        started_at=now,
        completed_at=now,
        message=message,
    )

    db.add(activity)
    db.flush()

    return activity


# ============================================================
# AGENT 1: CENTRAL ORCHESTRATOR
# ============================================================

def run_orchestrator(db, mission_id, products, suppliers):

    input_data = {
        "total_products": len(products),
        "total_suppliers": len(suppliers),
    }

    output_data = {
        "mission_id": mission_id,
        "workflow": "Supplier Crisis Management",
        "agents": AGENTS,
        "execution_order": AGENTS,
        "next_agent": AGENTS[1],
    }

    save_activity(
        db,
        mission_id,
        AGENTS[0],
        "Analyze mission and coordinate specialist agents",
        input_data,
        output_data,
        "Mission received. Seven specialist agents assigned.",
        AGENTS[1],
    )

    return output_data


# ============================================================
# AGENT 2: DEMAND INTELLIGENCE
# ============================================================

def run_demand_agent(db, mission_id, products):

    demand_results = []

    for product in products:

        stock = max(0, safe_integer(product.stock))

        daily_demand = max(
            safe_number(product.daily_demand, 1),
            0.1,
        )

        coverage = stock / daily_demand

        weekly_demand = daily_demand * 7

        demand_status = (
            "URGENT"
            if coverage <= 3
            else "WARNING"
            if coverage <= 7
            else "NORMAL"
        )

        demand_results.append({
            "product_id": product.id,
            "product_name": product.name,
            "current_stock": stock,
            "daily_demand": daily_demand,
            "weekly_demand": round(weekly_demand, 2),
            "stock_coverage_days": round(coverage, 2),
            "demand_status": demand_status,
        })

    output_data = {
        "products_analyzed": len(products),
        "demand_analysis": demand_results,
    }

    save_activity(
        db,
        mission_id,
        AGENTS[1],
        "Forecast demand and calculate stock coverage",
        {
            "products": [
                product_data(p) for p in products
            ]
        },
        output_data,
        "Demand analysis completed successfully.",
        AGENTS[2],
    )

    return demand_results


# ============================================================
# AGENT 3: RISK DETECTION
# ============================================================

def run_risk_agent(
    db,
    mission_id,
    products,
    demand_results=None,
    selected_supplier=None,
):

    risks = []

    supplier_lead_time = (
        selected_supplier["lead_time_days"]
        if selected_supplier else 0
    )

    demand_lookup = {
        item["product_id"]: item
        for item in (demand_results or [])
    }

    for product in products:

        stock = max(0, safe_integer(product.stock))

        reorder_point = max(
            0,
            safe_integer(product.reorder_point),
        )

        daily_demand = max(
            safe_number(product.daily_demand, 1),
            0.1,
        )

        coverage = stock / daily_demand

        reasons = []

        if stock == 0:
            reasons.append("Product is out of stock")

        if stock <= reorder_point:
            reasons.append("Stock reached or fell below reorder point")

        if coverage <= 5:
            reasons.append("Stock coverage is five days or less")

        if (
            selected_supplier is not None
            and coverage <= supplier_lead_time + 3
        ):
            reasons.append(
                "Stock coverage is insufficient for supplier delivery "
                "time and safety buffer"
            )

        if product.expiry_date is not None:
            if product.expiry_date < datetime.utcnow().date():
                reasons.append("Product has expired")

        if reasons:

            if stock == 0:
                risk_level = "CRITICAL"

            elif coverage <= supplier_lead_time:
                risk_level = "HIGH"

            elif coverage <= 5:
                risk_level = "HIGH"

            else:
                risk_level = "MEDIUM"

            risks.append({
                "product_id": product.id,
                "sku": product.sku,
                "product_name": product.name,
                "current_stock": stock,
                "reorder_point": reorder_point,
                "daily_demand": daily_demand,
                "coverage_days": round(coverage, 2),
                "supplier_lead_time_days": supplier_lead_time,
                "risk_level": risk_level,
                "reasons": reasons,
            })

    output_data = {
        "total_risks": len(risks),
        "critical_risks": sum(
            1 for r in risks
            if r["risk_level"] == "CRITICAL"
        ),
        "high_risks": sum(
            1 for r in risks
            if r["risk_level"] == "HIGH"
        ),
        "medium_risks": sum(
            1 for r in risks
            if r["risk_level"] == "MEDIUM"
        ),
        "risks": risks,
    }

    save_activity(
        db,
        mission_id,
        AGENTS[2],
        "Detect stock shortages and inventory risks",
        {
            "products_analyzed": len(products),
            "supplier_lead_time": supplier_lead_time,
        },
        output_data,
        f"Risk detection completed. {len(risks)} risks identified.",
        AGENTS[3],
    )

    return risks


# ============================================================
# AGENT 4: SUPPLIER INTELLIGENCE
# ============================================================

def run_supplier_agent(db, mission_id, suppliers):

    active_suppliers = []

    for supplier in suppliers:

        name = str(supplier.name or "").strip()

        if not name or name.lower() in (
            "string", "none", "null"
        ):
            continue

        reliability = safe_number(
            supplier.reliability, -1
        )

        lead_time = safe_integer(
            supplier.lead_time_days, -1
        )

        price_factor = safe_number(
            supplier.unit_price_factor, -1
        )

        if not 0 <= reliability <= 1:
            continue

        if lead_time <= 0 or price_factor <= 0:
            continue

        if str(supplier.status).lower() != "active":
            continue

        active_suppliers.append(supplier)

    ranked_suppliers = []

    for supplier in active_suppliers:

        reliability = safe_number(supplier.reliability)

        lead_time = safe_integer(supplier.lead_time_days)

        price_factor = safe_number(
            supplier.unit_price_factor
        )

        score = (
            reliability * 60
            + max(0, 30 - lead_time * 2)
            + max(0, 10 - price_factor * 10)
        )

        ranked_suppliers.append({
            "supplier_id": supplier.id,
            "supplier_name": supplier.name,
            "reliability": reliability,
            "lead_time_days": lead_time,
            "unit_price_factor": price_factor,
            "supplier_score": round(score, 2),
        })

    ranked_suppliers.sort(
        key=lambda item: item["supplier_score"],
        reverse=True,
    )

    selected_supplier = (
        ranked_suppliers[0]
        if ranked_suppliers
        else None
    )

    output_data = {
        "suppliers_analyzed": len(suppliers),
        "active_suppliers": len(active_suppliers),
        "invalid_suppliers_skipped": (
            len(suppliers) - len(active_suppliers)
        ),
        "ranked_suppliers": ranked_suppliers,
        "recommended_supplier": selected_supplier,
    }

    save_activity(
        db,
        mission_id,
        AGENTS[3],
        "Evaluate supplier reliability, delivery time and price",
        {
            "suppliers": [
                supplier_data(s) for s in suppliers
            ]
        },
        output_data,
        (
            f"Supplier analysis completed. Recommended supplier: "
            f"{selected_supplier['supplier_name']}."
            if selected_supplier
            else "No valid active suppliers are available."
        ),
        AGENTS[4],
    )

    return selected_supplier


# ============================================================
# AGENT 5: INVENTORY OPTIMIZATION
# ============================================================

def run_optimization_agent(
    db,
    mission_id,
    products,
    risks,
    selected_supplier,
):

    recommendations = []

    if selected_supplier is None:

        output_data = {
            "recommendation_count": 0,
            "recommendations": [],
            "message": "No valid active supplier available.",
        }

        save_activity(
            db,
            mission_id,
            AGENTS[4],
            "Optimize stock levels and calculate replenishment",
            {},
            output_data,
            "Optimization stopped. No valid supplier available.",
            AGENTS[5],
        )

        return recommendations

    risky_product_ids = {
        risk["product_id"]
        for risk in risks
    }

    lead_time = selected_supplier["lead_time_days"]

    price_factor = selected_supplier["unit_price_factor"]

    for product in products:

        stock = max(0, safe_integer(product.stock))

        reorder_point = max(
            0,
            safe_integer(product.reorder_point),
        )

        daily_demand = max(
            safe_number(product.daily_demand, 1),
            0.1,
        )

        coverage = stock / daily_demand

        # Only replenish products identified as risky.
        if product.id not in risky_product_ids:
            continue

        # Target: supplier lead time + 7 days safety stock.
        target_stock = max(
            reorder_point * 2,
            int(daily_demand * (lead_time + 7) + 0.999),
        )

        suggested_quantity = max(
            0,
            target_stock - stock,
        )

        if suggested_quantity <= 0:
            continue

        unit_cost = safe_number(product.unit_cost)

        estimated_unit_cost = unit_cost * price_factor

        estimated_total_cost = (
            suggested_quantity * estimated_unit_cost
        )

        recommendations.append({
            "product_id": product.id,
            "sku": product.sku,
            "product_name": product.name,
            "current_stock": stock,
            "reorder_point": reorder_point,
            "stock_coverage_days": round(coverage, 2),
            "target_stock": target_stock,
            "suggested_quantity": suggested_quantity,
            "daily_demand": daily_demand,
            "supplier_id": selected_supplier["supplier_id"],
            "supplier_name": selected_supplier["supplier_name"],
            "supplier_lead_time_days": lead_time,
            "estimated_unit_cost": round(
                estimated_unit_cost, 2
            ),
            "estimated_total_cost": round(
                estimated_total_cost, 2
            ),
        })

    total_cost = sum(
        item["estimated_total_cost"]
        for item in recommendations
    )

    output_data = {
        "recommendation_count": len(recommendations),
        "recommended_supplier": selected_supplier,
        "recommendations": recommendations,
        "total_estimated_cost": round(total_cost, 2),
    }

    save_activity(
        db,
        mission_id,
        AGENTS[4],
        "Optimize stock levels and calculate replenishment quantities",
        {
            "risk_count": len(risks),
            "selected_supplier": selected_supplier,
        },
        output_data,
        (
            f"Optimization completed. {len(recommendations)} "
            "replenishment recommendations generated."
        ),
        AGENTS[5],
    )

    return recommendations


# ============================================================
# AGENT 6: AUTONOMOUS EXECUTION
# ============================================================

def run_execution_agent(
    db,
    mission_id,
    recommendations,
):

    approval = None

    if recommendations:

        total_cost = round(
            sum(
                item["estimated_total_cost"]
                for item in recommendations
            ),
            2,
        )

        approval_details = {
            "mission_id": mission_id,
            "items": recommendations,
            "total_items": len(recommendations),
            "total_estimated_cost": total_cost,
            "execution_status": "awaiting_human_approval",
        }

        approval = Approval(
            mission_id=mission_id,
            title="Inventory Replenishment Purchase Approval",
            details=to_json(approval_details),
            status="pending",
        )

        db.add(approval)
        db.flush()

        output_data = {
            "approval_id": approval.id,
            "purchase_order_created": True,
            "approval_status": "pending",
            "items": recommendations,
            "total_estimated_cost": total_cost,
        }

        message = (
            "Purchase recommendation prepared. Human approval "
            "is required before inventory changes."
        )

    else:

        output_data = {
            "purchase_order_created": False,
            "approval_status": "not_required",
            "items": [],
            "total_estimated_cost": 0,
        }

        message = (
            "No replenishment is required. No purchase approval created."
        )

    save_activity(
        db,
        mission_id,
        AGENTS[5],
        "Prepare replenishment purchase order",
        {
            "recommendations": recommendations,
        },
        output_data,
        message,
        AGENTS[6],
    )

    return approval


# ============================================================
# AGENT 7: VERIFICATION AND LEARNING
# ============================================================

def run_verification_agent(
    db,
    mission_id,
    products,
    risks,
    recommendations,
    approval,
):

    approval_required = len(recommendations) > 0

    approval_handled = (
        approval is not None
        if approval_required
        else True
    )

    verification_checks = {
        "products_loaded": len(products) > 0,
        "risk_analysis_completed": risks is not None,
        "recommendations_generated": recommendations is not None,
        "approval_required": approval_required,
        "approval_handled": approval_handled,
    }

    all_checks_passed = all([
        verification_checks["products_loaded"],
        verification_checks["risk_analysis_completed"],
        verification_checks["recommendations_generated"],
        verification_checks["approval_handled"],
    ])

    output_data = {
        "verification_status": (
            "PASSED"
            if all_checks_passed
            else "COMPLETED_WITH_WARNINGS"
        ),
        "checks": verification_checks,
        "products_analyzed": len(products),
        "risks_detected": len(risks),
        "replenishment_items": len(recommendations),
        "approval_id": (
            approval.id if approval is not None else None
        ),
        "learning_insight": (
            "Future replenishment decisions should consider stock "
            "coverage, reorder points, supplier reliability, delivery "
            "time and historical demand patterns."
        ),
    }

    save_activity(
        db,
        mission_id,
        AGENTS[6],
        "Verify agent outputs and record operational insights",
        {
            "products": len(products),
            "risks": len(risks),
            "recommendations": len(recommendations),
        },
        output_data,
        (
            "Verification completed successfully."
            if all_checks_passed
            else "Verification completed with warnings."
        ),
        None,
    )

    return output_data


# ============================================================
# MAIN WORKFLOW: SUPPLIER CRISIS
# ============================================================

def run_supplier_crisis(db: Session):

    mission = Mission(
        title="Autonomous Supplier Crisis Management",
        status="running",
        summary=(
            "Seven specialist agents analyze inventory demand, "
            "detect stock risks, evaluate suppliers, optimize "
            "replenishment and prepare purchase approvals."
        ),
    )

    db.add(mission)
    db.commit()
    db.refresh(mission)

    try:

        products = (
            db.query(Product)
            .order_by(Product.id)
            .all()
        )

        suppliers = (
            db.query(Supplier)
            .order_by(Supplier.id)
            .all()
        )

        # AGENT 1
        run_orchestrator(
            db,
            mission.id,
            products,
            suppliers,
        )

        # AGENT 2
        demand_results = run_demand_agent(
            db,
            mission.id,
            products,
        )

        # AGENT 3 - Initial risk assessment
        # Supplier lead time is incorporated after supplier selection.

        # AGENT 4
        selected_supplier = run_supplier_agent(
            db,
            mission.id,
            suppliers,
        )

        # AGENT 3 - Final risk assessment
        risks = run_risk_agent(
            db,
            mission.id,
            products,
            demand_results,
            selected_supplier,
        )

        # AGENT 5
        recommendations = run_optimization_agent(
            db,
            mission.id,
            products,
            risks,
            selected_supplier,
        )

        # AGENT 6
        approval = run_execution_agent(
            db,
            mission.id,
            recommendations,
        )

        # AGENT 7
        verification = run_verification_agent(
            db,
            mission.id,
            products,
            risks,
            recommendations,
            approval,
        )

        if approval is not None:
            mission.status = "awaiting_approval"
        else:
            mission.status = "completed"

        mission.summary = (
            f"Mission analyzed {len(products)} products and "
            f"{len(suppliers)} suppliers. "
            f"Detected {len(risks)} risks and generated "
            f"{len(recommendations)} replenishment recommendations. "
            f"Verification: {verification['verification_status']}."
        )

        # AUDIT LOG
        db.add(
            AuditLog(
                action="SUPPLIER_CRISIS_MISSION_COMPLETED",
                details=to_json({
                    "mission_id": mission.id,
                    "products_analyzed": len(products),
                    "suppliers_analyzed": len(suppliers),
                    "risks_detected": len(risks),
                    "recommendations": len(recommendations),
                    "approval_id": (
                        approval.id
                        if approval is not None
                        else None
                    ),
                    "verification": verification,
                }),
            )
        )

        db.commit()
        db.refresh(mission)

        if approval is not None:
            db.refresh(approval)

        return mission, approval

    except Exception:

        db.rollback()

        failed_mission = db.get(Mission, mission.id)

        if failed_mission is not None:
            failed_mission.status = "failed"
            failed_mission.summary = (
                "Mission failed during agent workflow execution."
            )
            db.commit()

        raise
