# AI-Summary

**A local, privacy-respecting YouTube video summarizer with multilingual narrative generation**

Transform any YouTube video into structured summaries and flowing narratives in multiple languages — all running locally on your computer with no cloud APIs or subscriptions required.

---

## Features

- **Automatic Language Detection** — Whisper automatically detects the spoken language with confidence scoring
- **99+ Transcription Languages** — Support for virtually any spoken language via OpenAI's Whisper
- **Multilingual Output** — Generate narratives in 9 languages: English, Chinese, Spanish, French, German, Japanese, Korean, Portuguese, Indonesian
- **Chapter Summaries** — Automatic chapter detection with titles, summaries, and key takeaways
- **Privacy-First** — Everything runs locally; no data leaves your computer
- **Cross-Platform** — Works on macOS and Windows

---

## Table of Contents

- [Requirements](#requirements)
- [Installation](#installation)
  - [macOS](#macos-installation)
  - [Windows](#windows-installation)
- [Quick Start](#quick-start)
- [Usage](#usage)
  - [Basic Usage](#basic-usage)
  - [Language Options](#language-options)
  - [Time Range Processing](#time-range-processing)
  - [All Options](#all-options)
- [Output Files](#output-files)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [License](#license)
- [Author](#author)

---

## Requirements

### macOS
- macOS 10.15 or later
- 8GB RAM minimum (16GB recommended)
- 10GB free disk space
- Homebrew package manager

### Windows
- Windows 10 (version 1903+) or Windows 11
- 8GB RAM minimum (16GB recommended)
- 10GB free disk space
- Optional: NVIDIA GPU with CUDA for faster transcription

---

## Installation

### macOS Installation

1. **Install system dependencies:**
   ```bash
   brew install python@3.11 yt-dlp ffmpeg
   ```

2. **Install Ollama:**
   - Download from [https://ollama.com](https://ollama.com)
   - Drag to Applications and launch
   - Pull the language model:
     ```bash
     ollama pull qwen2.5:7b
     ```

3. **Clone and set up the project:**
   ```bash
   git clone https://github.com/hawardjie/ai-summary.git
   cd ai-summary
   python3.11 -m venv .venv
   source .venv/bin/activate
   pip install --upgrade pip
   pip install faster-whisper jinja2 requests python-slugify
   ```

### Windows Installation

1. **Install system dependencies:**
   ```powershell
   winget install Python.Python.3.11
   winget install yt-dlp.yt-dlp
   winget install Gyan.FFmpeg
   ```

2. **Install Ollama:**
   - Download from [https://ollama.com/download/windows](https://ollama.com/download/windows)
   - Run the installer and launch Ollama
   - Pull the language model:
     ```powershell
     ollama pull qwen2.5:7b
     ```

3. **Clone and set up the project:**
   ```powershell
   git clone https://github.com/hawardjie/ai-summary.git
   cd ai-summary
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   pip install --upgrade pip
   pip install faster-whisper jinja2 requests python-slugify
   ```

---

## Quick Start

```bash
# Activate virtual environment (macOS/Linux)
source .venv/bin/activate

# Activate virtual environment (Windows PowerShell)
.venv\Scripts\Activate.ps1

# Process a YouTube video
python run_local.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

---

## Usage

### Basic Usage

```bash
# Process a video with default settings (English output)
python run_local.py "https://www.youtube.com/watch?v=VIDEO_ID"
```

### Language Options

**Transcription Language** (`--language` / `-l`):
Specify the spoken language in the video, or let Whisper auto-detect.

```bash
# Auto-detect language (default)
python run_local.py "URL"

# Specify Chinese
python run_local.py "URL" -l zh

# Specify Japanese
python run_local.py "URL" --language ja
```

**Output Languages** (`--output-languages` / `-o`):
Generate narratives in one or more languages.

```bash
# English only (default)
python run_local.py "URL"

# English and Chinese
python run_local.py "URL" -o en,zh

# Multiple languages
python run_local.py "URL" -o en,zh,es,fr,ja

# All 9 supported languages
python run_local.py "URL" -o en,zh,es,fr,de,ja,ko,pt,id
```

**Supported Output Languages:**

| Code | Language    |
|------|-------------|
| `en` | English     |
| `zh` | Chinese     |
| `es` | Spanish     |
| `fr` | French      |
| `de` | German      |
| `ja` | Japanese    |
| `ko` | Korean      |
| `pt` | Portuguese  |
| `id` | Indonesian  |

### Time Range Processing

Process only a portion of the video:

```bash
# Start at 5 minutes 30 seconds
python run_local.py "URL" --start-at 5:30

# Process from 5:30 to 1:30:00
python run_local.py "URL" --start-at 5:30 --end-at 1:30:00

# Using seconds
python run_local.py "URL" -s 330 -e 5400
```

### All Options

```
usage: run_local.py [-h] [--start-at START_AT] [--end-at END_AT]
                    [--model MODEL] [--skip-video] [--skip-narrative]
                    [--language LANGUAGE] [--output-languages OUTPUT_LANGUAGES]
                    url

positional arguments:
  url                   YouTube video URL to process

options:
  -h, --help            Show help message and exit
  --start-at, -s        Start time (e.g., '5:30', '1:30:00', or '330')
  --end-at, -e          End time (e.g., '1:30:00', '90:00', or '5400')
  --model, -m           Ollama model (default: qwen2.5:7b)
  --skip-video          Skip downloading video (audio only)
  --skip-narrative      Skip narrative generation (summary only)
  --language, -l        Transcription language code (auto-detect if omitted)
  --output-languages, -o
                        Output language codes, comma-separated (default: en)
```

---

## Output Files

After processing, files are organized in three directories:

### `output/`
- `video-title.md` — Main summary with executive summary, key takeaways, chapter breakdown, and full transcript
- `video-title-narrative-en.md` — English narrative
- `video-title-narrative-zh.md` — Chinese narrative (if requested)
- Additional narrative files for each requested language

### `media/`
- Downloaded video files (MP4)
- Audio files (WAV)
- Trimmed clips (if using time ranges)

### `work/`
- `{video-id}_transcript.json` — Raw transcript data
- `{video-id}_chapters.json` — Chapter summaries
- `{video-id}_summary.json` — Global summary
- `{video-id}_narrative_{lang}.txt` — Raw narrative text

---

## Configuration

### Changing the LLM Model

Use a different Ollama model for summarization:

```bash
python run_local.py "URL" --model llama3.2:latest
python run_local.py "URL" --model mistral:7b
```

### Adding New Output Languages

Edit `run_local.py` and add an entry to the `LANGUAGES` dictionary:

```python
LANGUAGES = {
    # ... existing languages ...
    "vi": {
        "name": "Vietnamese",
        "suffix": "-vi",
        "labels": {
            "narrative_title": "Nội dung tường thuật",
            "overview": "Tổng quan",
            "content_narrative": "Nội dung tường thuật",
            "key_takeaways": "Điểm chính",
            "chapter_summary": "Tóm tắt chương",
            "generated_note": "Nội dung này được tạo từ video đăng ngày",
        }
    },
}
```

### Customizing Templates

Edit the Jinja2 templates in `templates/`:
- `summary_page.md.j2` — Main summary format
- `narrative.md.j2` — Narrative format (uses language-specific labels)

---

## Troubleshooting

### "Ollama connection refused"
Make sure Ollama is running:
- **macOS**: Look for the llama icon in the menu bar
- **Windows**: Check the system tray or run `ollama serve`

### "Model not found"
Download the model:
```bash
ollama pull qwen2.5:7b
```

### "yt-dlp not found" (Windows)
Add yt-dlp to your PATH or use the full path to the executable.

### Slow transcription
- First run downloads the Whisper model (~3GB)
- **macOS**: Apple Silicon Macs are much faster
- **Windows**: Install CUDA support for NVIDIA GPUs:
  ```bash
  pip install faster-whisper[cuda]
  ```

### Out of memory
- Close other applications
- Use `--start-at` and `--end-at` to process in segments
- Try a smaller Whisper model by editing `run_local.py`

### Encoding errors (Windows)
Run with UTF-8 encoding:
```powershell
python -X utf8 run_local.py "URL"
```

---

## Project Structure

```
ai-summary/
├── run_local.py          # Main application script
├── README.md             # This file
├── article_medium.md     # Detailed tutorial article
├── templates/
│   ├── summary_page.md.j2    # Summary template
│   └── narrative.md.j2       # Narrative template
├── output/               # Generated summaries (created on first run)
├── media/                # Downloaded media (created on first run)
└── work/                 # Intermediate files (created on first run)
```

---

## License

MIT License

Copyright (c) 2026 Haward Jie

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

## Disclaimer

This tool is provided for educational and personal use. Users are responsible for ensuring their use complies with YouTube's Terms of Service and applicable copyright laws. The author is not responsible for any misuse of this software.

---

## Author

**Haward Jie**

- GitHub: [https://github.com/hawardjie](https://github.com/hawardjie)
- Repository: [https://github.com/hawardjie/ai-summary](https://github.com/hawardjie/ai-summary)

---

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit your changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## Acknowledgments

- [OpenAI Whisper](https://github.com/openai/whisper) — Speech recognition model
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper) — Optimized Whisper implementation
- [Ollama](https://ollama.com) — Local LLM server
- [yt-dlp](https://github.com/yt-dlp/yt-dlp) — YouTube downloader
- [Qwen2.5](https://github.com/QwenLM/Qwen2.5) — Multilingual language model by Alibaba
