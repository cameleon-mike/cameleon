import asyncio

import pytest
from cameleon.core.db import (
    list_config_snapshots,
    restore_config_snapshot,
    save_config_snapshot,
)


async def test_save_and_list():
    snapshot_id = await save_config_snapshot(
        change_summary="initial", triggered_by="test", routing_state='{"model":"a"}'
    )
    result = await list_config_snapshots()
    ids = [r["id"] for r in result["unpinned"]]
    assert snapshot_id in ids
    assert result["pinned"] == []


async def test_rolling_prune_keeps_5_newest_unpinned():
    for i in range(7):
        await asyncio.sleep(0)  # yield to keep ts ordering deterministic
        await save_config_snapshot(
            change_summary=f"change {i}", triggered_by="test", routing_state=f'{{"v":{i}}}'
        )
    result = await list_config_snapshots()
    assert len(result["unpinned"]) == 5


async def test_pinned_survives_prune():
    pinned_id = await save_config_snapshot(
        change_summary="pinned entry", triggered_by="test",
        routing_state='{"pinned":true}', pinned=1
    )
    for i in range(6):
        await save_config_snapshot(
            change_summary=f"unpinned {i}", triggered_by="test", routing_state=f'{{"v":{i}}}'
        )
    result = await list_config_snapshots()
    pinned_ids = [r["id"] for r in result["pinned"]]
    assert pinned_id in pinned_ids
    assert len(result["unpinned"]) == 5


async def test_restore_returns_routing_state():
    state = '{"route":"claude-sonnet-4-5","threshold":0.8}'
    snapshot_id = await save_config_snapshot(
        change_summary="routing update", triggered_by="optimizer", routing_state=state
    )
    restored = await restore_config_snapshot(snapshot_id)
    assert restored == state
