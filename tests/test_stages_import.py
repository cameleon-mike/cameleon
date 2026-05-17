import importlib
import inspect

import pytest

STAGE_MODULES = [
    "cameleon.stages._01_intake",
    "cameleon.stages._02_roadmap",
    "cameleon.stages._03_dryrun",
    "cameleon.stages._04_toolkit",
    "cameleon.stages._05_bridge",
    "cameleon.stages._06_devsandbox",
    "cameleon.stages._07_review",
    "cameleon.stages._08_staging",
    "cameleon.stages._09_harden",
    "cameleon.stages._10_approval",
    "cameleon.stages._11_deploy",
    "cameleon.stages._12_watchdog",
]


@pytest.mark.parametrize("module_path", STAGE_MODULES)
def test_stage_imports_and_run_is_callable(module_path):
    mod = importlib.import_module(module_path)
    assert callable(mod.run)
    assert inspect.iscoroutinefunction(mod.run)
