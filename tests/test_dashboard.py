from fastapi.testclient import TestClient
from typer.testing import CliRunner

from cameleon.cli import app as cli_app
from cameleon.dashboard import STAGE_NAMES, app

client = TestClient(app)
runner = CliRunner()


def test_index_status_200():
    response = client.get("/")
    assert response.status_code == 200


def test_index_contains_cameleon():
    response = client.get("/")
    assert "CAMELEON" in response.text


def test_index_contains_all_stage_names():
    response = client.get("/")
    for name in STAGE_NAMES:
        assert name in response.text, f"Stage '{name}' missing from dashboard HTML"


def test_recent_cli_exits_zero():
    result = runner.invoke(cli_app, ["recent"])
    assert result.exit_code == 0, f"cameleon recent exited {result.exit_code}: {result.output}"
