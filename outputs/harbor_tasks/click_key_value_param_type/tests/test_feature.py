"""Feature tests for click.KeyValue structured parameter type."""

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
