import asyncio
import os

os.environ["DATABASE_PATH"] = "/workspaces/cameleon/test_cameleon.db"

import pytest
from cameleon.core.db import get_conn, init_db


@pytest.fixture(scope="session", autouse=True)
def db_session():
    db_path = os.environ["DATABASE_PATH"]
    if os.path.exists(db_path):
        os.remove(db_path)
    asyncio.run(init_db())
    yield
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture(autouse=True)
async def clean_tables():
    async with get_conn() as conn:
        await conn.execute("DELETE FROM cards")
        await conn.execute("DELETE FROM runs")
        await conn.execute("DELETE FROM templates")
        await conn.execute("DELETE FROM config_versions")
        await conn.commit()
    yield
