# Installation Guide (Windows 11)

This guide covers full local setup for **InnoBench AI** on Windows 11 using Python, Git, Docker Desktop with WSL 2, Harbor `0.25.0`, and Streamlit.

---

## 1. Tested Target Environment

| Component | Verified Version / Requirement |
| --- | --- |
| Operating System | Windows 11 |
| Python | `3.14.0` (project requires `>=3.11`; `pallets/click` baseline requires `>=3.10`) |
| Git | `2.55.0.windows.3` |
| `uv` | Installed (`uv` package manager for isolated venvs) |
| Docker Desktop / CLI | Docker Engine via WSL 2, CLI `29.10.1` |
| WSL 2 | Updated Linux kernel via `wsl --update` |
| Harbor | `harbor==0.25.0` (installed inside `.venv-harbor`) |
| Streamlit Dashboard | `streamlit>=1.40.0` (tested on `1.58.0`), `plotly>=5.24.0`, `pandas>=2.2.0`, `pydantic>=2.10.0` |

---

## 2. Clone & Base Repository Setup

From `Innodata-AI-Hackathon/`:

```powershell
# Clone baseline repository (if setting up fresh)
git clone https://github.com/pallets/click.git baselines/click
git -C baselines/click checkout cf19179e8e2fd54c601378cec9e0d21bb12b6fb1
git -C baselines/click status --short
```

Expected clean baseline hash:
`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (`Release version 8.5.1`).

---

## 3. Virtual Environment & Dependency Installation

### 3.1 Main Pipeline & Dashboard Dependencies

```powershell
# Install pipeline package in editable mode + test/dashboard packages
pip install -e .
pip install -r dashboard/requirements.txt
pip install pytest
```

*(Note: `pyproject.toml` pins core pipeline runtime dependency `pydantic>=2.10`. Dashboard UI dependencies live in `dashboard/requirements.txt`.)*

### 3.2 Baseline Click Test Environment (`.venv-baseline`)

```powershell
uv venv .venv-baseline
.\.venv-baseline\Scripts\python.exe -m pip install -e baselines/click pytest
```

Verify baseline tests pass inside `.venv-baseline`:

```powershell
Push-Location baselines/click
..\..\.venv-baseline\Scripts\pytest.exe -p no:cacheprovider -v --tb=short
Pop-Location
```

Expected baseline result: `2350 passed, 108 skipped, 1 xfailed` (with `pytest` deselecting `31000` stress tests per Click's `pyproject.toml`).

### 3.3 Harbor `0.25.0` Environment (`.venv-harbor`)

```powershell
uv venv .venv-harbor
.\.venv-harbor\Scripts\python.exe -m pip install "harbor==0.25.0"
.\.venv-harbor\Scripts\harbor.exe --version
```

---

## 4. Docker Desktop & WSL 2 Setup

Harbor `0.25.0` requires Docker Desktop with the WSL 2 Linux backend active (`desktop-linux` context).

```powershell
# Ensure WSL 2 is current
wsl --update

# Start Docker Desktop and wait for the Linux Engine pipe
docker desktop start
docker version
docker run --rm hello-world
```

If Docker CLI fails with `npipe:////./pipe/dockerDesktopLinuxEngine`, inspect [troubleshooting.md](troubleshooting.md).

---

## 5. Optional Live LLM Provider Keys

Phase 3 and Phase 4 support live LLM synthesis via environment variables (no hardcoded keys; do **not** commit `.env` files):

```powershell
# Choose one provider if running --provider gemini / openai / anthropic / auto
$env:GEMINI_API_KEY = "<your-key>"
# or
$env:OPENAI_API_KEY = "<your-key>"
# or
$env:ANTHROPIC_API_KEY = "<your-key>"
```

Without API keys set, `generate-tasks --provider fixture` and `--provider auto` cleanly fall back to deterministic validated fixtures (`validated-sample-fixture-v1`) without calling external APIs.

---

## 6. Running the Dashboard

```powershell
streamlit run dashboard/app.py
```

Open `http://localhost:8501` in your browser.
