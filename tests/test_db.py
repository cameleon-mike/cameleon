import pytest
from cameleon.core.db import (
    get_conn,
    init_db,
    list_unresolved_cards,
    load_run,
    resolve_card,
    save_card,
    save_run,
)
from cameleon.core.models import ApprovalCard, Run, StageResult, TaskSpec


async def test_init_db_idempotent():
    await init_db()
    await init_db()


async def test_save_and_load_run():
    run = Run(
        task=TaskSpec(goal="test goal"),
        stages=[StageResult(stage="intake", status="pass")],
        final_status="deployed",
    )
    await save_run(run)
    loaded = await load_run(run.id)
    assert loaded.final_status == "deployed"
    assert len(loaded.stages) == 1
    assert loaded.stages[0].stage == "intake"
    assert loaded.id == run.id


async def test_card_save_resolve():
    run = Run(task=TaskSpec(goal="card test"))
    await save_run(run)
    card = ApprovalCard(run_id=run.id, source="test", verdict="ok")
    await save_card(card)
    unresolved = await list_unresolved_cards()
    assert len(unresolved) == 1
    await resolve_card(card.id, "approved")
    unresolved = await list_unresolved_cards()
    assert len(unresolved) == 0


async def test_group_by_status():
    for status in ("pending", "deployed", "failed"):
        run = Run(task=TaskSpec(goal=f"test {status}"), final_status=status)
        await save_run(run)
    async with get_conn() as conn:
        async with conn.execute(
            "SELECT final_status, COUNT(*) AS cnt FROM runs GROUP BY final_status"
        ) as cursor:
            rows = await cursor.fetchall()
    assert len(rows) == 3
    for row in rows:
        assert row["cnt"] == 1


async def test_cascade_delete():
    run = Run(task=TaskSpec(goal="cascade test"))
    await save_run(run)
    card = ApprovalCard(run_id=run.id, source="test", verdict="ok")
    await save_card(card)
    async with get_conn() as conn:
        await conn.execute("DELETE FROM runs WHERE id = ?", (str(run.id),))
        await conn.commit()
    unresolved = await list_unresolved_cards()
    assert len(unresolved) == 0
