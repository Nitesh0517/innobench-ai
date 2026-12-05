# Reproducibility Guide

All phases of **InnoBench AI** are deterministic given a pinned baseline commit (`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`), isolated Python virtual environments, explicit CLI entrypoints, and containerized Harbor `0.25.0` Docker execution.

---

## 1. End-to-End Pipeline Execution Commands

Run all commands from `Innodata-AI-Hackathon/` (after `pip install -e .` or with `$env:PYTHONPATH = "src"`):

### Phase 2 — Repository Analysis Engine
```powershell
analyze-repo --repo baselines/click --output-dir outputs/repository_analysis
```
Generates `analysis_report.json`, `analysis_report.md`, and `repository_manifest.json`.

### Phase 3 — Task Generation Engine
```powershell
# Deterministic offline fixture run (default when no API keys are set):
generate-tasks --repo baselines/click --analysis-dir outputs/repository_analysis --output-dir outputs/task_generation --provider auto
```
Generates `generated_tasks.json`, `task_quality_report.json`, `opportunities_validated.json`, and `task_generation_report.md`.

### Phase 4 — Reference Implementation Engine
```powershell
generate-refs --repo baselines/click --analysis-dir outputs/repository_analysis --tasks-json outputs/task_generation/generated_tasks.json --output-dir outputs/reference_implementations --provider fixture
```
Generates per-task `implementation_plan.md`, `solution.patch`, `patch_metadata.json`, `validation_report.json`, and `reference_generation_report.md`.

### Phase 5 — Automated Test Generation & Mutation Engine
```powershell
generate-tests --repo baselines/click --tasks-json outputs/task_generation/generated_tasks.json --refs-dir outputs/reference_implementations --output-dir outputs/generated_tests
```
Generates per-task `test_feature.py`, `test_scenarios.json`, `validation_report.json`, `mutation_report.json`, and `test_quality_report.json`.

### Phase 6 — Harbor `0.25.x` Packaging Engine
```powershell
package-harbor --repo baselines/click --tasks-json outputs/task_generation/generated_tasks.json --refs-dir outputs/reference_implementations --tests-dir outputs/generated_tests --output-dir outputs/harbor_tasks
```
Generates all 5 self-contained Harbor packages and runs `harbor lint` (`harbor_package_validation.json`).

### Phase 7 — Containerized Docker, NOP & Oracle Validation
```powershell
evaluate-harbor --repo baselines/click --tasks-json outputs/task_generation/generated_tasks.json --harbor-tasks-dir outputs/harbor_tasks --output-dir outputs/harbor_validation
```
Executes all 5 Docker builds, 5 NOP trials, and 5 Oracle trials, storing full logs and summaries in `outputs/harbor_validation/`.

---

## 2. Running Direct Harbor CLI Trials Manually

To run a single task directly with `.venv-harbor\Scripts\harbor.exe`:

### Lint Check
```powershell
.\.venv-harbor\Scripts\harbor.exe lint outputs/harbor_tasks/click_key_value_param_type
```

### Single-Task NOP Evaluation (Expected Reward: `0.0`)
```powershell
.\.venv-harbor\Scripts\harbor.exe run -p outputs/harbor_tasks/click_key_value_param_type -a nop -k 1 -o outputs/harbor_validation/harbor_jobs/click_key_value_param_type/nop --no-delete -y
```

### Single-Task Oracle Evaluation (Expected Reward: `1.0`)
```powershell
.\.venv-harbor\Scripts\harbor.exe run -p outputs/harbor_tasks/click_key_value_param_type -a oracle -k 1 -o outputs/harbor_validation/harbor_jobs/click_key_value_param_type/oracle --no-delete -y
```

---

## 3. Running Automated Test Suites & Dashboard

```powershell
# Fast dashboard UI, data loader, error handling & security suite (5 tests, ~5.5s):
pytest tests/test_dashboard.py -v

# Complete end-to-end test suite across all pipeline phases (21 tests):
pytest -v --tb=short

# Launch live Streamlit dashboard:
streamlit run dashboard/app.py
```

---

## 4. Determinism & Non-Mutation Guarantees

1. `baselines/click` is **never modified** (`git -C baselines/click status --short` stays clean). Reference patch application, baseline fail checks, and mutation injections operate on temporary git worktrees/copies or inside ephemeral Docker containers.
2. Live LLM generation metadata records provider, model, latency, retry attempts, and explicit `is_ai_generated` / `generation_mode` flags so fixture runs vs live LLM runs are never confused.
