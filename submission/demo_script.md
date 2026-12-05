# InnoBench AI — Live Hackathon Demonstration Script (5–7 Minutes)

**Presenter Goal:** Walk judges from raw open-source code (`pallets/click`) to verified Harbor `0.25.0` containers (`NOP = 0.0`, `Oracle = 1.0`) and the interactive 9-page **InnoBench AI** dashboard using only tested, live commands.

**Pre-Demo Setup Check (From `Innodata-AI-Hackathon/`):**
- Ensure Docker Desktop is running if running live container commands (`docker version` exits `0`).
- Pre-launch the Streamlit dashboard in a terminal window (`streamlit run dashboard/app.py`) on `http://localhost:8501`.

---

## Segment 1: Opening Introduction & Problem Statement (0:00 – 0:45)

> *"Hello judges — I'm presenting **InnoBench AI**: From Repository Intelligence to Verified AI Coding Benchmarks. Evaluating AI coding agents fails when benchmarks are brittle, overlap conceptually, leak hints, or behave differently across laptops. InnoBench AI automates the entire benchmark creation lifecycle from a raw Git repository down to isolated Dockerized Harbor 0.25.0 tasks with dual NOP and Oracle verification."*

---

## Segment 2: Architecture Overview & Baseline Integrity (0:45 – 1:30)

Verify in terminal that the base repository `baselines/click` is completely unmodified at its pinned release commit:

```powershell
git -C baselines/click rev-parse HEAD
git -C baselines/click status --short
```

**Expected Output:**
```text
cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
```
*(Empty `git status --short` proves Phases 2–8 never modified the baseline repository.)*

---

## Segment 3: Repository Analysis & Task Generation Demo (1:30 – 2:30)

Run Phase 2 static analysis into a temporary inspection directory (preserving original `outputs/`):

```powershell
$env:PYTHONPATH = "src"
python -m benchmark_pipeline.cli --repo baselines/click --output-dir outputs/repository_analysis
```

Or inspect live dashboard Page 1 (**Executive Overview**) and Page 2 (**Repository Intelligence**) showing:
- `179` files scanned, `17` Python modules (`12,706` source LOC), `81` classes, `387` methods, `59` test files, `12` extracted features, `0` parse errors.
- Switch to Page 3 (**AI Task Generation**): show all `5` distinct tasks (`mean quality 9.25/10`, max pairwise overlap `0.0421`), pointing out transparent `sample_fixture` metadata and zero patch leakage.

---

## Segment 4: Reference Patches & Mutation-Verified Tests (2:30 – 3:45)

1. Navigate to Page 4 (**Reference Implementations**): point out the **`EVALUATOR-ONLY ARTIFACTS`** security banner, scope verification (`0` unrelated files), and regression suite pass counts (`272`, `1,023`, `1,280`, `241`, `883`).
2. Navigate to Page 5 (**Test Intelligence**): highlight `41` runtime feature tests across all `7` categories, `41/41` Fail-to-Pass delta, and `10/10` (`100%`) controlled mutation detection.
3. Run fast dashboard + security test verification in terminal:

```powershell
pytest tests/test_dashboard.py -v
```

**Expected Output:**
```text
5 passed in ~5s
```

---

## Segment 5: Harbor 0.25.0 Packaging & Container Execution (3:45 – 5:15)

Verify Harbor package schema and lint compliance directly via Harbor CLI:

```powershell
.\.venv-harbor\Scripts\harbor.exe lint outputs/harbor_tasks/click_key_value_param_type
```

**Expected Output:** Clean `harbor lint` pass (`0` findings).

Navigate in the dashboard to:
- Page 6 (**Harbor Packages**): inspect `instruction.md`, `task.toml`, `Dockerfile`, and `tests/test.sh` (confirming `solution/reference.patch` is hidden from public task views).
- Page 7 (**NOP vs Oracle Evaluation**): highlight the side-by-side Plotly comparison chart proving **all 5/5 NOP runs score `0.0`** (`expected_nop_feature_failure`) and **all 5/5 Oracle runs score `1.0`** (`none` failures).
- Page 8 (**Execution Logs**): select `click_key_value_param_type` -> `Oracle Validation`, filter log output, and inspect real `feature_pytest.log` and `harbor_cli.log`.

---

## Segment 6: Report Center & Closing Statement (5:15 – 6:00)

Open Page 9 (**Report Center**): point out `19 / 19` validated reports and click **Download Executive Benchmark Summary (Markdown)**.

> *"Every metric you saw — from AST symbol counts to Docker build timings and 100% mutation kills — is computed live from real Phase 1–7 artifacts. InnoBench AI turns software repositories into reproducible, leak-free, container-verified AI coding benchmarks ready for evaluating next-generation coding agents. Thank you!"*
