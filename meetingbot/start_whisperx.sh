#!/bin/zsh

# -----------------------------
# WhisperX Folder Action Script (QuickTime fix, bez kontroly stability)
# -----------------------------

# 1️⃣ Load secrets from .env
set -a
source "/Volumes/Data 1/martinargalasxt/meetingbot_project/.env"
set +a

# 2️⃣ Přidání cesty pro ffmpeg (Homebrew na Mac M1/M2)
export PATH="/opt/homebrew/bin:$PATH"

# 3️⃣ Plná cesta k whisperx ve virtuálním prostředí
WHISPERX_BIN="/Volumes/Data/martinargalasxt/whisperx_env/bin/whisperx"

# 4️⃣ Výstupní složka
OUTPUT_DIR="/Volumes/Data 1/martinargalasxt/meetingbot_project/output"

# 5️⃣ Parametry čekání
CHECK_INTERVAL=5      # sekundy mezi kontrolami čitelnosti
MAX_CHECKS=12         # kolikrát kontrolovat čitelnost souboru

# -----------------------------
# Pomocné funkce
# -----------------------------
is_file_readable() {
    local file="$1"
    ffmpeg -nostdin -i "$file" -f null - > /dev/null 2>&1
    return $?
}

# Otevře QuickTime Player na soubor a hned ho zavře (OneDrive fix)
open_quicktime_once() {
    local file="$1"
    osascript <<EOF
tell application "QuickTime Player"
    open POSIX file "$file"
    delay 0.5
    close (every document whose name is "$(basename "$file")")
end tell
EOF
}

# -----------------------------
# Zpracování souborů předaných Folder Action
# -----------------------------
for f in "$@"; do
    if [[ "$f" == *.mp3 ]] || [[ "$f" == *.mp4 ]]; then
        echo "🧠 Detekován soubor $f" >> ~/whisperx.log

        # 🔹 Natvrdo počkáme 30s po detekci souboru (OneDrive)
        echo "⏱ Počkáme 30s, aby OneDrive dokončil stahování..." >> ~/whisperx.log
        sleep 30

        # 🔹 Spustíme QuickTime Player a zavřeme soubor (OneDrive fix)
        echo "🎬 Spouštíme QuickTime pro OneDrive fix..." >> ~/whisperx.log
        open_quicktime_once "$f"

        # 🔹 Kontrola čitelnosti ffmpegem
        echo "🔓 Kontrola čitelnosti souboru..." >> ~/whisperx.log
        readable=0
        for i in $(seq 1 $MAX_CHECKS); do
            if is_file_readable "$f"; then
                readable=1
                break
            fi
            echo "⚠️ Soubor $f stále nelze přečíst, čekám $CHECK_INTERVAL s…" >> ~/whisperx.log
            sleep $CHECK_INTERVAL
        done

        if [[ $readable -eq 0 ]]; then
            echo "❌ Soubor $f nelze načíst, přeskočeno." >> ~/whisperx.log
            continue
        fi

        # 🔹 Spuštění WhisperX
        echo "🧠 Zpracovávám $f" >> ~/whisperx.log
        {
            echo "🚀 Spouštím WhisperX: $(date)"
            echo "Soubor: $f"
            echo "-----------------------------"
        } >> ~/whisperx.log

        "$WHISPERX_BIN" "$f" \
            --model large-v3 \
            --output_dir "$OUTPUT_DIR" \
            --output_format txt \
            --diarize \
            --compute_type int8 \
            --device cpu \
            --hf_token "$HF_TOKEN" >> ~/whisperx.log 2>&1

        STATUS=$?
        if [[ $STATUS -eq 0 ]]; then
            echo "✅ Hotovo: $f" >> ~/whisperx.log
        else
            echo "❌ Chyba při zpracování $f (exit code: $STATUS)" >> ~/whisperx.log
        fi

        echo "🏁 WhisperX dokončil běh $(date)" >> ~/whisperx.log
        echo "-----------------------------" >> ~/whisperx.log
    fi
done
