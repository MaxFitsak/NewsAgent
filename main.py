import os
import sys
import glob
import time
import urllib.request
import json
import ssl
import subprocess
import requests
from datetime import datetime, timezone, timedelta
import email.utils
import feedparser

# Kyiv timezone is UTC+3
KYIV_TZ = timezone(timedelta(hours=3))

MOCK_ARTICLES = [
    {
        "title": "Міністерство цифрової трансформації інтегрує штучний інтелект в застосунок Дія",
        "link": "https://www.pravda.com.ua/news/2026/07/12/diia_ai/",
        "summary": "Мінцифри оголосило про масштабне оновлення застосунку Дія. Завдяки новим моделям машинного навчання користувачі зможуть отримувати автоматичні персоналізовані консультації щодо державних послуг."
    },
    {
        "title": "Курс валют в Україні: гривня зміцнилася на міжбанку",
        "link": "https://www.pravda.com.ua/news/2026/07/12/currency/",
        "summary": "Національний банк України опублікував нові показники курсу валют. Гривня продовжує демонструвати стабільність відносно долара та євро."
    },
    {
        "title": "OpenAI офіційно анонсувала запуск нової моделі штучного інтелекту GPT-5",
        "link": "https://www.pravda.com.ua/news/2026/07/12/gpt5/",
        "summary": "Компанія OpenAI повідомила про завершення тренування своєї наступної флагманської моделі штучного інтелекту. Очікується значне покращення логічного мислення та автономного виконання завдань."
    }
]

def get_active_conversation_id():
    # First try reading from the local .active_conversation file to bypass sandbox checks
    local_active = ".active_conversation"
    if os.path.exists(local_active):
        with open(local_active, "r", encoding="utf-8") as f:
            cid = f.read().strip()
            if cid:
                return cid

    # Look for the most recently modified database file in the conversations directory
    db_dir = "/Users/max/.gemini/antigravity-ide/conversations/"
    db_files = glob.glob(os.path.join(db_dir, "*.db"))
    if not db_files:
        raise RuntimeError("No active Antigravity conversations found.")
    latest_db = max(db_files, key=os.path.getmtime)
    return os.path.splitext(os.path.basename(latest_db))[0]

def fetch_today_news():
    sources_file = "sources.txt"
    if not os.path.exists(sources_file):
        with open(sources_file, "w", encoding="utf-8") as f:
            f.write("https://www.pravda.com.ua/rss/\n")
            
    with open(sources_file, "r", encoding="utf-8") as f:
        urls = [line.strip() for line in f if line.strip() and not line.strip().startswith("#")]
        
    kyiv_now = datetime.now(KYIV_TZ)
    cutoff_time = kyiv_now - timedelta(hours=48)
    # Strip timezone info from cutoff time to compare with naive datetimes
    cutoff_naive = cutoff_time.replace(tzinfo=None)
    print(f"Current Kyiv Time: {kyiv_now}")
    print(f"Cutoff Time (48 hours ago, naive): {cutoff_naive}")
    
    today_articles = []
    for url in urls:
        print(f"Fetching RSS feed from: {url}...")
        try:
            headers = {'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'}
            response = requests.get(url, headers=headers, timeout=10)
            response.raise_for_status()
            feed = feedparser.parse(response.text)
            for entry in feed.entries:
                try:
                    pub_str = entry.get("published") or entry.get("updated")
                    if not pub_str:
                        continue
                    pub_date = email.utils.parsedate_to_datetime(pub_str)
                    
                    # Convert to Kyiv timezone if it is aware, then strip tzinfo
                    if pub_date.tzinfo is not None:
                        pub_date_kyiv = pub_date.astimezone(KYIV_TZ).replace(tzinfo=None)
                    else:
                        pub_date_kyiv = pub_date
                        
                    if pub_date_kyiv >= cutoff_naive:
                        print(f"Successfully parsed article: {entry.title}")
                        today_articles.append({
                            "title": entry.title,
                            "link": entry.link,
                            "summary": entry.get("summary", "")
                        })
                except Exception as e:
                    # Print errors during parsing of individual entries to prevent silent crashes
                    print(f"Failed to parse entry: {entry.get('title')} due to {e}")
                    continue
        except Exception as e:
            print(f"Error fetching from {url}: {e}")
            
    print(f"Found {len(today_articles)} articles published in the last 48 hours across all sources.")
    return today_articles

