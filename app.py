import os
import re
from fastapi import FastAPI, Request, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from main import trigger_scan, discover_sources

app = FastAPI(title="Ukrainian Tech News AI Filter Dashboard")

# Custom markdown parser for our specific report format
def parse_report_to_html(filename="ai_daily_report.md"):
    if not os.path.exists(filename):
        return "<p class='no-report'>No daily report generated yet. Click 'Scan Now' to build one.</p>"
        
    try:
        with open(filename, "r", encoding="utf-8") as f:
            content = f.read().strip()
    except Exception as e:
        return f"<p class='error'>Error reading report: {e}</p>"
        
    if not content:
        return "<p class='no-report'>Report is empty.</p>"
        
    html = ""
    lines = content.split("\n")
    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("# "):
            html += f"<h1>{line[2:]}</h1>"
        elif line.startswith("## "):
            html += f"<h2>{line[3:]}</h2>"
        elif line.startswith("### "):
            match = re.match(r"###\s+\[(.*?)\]\((.*?)\)", line)
            if match:
                title, link = match.groups()
                html += f"<div class='article-title'><h3><a href='{link}' target='_blank'>{title} ↗</a></h3></div>"
            else:
                html += f"<h3>{line[4:]}</h3>"
        elif line.startswith("**Why this matters for the AI community:**") or line.startswith("**Чому це важливо для AI-спільноти:**"):
            clean_line = line.replace("**Why this matters for the AI community:**", "").replace("**Чому це важливо для AI-спільноти:**", "").strip()
            html += f"<div class='article-matters'><span class='matters-label'>Чому це важливо для AI-спільноти:</span> {clean_line}</div>"
        else:
            html += f"<p>{line}</p>"
            
    return html

# Helper to read and display current sources
def get_sources_html(filename="sources.txt"):
    if not os.path.exists(filename):
        return "<li><a href='https://www.pravda.com.ua/rss/' target='_blank'>pravda.com.ua</a></li>"
    try:
        with open(filename, "r", encoding="utf-8") as f:
            sources = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]
    except Exception:
        return "<li><a href='https://www.pravda.com.ua/rss/' target='_blank'>pravda.com.ua</a></li>"
        
    html = ""
    for s in sources:
        # Generate a friendly display name (e.g. dou.ua)
        display_name = s.replace("https://", "").replace("http://", "").split("/")[0]
        html += f"<li><a href='{s}' target='_blank'>{display_name} ↗</a></li>"
    return html

