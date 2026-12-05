# Feature Implementation Task: Nushell Completion Backend Registered via ShellComplete

## Repository & Environment
- **Repository**: `pallets/click`
- **Base Commit**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Workspace**: `/app`

## Problem Statement
Click currently provides built-in tab completion backends for bash, zsh, fish, and powershell, leaving Nushell users without native completion script generation or command-line completion integration.

## Background
click.shell_completion defines ShellComplete, CompletionItem, and _available_shells registry with add_completion_class() and get_completion_class().

## Relevant Source Modules
- `click.shell_completion`

## Functional Requirements
1. Implement NushellComplete(ShellComplete) with name = 'nushell' in click.shell_completion.
2. Register NushellComplete in _available_shells so get_completion_class('nushell') resolves it.
3. Generate a valid Nushell completion script from source() that invokes the CLI with complete_var and instruction 'nushell_complete'.
4. Format CompletionItem entries in format_completion() cleanly for Nushell consumption (including value, help text, and type handling).
5. Support file/directory completion item types cleanly without breaking existing backends.

## Expected Behavior
Setting _<PROG>_COMPLETE=nushell_source produces a Nushell extern/completer script, and setting _<PROG>_COMPLETE=nushell_complete runs get_completions() and formats each CompletionItem for Nushell.

## Public API Expectations
- Add NushellComplete(ShellComplete) in click.shell_completion
- Register 'nushell' in _available_shells
- **User Interaction Surface**: Shell completion envvar protocol (_PROG_COMPLETE=nushell_source / nushell_complete).

## Acceptance Criteria
- [ ] get_completion_class('nushell') returns NushellComplete.
- [ ] Invoking a CLI with _PROG_COMPLETE=nushell_source outputs a Nushell script referencing the prog_name and complete_var.
- [ ] Invoking with _PROG_COMPLETE=nushell_complete and COMP_WORDS/COMP_CWORD environment variables emits expected completions.
- [ ] CompletionItem help strings and special characters are properly escaped/serialized.

## Edge Cases to Handle
- Program names containing hyphens or dots.
- Completion items with empty help strings vs help text containing tabs or newlines.
- Incomplete partial flags vs subcommand arguments in nested Groups.

## Implementation Constraints & Non-Functional Requirements
- Follow the exact ShellComplete subclass contract and template style used by FishComplete/PowerShellComplete.
- Keep BashComplete, ZshComplete, FishComplete, and PowerShellComplete outputs unchanged.
- Preserve all existing public APIs, CLI help formatting, and `to_info_dict()` compatibility.
- Do not introduce new third-party runtime dependencies.
- Do not rely on network access or external credentials.
- Ensure existing `pytest` regression tests continue to pass (`pytest -p no:cacheprovider`).
