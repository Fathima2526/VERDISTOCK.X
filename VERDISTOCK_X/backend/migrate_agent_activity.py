
from sqlalchemy import inspect, text
from app.database import engine, Base
from app import models

# Create any missing tables without deleting existing data
Base.metadata.create_all(bind=engine)

# New columns required for agent execution tracking
new_columns = {
    "task": "TEXT NOT NULL DEFAULT ''",
    "input_data": "TEXT NOT NULL DEFAULT '{}'",
    "output_data": "TEXT NOT NULL DEFAULT '{}'",
    "handoff_to": "VARCHAR(100)",
    "started_at": "DATETIME",
    "completed_at": "DATETIME",
}

inspector = inspect(engine)
existing_columns = {
    column["name"]
    for column in inspector.get_columns("agent_activities")
}

with engine.begin() as connection:
    for column_name, column_type in new_columns.items():
        if column_name not in existing_columns:
            connection.execute(
                text(
                    f"ALTER TABLE agent_activities "
                    f"ADD COLUMN {column_name} {column_type}"
                )
            )
            print(f"Added column: {column_name}")
        else:
            print(f"Already exists: {column_name}")

print("\nDatabase migration completed successfully!")