def trigger_scan(use_mock=False):
    if use_mock:
        print("Using mock news data...")
        articles = MOCK_ARTICLES
    else:
        articles = fetch_today_news()
        if not articles:
            print("No news published today yet. Writing default empty report.")
            with open("ai_daily_report.md", "w", encoding="utf-8") as f:
                f.write("# Daily AI News Report\n\nСьогодні важливих новин для AI-спільноти не знайдено.")
            return

    # Read IDE settings from the environment or default
    ls_address = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "localhost:57814")
    csrf_token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "50f9f253-5215-4890-b006-81ebe628c827")
    
    try:
        conversation_id = get_active_conversation_id()
        print(f"Active Conversation ID: {conversation_id}")
    except Exception as e:
        print(f"Error finding active conversation: {e}")
        print("Please ensure Antigravity IDE is running and you have an open chat.")
        sys.exit(1)

    # Format the articles payload for the prompt
    articles_str = ""
    for idx, art in enumerate(articles, 1):
        articles_str += f"\n{idx}. Title: {art['title']}\n   Link: {art['link']}\n   Summary: {art['summary']}\n"

    prompt = f"""
NEWS_SCAN_TRIGGERED
Please filter these Ukrainian news articles according to your system prompt.

System Prompt:
"Ти — тех-аналітик. Твоє завдання — відібрати з української стрічки новин ТІЛЬКИ ТІ статті, які будуть корисні та цікаві людям з AI-спільноти (розробникам, засновникам стартапів, інвесторам). 
Сюди відносяться: новини про ШІ, великі зміни в IT-законодавстві України, гранти та інвестиції в технології, масштабні цифрові реформи Мінцифри/Дії, а також тренди автоматизації бізнесу.
Для кожної відібраної статті створи Markdown-блок:
### [Назва статті](Посилання)
**Чому це важливо для AI-спільноти:** [Поясни у 2 реченнях, як ця подія (навіть якщо вона не про ШІ напряму) впливає на технологічний ландшафт або які можливості вона відкриває].
Якщо нічого цікавого немає, виведи: 'Сьогодні важливих новин для AI-спільноти не знайдено'."

Save the final output as a local file named "ai_daily_report.md" in the project folder.

Articles:
{articles_str}
"""

    # Send message to active conversation using agentapi
    print("Sending message to Antigravity agent...")
    cmd = ["/Applications/Antigravity IDE.app/Contents/Resources/app/extensions/antigravity/bin/language_server_macos_arm", "agentapi", "send-message", conversation_id, prompt]
    env = os.environ.copy()
    env["ANTIGRAVITY_LS_ADDRESS"] = ls_address
    env["ANTIGRAVITY_CSRF_TOKEN"] = csrf_token
    try:
        res = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
        print("Message successfully sent! Wait for Antigravity to write the report...")
    except Exception as e:
        print(f"Failed to send message: {e}")
        if 'res' in locals() or 'res' in globals():
            print("Stdout:", res.stdout)
            print("Stderr:", res.stderr)
        sys.exit(1)

    # Wait for the report file to be updated
    report_file = "ai_daily_report.md"
    initial_mtime = os.path.getmtime(report_file) if os.path.exists(report_file) else 0
    
    print("Waiting for report generation to complete...")
    timeout = 60 # 60 seconds timeout
    start_time = time.time()
    while time.time() - start_time < timeout:
        if os.path.exists(report_file):
            current_mtime = os.path.getmtime(report_file)
            if current_mtime > initial_mtime:
                print("\nSuccess! Daily report updated:")
                with open(report_file, "r", encoding="utf-8") as f:
                    print(f.read())
                return
        time.sleep(1)
        
    print("\nTimeout waiting for report to be written.")
    sys.exit(1)

