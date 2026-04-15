import os
import time
import json
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler
import requests
from notion_client import Client

OUTPUT_FOLDER = Path("/data/output")  # mount z hosta
OLLAMA_API_BASE = os.getenv("OLLAMA_API_BASE")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:8b")
NOTION_TOKEN = os.getenv("NOTION_TOKEN")
NOTION_DATABASE_ID = os.getenv("NOTION_DATABASE_ID")
NOTION_SUMMARY_PROPERTY = "Summary"  # uprav podle své databáze

# Notion client
notion = Client(auth=NOTION_TOKEN)

def add_summary_to_notion(title, summary):
    try:
        notion.pages.create(
            parent={"database_id": NOTION_DATABASE_ID},
            properties={
                "Name": {"title": [{"text": {"content": title}}]},
                NOTION_SUMMARY_PROPERTY: {"rich_text": [{"text": {"content": summary}}]}
            }
        )
        print(f"[NOTION] Přidáno shrnutí pro: {title}")
    except Exception as e:
        print(f"[ERROR] Notion API selhalo: {e}")

class SummaryHandler(FileSystemEventHandler):
    def on_created(self, event):
        if event.is_directory:
            return
        src_path = Path(event.src_path)
        if src_path.suffix.lower() != ".txt":
            return

        print(f"[DOCKER WATCHDOG] Nový přepis: {src_path}")
        with open(src_path, "r", encoding="utf-8") as f:
            transcript = f.read()

        # Ollama shrnutí
        try:
            url = f"{OLLAMA_API_BASE}/api/generate"
            headers = {"Content-Type": "application/json"}
            data = {
                "model": OLLAMA_MODEL,
                "prompt": f"Shrň následující text jako přepis schůzky v češtině, stručně a jasně:\n\n{transcript}",
                "stream": False
            }
            response = requests.post(url, headers=headers, data=json.dumps(data))
            response.raise_for_status()
            summary = response.json().get("response", "")
            print(f"[SUMMARY] {summary}")

            # zápis do Notion
            add_summary_to_notion(src_path.name, summary)

            # volitelně uložit shrnutí do souboru
            summary_file = src_path.with_name(f"{src_path.stem}_summary.txt")
            with open(summary_file, "w", encoding="utf-8") as f:
                f.write(summary)

        except Exception as e:
            print(f"[ERROR] Ollama selhalo: {e}")

if __name__ == "__main__":
    observer = Observer()
    observer.schedule(SummaryHandler(), str(OUTPUT_FOLDER), recursive=False)
    observer.start()
    print(f"[DOCKER WATCHDOG] Sleduji složku: {OUTPUT_FOLDER}")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()
