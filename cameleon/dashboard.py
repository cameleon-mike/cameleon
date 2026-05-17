from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from cameleon.core.db import init_db, list_recent_runs
from cameleon.orchestrator import STAGES

STAGE_NAMES = [name for name, _ in STAGES]

app = FastAPI(title="CAMELEON Dashboard")

_MATURITY_CSS = """
body { font-family: monospace; background: #111; color: #eee; padding: 2rem; }
h1 { color: #0f0; letter-spacing: 0.1em; }
h2 { color: #0af; border-bottom: 1px solid #333; padding-bottom: 0.3rem; }
.L1 { color: #fa0; }
ul { list-style: none; padding: 0; }
ul li { padding: 0.2rem 0; }
table { border-collapse: collapse; width: 100%; margin-top: 0.5rem; }
th, td { border: 1px solid #444; padding: 0.4rem 0.8rem; text-align: left; }
th { background: #222; color: #0af; }
tr:hover { background: #1a1a1a; }
.deployed { color: #0f0; }
.failed { color: #f44; }
.running { color: #fa0; }
"""


@app.get("/", response_class=HTMLResponse)
async def index() -> str:
    await init_db()
    runs = await list_recent_runs(20)

    stages_html = "\n".join(
        f'    <li class="L1">{name} <span style="color:#555">[L1]</span></li>'
        for name in STAGE_NAMES
    )

    def _status_cell(status: str) -> str:
        cls = status if status in ("deployed", "failed", "running") else ""
        return f'<td class="{cls}">{status}</td>'

    runs_html = "\n".join(
        f"    <tr><td>{r['id']}</td><td>{r['goal'][:80]}</td>"
        f"{_status_cell(r['final_status'])}<td>{r['started_at']}</td></tr>"
        for r in runs
    ) or "    <tr><td colspan='4' style='color:#555'>No runs yet</td></tr>"

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>CAMELEON Dashboard</title>
  <style>{_MATURITY_CSS}</style>
</head>
<body>
  <h1>CAMELEON</h1>
  <h2>Stages</h2>
  <ul>
{stages_html}
  </ul>
  <h2>Recent Runs</h2>
  <table>
    <tr><th>ID</th><th>Goal</th><th>Status</th><th>Started At</th></tr>
{runs_html}
  </table>
</body>
</html>"""
