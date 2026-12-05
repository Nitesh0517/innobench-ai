# Feature-Development Task Generation Prompt for `pallets/click`

## Target Baseline
- **Repository**: `pallets/click` (https://github.com/pallets/click.git)
- **Pinned Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Layout**: `src-layout` | **Python**: `>=3.10`
- **Runtime Dependencies**: None (Python stdlib only)

## Important Modules & Public Surfaces
- `click._compat` (`src/click/_compat.py`, 590 lines, imported_by=9): classes=[], functions=['is_ascii_encoding', 'get_best_encoding', 'get_binary_stdin', 'get_binary_stdout', 'get_binary_stderr', 'get_text_stdin'], tests=8
- `click.core` (`src/click/core.py`, 3825 lines, imported_by=8): classes=['ParameterSource', 'Context', 'Command', 'Group', 'CommandCollection', 'Parameter'], functions=['batch', 'augment_usage_errors', 'iter_params_for_processing'], tests=5
- `click.utils` (`src/click/utils.py`, 676 lines, imported_by=8): classes=[], functions=['make_str', 'echo', 'open_file', 'format_filename', 'get_app_dir'], tests=16
- `click.exceptions` (`src/click/exceptions.py`, 378 lines, imported_by=7): classes=['ClickException', 'UsageError', 'BadParameter', 'MissingParameter', 'NoSuchOption', 'NoSuchCommand'], functions=[], tests=4
- `click.globals` (`src/click/globals.py`, 67 lines, imported_by=6): classes=[], functions=['get_current_context', 'get_current_context', 'get_current_context', 'push_context', 'pop_context', 'resolve_color_default'], tests=0
- `click.shell_completion` (`src/click/shell_completion.py`, 796 lines, imported_by=3): classes=['CompletionItem', 'ShellComplete', 'BashComplete', 'ZshComplete', 'FishComplete', 'PowerShellComplete'], functions=['shell_complete', 'add_completion_class', 'get_completion_class', 'get_completion_class', 'get_completion_class', 'get_completion_class'], tests=3
- `click.parser` (`src/click/parser.py`, 533 lines, imported_by=3): classes=[], functions=[], tests=2
- `click.types` (`src/click/types.py`, 1437 lines, imported_by=2): classes=['ParamTypeInfoDict', 'ParamType', 'CompositeParamType', 'FuncParamType', 'UnprocessedParamType', 'StringParamType'], functions=['convert_type', 'convert_type', 'convert_type', 'convert_type'], tests=11
- `click.termui` (`src/click/termui.py`, 1024 lines, imported_by=2): classes=[], functions=['hidden_prompt_func', 'prompt', 'prompt', 'prompt', 'confirm', 'get_pager_file'], tests=2
- `click.decorators` (`src/click/decorators.py`, 625 lines, imported_by=2): classes=[], functions=['pass_context', 'pass_obj', 'make_pass_decorator', 'pass_meta_key', 'command', 'command'], tests=1

## Existing Capabilities (Do Not Duplicate)
- **Core** (`click.core`): Provides Argument, Command, CommandCollection, Context, Group across click.core.
- **Decorators** (`click.decorators`): Provides argument, command, confirmation_option, custom_version_option, group across click.decorators.
- **Exceptions** (`click.exceptions`): Provides Abort, BadArgumentUsage, BadOptionUsage, BadParameter, ClickException across click.exceptions.
- **Formatting** (`click.formatting`): Provides HelpFormatter, iter_rows, join_options, measure_table, wrap_text across click.formatting.
- **Globals** (`click.globals`): Provides get_current_context, pop_context, push_context, resolve_color_default across click.globals.
- **Parser** (`click.parser`): This module started out as largely a copy paste from the stdlib's
- **Shell Completion** (`click.shell_completion`): Provides BashComplete, CompletionItem, FishComplete, PowerShellComplete, ShellComplete across click.shell_completion.
- **Terminal UI & Interactive Prompts** (`click._termui_impl, click.termui`): Provides Editor, ProgressBar, clear, confirm, echo_via_pager across click._termui_impl, click.termui.
- **Testing** (`click.testing`): Provides BytesIOCopy, CliRunner, EchoingStdin, Result, StreamMixer across click.testing.
- **Types** (`click.types`): Provides BoolParamType, Choice, CompositeParamType, DateTime, DateTimeInfoDict across click.types.
- **Utils** (`click._utils, click.utils`): Provides Sentinel, echo, format_filename, get_app_dir, make_str across click._utils, click.utils.
- **Platform Compatibility & Console Support** (`click._compat, click._textwrap, click._winconsole`): Cross-platform stream handling, Windows console support, and text wrapping internals.

## Validated Candidate Opportunities (Scoped to Genuine Gaps)
### `opp_structured_param_types` — Structured & Composite Parameter Types (e.g., Key-Value / JSON / Range) (accepted_scoped)
- **Modules**: `click.types`
- **Extension Points**: `click.types.ParamType`, `click.types.CompositeParamType`, `click.types.convert_type`
- **Recommended Novel Scope**: Scope strictly to genuinely missing structured ParamType implementations (such as KeyValue mapping pairs) and exclude DateTime/Range variants.
- **Existing Overlaps to Avoid**: 5 noted

### `opp_structured_help_and_schema` — Structured Help / CLI Schema Export & Custom Section Rendering (accepted_scoped)
- **Modules**: `click.formatting`, `click.core`
- **Extension Points**: `click.formatting.HelpFormatter`, `click.core.Command.format_help`, `click.core.Command.to_info_dict`
- **Recommended Novel Scope**: Scope strictly to deterministic CLI schema export (JSON/Markdown) via Command/HelpFormatter without duplicating existing deprecated=True labels.
- **Existing Overlaps to Avoid**: 5 noted

### `opp_declarative_param_constraints` — Declarative Parameter Constraints (Mutually Exclusive / Dependent Options) (accepted)
- **Modules**: `click.core`, `click.exceptions`, `click.parser`
- **Extension Points**: `click.core.Parameter`, `click.core.Option`, `click.core.Command.parse_args`, `click.exceptions.UsageError`
- **Recommended Novel Scope**: Implement declarative conflict/co-dependency validation on Option/Command evaluated after parameter parsing while preserving resilient_parsing mode.
- **Existing Overlaps to Avoid**: 2 noted

### `opp_shell_completion_targets` — Additional Shell Completion Backends & Dynamic Completion Filtering (accepted)
- **Modules**: `click.shell_completion`
- **Extension Points**: `click.shell_completion.ShellComplete`, `click.shell_completion.add_completion_class`, `click.shell_completion._available_shells`
- **Recommended Novel Scope**: Add NushellComplete registered under 'nushell' via add_completion_class with Nushell completion script generation and _complete_internal integration.
- **Existing Overlaps to Avoid**: 4 noted

### `opp_cli_runner_diagnostics` — Enhanced CliRunner Result Diagnostics & Invocation Sandboxing (accepted_scoped)
- **Modules**: `click.testing`
- **Extension Points**: `click.testing.CliRunner.invoke`, `click.testing.Result`
- **Recommended Novel Scope**: Scope strictly to non-deprecated Result diagnostics (duration_seconds, stdout_lines, stderr_lines, json(), to_dict()) without modifying isolated_filesystem().
- **Existing Overlaps to Avoid**: 5 noted

## Rejected Opportunities (Already Implemented / Out of Scope)
- `opp_command_suggestions_and_aliases`: Rejected: fuzzy 'Did you mean ...?' suggestions via difflib.get_close_matches are already implemented in click.exceptions.NoSuchOption and NoSuchCommand, and command alias/prefix dispatch is explicitly documented in docs/extending-click.md (AliasedGroup) as an intentional subclassing recipe rather than built-in Group behavior.

## Generation Instructions
Generate exactly 5 substantively different feature-development tasks as valid JSON matching `TaskGenerationLLMOutput`.
Rules:
1. Every task must target the exact pinned 40-char commit hash above.
2. Focus on genuinely new features (not bug fixes, not renames, not existing features).
3. Introduce zero third-party runtime dependencies and zero network/credential requirements.
4. Each task must differ in core behavior, user interaction surface, API surface, target internal architecture, and acceptance criteria.
