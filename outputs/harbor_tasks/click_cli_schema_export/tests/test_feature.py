"""Feature tests for Command.format_schema() CLI schema export."""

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
