import time
from pathlib import Path
import subprocess

WATCH_FOLDER = Path("/Volumes/Data/martinargalasxt/Library/CloudStorage/OneDrive-Personal/Documents/Recordings/Meetings")
CHECK_INTERVAL = 5
WHISPERX_CMD = "whisperx"
FIXED_WAIT_AFTER_DETECT = 30  # pevné čekání 30 sekund

def wait_for_file_download(file_path: Path):
    """Čeká, dokud soubor neroste, tj. dokud se nestahuje z OneDrive."""
    print(f"⏳ Detekován nový soubor: {file_path.name}")
    print(f"⏱ Čekám {FIXED_WAIT_AFTER_DETECT} sekund, než začnu kontrolovat stahování...")
    time.sleep(FIXED_WAIT_AFTER_DETECT)

    last_size = -1
    stable_counter = 0

    while stable_counter < 3:  # soubor musí být 3x po sobě stejné velikosti
        if not file_path.exists():
            stable_counter = 0
            time.sleep(CHECK_INTERVAL)
            continue

        current_size = file_path.stat().st_size
        if current_size == last_size:
            stable_counter += 1
        else:
            stable_counter = 0
            last_size = current_size
        time.sleep(CHECK_INTERVAL)

    print(f"✅ Soubor {file_path.name} je stažený a stabilní.")

def process_with_whisperx(file_path: Path):
    print(f"🚀 Spouštím WhisperX: {file_path.name}")
    try:
        subprocess.run([WHISPERX_CMD, str(file_path)], check=True)
        print(f"✅ Hotovo: {file_path.name}")
    except subprocess.CalledProcessError as e:
        print(f"❌ Chyba při zpracování {file_path.name}: {e}")

def main():
    processed_files = set()
    while True:
        for ext in ("*.mp4", "*.mp3", "*.m4a", "*.wav", "*.flac", "*.ogg", "*.webm"):
            for file_path in WATCH_FOLDER.glob(ext):
                if file_path in processed_files:
                    continue
                wait_for_file_download(file_path)
                process_with_whisperx(file_path)
                processed_files.add(file_path)
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    main()
