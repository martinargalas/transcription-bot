# Transcription bot

Automated meeting transcription pipeline. Watches a folder for new recordings, transcribes them with WhisperX (speaker diarization included), summarizes the content and extracts action items using a local Ollama LLM, then syncs results to Notion.

## How it works

```
Recording saved to OneDrive
        ↓
start_whisperx.sh  (Folder Action trigger)
  – waits for file to finish downloading
  – transcribes with WhisperX large-v3
  – diarizes speakers (SPEAKER_00, SPEAKER_01, …)
  – writes .txt transcript to output/
        ↓
Docker container (main.py)
  – watches output/ for new .txt files
  – sends transcript to local Ollama LLM
  – generates summary + action items in Czech
  – saves result to output/AIsummary/
  – creates or updates a Notion database entry
```

## Requirements

### Local machine
- **macOS** with Folder Actions (to trigger `start_whisperx.sh` automatically)
- **WhisperX** installed in a Python virtual environment
  ```
  pip install whisperx
  ```
- **ffmpeg** (via Homebrew)
  ```
  brew install ffmpeg
  ```
- **Ollama** running locally with a supported model pulled, e.g.:
  ```
  ollama pull qwen3:8b
  ```
- **HuggingFace account** with access granted to the pyannote speaker diarization models:
  - [pyannote/speaker-diarization-3.1](https://huggingface.co/pyannote/speaker-diarization-3.1)
  - [pyannote/segmentation-3.0](https://huggingface.co/pyannote/segmentation-3.0)

### Docker
- **Docker** and **Docker Compose**

### Notion
- A Notion integration token with access to your database
- A Notion database with the following properties:
  - `Name` (title)
  - `Summary` (rich text)
  - `ActionItems` (rich text)

## Setup

### 1. Clone the repo

```bash
git clone https://github.com/your-username/transcription-bot.git
cd transcription-bot
```

### 2. Configure secrets

Copy the example env file and fill in your credentials:

```bash
cp .env.example .env
```

Edit `.env`:

```env
HF_TOKEN=your_huggingface_token_here
OLLAMA_API_BASE=http://host.docker.internal:11434
OLLAMA_MODEL=qwen3:8b
NOTION_TOKEN=your_notion_integration_token_here
NOTION_DATABASE_ID=your_notion_database_id_here
```

### 3. Set up the Folder Action (macOS)

Attach `meetingbot/start_whisperx.sh` as a Folder Action to your OneDrive Meetings folder so it triggers automatically whenever a new recording appears.

1. Right-click your Meetings folder in Finder → Services → Folder Action Setup
2. Add `start_whisperx.sh` as the action script
3. Make the script executable:
   ```bash
   chmod +x meetingbot/start_whisperx.sh
   ```

### 4. Start the Docker container

```bash
docker compose up -d
```

The container watches the `output/` folder and processes any new transcripts automatically.

## Supported audio/video formats

WhisperX accepts any format supported by ffmpeg. The watcher script currently handles:

`mp4` `mp3` `m4a` `wav` `flac` `ogg` `webm`

## Output

For each recording, the pipeline produces:

| File | Description |
|------|-------------|
| `output/<name>.txt` | Full transcript with speaker labels |
| `output/AIsummary/<name>_AI_summary.txt` | AI-generated summary + action items |
| Notion entry | Summary and action items synced to your database |

## Project structure

```
meetingbot_project/
├── .env                        # secrets (not committed)
├── .env.example                # template for secrets
├── docker-compose.yml
├── output/                     # transcripts and summaries (not committed)
└── meetingbot/
    ├── main.py                 # Docker watcher: summarization + Notion sync
    ├── start_whisperx.sh       # Folder Action script: transcription + diarization
    ├── whisperx_watcher.py     # alternative Python-based watcher (not used by default)
    ├── docker_watchdog_ollama.py  # legacy watchdog (superseded by main.py)
    ├── Dockerfile
    └── requirements.txt
```
