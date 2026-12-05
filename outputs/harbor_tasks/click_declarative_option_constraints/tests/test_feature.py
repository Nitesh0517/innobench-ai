"""Feature tests for declarative conflicts_with and requires_params constraints."""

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