@app.get("/", response_class=HTMLResponse)
async def get_dashboard():
    report_html = parse_report_to_html()
    sources_html = get_sources_html()
    
    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>Tech News AI Filter</title>
        <!-- Google Fonts -->
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;500;600;700&family=Plus+Jakarta+Sans:wght@300;400;500;600;700&display=swap" rel="stylesheet">
        
        <style>
            :root {{
                --bg-gradient: linear-gradient(135deg, #0f0c1b 0%, #150f2e 50%, #0b071e 100%);
                --glass-bg: rgba(25, 18, 48, 0.45);
                --glass-border: rgba(255, 255, 255, 0.08);
                --text-primary: #f1ecf9;
                --text-secondary: #a59cb5;
                --accent-purple: #8b5cf6;
                --accent-pink: #d946ef;
                --accent-cyan: #06b6d4;
                --btn-hover: linear-gradient(90deg, #8b5cf6 0%, #d946ef 100%);
            }}

            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }}

            body {{
                font-family: 'Plus Jakarta Sans', sans-serif;
                background: var(--bg-gradient);
                color: var(--text-primary);
                min-height: 100vh;
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: flex-start;
                padding: 3rem 1.5rem;
                overflow-x: hidden;
            }}

            .container {{
                width: 100%;
                max-width: 850px;
                display: flex;
                flex-direction: column;
                gap: 2rem;
            }}

            /* Header Section */
            header {{
                text-align: center;
                display: flex;
                flex-direction: column;
                gap: 0.5rem;
                margin-bottom: 1rem;
            }}

            header h1 {{
                font-family: 'Outfit', sans-serif;
                font-size: 3rem;
                font-weight: 700;
                background: linear-gradient(90deg, #a78bfa 0%, #f472b6 50%, #22d3ee 100%);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                letter-spacing: -0.03em;
            }}

            header p {{
                color: var(--text-secondary);
                font-size: 1.1rem;
                font-weight: 400;
            }}

            /* Control Panel / Buttons */
            .controls-panel {{
                background: var(--glass-bg);
                border: 1px solid var(--glass-border);
                border-radius: 20px;
                padding: 1.5rem 2rem;
                backdrop-filter: blur(16px);
                -webkit-backdrop-filter: blur(16px);
                display: flex;
                justify-content: center;
                gap: 1.5rem;
                box-shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.3);
            }}

            .btn {{
                flex: 1;
                max-width: 250px;
                padding: 0.85rem 1.5rem;
                border-radius: 12px;
                border: none;
                font-family: 'Outfit', sans-serif;
                font-size: 1rem;
                font-weight: 600;
                cursor: pointer;
                transition: all 0.3s cubic-bezier(0.16, 1, 0.3, 1);
                display: inline-flex;
                align-items: center;
                justify-content: center;
                gap: 0.5rem;
                text-decoration: none;
            }}

            .btn-real {{
                background: linear-gradient(90deg, #7c3aed 0%, #db2777 100%);
                color: #fff;
                box-shadow: 0 4px 15px rgba(124, 58, 237, 0.4);
            }}

            .btn-real:hover {{
                transform: translateY(-2px);
                box-shadow: 0 6px 20px rgba(124, 58, 237, 0.6);
            }}

            .btn-mock {{
                background: rgba(255, 255, 255, 0.08);
                color: var(--text-primary);
                border: 1px solid rgba(255, 255, 255, 0.1);
            }}

            .btn-mock:hover {{
                background: rgba(255, 255, 255, 0.15);
                transform: translateY(-2px);
            }}

            .btn-discover {{
                background: rgba(6, 182, 212, 0.15);
                color: #22d3ee;
                border: 1px solid rgba(6, 182, 212, 0.3);
                box-shadow: 0 4px 15px rgba(6, 182, 212, 0.1);
            }}

            .btn-discover:hover {{
                background: rgba(6, 182, 212, 0.3);
                transform: translateY(-2px);
                box-shadow: 0 6px 20px rgba(6, 182, 212, 0.25);
            }}

            /* Sources list panel */
            .sources-list-panel {{
                background: var(--glass-bg);
                border: 1px solid var(--glass-border);
                border-radius: 16px;
                padding: 1.25rem 2rem;
                backdrop-filter: blur(16px);
                -webkit-backdrop-filter: blur(16px);
                box-shadow: 0 4px 20px rgba(0, 0, 0, 0.2);
            }}

            .sources-list-panel h3 {{
                font-family: 'Outfit', sans-serif;
                font-size: 1.1rem;
                font-weight: 600;
                color: #a78bfa;
                margin-bottom: 0.75rem;
            }}

            .sources-list-panel ul {{
                list-style: none;
                display: flex;
                flex-wrap: wrap;
                gap: 0.75rem;
            }}

            .sources-list-panel li a {{
                color: var(--text-secondary);
                text-decoration: none;
                font-size: 0.9rem;
                background: rgba(255, 255, 255, 0.04);
                border: 1px solid rgba(255, 255, 255, 0.06);
                padding: 0.35rem 0.75rem;
                border-radius: 8px;
                transition: all 0.2s ease;
                display: inline-block;
            }}

            .sources-list-panel li a:hover {{
                color: #fff;
                background: rgba(255, 255, 255, 0.08);
                border-color: rgba(255, 255, 255, 0.15);
            }}

            /* Report Panel */
            .report-panel {{
                background: var(--glass-bg);
                border: 1px solid var(--glass-border);
                border-radius: 24px;
                padding: 2.5rem;
                backdrop-filter: blur(16px);
                -webkit-backdrop-filter: blur(16px);
                box-shadow: 0 12px 40px 0 rgba(0, 0, 0, 0.4);
                display: flex;
                flex-direction: column;
                gap: 1.5rem;
                min-height: 300px;
            }}

            /* Scanned Report Content Styling */
            .report-content h1 {{
                font-family: 'Outfit', sans-serif;
                font-size: 2.2rem;
                font-weight: 600;
                margin-bottom: 1.5rem;
                border-bottom: 1px solid rgba(255, 255, 255, 0.1);
                padding-bottom: 0.75rem;
                color: #fff;
            }}

            .report-content h2 {{
                font-family: 'Outfit', sans-serif;
                font-size: 1.6rem;
                color: var(--accent-cyan);
                margin: 1.5rem 0 1rem 0;
            }}

            .report-content p {{
                color: var(--text-secondary);
                line-height: 1.6;
                font-size: 1.05rem;
                margin-bottom: 1.5rem;
            }}

            .article-title {{
                margin-top: 1.5rem;
            }}

            .article-title h3 a {{
                color: #fff;
                text-decoration: none;
                font-size: 1.3rem;
                font-weight: 600;
                transition: color 0.2s ease;
            }}

            .article-title h3 a:hover {{
                color: var(--accent-cyan);
            }}

            .article-matters {{
                background: rgba(139, 92, 246, 0.1);
                border-left: 4px solid var(--accent-purple);
                padding: 1rem 1.25rem;
                border-radius: 0 12px 12px 0;
                line-height: 1.5;
                font-size: 1rem;
                color: var(--text-primary);
                margin-bottom: 1.5rem;
            }}

            .matters-label {{
                font-weight: 700;
                color: #a78bfa;
            }}

            .no-report {{
                text-align: center;
                color: var(--text-secondary);
                font-size: 1.1rem;
                margin-top: 5rem;
            }}

            /* Loader Overlay */
            .loader-overlay {{
                position: fixed;
                top: 0;
                left: 0;
                width: 100%;
                height: 100%;
                background: rgba(11, 7, 30, 0.85);
                backdrop-filter: blur(8px);
                display: flex;
                flex-direction: column;
                align-items: center;
                justify-content: center;
                z-index: 1000;
                opacity: 0;
                pointer-events: none;
                transition: opacity 0.3s ease;
            }}

            .loader-overlay.active {{
                opacity: 1;
                pointer-events: auto;
            }}

            .spinner {{
                width: 60px;
                height: 60px;
                border: 4px solid rgba(255, 255, 255, 0.1);
                border-top-color: var(--accent-purple);
                border-radius: 50%;
                animation: spin 1s infinite linear;
                margin-bottom: 1.5rem;
            }}

            @keyframes spin {{
                0% {{ transform: rotate(0deg); }}
                100% {{ transform: rotate(360deg); }}
            }}

            .loader-text {{
                font-family: 'Outfit', sans-serif;
                font-size: 1.25rem;
                color: #fff;
                font-weight: 500;
                animation: pulse 1.5s infinite ease-in-out;
            }}

            @keyframes pulse {{
                0%, 100% {{ opacity: 0.6; }}
                50% {{ opacity: 1; }}
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <header>
                <h1>Tech News AI Filter</h1>
                <p>Automated analysis of Ukrainian technology & AI news</p>
            </header>

            <div class="controls-panel">
                <form action="/scan" method="post" style="display: contents;" onsubmit="showLoader('Scanning RSS feeds & running AI analysis...')">
                    <input type="hidden" name="mock" value="false">
                    <button type="submit" class="btn btn-real">Scan Now (Real Data)</button>
                </form>
                <form action="/scan" method="post" style="display: contents;" onsubmit="showLoader('Injecting mock news & running AI analysis...')">
                    <input type="hidden" name="mock" value="true">
                    <button type="submit" class="btn btn-mock">Run Test Scan (Mock Data)</button>
                </form>
                <form action="/discover" method="post" style="display: contents;" onsubmit="showLoader('Running AI Web Search to discover new RSS sources...')">
                    <button type="submit" class="btn btn-discover">Auto-Discover Sources</button>
                </form>
            </div>

            <div class="sources-list-panel">
                <h3>Active RSS Feeds</h3>
                <ul>
                    {sources_html}
                </ul>
            </div>

            <div class="report-panel">
                <div class="report-content">
                    {report_html}
                </div>
            </div>
        </div>

        <div id="loader" class="loader-overlay">
            <div class="spinner"></div>
            <div id="loader-text" class="loader-text">Analyzing news feed...</div>
        </div>

        <script>
            function showLoader(text) {{
                const loader = document.getElementById('loader');
                const loaderText = document.getElementById('loader-text');
                loaderText.innerText = text;
                loader.classList.add('active');
            }}
        </script>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)

@app.post("/scan")
async def run_scan_route(mock: str = Form("false")):
    use_mock = (mock == "true")
    trigger_scan(use_mock=use_mock)
    return RedirectResponse(url="/", status_code=303)

@app.post("/discover")
async def run_discover_route():
    discover_sources()
    return RedirectResponse(url="/", status_code=303)
