from typer.testing import CliRunner

from cameleon.cli import app

runner = CliRunner()


def test_run_exits_zero_and_deployed():
    result = runner.invoke(app, ["run", "add 2 and 3"])
    assert result.exit_code == 0, result.output
    assert "deployed" in result.output
