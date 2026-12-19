"""Run the MySQL outbox -> MongoDB activity projection worker.

Usage from the backend directory:
    .venv/bin/python scripts/run_outbox_worker.py
"""
import sys
from pathlib import Path

# When a file inside scripts/ is executed directly, Python puts scripts/
# (not the backend project root) on sys.path. Add the backend root so that
# the app package can be imported reliably without setting PYTHONPATH.
BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

import argparse
import json
import time
from datetime import datetime, timezone

from sqlalchemy import select

from app.database.mongodb import mongo_database
from app.database.mysql import SessionLocal
from app.models import OutboxEvent


def process_batch(batch_size: int = 50) -> int:
    processed = 0
    collection = mongo_database["activity_events"]
    collection.create_index("event_id", unique=True)

    with SessionLocal() as db:
        events = db.scalars(
            select(OutboxEvent)
            .where(OutboxEvent.processed_at.is_(None))
            .order_by(OutboxEvent.id)
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        ).all()

        for event in events:
            try:
                document = {
                    "event_id": event.event_id,
                    "aggregate_type": event.aggregate_type,
                    "aggregate_id": event.aggregate_id,
                    "event_type": event.event_type,
                    "payload": json.loads(event.payload),
                    "occurred_at": event.created_at,
                }
                # Unique event_id + setOnInsert makes retries idempotent.
                collection.update_one(
                    {"event_id": event.event_id},
                    {"$setOnInsert": document},
                    upsert=True,
                )
                event.processed_at = datetime.now(timezone.utc).isoformat()
                processed += 1
            except Exception:
                event.attempts += 1

        db.commit()

    return processed


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Project MySQL outbox events into MongoDB"
    )
    parser.add_argument(
        "--once", action="store_true",
        help="Process one batch and exit",
    )
    parser.add_argument(
        "--interval", type=float, default=2.0,
        help="Polling interval in seconds",
    )
    args = parser.parse_args()

    while True:
        count = process_batch()
        if args.once:
            print(f"Processed {count} outbox event(s)")
            return
        if count == 0:
            time.sleep(max(args.interval, 0.2))


if __name__ == "__main__":
    main()
