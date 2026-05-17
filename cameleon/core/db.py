import json
import os
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite
from dotenv import load_dotenv

from cameleon.core.models import ApprovalCard, Run

load_dotenv()

_MIGRATIONS_DIR = Path(__file__).parent.parent / "migrations"


def _db_path() -> str:
    return os.environ.get("DATABASE_PATH", "/workspaces/cameleon/cameleon.db")


@asynccontextmanager
async def get_conn():
    async with aiosqlite.connect(_db_path()) as conn:
        conn.row_factory = aiosqlite.Row
        await conn.execute("PRAGMA foreign_keys = ON;")
        yield conn


async def init_db() -> None:
    async with get_conn() as conn:
        for path in sorted(_MIGRATIONS_DIR.glob("*.sql")):
            sql = path.read_text().strip()
            if sql:
                await conn.executescript(sql)


async def save_run(run: Run) -> None:
    data = run.model_dump(mode="json")
    async with get_conn() as conn:
        await conn.execute(
            """
            INSERT OR REPLACE INTO runs
              (id, task, started_at, finished_at, stages, final_status, artifact)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(run.id),
                json.dumps(data["task"]),
                data["started_at"],
                data["finished_at"],
                json.dumps(data["stages"]),
                run.final_status,
                json.dumps(data["artifact"]) if data["artifact"] is not None else None,
            ),
        )
        await conn.commit()


async def load_run(run_id) -> Run:
    async with get_conn() as conn:
        async with conn.execute(
            "SELECT * FROM runs WHERE id = ?", (str(run_id),)
        ) as cursor:
            row = await cursor.fetchone()
    if row is None:
        raise ValueError(f"Run {run_id} not found")
    return Run(
        id=row["id"],
        task=json.loads(row["task"]),
        started_at=row["started_at"],
        finished_at=row["finished_at"],
        stages=json.loads(row["stages"]),
        final_status=row["final_status"],
        artifact=json.loads(row["artifact"]) if row["artifact"] is not None else None,
    )


async def save_card(card: ApprovalCard) -> None:
    data = card.model_dump(mode="json")
    async with get_conn() as conn:
        await conn.execute(
            """
            INSERT OR REPLACE INTO cards
              (id, run_id, source, verdict, metrics, actions, priority,
               created_at, resolved_at, resolution)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(card.id),
                str(card.run_id),
                card.source,
                card.verdict,
                json.dumps(data["metrics"]),
                json.dumps(data["actions"]),
                card.priority,
                data["created_at"],
                data["resolved_at"],
                card.resolution,
            ),
        )
        await conn.commit()


async def list_unresolved_cards() -> list[ApprovalCard]:
    async with get_conn() as conn:
        async with conn.execute(
            """
            SELECT * FROM cards
            WHERE resolved_at IS NULL
            ORDER BY priority DESC, created_at DESC
            """
        ) as cursor:
            rows = await cursor.fetchall()
    return [
        ApprovalCard(
            id=row["id"],
            run_id=row["run_id"],
            source=row["source"],
            verdict=row["verdict"],
            metrics=json.loads(row["metrics"]),
            actions=json.loads(row["actions"]),
            priority=row["priority"],
            created_at=row["created_at"],
            resolved_at=row["resolved_at"],
            resolution=row["resolution"],
        )
        for row in rows
    ]


async def resolve_card(card_id, resolution: str) -> None:
    async with get_conn() as conn:
        await conn.execute(
            "UPDATE cards SET resolved_at = datetime('now'), resolution = ? WHERE id = ?",
            (resolution, str(card_id)),
        )
        await conn.commit()


async def save_config_snapshot(
    change_summary: str,
    triggered_by: str,
    routing_state: str,
    pinned: int = 0,
) -> str:
    snapshot_id = str(uuid.uuid4())
    ts = datetime.now(timezone.utc).isoformat()
    async with get_conn() as conn:
        await conn.execute(
            """
            INSERT INTO config_versions (id, ts, change_summary, triggered_by, routing_state, pinned)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (snapshot_id, ts, change_summary, triggered_by, routing_state, pinned),
        )
        await conn.execute(
            """
            DELETE FROM config_versions
            WHERE pinned = 0
              AND id NOT IN (
                SELECT id FROM config_versions
                WHERE pinned = 0
                ORDER BY ts DESC
                LIMIT 5
              )
            """
        )
        await conn.commit()
    return snapshot_id


async def list_config_snapshots(limit: int = 5) -> dict:
    async with get_conn() as conn:
        async with conn.execute(
            "SELECT * FROM config_versions WHERE pinned = 0 ORDER BY ts DESC LIMIT ?",
            (limit,),
        ) as cursor:
            unpinned = [dict(row) for row in await cursor.fetchall()]
        async with conn.execute(
            "SELECT * FROM config_versions WHERE pinned = 1 ORDER BY ts DESC",
        ) as cursor:
            pinned = [dict(row) for row in await cursor.fetchall()]
    return {"unpinned": unpinned, "pinned": pinned}


async def restore_config_snapshot(snapshot_id: str) -> str:
    async with get_conn() as conn:
        async with conn.execute(
            "SELECT routing_state FROM config_versions WHERE id = ?",
            (snapshot_id,),
        ) as cursor:
            row = await cursor.fetchone()
    if row is None:
        raise ValueError(f"Snapshot {snapshot_id} not found")
    return row["routing_state"]


async def list_recent_runs(limit: int = 10) -> list[dict]:
    async with get_conn() as conn:
        async with conn.execute(
            "SELECT id, task, final_status, started_at FROM runs ORDER BY started_at DESC LIMIT ?",
            (limit,),
        ) as cursor:
            rows = await cursor.fetchall()
    result = []
    for row in rows:
        task = json.loads(row["task"])
        result.append({
            "id": str(row["id"])[:8],
            "goal": task.get("goal", ""),
            "final_status": row["final_status"],
            "started_at": row["started_at"],
        })
    return result
