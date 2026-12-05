# Benchmark Evaluation Technical Report

**Base Repository:** `pallets/click` (`Release version 8.5.1`)  
**Pinned Base Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`  
**Container Runtime:** Docker CLI `29.10.1` + Harbor `0.25.0`

---

## 1. Provenance & Generation Transparency

To maintain strict scientific integrity, **InnoBench AI** records exact generation metadata across every artifact rather than attributing deterministic outputs to an uncalled LLM:

| Pipeline Stage | Verified Execution Mode (`generation_mode`) | AI-Generated Flag | Notes |
| --- | --- | --- | --- |
| **Phase 3 (Task Specifications)** | `sample_fixture` (`provider=fixture`, `model=validated-sample-fixture-v1`) | Fixture-backed (`provider="fixture"`) | Full `GeminiProvider`, `OpenAIProvider`, and `AnthropicProvider` clients exist in `llm_provider.py` and pass retry/validation tests; local execution had no external API key env vars set (`OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY` all absent) and selected validated offline fixtures |
| **Phase 4 (Reference Patches)** | `manually_authored_fixture` | `is_ai_generated: false` | Minimal, baseline-compatible patches verified via clean `git apply`, AST syntax, imports, and full mapped regression suites |
| **Phase 5 (Feature Test Suites)** | `deterministic_template` | `is_ai_generated: false` | `38` structured scenarios (`7` categories) expanding into `41` runtime pytest cases, `100%` acceptance criteria coverage, and `10/10` mutation detection |

---

## 2. Portfolio Summary Metrics

- **Base Test Suite (Phase 1):** `2,350 passed`, `108 skipped`, `1 xfailed` (`31,000` stress tests deselected via `pyproject.toml`), exit code `0` (`13.48s`).
- **Task Quality & Diversity (Phase 3):** Mean task quality score **`9.25 / 10`**, max pairwise Jaccard overlap **`0.0421`** (well below threshold `0.45`), `5/6` opportunities accepted (`diversity_passed: true`).
- **Reference Patch Verification (Phase 4):** **`5 / 5`** passed, `0` unrelated file edits, `0` regression failures.
- **Test Generation & Mutation Verification (Phase 5):** **`41`** generated runtime feature tests (`41/41` fail on baseline, `41/41` pass on reference), mean test quality score **`10.0 / 10`**, **`10 / 10` (`100.0%`)** controlled mutations caught.
- **Harbor 0.25.x Packaging & Execution (Phases 6–7):** **`5 / 5`** Harbor `0.25.0` packages (`0` lint findings, leak-free instructions), **`5 / 5`** Docker builds passed, **`5 / 5`** NOP trials scored **`0.0`**, and **`5 / 5`** Oracle trials scored **`1.0`**.

---

## 3. Master Per-Task Evaluation Table

| Task ID | Target Modules | Complexity | Quality Score | Patch Lines (`+/-`) | Feature Tests | Local Baseline Fail / Ref Pass | Local Reg Pass | Mut Detected | Harbor Lint | Docker Build (s) | NOP Reward (Duration) | Oracle Reward (Duration) |
| --- | --- | --- | ---: | --- | ---: | --- | ---: | ---: | --- | ---: | --- | --- |
| `click_key_value_param_type` | `click.types`, `click` | `medium` | `9.31` | `+99 / -0` | `11` | `11F / 11P` | `272P` | `2/2` | `0 findings` | `passed (2.33s)` | `0.0` (`60.51s`, `11F/274P`) | `1.0` (`61.82s`, `11P/274P`) |
| `click_cli_schema_export` | `click.formatting`, `click.core` | `medium` | `9.26` | `+120 / -0` | `7` | `7F / 7P` | `1023P` | `2/2` | `0 findings` | `passed (3.35s)` | `0.0` (`61.95s`, `7F/1023P`) | `1.0` (`64.22s`, `7P/1023P`) |
| `click_declarative_option_constraints` | `click.core`, `click.exceptions` | `medium-high` | `9.12` | `+63 / -0` | `7` | `7F / 7P` | `1280P` | `2/2` | `0 findings` | `passed (3.24s)` | `0.0` (`62.93s`, `7F/1290P`) | `1.0` (`62.94s`, `7P/1290P`) |
| `click_nushell_completion_backend` | `click.shell_completion` | `medium` | `9.18` | `+57 / -0` | `8` | `8F / 8P` | `241P` | `2/2` | `0 findings` | `passed (3.11s)` | `0.0` (`55.62s`, `8F/241P`) | `1.0` (`59.51s`, `8P/241P`) |
| `click_runner_result_telemetry` | `click.testing` | `low` | `9.39` | `+40 / -0` | `8` | `8F / 8P` | `883P` | `2/2` | `0 findings` | `passed (3.31s)` | `0.0` (`63.73s`, `8F/892P`) | `1.0` (`71.95s`, `8P/892P`) |

*(Note: Container verifier regression test counts reflect the complete test selection run inside the Ubuntu Python 3.12 Docker environment, whereas Phase 4/5 local regression checks targeted module-mapped suites.)*

---

## 4. Detailed Task Profiles

### Task 1: `click_key_value_param_type`
- **Title:** KeyValue Structured Parameter Type for Key-Value CLI Pairs
- **Modules:** `src/click/types.py`, `src/click/__init__.py`
- **Requirements / AC:** `5` functional requirements, `5` acceptance criteria (`100%` test coverage)
- **Summary:** Introduces a `KeyValueParamType` (and `KEY_VALUE` / public export) validating structured `KEY=VALUE` pairs with duplicate/separator handling and clear Click `BadParameter` error reporting.
- **Validation:** `8` scenarios -> `11` pytest cases (`11` fail on baseline, `11` pass on Oracle), `2/2` mutants killed, NOP=`0.0` (`expected_nop_feature_failure`), Oracle=`1.0` (`none`).

### Task 2: `click_cli_schema_export`
- **Title:** Deterministic Markdown and JSON CLI Schema Formatter on Command
- **Modules:** `src/click/formatting.py`, `src/click/core.py`
- **Requirements / AC:** `5` functional requirements, `4` acceptance criteria (`100%` coverage)
- **Summary:** Adds structured inspection & formatting helpers exporting Click command trees, arguments, options, and defaults into deterministic JSON and Markdown schemas.
- **Validation:** `7` scenarios -> `7` pytest cases (`7` fail on baseline, `7` pass on Oracle), `2/2` mutants killed, NOP=`0.0` (`7F/1023P`), Oracle=`1.0` (`7P/1023P`).

### Task 3: `click_declarative_option_constraints`
- **Title:** Declarative Mutually Exclusive and Co-Required Option Constraints
- **Modules:** `src/click/core.py` (with `click.exceptions` integration)
- **Requirements / AC:** `5` functional requirements, `4` acceptance criteria (`100%` coverage)
- **Summary:** Allows declarative constraint metadata on options (`mutually_exclusive` / co-required semantics) raising Click `UsageError` when conflicting or incomplete option sets are invoked.
- **Validation:** `7` scenarios -> `7` pytest cases (`7` fail on baseline, `7` pass on Oracle), `2/2` mutants killed, NOP=`0.0` (`7F/1290P`), Oracle=`1.0` (`7P/1290P`).

### Task 4: `click_nushell_completion_backend`
- **Title:** Nushell Completion Backend Registered via ShellComplete
- **Modules:** `src/click/shell_completion.py`
- **Requirements / AC:** `5` functional requirements, `4` acceptance criteria (`100%` coverage)
- **Summary:** Registers a `nu` (`NushellComplete`) shell completion class compatible with Click's `ShellComplete` registry, emitting valid Nushell completion scripts and completion items.
- **Validation:** `8` scenarios -> `8` pytest cases (`8` fail on baseline, `8` pass on Oracle), `2/2` mutants killed, NOP=`0.0` (`8F/241P`), Oracle=`1.0` (`8P/241P`).

### Task 5: `click_runner_result_telemetry`
- **Title:** CliRunner Result Execution Timing and Structured Output Helpers
- **Modules:** `src/click/testing.py`
- **Requirements / AC:** `5` functional requirements, `5` acceptance criteria (`100%` coverage)
- **Summary:** Adds execution duration tracking (`duration_seconds` / telemetry helpers) and structured output parsing helpers (such as JSON output parsing) to `click.testing.Result` without breaking existing `CliRunner` contracts.
- **Validation:** `8` scenarios -> `8` pytest cases (`8` fail on baseline, `8` pass on Oracle), `2/2` mutants killed, NOP=`0.0` (`8F/892P`), Oracle=`1.0` (`8P/892P`).

---

## 5. Scenario Coverage Across All 7 Validation Categories

Across all five suites (`38` structured scenarios generating `41` runtime tests):

| Validation Category | Scenario Count | Purpose |
| --- | ---: | --- |
| `happy_path` | 8 | Core feature contract verification |
| `boundary_value` | 5 | Limits, empty inputs, min/max lengths |
| `invalid_input` | 5 | Malformed flags, types, delimiters |
| `exception_handling` | 5 | Explicit `UsageError` / `BadParameter` / `ValueError` checks |
| `edge_case` | 5 | Nested commands, special characters, subtle defaults |
| `backward_compatibility` | 5 | Unmodified behavior on standard Click invocations |
| `integration` | 5 | End-to-end `CliRunner` / Click lifecycle execution |
| **Total** | **38** *(41 parametrized runtime cases)* | **100% AC mapped** |
