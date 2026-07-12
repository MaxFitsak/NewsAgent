# Tech News AI Filter & Discovery Agent 🤖📰

A Python-based background AI Agent and web dashboard designed to automate tech news gathering, filtering, and analysis for the Ukrainian and global AI community (developers, startup founders, and investors).

The agent reads from custom RSS feeds, filters stories from the last 48 hours, bypasses Cloudflare security blocks, uses the workspace Gemini LLM to write smart summaries, and features an interactive web dashboard.

---

## Key Features

1. **AI Tech Analyst Filtering**
   - Employs a custom prompt that acts as a technology analyst.
   - Selects only news relevant to AI, machine learning, automation, startup investments, and digital/IT regulations in Ukraine (e.g., Diia, Ministry of Digital Transformation updates).
   - Explains the significance of each story (not just a summary) under the section **"Why this matters for the AI community"**.

2. **Automatic Source Discovery**
   - Click the "Auto-Discover Sources" button to trigger the agent to search the web for Ukrainian technology and IT news sites with active RSS feeds.
   - Automatically registers newly found feeds (like DOU, ITC, Mezha, AIN, dev.ua, Vector) dynamically into the local configuration.

3. **Robust RSS Handling**
   - Configured with custom browser headers to successfully bypass Cloudflare 403 Forbidden protection on tech sites.
   - Uses completely timezone-agnostic date logic to retrieve all articles from the preceding 48 hours (ensuring you do not miss stories over weekends or early mornings).

4. **Premium Glassmorphic Dashboard**
   - Minimalist, responsive web UI designed with modern glassmorphism aesthetics.
   - Displays currently tracked RSS sources.
   - Features manual controls to **Scan Now (Real Data)**, **Run Test Scan (Mock Data)**, and **Auto-Discover Sources**.

---

## File Structure

- [main.py](main.py) — Core agent engine: RSS parser, date cutoff filter, mock data injection, and connection to the Antigravity conversation runner.
- [app.py](app.py) — FastAPI web dashboard routing and Jinja2 HTML templates.
- [sources.txt](sources.txt) — Configuration file listing all active RSS feed URLs.
- [ai_daily_report.md](ai_daily_report.md) — The latest Markdown analysis report written by the agent.

---

## Setup & Local Execution

### 1. Requirements
Ensure you are using Python 3.10+ and have configured the Antigravity IDE. Install dependencies:
```bash
pip install -r requirements.txt
```

### 2. Start the Web Dashboard
Since command sandboxing restrictions apply to background port binding, please start the dashboard server manually in your local terminal:
```bash
.venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8080 --reload
```
Open your browser and navigate to **[http://127.0.0.1:8080/](http://127.0.0.1:8080/)** to access the premium control center.

### 3. Command Line Interface (CLI)
You can also run the agent steps directly from the command line:

- **Trigger Real News Scan**:
  ```bash
  .venv/bin/python main.py
  ```
- **Trigger Test Scan (Mock Data)**:
  ```bash
  .venv/bin/python main.py -m
  ```
- **Trigger AI Source Discovery**:
  ```bash
  .venv/bin/python main.py -d
  ```

---

## Technologies Used
- **Core Language**: Python 3.14
- **Web Framework**: FastAPI (Uvicorn, Jinja2)
- **Parser**: Feedparser & Requests
- **LLM/Agent System**: Antigravity IDE (Gemini Workspace Model)
