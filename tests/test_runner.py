from cameleon.core.runner import PythonRunner, Runner


async def test_simple_code_ok_and_context_captures_result():
    ctx = {}
    result = await PythonRunner().run("result = 2+3", ctx)
    assert result.ok is True
    assert ctx.get("result") == 5


async def test_broken_code_returns_ok_false_no_exception_raised():
    result = await PythonRunner().run("1/0", {})
    assert result.ok is False
    assert "ZeroDivision" in result.error


async def test_print_output_captured():
    result = await PythonRunner().run('print("hi")', {})
    assert result.ok is True
    assert "hi" in result.output


def test_python_runner_satisfies_runner_protocol():
    assert isinstance(PythonRunner(), Runner)
