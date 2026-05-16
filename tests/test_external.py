import pytest

from cameleon.core.external import CALL_LOG, external_call


@pytest.fixture(autouse=True)
def clear_call_log():
    CALL_LOG.clear()
    yield


async def test_sync_fn_returns_value_log_grows_and_ok():
    result = await external_call("test", lambda: 42)
    assert result == 42
    assert len(CALL_LOG) == 1
    assert CALL_LOG[0]["ok"] is True


async def test_async_fn_is_awaited_and_returns():
    async def async_fn():
        return "async_result"

    result = await external_call("test", async_fn)
    assert result == "async_result"
    assert len(CALL_LOG) == 1
    assert CALL_LOG[0]["ok"] is True


async def test_exception_reraises_and_logs_error():
    def boom():
        raise RuntimeError("kaboom")

    with pytest.raises(RuntimeError, match="kaboom"):
        await external_call("test", boom)
    assert len(CALL_LOG) == 1
    assert CALL_LOG[0]["ok"] is False
    assert "kaboom" in CALL_LOG[0]["error"]


async def test_elapsed_ms_present_and_non_negative():
    await external_call("test", lambda: None)
    for entry in CALL_LOG:
        assert "elapsed_ms" in entry
        assert entry["elapsed_ms"] >= 0
