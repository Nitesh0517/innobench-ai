"""Module 4: Reference Implementation Generator (LLM-backed or explicit manual fixture)."""

from __future__ import annotations

import logging
from pathlib import Path

from pydantic import BaseModel
from pydantic import Field

from benchmark_pipeline.ref_implementer.models import FileEditOperation
from benchmark_pipeline.ref_implementer.models import ImplementationPlan
from benchmark_pipeline.ref_implementer.models import ReferenceImplementationSpec
from benchmark_pipeline.ref_implementer.models import SourceContextBundle
from benchmark_pipeline.task_generator.llm_provider import LLMProvider
from benchmark_pipeline.task_generator.llm_provider import create_live_provider
from benchmark_pipeline.task_generator.llm_provider import detect_available_providers
from benchmark_pipeline.task_generator.models import FeatureTaskSpec

logger = logging.getLogger(__name__)


class _LLMFileEditsPayload(BaseModel):
    """Structured JSON schema expected when generating edits via a live LLM."""

    edits: list[FileEditOperation] = Field(min_length=1)


# Explicitly authored, repository-compatible reference implementations used when
# no external LLM API key is configured. Never labeled as AI-generated.
_MANUAL_REFERENCE_EDITS: dict[str, list[FileEditOperation]] = {
    "click_key_value_param_type": [
        FileEditOperation(
            relative_path="src/click/types.py",
            action="modify",
            description="Add KeyValue(ParamType) supporting typed key/value pairs and custom separators.",
            search_block="""        return tuple(
            ty(x, param, ctx) for ty, x in zip(self.types, value, strict=False)
        )


def _guess_type(""",
            replace_block="""        return tuple(
            ty(x, param, ctx) for ty, x in zip(self.types, value, strict=False)
        )


class KeyValue(ParamType):
    \"\"\"A parameter type that parses delimited ``key=value`` pairs into a
    2-tuple ``(key, value)`` with optional type conversion on each side.

    :param key_type: Type for the key portion (defaults to :data:`STRING`).
    :param value_type: Type for the value portion (defaults to :data:`STRING`).
    :param separator: Delimiter separating key and value (defaults to ``"="``).
    :param allow_empty_value: Whether an empty value after ``separator`` is valid.
    \"\"\"

    name = "key_value"

    def __init__(
        self,
        key_type: type[t.Any] | ParamType[t.Any] | None = None,
        value_type: type[t.Any] | ParamType[t.Any] | None = None,
        separator: str = "=",
        allow_empty_value: bool = False,
    ) -> None:
        if not separator:
            raise ValueError("'separator' must be a non-empty string.")
        self.key_type: ParamType[t.Any] = convert_type(key_type)
        self.value_type: ParamType[t.Any] = convert_type(value_type)
        self.separator = separator
        self.allow_empty_value = allow_empty_value

    def to_info_dict(self) -> dict[str, t.Any]:
        info_dict = super().to_info_dict()
        info_dict["key_type"] = self.key_type.to_info_dict()
        info_dict["value_type"] = self.value_type.to_info_dict()
        info_dict["separator"] = self.separator
        info_dict["allow_empty_value"] = self.allow_empty_value
        return info_dict

    def get_metavar(self, param: Parameter, ctx: Context) -> str:
        return f"KEY{self.separator}VALUE"

    def convert(
        self, value: t.Any, param: Parameter | None, ctx: Context | None
    ) -> tuple[t.Any, t.Any]:
        if isinstance(value, tuple):
            if len(value) != 2:
                self.fail(
                    _("Expected a 2-tuple of (key, value), got length {length}.").format(
                        length=len(value)
                    ),
                    param=param,
                    ctx=ctx,
                )
            return (
                self.key_type.convert(value[0], param, ctx),
                self.value_type.convert(value[1], param, ctx),
            )

        if not isinstance(value, str):
            self.fail(
                _("{value!r} is not a valid key{sep}value pair.").format(
                    value=value, sep=self.separator
                ),
                param=param,
                ctx=ctx,
            )

        if self.separator not in value:
            self.fail(
                _(
                    "{value!r} is missing required separator {sep!r}."
                ).format(value=value, sep=self.separator),
                param=param,
                ctx=ctx,
            )

        raw_key, raw_val = value.split(self.separator, 1)
        if not raw_key:
            self.fail(
                _("Key in {value!r} cannot be empty.").format(value=value),
                param=param,
                ctx=ctx,
            )

        if not raw_val and not self.allow_empty_value:
            self.fail(
                _("Value for key {key!r} cannot be empty.").format(key=raw_key),
                param=param,
                ctx=ctx,
            )

        converted_key = self.key_type.convert(raw_key, param, ctx)
        converted_val = self.value_type.convert(raw_val, param, ctx)
        return (converted_key, converted_val)

    def __repr__(self) -> str:
        return (
            f"KeyValue({self.key_type!r}, {self.value_type!r}, "
            f"separator={self.separator!r})"
        )


def _guess_type(""",
        ),
        FileEditOperation(
            relative_path="src/click/__init__.py",
            action="modify",
            description="Export KeyValue from top-level click package.",
            search_block="""from .types import IntRange as IntRange
from .types import ParamType as ParamType""",
            replace_block="""from .types import IntRange as IntRange
from .types import KeyValue as KeyValue
from .types import ParamType as ParamType""",
        ),
    ],
    "click_cli_schema_export": [
        FileEditOperation(
            relative_path="src/click/formatting.py",
            action="modify",
            description="Add deterministic Markdown CLI schema rendering helper.",
            search_block="""    rv.sort(key=lambda x: x[0])
    return ", ".join(x[1] for x in rv), any_prefix_is_slash""",
            replace_block="""    rv.sort(key=lambda x: x[0])
    return ", ".join(x[1] for x in rv), any_prefix_is_slash


def render_schema_markdown(schema: dict[str, t.Any], level: int = 1) -> str:
    \"\"\"Render a normalized command schema dictionary into deterministic Markdown.

    :param schema: Normalized schema dictionary produced by ``Command.format_schema``.
    :param level: Starting Markdown heading level.
    \"\"\"
    heading_prefix = "#" * min(max(level, 1), 6)
    name = schema.get("name") or "cli"
    lines: list[str] = [f"{heading_prefix} `{name}`", ""]

    if schema.get("deprecated"):
        dep_note = (
            schema["deprecated"]
            if isinstance(schema["deprecated"], str)
            else "This command is deprecated."
        )
        lines.append(f"> **Deprecated**: {dep_note}")
        lines.append("")

    help_text = schema.get("help")
    if help_text:
        lines.append(str(help_text))
        lines.append("")

    params = schema.get("params", [])
    if params:
        lines.extend(
            [
                "| Parameter | Kind | Flags / Names | Type | Required | Default |",
                "| --- | --- | --- | --- | --- | --- |",
            ]
        )
        for param in params:
            opts = ", ".join(f"`{o}`" for o in param.get("opts", [])) or "-"
            ptype = param.get("type", {})
            type_label = ptype.get("name") or ptype.get("param_type") or "text"
            default_val = param.get("default")
            default_str = "`None`" if default_val is None else f"`{default_val}`"
            lines.append(
                f"| `{param.get('name', '')}` | `{param.get('param_type_name', '')}` | "
                f"{opts} | `{type_label}` | `{bool(param.get('required', False))}` | {default_str} |"
            )
        lines.append("")

    commands = schema.get("commands", {})
    if isinstance(commands, dict) and commands:
        for sub_name in sorted(commands):
            lines.append(render_schema_markdown(commands[sub_name], level=level + 1).rstrip())
            lines.append("")

    return "\\n".join(lines).rstrip() + "\\n"
""",
        ),
        FileEditOperation(
            relative_path="src/click/formatting.py",
            action="modify",
            description="Ensure typing import is available in click/formatting.py for type annotations.",
            search_block="""import collections.abc as cabc
from contextlib import contextmanager""",
            replace_block="""import collections.abc as cabc
import typing as t
from contextlib import contextmanager""",
        ),
        FileEditOperation(
            relative_path="src/click/core.py",
            action="modify",
            description="Add _normalize_schema_value and Command.format_schema() without altering to_info_dict().",
            search_block="""    def to_info_dict(self, ctx: Context) -> dict[str, t.Any]:
        return {
            "name": self.name,
            "params": [param.to_info_dict() for param in self.get_params(ctx)],
            "help": self.help,
            "epilog": self.epilog,
            "short_help": self.short_help,
            "hidden": self.hidden,
            "deprecated": self.deprecated,
        }""",
            replace_block="""    def to_info_dict(self, ctx: Context) -> dict[str, t.Any]:
        return {
            "name": self.name,
            "params": [param.to_info_dict() for param in self.get_params(ctx)],
            "help": self.help,
            "epilog": self.epilog,
            "short_help": self.short_help,
            "hidden": self.hidden,
            "deprecated": self.deprecated,
        }

    def format_schema(
        self,
        ctx: Context,
        format: t.Literal["json", "markdown"] = "json",
        *,
        indent: int = 2,
        include_hidden: bool = False,
    ) -> str:
        \"\"\"Export the command structure as deterministic JSON or Markdown schema.

        :param ctx: Invocation context used to inspect parameters and subcommands.
        :param format: Output format (``"json"`` or ``"markdown"``).
        :param indent: JSON indentation width when ``format="json"``.
        :param include_hidden: Whether hidden parameters and subcommands are included.
        \"\"\"
        raw_info = self.to_info_dict(ctx)
        normalized = _normalize_schema_value(raw_info)
        if not include_hidden:
            normalized = _filter_hidden_schema(normalized)

        fmt = format.lower()
        if fmt == "json":
            import json

            return json.dumps(normalized, indent=indent, sort_keys=True) + "\\n"
        if fmt == "markdown":
            from .formatting import render_schema_markdown

            return render_schema_markdown(normalized)
        raise ValueError(f"Unsupported schema format: {format!r}. Use 'json' or 'markdown'.")""",
        ),
        FileEditOperation(
            relative_path="src/click/core.py",
            action="modify",
            description="Add module-level schema normalization helpers in click/core.py.",
            search_block="""def _format_deprecated_suffix(deprecated: bool | str) -> str:""",
            replace_block="""def _normalize_schema_value(value: t.Any) -> t.Any:
    \"\"\"Convert command info-dict values into JSON-safe deterministic primitives.\"\"\"
    if value is UNSET:
        return None
    if value is None or isinstance(value, (bool, int, float, str)):
        return value
    if isinstance(value, dict):
        return {
            str(k): _normalize_schema_value(v)
            for k, v in sorted(value.items(), key=lambda item: str(item[0]))
        }
    if isinstance(value, (list, tuple)):
        return [_normalize_schema_value(item) for item in value]
    if callable(value):
        return getattr(value, "__name__", repr(value))
    return str(value)


def _filter_hidden_schema(schema: dict[str, t.Any]) -> dict[str, t.Any]:
    \"\"\"Recursively drop hidden parameters and hidden subcommands from a schema dict.\"\"\"
    filtered = dict(schema)
    params = filtered.get("params")
    if isinstance(params, list):
        filtered["params"] = [p for p in params if not p.get("hidden", False)]
    commands = filtered.get("commands")
    if isinstance(commands, dict):
        filtered["commands"] = {
            name: _filter_hidden_schema(sub)
            for name, sub in commands.items()
            if not sub.get("hidden", False)
        }
    return filtered


def _format_deprecated_suffix(deprecated: bool | str) -> str:""",
        ),
    ],
    "click_declarative_option_constraints": [
        FileEditOperation(
            relative_path="src/click/core.py",
            action="modify",
            description="Validate declarative parameter constraints in Command.parse_args().",
            search_block="""        ctx.args = args
        ctx._opt_prefixes.update(parser._opt_prefixes)
        return args""",
            replace_block="""        if not ctx.resilient_parsing:
            self._validate_param_constraints(ctx)

        ctx.args = args
        ctx._opt_prefixes.update(parser._opt_prefixes)
        return args

    def _validate_param_constraints(self, ctx: Context) -> None:
        \"\"\"Evaluate declarative conflicts_with and requires_params option rules.\"\"\"
        params = self.get_params(ctx)
        by_name: dict[str, Parameter] = {
            param.name: param for param in params if param.name is not None
        }

        def _is_active(param_name: str) -> bool:
            source = ctx.get_parameter_source(param_name)
            return source not in (None, ParameterSource.DEFAULT)

        def _display_name(param: Parameter) -> str:
            if param.opts:
                return f"'{'/'.join(param.opts)}'"
            return f"'{param.human_readable_name}'"

        for param in params:
            if param.name is None:
                continue
            if not (param.conflicts_with or param.requires_params):
                continue

            for target in (*param.conflicts_with, *param.requires_params):
                if target not in by_name:
                    raise ValueError(
                        f"Constraint on parameter {param.name!r} references unknown "
                        f"parameter {target!r}."
                    )

            if not _is_active(param.name):
                continue

            for conflict_name in param.conflicts_with:
                if conflict_name == param.name:
                    continue
                if _is_active(conflict_name):
                    other = by_name[conflict_name]
                    raise UsageError(
                        f"Illegal usage: {_display_name(param)} is mutually exclusive with "
                        f"{_display_name(other)}.",
                        ctx=ctx,
                    )

            for req_name in param.requires_params:
                if req_name == param.name:
                    continue
                if not _is_active(req_name):
                    other = by_name[req_name]
                    raise UsageError(
                        f"Illegal usage: {_display_name(param)} requires "
                        f"{_display_name(other)}.",
                        ctx=ctx,
                    )""",
        ),
        FileEditOperation(
            relative_path="src/click/core.py",
            action="modify",
            description="Add conflicts_with and requires_params attributes on Parameter.__init__.",
            search_block="""    deprecated: bool | str
    help: str | None

    def __init__(
        self,
        param_decls: cabc.Sequence[str] | None = None,""",
            replace_block="""    deprecated: bool | str
    help: str | None
    conflicts_with: tuple[str, ...]
    requires_params: tuple[str, ...]

    def __init__(
        self,
        param_decls: cabc.Sequence[str] | None = None,""",
        ),
        FileEditOperation(
            relative_path="src/click/core.py",
            action="modify",
            description="Accept and store conflicts_with and requires_params in Parameter.__init__.",
            search_block="""        deprecated: bool | str = False,
        help: str | None = None,
    ) -> None:""",
            replace_block="""        deprecated: bool | str = False,
        help: str | None = None,
        conflicts_with: cabc.Sequence[str] | None = None,
        requires_params: cabc.Sequence[str] | None = None,
    ) -> None:""",
        ),
        FileEditOperation(
            relative_path="src/click/core.py",
            action="modify",
            description="Assign self.conflicts_with and self.requires_params on Parameter.",
            search_block="""        self._custom_shell_complete = shell_complete
        self.deprecated = deprecated""",
            replace_block="""        self._custom_shell_complete = shell_complete
        self.deprecated = deprecated
        self.conflicts_with = tuple(conflicts_with) if conflicts_with else ()
        self.requires_params = tuple(requires_params) if requires_params else ()""",
        ),
    ],
    "click_nushell_completion_backend": [
        FileEditOperation(
            relative_path="src/click/shell_completion.py",
            action="modify",
            description="Add _SOURCE_NUSHELL completion template.",
            search_block="""class _SourceVarsDict(t.TypedDict):""",
            replace_block="""_SOURCE_NUSHELL = \"\"\"\\
def "%(complete_func)s" [spans: list<string>] {
    let words = ($spans | str join " ")
    let cword = (($spans | length) - 1)
    let raw = (
        with-env {
            %(complete_var)s: "nushell_complete"
            COMP_WORDS: $words
            COMP_CWORD: ($cword | into string)
        } {
            ^%(prog_name)s | complete | get stdout
        }
    )
    $raw
    | lines
    | where {|line| ($line | is-not-empty) }
    | each {|line|
        let parts = ($line | split row "\\t")
        {
            value: ($parts | get 1? | default "")
            description: ($parts | get 2? | default "")
        }
    }
}

export extern "%(prog_name)s" [
    ...args: string@"%(complete_func)s"
]
\"\"\"


class _SourceVarsDict(t.TypedDict):""",
        ),
        FileEditOperation(
            relative_path="src/click/shell_completion.py",
            action="modify",
            description="Add NushellComplete subclass, register 'nushell', and add typing overload.",
            search_block="""_available_shells: t.Final[dict[str, type[ShellComplete]]] = {
    "bash": BashComplete,
    "fish": FishComplete,
    "powershell": PowerShellComplete,
    "zsh": ZshComplete,
}""",
            replace_block="""class NushellComplete(ShellComplete):
    \"\"\"Shell completion for Nushell.\"\"\"

    name: t.ClassVar[str] = "nushell"
    source_template: t.ClassVar[str] = _SOURCE_NUSHELL

    def get_completion_args(self) -> tuple[list[str], str]:
        cwords = split_arg_string(os.environ["COMP_WORDS"])
        cword = int(os.environ["COMP_CWORD"])
        args = cwords[1:cword]

        try:
            incomplete = cwords[cword]
        except IndexError:
            incomplete = ""

        return args, incomplete

    def format_completion(self, item: CompletionItem[str]) -> str:
        help_ = (item.help or "").replace("\\r", " ").replace("\\n", " ").replace("\\t", " ")
        return f"{item.type}\\t{item.value}\\t{help_}"


_available_shells: t.Final[dict[str, type[ShellComplete]]] = {
    "bash": BashComplete,
    "fish": FishComplete,
    "nushell": NushellComplete,
    "powershell": PowerShellComplete,
    "zsh": ZshComplete,
}""",
        ),
        FileEditOperation(
            relative_path="src/click/shell_completion.py",
            action="modify",
            description="Add get_completion_class('nushell') overload.",
            search_block="""@t.overload
def get_completion_class(shell: t.Literal["zsh"]) -> type[ZshComplete]: ...""",
            replace_block="""@t.overload
def get_completion_class(shell: t.Literal["nushell"]) -> type[NushellComplete]: ...
@t.overload
def get_completion_class(shell: t.Literal["zsh"]) -> type[ZshComplete]: ...""",
        ),
    ],
    "click_runner_result_telemetry": [
        FileEditOperation(
            relative_path="src/click/testing.py",
            action="modify",
            description="Import time in click/testing.py for monotonic duration measurement.",
            search_block="""import tempfile
import typing as t""",
            replace_block="""import tempfile
import time
import typing as t""",
        ),
        FileEditOperation(
            relative_path="src/click/testing.py",
            action="modify",
            description="Extend Result with duration_seconds, stdout_lines, stderr_lines, json(), and to_dict().",
            search_block="""    exit_code: int
    exception: BaseException | None
    exc_info: ExceptionInfo | None

    def __init__(
        self,
        runner: CliRunner,
        stdout_bytes: bytes,
        stderr_bytes: bytes,
        output_bytes: bytes,
        return_value: t.Any,
        exit_code: int,
        exception: BaseException | None,
        exc_info: ExceptionInfo | None = None,
    ) -> None:
        self.runner = runner
        self.stdout_bytes = stdout_bytes
        self.stderr_bytes = stderr_bytes
        self.output_bytes = output_bytes
        self.return_value = return_value
        self.exit_code = exit_code
        self.exception = exception
        self.exc_info = exc_info""",
            replace_block="""    exit_code: int
    exception: BaseException | None
    exc_info: ExceptionInfo | None
    duration_seconds: float

    def __init__(
        self,
        runner: CliRunner,
        stdout_bytes: bytes,
        stderr_bytes: bytes,
        output_bytes: bytes,
        return_value: t.Any,
        exit_code: int,
        exception: BaseException | None,
        exc_info: ExceptionInfo | None = None,
        duration_seconds: float = 0.0,
    ) -> None:
        self.runner = runner
        self.stdout_bytes = stdout_bytes
        self.stderr_bytes = stderr_bytes
        self.output_bytes = output_bytes
        self.return_value = return_value
        self.exit_code = exit_code
        self.exception = exception
        self.exc_info = exc_info
        self.duration_seconds = duration_seconds""",
        ),
        FileEditOperation(
            relative_path="src/click/testing.py",
            action="modify",
            description="Add stdout_lines, stderr_lines, json(), and to_dict() helpers on Result.",
            search_block="""    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
""",
            replace_block="""    @property
    def stdout_lines(self) -> list[str]:
        \"\"\"Standard output split into lines without line endings.\"\"\"
        return self.stdout.splitlines()

    @property
    def stderr_lines(self) -> list[str]:
        \"\"\"Standard error split into lines without line endings.\"\"\"
        return self.stderr.splitlines()

    def json(self, **kwargs: t.Any) -> t.Any:
        \"\"\"Parse :attr:`stdout` as JSON and return the decoded object.\"\"\"
        import json

        try:
            return json.loads(self.stdout, **kwargs)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Failed to decode Result.stdout as JSON (exit_code={self.exit_code}): {exc}"
            ) from exc

    def to_dict(self) -> dict[str, t.Any]:
        \"\"\"Return a JSON-serializable diagnostic summary of the invocation.\"\"\"
        return {
            "exit_code": self.exit_code,
            "duration_seconds": self.duration_seconds,
            "stdout": self.stdout,
            "stderr": self.stderr,
            "has_exception": self.exception is not None,
            "exception_type": type(self.exception).__name__ if self.exception else None,
        }

    def __repr__(self) -> str:
        exc_str = repr(self.exception) if self.exception else "okay"
        return f"<{type(self).__name__} {exc_str}>"
""",
        ),
        FileEditOperation(
            relative_path="src/click/testing.py",
            action="modify",
            description="Measure invocation duration in CliRunner.invoke() using perf_counter.",
            search_block="""            try:
                return_value = cli.main(args=args or (), prog_name=prog_name, **extra)
            except SystemExit as e:""",
            replace_block="""            started_at = time.perf_counter()
            duration_seconds = 0.0
            try:
                return_value = cli.main(args=args or (), prog_name=prog_name, **extra)
            except SystemExit as e:""",
        ),
        FileEditOperation(
            relative_path="src/click/testing.py",
            action="modify",
            description="Record duration_seconds in finally block and pass it to Result.",
            search_block="""            finally:
                sys.stdout.flush()
                sys.stderr.flush()

                # Stop fd capture and merge the captured bytes into
                # the stdout/stderr BytesIO streams. BytesIOCopy mirrors
                # those writes into outstreams[2] automatically.
                if cap_out is not None and cap_err is not None:
                    fd_out = cap_out.stop()
                    fd_err = cap_err.stop()
                    if fd_out:
                        outstreams[0].write(fd_out)
                    if fd_err:
                        outstreams[1].write(fd_err)

                stdout = outstreams[0].getvalue()
                stderr = outstreams[1].getvalue()
                output = outstreams[2].getvalue()

        return Result(
            runner=self,
            stdout_bytes=stdout,
            stderr_bytes=stderr,
            output_bytes=output,
            return_value=return_value,
            exit_code=exit_code,
            exception=exception,
            exc_info=exc_info,  # type: ignore
        )""",
            replace_block="""            finally:
                duration_seconds = max(0.0, time.perf_counter() - started_at)
                sys.stdout.flush()
                sys.stderr.flush()

                # Stop fd capture and merge the captured bytes into
                # the stdout/stderr BytesIO streams. BytesIOCopy mirrors
                # those writes into outstreams[2] automatically.
                if cap_out is not None and cap_err is not None:
                    fd_out = cap_out.stop()
                    fd_err = cap_err.stop()
                    if fd_out:
                        outstreams[0].write(fd_out)
                    if fd_err:
                        outstreams[1].write(fd_err)

                stdout = outstreams[0].getvalue()
                stderr = outstreams[1].getvalue()
                output = outstreams[2].getvalue()

        return Result(
            runner=self,
            stdout_bytes=stdout,
            stderr_bytes=stderr,
            output_bytes=output,
            return_value=return_value,
            exit_code=exit_code,
            exception=exception,
            exc_info=exc_info,  # type: ignore
            duration_seconds=duration_seconds,
        )""",
        ),
    ],
}


