# Dark Pattern Detection and Risk Analysis

Streamlit dashboard that extracts text from a web page (URL or uploaded HTML), detects five dark pattern categories with
**rule-based matching** and a **separate TF-IDF + Logistic Regression model**, computes a **heuristic risk score**, and exports a CSV report.

Stack: Python, Streamlit, HTML/CSS, BeautifulSoup, Playwright, Pandas, Scikit-learn, Joblib (charts use Altair, bundled with Streamlit).
No generative AI, LLMs or deep learning are used.

## Run in VS Code on Windows
1. Install Python 3.10+ from python.org (tick "Add Python to PATH"). Open this folder in VS Code (File > Open Folder).
2. Open a terminal (Ctrl+`) and run:
```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium
python make_dataset.py
python -c "import ml_model; ml_model.train()"
streamlit run app.py
```
   If PowerShell blocks activation, run `Set-ExecutionPolicy -Scope Process Bypass` first.
3. The app opens at http://localhost:8501. Use **Website Scanner > Try the sample page** first.
   (Steps `make_dataset.py` and `train()` are optional: the model auto-trains on first launch if missing.)

`playwright install chromium` is optional: without it the app falls back to plain HTTP fetching (no JavaScript rendering).

## Files
| File | Purpose |
|---|---|
| app.py | Streamlit dashboard (7 pages) |
| extractor.py | URL validation, Playwright/requests fetching, BeautifulSoup text extraction |
| detector.py | Keyword/regex rules, HTML checks, risk score |
| ml_model.py | TF-IDF + Logistic Regression training, Joblib save/load, prediction |
| make_dataset.py | Generates the synthetic sample dataset |
| sample_dataset.csv (or data/) | Synthetic labelled data (640 rows) |
| sample_dark_pattern_site.html, clean_site.html | Test pages (one manipulative, one clean); may sit in sample_site/ |
| run_cli_test.py, test_app.py | Pipeline and UI smoke tests |

Files are located automatically, so the project works whether the data, model and sample pages are in the root folder or in `data/`, `models/` and `sample_site/`.

## Honest limitations
- **The dataset is synthetic** (hand-written phrases x wrappers). Reported accuracy (~75% on held-out phrases) is NOT real-world performance.
  To use real data, supply a CSV with columns `text,label` (labels: the 5 category names or `No Dark Pattern`) and call `ml_model.train("your.csv")`.
- Risk scores use illustrative weights and are heuristic; they require validation.
- Text/HTML rules cannot see colours, layout prominence or behaviour. Keyword rules can produce false positives (e.g. "free trial").
