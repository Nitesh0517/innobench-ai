"""Feature tests for NushellCompletion backend in click.shell_completion."""

from __future__ import annotations

import pytest

import click
from click.shell_completion import CompletionItem
from click.shell_completion import get_completion_class


def _build_demo_cli() -> click.Group:
    @click.group()
    @click.option("--verbose", is_flag=True, help="Enable verbose\tlogs\nhere")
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
    assert "plain\tdeploy\tDeploy app" in r_sub.output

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
        CompletionItem("--flag", help="Line1\nLine2\tTab")
    )
    assert formatted == "plain\t--flag\tLine1 Line2 Tab"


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
