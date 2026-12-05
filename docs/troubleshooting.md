# Troubleshooting Guide (Windows 11, Docker, Harbor & Dashboard)

This guide covers known operational issues encountered during Phase 1–8 execution and verification.

---

## 1. Docker Engine Pipe Unavailable on Windows 11

**Symptom:**
```text
failed to connect to the docker API at npipe:////./pipe/dockerDesktopLinuxEngine
The system cannot find the file specified.
```

**Root Cause:** Docker CLI is installed (`desktop-linux` context active), but the Docker Desktop backend / `com.docker.service` Linux engine is not running or WSL 2 needs an update.

**Resolution Steps:**
```powershell
# 1. Update WSL 2 kernel
wsl --update

# 2. Confirm active Docker context
docker context ls

# 3. Start Docker Desktop backend and wait for daemon readiness
docker desktop start
docker version
```
Ensure Docker Desktop keeps running while executing `evaluate-harbor` or `harbor run`.

---

## 2. Harbor CLI Not Found on Global PATH

**Symptom:** `harbor : The term 'harbor' is not recognized...`

**Root Cause:** Harbor `0.25.0` is isolated inside `.venv-harbor\` (`Scripts\harbor.exe`) rather than installed into the global system Python.

**Resolution:** Invoke Harbor explicitly via `.\.venv-harbor\Scripts\harbor.exe ...` or activate `.venv-harbor\Scripts\Activate.ps1`. Pipeline modules (`harbor_packager`, `harbor_evaluator`) automatically check both `PATH` and `.venv-harbor\Scripts\harbor.exe`.

---

## 3. Live LLM Request Fails with Missing API Key

**Symptom:** `MissingAPIKeyError` when running `generate-tasks --provider openai` (or `gemini` / `anthropic`).

**Resolution:** Set the corresponding environment variable (`GEMINI_API_KEY`, `GOOGLE_API_KEY`, `OPENAI_API_KEY`, or `ANTHROPIC_API_KEY`) in the active shell, or pass `--provider auto` / `--provider fixture` for offline deterministic execution.

---

## 4. Streamlit Import or Duplicate Sidebar Navigation Errors

**Symptom:** `ModuleNotFoundError: No module named 'dashboard'` when launching Streamlit outside project root, or duplicate Streamlit multipage file links in the sidebar.

**Resolution:**
- Always launch from `Innodata-AI-Hackathon/`: `streamlit run dashboard/app.py`. (`app.py` also injects `PROJECT_ROOT` into `sys.path`.)
- Keep `dashboard/.streamlit/config.toml` configured with `[client] showSidebarNavigation = false`.

---

## 5. `outputs/` Missing or Corrupted JSON Shown in Dashboard

**Symptom:** Warning banners appear in the dashboard indicating an artifact is `missing` or `malformed`.

**Behavior & Fix:** By design, `dashboard/services/data_loader.py` isolates broken/missing files per artifact instead of crashing or showing fake defaults. Re-run the corresponding pipeline phase (e.g., `analyze-repo`, `generate-tasks`, `evaluate-harbor`) and click **Refresh Data** in the dashboard sidebar to clear `@st.cache_data`.