def _build_llm_prompt(
    task: FeatureTaskSpec,
    plan: ImplementationPlan,
    context: SourceContextBundle,
    repo_root: Path,
) -> str:
    """Construct a source-grounded prompt for LLM reference implementation generation."""
    snippets: list[str] = []
    for rel_path in plan.files_to_modify:
        text = (repo_root / rel_path).read_text(encoding="utf-8")
        snippets.append(f"### `{rel_path}` ({len(text.splitlines())} lines)\n```python\n{text[:6000]}\n```")

    return (
        f"Generate exact search-and-replace FileEditOperation entries as JSON for task `{task.task_id}` "
        f"at commit `{task.base_commit}`.\n"
        f"Requirements: {task.functional_requirements}\n"
        f"Plan files: {plan.files_to_modify}\n"
        f"Constraints: {context.compatibility_constraints}\n\n"
        + "\n\n".join(snippets)
    )


def generate_reference_implementation(
    task: FeatureTaskSpec,
    plan: ImplementationPlan,
    context: SourceContextBundle,
    repo_root: Path,
    provider_name: str = "auto",
    model: str | None = None,
    custom_provider: LLMProvider | None = None,
) -> ReferenceImplementationSpec:
    """Generate reference FileEditOperation edits via live LLM or explicit manual fixture."""
    if not plan.scope_valid:
        raise ValueError(
            f"Refusing to generate implementation for rejected plan {task.task_id}: "
            f"{plan.scope_rejection_reason}"
        )

    selected_provider: LLMProvider | None = custom_provider
    if selected_provider is None and provider_name != "fixture":
        if provider_name == "auto":
            avail = detect_available_providers()
            if avail.gemini:
                selected_provider = create_live_provider("gemini", model=model)
            elif avail.openai:
                selected_provider = create_live_provider("openai", model=model)
            elif avail.anthropic:
                selected_provider = create_live_provider("anthropic", model=model)
        else:
            selected_provider = create_live_provider(provider_name, model=model)

    if selected_provider is not None:
        prompt = _build_llm_prompt(task, plan, context, repo_root)
        payload, meta = selected_provider.generate_structured(prompt, _LLMFileEditsPayload)
        return ReferenceImplementationSpec(
            task_id=task.task_id,
            base_commit=task.base_commit,
            generation_mode="live_llm",
            is_ai_generated=True,
            provider_name=meta.provider,
            model_name=meta.model,
            edits=payload.edits,
        )

    if task.task_id not in _MANUAL_REFERENCE_EDITS:
        raise KeyError(
            f"No live LLM API key available and no manual fixture registered for {task.task_id!r}."
        )

    logger.warning(
        "No live LLM API key available for %s; using explicitly labeled manually authored reference fixture.",
        task.task_id,
    )
    return ReferenceImplementationSpec(
        task_id=task.task_id,
        base_commit=task.base_commit,
        generation_mode="manually_authored_fixture",
        is_ai_generated=False,
        provider_name="manual_fixture",
        model_name="click-8.5.1-manual-reference-v1",
        edits=_MANUAL_REFERENCE_EDITS[task.task_id],
    )
