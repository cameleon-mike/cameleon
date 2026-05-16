from cameleon.core.models import TaskSpec

_DEFAULT_MODEL = "claude-sonnet-4-5"


def route(task: TaskSpec) -> str:
    return _DEFAULT_MODEL
