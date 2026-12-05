"""Modules 3 & 4: Executable Pytest Generator and FAIL_TO_PASS / PASS_TO_PASS Manifests."""

from __future__ import annotations

import ast
from pathlib import Path

from benchmark_pipeline.test_suite_generator.models import FailToPassManifest
from benchmark_pipeline.test_suite_generator.models import PassToPassManifest
from benchmark_pipeline.task_generator.models import FeatureTaskSpec

_FEATURE_TEST_TEMPLATES: dict[str, str] = {
    "click_key_value_param_type": '''"""Feature tests for click.KeyValue structured parameter type."""

from __future__ import annotations

import pytest

import click


def test_key_value_happy_path_default_strings(runner):
    @click.command()
    @click.option("--meta", type=click.KeyValue())
    def cli(meta):
        click.echo(repr(meta))

    result = runner.invoke(cli, ["--meta", "env=prod"])
    assert result.exit_code == 0
    assert result.output.strip() == "('env', 'prod')"


def test_key_value_typed_conversion(runner):
    @click.command()
    @click.option("--limit", type=click.KeyValue(key_type=str, value_type=int))
    def cli(limit):
        click.echo(f"{limit[0]}:{limit[1] + 1}")

    result = runner.invoke(cli, ["--limit", "max=42"])
    assert result.exit_code == 0
    assert result.output.strip() == "max:43"


def test_key_value_multiple_option_integration(runner):
    @click.command()
    @click.option("--meta", multiple=True, type=click.KeyValue(value_type=int))
    def cli(meta):
        click.echo(repr(meta))

    result = runner.invoke(cli, ["--meta", "a=1", "--meta", "b=2"])
    assert result.exit_code == 0
    assert result.output.strip() == "(('a', 1), ('b', 2))"


def test_key_value_edge_cases_extra_separator_and_empty_value():
    kv_strict = click.KeyValue()
    assert kv_strict.convert("url=https://a.test?x=1", None, None) == (
        "url",
        "https://a.test?x=1",
    )

    kv_allow_empty = click.KeyValue(allow_empty_value=True)
    assert kv_allow_empty.convert("flag=", None, None) == ("flag", "")

    kv_colon = click.KeyValue(value_type=int, separator=":")
    assert kv_colon.convert("port:8080", None, None) == ("port", 8080)


def test_key_value_boundary_tuple_and_non_string_inputs():
    kv = click.KeyValue(value_type=int)
    assert kv.convert(("k", "42"), None, None) == ("k", 42)

    with pytest.raises(click.BadParameter):
        kv.convert((1, 2, 3), None, None)

    with pytest.raises(click.BadParameter):
        kv.convert(123, None, None)


@pytest.mark.parametrize(
    "raw_value",
    [
        "missing_separator",
        "=123",
        "empty_val=",
        "count=not_an_int",
    ],
)
def test_key_value_invalid_inputs_and_empty_separator_error(runner, raw_value):
    with pytest.raises(ValueError):
        click.KeyValue(separator="")

    @click.command()
    @click.option("--item", type=click.KeyValue(value_type=int))
    def cli(item):
        click.echo(repr(item))

    result = runner.invoke(cli, ["--item", raw_value])
    assert result.exit_code == 2


def test_key_value_exception_and_info_dict_introspection():
    kv = click.KeyValue(key_type=str, value_type=float, separator=":")
    param = click.Option(["--ratio"], type=kv)
    ctx = click.Context(click.Command("app", params=[param]))

    assert kv.get_metavar(param, ctx) == "KEY:VALUE"
    info = kv.to_info_dict()
    assert info["param_type"] == "KeyValue"
    assert info["separator"] == ":"
    assert info["allow_empty_value"] is False
    assert info["value_type"]["param_type"] == "Float"

    cmd_info = ctx.command.to_info_dict(ctx)
    assert cmd_info["params"][0]["type"]["param_type"] == "KeyValue"


def test_key_value_envvar_and_toplevel_export_compat(runner):
    assert hasattr(click, "KeyValue")

    @click.command()
    @click.argument("pair", envvar="CLICK_KV", type=click.KeyValue())
    def cli(pair):
        click.echo(f"{pair[0]}={pair[1]}")

    result = runner.invoke(cli, [], env={"CLICK_KV": "env=staging"})
    assert result.exit_code == 0
    assert result.output.strip() == "env=staging"
''',
    "click_cli_schema_export": '''"""Feature tests for Command.format_schema() CLI schema export."""

from __future__ import annotations

import json

import pytest

import click


def _build_sample_cli() -> click.Group:
    @click.group(help="Root CLI tool.")
    @click.option("--verbose", is_flag=True, help="Verbose output.")
    def cli(verbose):
        pass

    @cli.command(help="Deploy service.")
    @click.option("--env", default="dev", help="Target environment.")
    @click.option("--secret", hidden=True, default="x", help="Hidden flag.")
    @click.argument("target")
    def deploy(env, secret, target):
        pass

    @cli.command(hidden=True, help="Internal command.")
    def internal():
        pass

    return cli


def test_schema_export_json_happy_path():
    cli = _build_sample_cli()
    with click.Context(cli, info_name="app") as ctx:
        raw = cli.format_schema(ctx, format="json")

    data = json.loads(raw)
    assert data["name"] == "cli"
    assert data["help"] == "Root CLI tool."
    assert "deploy" in data["commands"]
    deploy_param_names = [p["name"] for p in data["commands"]["deploy"]["params"]]
    assert "env" in deploy_param_names
    assert "target" in deploy_param_names


def test_schema_export_markdown_nested_groups():
    cli = _build_sample_cli()
    with click.Context(cli, info_name="app") as ctx:
        md = cli.format_schema(ctx, format="markdown")

    assert "# `cli`" in md
    assert "## `deploy`" in md
    assert "| Parameter | Kind | Flags / Names | Type | Required | Default |" in md
    assert "`--env`" in md


def test_schema_export_hidden_filtering_and_include_hidden():
    cli = _build_sample_cli()
    with click.Context(cli, info_name="app") as ctx:
        default_data = json.loads(cli.format_schema(ctx, format="json"))
        full_data = json.loads(cli.format_schema(ctx, format="json", include_hidden=True))

    assert "internal" not in default_data["commands"]
    assert "internal" in full_data["commands"]
    deploy_default_params = {p["name"] for p in default_data["commands"]["deploy"]["params"]}
    deploy_full_params = {p["name"] for p in full_data["commands"]["deploy"]["params"]}
    assert "secret" not in deploy_default_params
    assert "secret" in deploy_full_params


def test_schema_export_edge_cases_unset_callable_empty_cmd():
    def _dynamic_default():
        return "dyn"

    @click.command(deprecated="Use new-cmd")
    @click.option("--dyn", default=_dynamic_default)
    @click.option("--unset-opt")
    def old_cmd(dyn, unset_opt):
        pass

    empty_cmd = click.Command("noop")

    with click.Context(old_cmd, info_name="old") as ctx:
        parsed = json.loads(old_cmd.format_schema(ctx, format="json"))
        md = old_cmd.format_schema(ctx, format="markdown")
    assert parsed["deprecated"] == "Use new-cmd"
    assert "Deprecated" in md

    with click.Context(empty_cmd, info_name="noop") as ctx2:
        empty_parsed = json.loads(empty_cmd.format_schema(ctx2, format="json"))
    assert empty_parsed["name"] == "noop"


def test_schema_export_invalid_format_raises_value_error():
    cli = click.Command("demo")
    with click.Context(cli, info_name="demo") as ctx:
        with pytest.raises(ValueError):
            cli.format_schema(ctx, format="yaml")


def test_schema_export_invalid_whitespace_format():
    cli = click.Command("demo")
    with click.Context(cli, info_name="demo") as ctx:
        with pytest.raises(ValueError):
            cli.format_schema(ctx, format="")


def test_schema_export_preserves_to_info_dict_and_determinism():
    cli = _build_sample_cli()
    with click.Context(cli, info_name="app") as ctx:
        before_info = cli.to_info_dict(ctx)
        json_a = cli.format_schema(ctx, format="json")
        json_b = cli.format_schema(ctx, format="json")
        md_a = cli.format_schema(ctx, format="markdown")
        md_b = cli.format_schema(ctx, format="markdown")
        after_info = cli.to_info_dict(ctx)

    assert json_a == json_b
    assert md_a == md_b
    assert before_info == after_info
''',
    "click_declarative_option_constraints": '''"""Feature tests for declarative conflicts_with and requires_params constraints."""

from __future__ import annotations

import pytest

import click


def _make_cli() -> click.Command:
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_csv"])
    @click.option("--csv", "as_csv", is_flag=True)
    @click.option("--host")
    @click.option("--port", type=int, requires_params=["host"])
    def cli(as_json, as_csv, host, port):
        click.echo(f"{as_json}:{as_csv}:{host}:{port}")

    return cli


def test_constraints_happy_path_single_and_paired_options(runner):
    cli = _make_cli()

    r1 = runner.invoke(cli, ["--json"])
    assert r1.exit_code == 0
    assert r1.output.strip() == "True:False:None:None"

    r2 = runner.invoke(cli, ["--host", "localhost", "--port", "8080"])
    assert r2.exit_code == 0
    assert r2.output.strip() == "False:False:localhost:8080"


def test_constraints_mutually_exclusive_raises_usage_error(runner):
    cli = _make_cli()
    result = runner.invoke(cli, ["--json", "--csv"])
    assert result.exit_code == 2
    assert "mutually exclusive" in result.output.lower()


def test_constraints_requires_params_missing_companion(runner):
    cli = _make_cli()
    result = runner.invoke(cli, ["--port", "8080"])
    assert result.exit_code == 2
    assert "--host" in result.output


def test_constraints_resilient_parsing_help_skips_validation(runner):
    cli = _make_cli()
    result = runner.invoke(cli, ["--json", "--csv", "--help"])
    assert result.exit_code == 0
    assert "Show this message and exit." in result.output

    with cli.make_context("cli", ["--json", "--csv"], resilient_parsing=True) as ctx:
        assert ctx.params["as_json"] is True
        assert ctx.params["as_csv"] is True


def test_constraints_boundary_defaults_not_false_positive(runner):
    @click.command()
    @click.option("--fast", is_flag=True, conflicts_with=["mode"])
    @click.option("--mode", default="standard")
    def cli(fast, mode):
        click.echo(f"{fast}:{mode}")

    result = runner.invoke(cli, ["--fast"])
    assert result.exit_code == 0
    assert result.output.strip() == "True:standard"


def test_constraints_edge_case_envvar_and_unknown_target_error(runner):
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["as_csv"])
    @click.option("--csv", "as_csv", is_flag=True, envvar="TEST_AS_CSV")
    def cli(as_json, as_csv):
        click.echo("ok")

    env_conflict = runner.invoke(cli, ["--json"], env={"TEST_AS_CSV": "1"})
    assert env_conflict.exit_code == 2

    @click.command()
    @click.option("--a", conflicts_with=["nonexistent"])
    def bad_cli(a):
        pass

    with pytest.raises(ValueError, match="unknown parameter"):
        bad_cli.make_context("bad", ["--a", "1"])


def test_constraints_boundary_self_reference_ignored(runner):
    @click.command()
    @click.option("--flag", is_flag=True, conflicts_with=["flag"], requires_params=["flag"])
    def cli(flag):
        click.echo(str(flag))

    result = runner.invoke(cli, ["--flag"])
    assert result.exit_code == 0
    assert result.output.strip() == "True"
''',
    "click_nushell_completion_backend": '''"""Feature tests for NushellCompletion backend in click.shell_completion."""

from __future__ import annotations

import pytest

import click
from click.shell_completion import CompletionItem
from click.shell_completion import get_completion_class


def _build_demo_cli() -> click.Group:
    @click.group()
    @click.option("--verbose", is_flag=True, help="Enable verbose\\tlogs\\nhere")
    def demo(verbose):
        pass

    @demo.command(help="Deploy app")
    def deploy():
        pass

    return demo


def test_nushell_registered_in_available_shells():
    cls = get_completion_class("nushell")
    assert cls is not None
    assert cls.name == "nushell"


def test_nushell_source_script_generation(runner):
    cli = _build_demo_cli()
    result = runner.invoke(cli, [], env={"_DEMO_COMPLETE": "nushell_source"})
    assert result.exit_code == 0
    assert "export extern" in result.output
    assert "_DEMO_COMPLETE" in result.output
    assert "nushell_complete" in result.output


def test_nushell_complete_subcommands_and_options(runner):
    cli = _build_demo_cli()

    r_sub = runner.invoke(
        cli,
        [],
        env={
            "_DEMO_COMPLETE": "nushell_complete",
            "COMP_WORDS": "demo de",
            "COMP_CWORD": "1",
        },
    )
    assert r_sub.exit_code == 0
    assert "plain\\tdeploy\\tDeploy app" in r_sub.output

    r_opt = runner.invoke(
        cli,
        [],
        env={
            "_DEMO_COMPLETE": "nushell_complete",
            "COMP_WORDS": "demo --v",
            "COMP_CWORD": "1",
        },
    )
    assert r_opt.exit_code == 0
    assert "--verbose" in r_opt.output


def test_nushell_edge_case_hyphenated_prog_and_multiline_help():
    from click.shell_completion import NushellComplete

    cli = _build_demo_cli()
    comp = NushellComplete(cli, {}, "my-app.cli", "_MY_APP_CLI_COMPLETE")
    script = comp.source()
    assert "my-app.cli" in script

    formatted = comp.format_completion(
        CompletionItem("--flag", help="Line1\\nLine2\\tTab")
    )
    assert formatted == "plain\\t--flag\\tLine1 Line2 Tab"


def test_nushell_boundary_missing_cword_index(runner):
    cli = _build_demo_cli()
    result = runner.invoke(
        cli,
        [],
        env={
            "_DEMO_COMPLETE": "nushell_complete",
            "COMP_WORDS": "demo",
            "COMP_CWORD": "1",
        },
    )
    assert result.exit_code == 0
    assert "deploy" in result.output


def test_nushell_invalid_instruction_exits_nonzero(runner):
    assert get_completion_class("nushell") is not None
    cli = _build_demo_cli()
    result = runner.invoke(cli, [], env={"_DEMO_COMPLETE": "nushell_invalid"})
    assert result.exit_code == 1


def test_nushell_exception_missing_comp_words(monkeypatch):
    from click.shell_completion import NushellComplete

    monkeypatch.delenv("COMP_WORDS", raising=False)
    monkeypatch.delenv("COMP_CWORD", raising=False)
    comp = NushellComplete(_build_demo_cli(), {}, "demo", "_DEMO_COMPLETE")
    with pytest.raises(KeyError):
        comp.get_completion_args()


def test_nushell_preserves_existing_shells_compat():
    for shell in ("bash", "zsh", "fish", "powershell", "nushell"):
        assert get_completion_class(shell) is not None
''',
    "click_runner_result_telemetry": '''"""Feature tests for CliRunner Result telemetry and structured output helpers."""

from __future__ import annotations

import json

import pytest

import click
from click.testing import Result


def test_runner_result_duration_seconds_happy_path(runner):
    @click.command()
    def cli():
        click.echo("ok")

    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert isinstance(result.duration_seconds, float)
    assert result.duration_seconds >= 0.0


def test_runner_result_stdout_and_stderr_lines(runner):
    @click.command()
    def cli():
        click.echo("line1")
        click.echo("line2")
        click.echo("err1", err=True)
        click.echo("err2", err=True)

    result = runner.invoke(cli)
    assert result.exit_code == 0
    assert result.stdout_lines == ["line1", "line2"]
    assert result.stderr_lines == ["err1", "err2"]


def test_runner_result_json_parsing_happy_and_invalid(runner):
    @click.command()
    @click.option("--bad", is_flag=True)
    def cli(bad):
        if bad:
            click.echo("not-json")
        else:
            click.echo(json.dumps({"status": "ok", "count": 3}))

    ok_res = runner.invoke(cli)
    assert ok_res.json() == {"status": "ok", "count": 3}

    bad_res = runner.invoke(cli, ["--bad"])
    with pytest.raises(ValueError, match="Failed to decode Result.stdout as JSON"):
        bad_res.json()


def test_runner_result_to_dict_integration(runner):
    @click.command()
    def cli():
        click.echo("hello")

    result = runner.invoke(cli)
    summary = result.to_dict()
    assert summary["exit_code"] == 0
    assert summary["stdout"] == "hello\\n"
    assert summary["stderr"] == ""
    assert summary["has_exception"] is False
    assert summary["exception_type"] is None
    assert isinstance(summary["duration_seconds"], float)
    json.dumps(summary)


def test_runner_result_exception_and_system_exit_telemetry(runner):
    @click.command()
    @click.option("--boom", is_flag=True)
    def cli(boom):
        if boom:
            raise RuntimeError("boom")
        raise SystemExit(3)

    r_exit = runner.invoke(cli)
    assert r_exit.exit_code == 3
    assert r_exit.duration_seconds >= 0.0
    assert r_exit.to_dict()["has_exception"] is True

    r_err = runner.invoke(cli, ["--boom"])
    assert r_err.exit_code == 1
    assert r_err.duration_seconds >= 0.0
    assert r_err.to_dict()["exception_type"] == "RuntimeError"


def test_runner_result_crlf_edge_case(runner):
    manual = Result(runner, b"r1\\r\\nr2\\r\\n", b"e1\\r\\n", b"r1\\r\\nr2\\r\\n", None, 0, None)
    assert manual.stdout_lines == ["r1", "r2"]
    assert manual.stderr_lines == ["e1"]


def test_runner_result_boundary_empty_output(runner):
    @click.command()
    def cli():
        pass

    result = runner.invoke(cli)
    assert result.stdout_lines == []
    assert result.stderr_lines == []
    with pytest.raises(ValueError):
        result.json()


def test_runner_result_backward_compatible_positional_init(runner):
    manual = Result(runner, b"a\\nb\\n", b"", b"a\\nb\\n", None, 0, None)
    assert manual.duration_seconds == 0.0
    assert manual.stdout_lines == ["a", "b"]
    assert manual.stderr_lines == []
''',
}


