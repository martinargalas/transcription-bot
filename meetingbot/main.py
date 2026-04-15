import os
import time
from pathlib import Path
import requests
import json
import re
from notion_client import Client
from watchdog.observers.polling import PollingObserver as Observer
from watchdog.events import FileSystemEventHandler

# -------------------------
# 🔧 Konfigurace
# -------------------------
WATCH_FOLDER = "/data/output"
AI_SUMMARY_FOLDER = Path(WATCH_FOLDER) / "AIsummary"
AI_SUMMARY_FOLDER.mkdir(parents=True, exist_ok=True)

OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE", "http://host.docker.internal:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:14b")
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")

NOTION_SUMMARY_PROPERTY = "Summary"
NOTION_ACTION_PROPERTY = "ActionItems"

# -------------------------
# 🧠 Notion helper
# -------------------------
notion = Client(auth=NOTION_TOKEN)

def add_or_update_notion_page(title, summary, action_items):
    """
    Najde existující stránku podle názvu a aktualizuje ji.
    Pokud neexistuje, vytvoří novou.
    """
    try:
        results = notion.databases.query(
            **{
                "database_id": NOTION_DATABASE_ID,
                "filter": {"property": "Name", "title": {"equals": title}},
            }
        ).get("results", [])

        properties = {
            "Name": {"title": [{"text": {"content": title}}]},
            NOTION_SUMMARY_PROPERTY: {
                "rich_text": [{"text": {"content": summary[:1000]}}]
            },
            NOTION_ACTION_PROPERTY: {
                "rich_text": [{"text": {"content": action_items[:1000]}}]
                if action_items
                else {"rich_text": []},
            },
        }

        if results:
            page_id = results[0]["id"]
            notion.pages.update(page_id=page_id, properties=properties)
            print(f"[NOTION] 🔄 Aktualizováno: {title}")
        else:
            notion.pages.create(
                parent={"database_id": NOTION_DATABASE_ID},
                properties=properties,
            )
            print(f"[NOTION] ➕ Vytvořeno: {title}")

    except Exception as e:
        print(f"[ERROR] ❌ Chyba při zápisu do Notion: {e}")


# -------------------------
# 💬 Funkce pro Ollama
# -------------------------
def summarize_with_ollama(text, prompt_type="summary"):
    if not text or text.strip() == "":
        raise ValueError("⚠️ Text přepisu je prázdný – zkontroluj vstupní soubor.")

    url = f"{OLLAMA_API_BASE}/api/generate"
    headers = {"Content-Type": "application/json"}

    if prompt_type == "summary":
        prompt = (
            "Shrň následující přepis meetingu do češtiny.\n"
            "Piš přehledně, stručně a jen podle skutečného obsahu.\n"
            "Nepřidávej žádné vysvětlování, překlady nebo meta-komentáře.\n"
            "Odpověz výhradně česky.\n\n"
            "PŘEPIS:\n"
            f"{text}\n\n"
            "🧠 Shrni ho do maximálně 1000 znaků, jako přehled hlavních bodů."
        )
    else:  # action_items
        prompt = (
            "Z následujícího přepisu meetingu vyhledej konkrétní úkoly (akční body):\n"
            "kdo má co udělat, do kdy – pokud je to uvedeno.\n"
            "Odpověz pouze seznamem bodů v češtině, bez úvodu.\n\n"
            "PŘEPIS:\n"
            f"{text}\n\n"
            "✅ Vypiš konkrétní akční body (max 1000 znaků)."
        )

    data = {"model": OLLAMA_MODEL, "prompt": prompt, "stream": False}

    resp = requests.post(url, headers=headers, data=json.dumps(data))
    if resp.status_code != 200:
        raise Exception(f"Ollama API error: {resp.text}")

    try:
        response_json = resp.json()
        content = response_json.get("response", "").strip()
    except Exception:
        content = resp.text.strip()

    # odstraníme vnitřní myšlenkové bloky modelu
    content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()

    return content


# -------------------------
# 📂 Watchdog handler
# -------------------------
class TextHandler(FileSystemEventHandler):
    def process(self, event):
        if event.is_directory:
            return
        src_path = Path(event.src_path)
        if src_path.suffix.lower() != ".txt":
            return

        print(f"[📄] Nový přepis detekován: {src_path.name}")

        try:
            text = src_path.read_text(encoding="utf-8", errors="replace")
        except Exception as e:
            print(f"[ERROR] Nelze načíst soubor {src_path}: {e}")
            return

        if not text.strip():
            print(f"[WARN] Soubor {src_path} je prázdný – přeskočeno.")
            return

        try:
            summary = summarize_with_ollama(text, prompt_type="summary")
            action_items = summarize_with_ollama(text, prompt_type="action_items")

            # Uložit plnou verzi do AIsummary složky
            ai_summary_file = AI_SUMMARY_FOLDER / f"{src_path.stem}_AI_summary.txt"
            with open(ai_summary_file, "w", encoding="utf-8") as f:
                f.write("🧠 SHRNUTÍ MEETINGU (česky)\n")
                f.write("=" * 40 + "\n\n")
                f.write(summary + "\n\n")
                f.write("✅ AKČNÍ BODY (česky)\n")
                f.write("=" * 40 + "\n\n")
                f.write(action_items or "Žádné akční body nebyly nalezeny.\n")

            print(f"[💾] Uloženo do: {ai_summary_file}")

            # Poslat do Notion
            add_or_update_notion_page(src_path.stem, summary, action_items)

        except Exception as e:
            print(f"[ERROR] Shrnutí nebo zápis selhal: {e}")

    def on_created(self, event):
        self.process(event)

    def on_modified(self, event):
        self.process(event)


# -------------------------
# 🚀 Spuštění
# -------------------------
if __name__ == "__main__":
    Path(WATCH_FOLDER).mkdir(parents=True, exist_ok=True)
    print(f"[👀] Sleduji složku: {WATCH_FOLDER}")

    event_handler = TextHandler()
    observer = Observer()
    observer.schedule(event_handler, WATCH_FOLDER, recursive=False)
    observer.start()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()

    observer.join()
