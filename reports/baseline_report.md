# Phase 1 Baseline Report

## 1. Environment Verification

| Component | Status / Version | Notes |
| --- | --- | --- |
| OS | Windows (`win32`) | Local host environment |
| Python | `3.14.0` | `C:\Program Files\Python314\python.exe` |
| Git | `2.55.0.windows.3` | Available in `PATH` |
| `uv` | Installed | `c:\users\nites\.local\bin\uv.exe` |
| Docker CLI | `29.3.1` (build `c2be9cc`) | Installed |
| Docker Daemon | **Stopped** | `com.docker.service` is `Stopped`; named pipe `//./pipe/dockerDesktopLinuxEngine` unavailable |
| Key Python Packages | `pytest 9.1.1`, `pydantic 2.12.5`, `streamlit 1.58.0`, `toml 0.10.2`, `google-genai 2.25.0`, `openai 2.29.0` | Installed globally; isolated test venv created at `.venv-baseline` |
| Harbor (`0.25.x`) | Not installed locally | `harbor==0.25.0` confirmed available on PyPI |
| API Keys in Environment | Not set | `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`, `ANTHROPIC_API_KEY` are all unset |

## 2. Target Repository & Baseline Commit

- **Repository**: `pallets/click` (`https://github.com/pallets/click.git`)
- **Local Baseline Path**: `Innodata-AI-Hackathon/baselines/click` (kept unmodified; `git status --ignored --short` is clean)
- **Selected Tag**: `8.5.1`
- **40-Character Commit Hash**: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- **Commit Date**: `2026-11-05 22:25:43 -0800`
- **Commit Subject**: `Release version 8.5.1`
- **Python Requirement**: `>=3.10` (`flit_core>=3.11,<4` build backend)

## 3. Baseline Test Execution

Executed inside an isolated `uv` virtual environment (`Innodata-AI-Hackathon/.venv-baseline`, Python `3.14.0`, `pytest 9.2.0`) with `PYTHONDONTWRITEBYTECODE=1` and `-p no:cacheprovider`, running from the repository root (`Innodata-AI-Hackathon/baselines/click`) so relative-path tests (such as `tests/test_utils/test__expand_args.py::test_expand_args`) resolve against `pyproject.toml`.

- **Command**: `pytest -p no:cacheprovider -v --tb=short`
- **Exit Code**: `0`
- **Collected**: `33,459` items
- **Deselected**: `31,000` (`pyproject.toml` configures `addopts = "-m 'not stress'"`)
- **Selected**: `2,459`
- **Results**: **`2350 passed, 108 skipped, 31000 deselected, 1 xfailed in 13.48s`**
- **Failures**: `0`
- **Full Log**: `Innodata-AI-Hackathon/logs/baseline_pytest.log`

## 4. Remaining Problems / Prerequisites for Later Phases

1. **Docker Daemon Not Running**: Docker Desktop / `com.docker.service` must be started before Phase 6/7 Docker image builds and Harbor NOP/Oracle container validation.
2. **LLM API Key Configuration**: None of `OPENAI_API_KEY`, `GEMINI_API_KEY`, `GOOGLE_API_KEY`, or `ANTHROPIC_API_KEY` are currently exported in the shell environment; an API key environment variable will be needed for Phase 3–5 if using live LLM calls.
3. **Harbor CLI Installation**: `harbor` is not yet installed locally; `harbor==0.25.0` will need to be installed into the pipeline's environment when implementing/validating Phase 6/7.
