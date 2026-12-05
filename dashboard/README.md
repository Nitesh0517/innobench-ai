# InnoBench AI Dashboard

**From Repository Intelligence to Verified AI Coding Benchmarks**

An interactive engineering telemetry and evaluation dashboard built for the Innodata AI Hackathon 2026 pipeline (`pallets/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`).

## Architecture

- `app.py`: Streamlit application entrypoint (`st.set_page_config`, CSS theme injection, sidebar navigation dispatch)
- `services/data_loader.py`: Cached loader reading real Phase 1–7 JSON, Markdown, patch, test, and Harbor artifacts with explicit missing/malformed error isolation
- `services/evaluation_service.py`: Pipeline KPI computation, 8-phase status tracker, NOP vs Oracle dataframe builder, and execution log reader
- `services/report_service.py`: Downloadable report inventory and Markdown executive summary builder
- `components/`: Reusable hero header, KPI cards, status badges, Plotly dark-mode charts, dataframes, and navigation sidebar
- `pages/`: 9 interactive views:
  1. **Executive Overview**
  2. **Repository Intelligence**
  3. **AI Task Generation**
  4. **Reference Implementations** *(Evaluator-Only)*
  5. **Test Intelligence**
  6. **Harbor Packages**
  7. **NOP vs Oracle Evaluation**
  8. **Execution Logs**
  9. **Report Center**

## Running Locally

From `Innodata-AI-Hackathon/`:

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

## Testing

```bash
pytest tests/test_dashboard.py -v
```