def extract_pytest_node_ids(test_source: str, test_filename: str = "test_feature.py") -> list[str]:
    """Parse test_feature.py via AST to extract deterministic pytest node IDs."""
    tree = ast.parse(test_source, filename=test_filename)
    node_ids: list[str] = []
    for stmt in tree.body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)) and stmt.name.startswith("test_"):
            node_ids.append(f"{test_filename}::{stmt.name}")
    return node_ids


def generate_feature_tests_for_task(
    task: FeatureTaskSpec,
    regression_test_files: list[str],
    output_task_dir: Path,
) -> tuple[Path, FailToPassManifest, PassToPassManifest, str]:
    """Write test_feature.py and build Harbor-compatible fail_to_pass/pass_to_pass manifests."""
    if task.task_id not in _FEATURE_TEST_TEMPLATES:
        raise KeyError(f"No feature test template registered for {task.task_id!r}")

    output_task_dir.mkdir(parents=True, exist_ok=True)
    test_code = _FEATURE_TEST_TEMPLATES[task.task_id].replace("\r\n", "\n")
    if not test_code.endswith("\n"):
        test_code += "\n"

    # Syntax-verify generated code before saving
    ast.parse(test_code, filename="test_feature.py")

    test_file_path = output_task_dir / "test_feature.py"
    with test_file_path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write(test_code)

    node_ids = extract_pytest_node_ids(test_code, "test_feature.py")
    if not node_ids:
        raise ValueError(f"Generated empty test suite for {task.task_id}")

    f2p = FailToPassManifest(
        task_id=task.task_id,
        base_commit=task.base_commit,
        test_file="test_feature.py",
        test_node_ids=node_ids,
    )
    p2p = PassToPassManifest(
        task_id=task.task_id,
        base_commit=task.base_commit,
        test_files=sorted(regression_test_files),
    )
    return test_file_path, f2p, p2p, "deterministic_template"
