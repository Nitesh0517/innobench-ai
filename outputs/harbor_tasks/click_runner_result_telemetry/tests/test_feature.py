"""Feature tests for CliRunner Result telemetry and structured output helpers."""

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
    assert summary["stdout"] == "hello\n"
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
    manual = Result(runner, b"r1\r\nr2\r\n", b"e1\r\n", b"r1\r\nr2\r\n", None, 0, None)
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
    manual = Result(runner, b"a\nb\n", b"", b"a\nb\n", None, 0, None)
    assert manual.duration_seconds == 0.0
    assert manual.stdout_lines == ["a", "b"]
    assert manual.stderr_lines == []