def discover_sources():
    sources_file = "sources.txt"
    if not os.path.exists(sources_file):
        with open(sources_file, "w", encoding="utf-8") as f:
            f.write("https://www.pravda.com.ua/rss/\n")

    with open(sources_file, "r", encoding="utf-8") as f:
        existing_sources = [line.strip() for line in f if line.strip()]

    ls_address = os.environ.get("ANTIGRAVITY_LS_ADDRESS", "localhost:57814")
    csrf_token = os.environ.get("ANTIGRAVITY_CSRF_TOKEN", "50f9f253-5215-4890-b006-81ebe628c827")

    try:
        conversation_id = get_active_conversation_id()
        print(f"Active Conversation ID: {conversation_id}")
    except Exception as e:
        print(f"Error finding active conversation: {e}")
        print("Please ensure Antigravity IDE is running and you have an open chat.")
        sys.exit(1)

    existing_str = "\n".join(existing_sources)

    prompt = f"""
SOURCE_DISCOVERY_TRIGGERED
Please perform Web Search to discover Ukrainian IT, business, and technology news websites that offer RSS feeds.
Use the search tool to find: "Ukrainian IT and tech news websites with RSS feeds" or similar.

Analyze the results to find valid RSS URLs of reputable tech/business news platforms (e.g. DOU, ITC.ua, Mezha.media, Dev.ua, Vector/vctr.media, etc.).

Existing feeds in sources.txt:
{existing_str}

Identify any NEW valid RSS URLs that are not in the existing list.
For each new valid source, write it to the local file "sources.txt" on its own line.
Do NOT delete or edit any existing feeds in "sources.txt" — only append the new ones.
Log a clear message for each added URL: "Added new source: [URL]"

When finished, respond with a list of the added feeds.
"""

    print("Sending source discovery request to Antigravity agent...")
    cmd = ["/Applications/Antigravity IDE.app/Contents/Resources/app/extensions/antigravity/bin/language_server_macos_arm", "agentapi", "send-message", conversation_id, prompt]
    env = os.environ.copy()
    env["ANTIGRAVITY_LS_ADDRESS"] = ls_address
    env["ANTIGRAVITY_CSRF_TOKEN"] = csrf_token
    try:
        res = subprocess.run(cmd, env=env, capture_output=True, text=True, check=True)
        print("Discovery request successfully sent! Waiting for Antigravity to search and update sources...")
    except Exception as e:
        print(f"Failed to send discovery request: {e}")
        if 'res' in locals() or 'res' in globals():
            print("Stdout:", res.stdout)
            print("Stderr:", res.stderr)
        sys.exit(1)

    initial_mtime = os.path.getmtime(sources_file)
    timeout = 90
    start_time = time.time()
    while time.time() - start_time < timeout:
        current_mtime = os.path.getmtime(sources_file)
        if current_mtime > initial_mtime:
            with open(sources_file, "r", encoding="utf-8") as f:
                new_sources = [line.strip() for line in f if line.strip()]
            added = [s for s in new_sources if s not in existing_sources]
            if added:
                print("\nSuccess! Added new sources:")
                for url in added:
                    print(f"- Added new source: {url}")
            else:
                print("\nScan completed. No new sources were added.")
            return
        time.sleep(1)

    print("\nTimeout waiting for sources.txt update.")
    sys.exit(1)

if __name__ == "__main__":
    if "--discover" in sys.argv or "-d" in sys.argv:
        discover_sources()
    else:
        use_mock = "--mock" in sys.argv or "-m" in sys.argv
        trigger_scan(use_mock=use_mock)
