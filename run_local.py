#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
AI-Summary: YouTube Video Summarizer with Multilingual Narrative Generation

A local, privacy-respecting tool that transcribes YouTube videos using Whisper,
generates chapter summaries using Ollama LLMs, and creates multilingual narratives.

Author:     Haward Jie
Repository: https://github.com/hawardjie/ai-summary
Created:    2026
License:    MIT License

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

DISCLAIMER:
    This tool is provided for educational and personal use. Users are responsible
    for ensuring their use of this software complies with YouTube's Terms of Service
    and applicable copyright laws. The author is not responsible for any misuse of
    this software or any content processed through it.

DEPENDENCIES:
    - Python 3.11+
    - faster-whisper (Whisper speech recognition)
    - Ollama (local LLM server)
    - yt-dlp (YouTube downloader)
    - ffmpeg (audio/video processing)
    - jinja2 (template engine)
    - requests (HTTP library)
    - python-slugify (filename sanitization)

USAGE:
    python run_local.py "https://youtube.com/watch?v=VIDEO_ID"
    python run_local.py "URL" --language en --output-languages en,zh,es

For more information, see the README.md file or visit the repository.
"""

import argparse
import json
import math
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Optional

import requests
from faster_whisper import WhisperModel
from jinja2 import Environment, FileSystemLoader
from slugify import slugify


WORK = Path("work")
OUTPUT = Path("output")
TEMPLATES = Path("templates")
MEDIA = Path("media")  # Directory for persisted video/audio files

# Language configuration for multilingual output
LANGUAGES = {
    "en": {
        "name": "English",
        "suffix": "-en",
        "labels": {
            "narrative_title": "Narrative",
            "overview": "Overview",
            "content_narrative": "Narrative",
            "key_takeaways": "Key Takeaways",
            "chapter_summary": "Chapter Summary",
            "generated_note": "This narrative was generated from content published on",
        }
    },
    "zh": {
        "name": "Chinese",
        "suffix": "-zh",
        "labels": {
            "narrative_title": "内容叙事",
            "overview": "概述",
            "content_narrative": "内容叙事",
            "key_takeaways": "要点总结",
            "chapter_summary": "章节概要",
            "generated_note": "本叙事基于以下日期发布的内容生成：",
        }
    },
    "es": {
        "name": "Spanish",
        "suffix": "-es",
        "labels": {
            "narrative_title": "Narrativa",
            "overview": "Resumen",
            "content_narrative": "Narrativa",
            "key_takeaways": "Puntos Clave",
            "chapter_summary": "Resumen por Capítulos",
            "generated_note": "Esta narrativa fue generada a partir de contenido publicado el",
        }
    },
    "fr": {
        "name": "French",
        "suffix": "-fr",
        "labels": {
            "narrative_title": "Récit",
            "overview": "Aperçu",
            "content_narrative": "Récit",
            "key_takeaways": "Points Clés",
            "chapter_summary": "Résumé des Chapitres",
            "generated_note": "Ce récit a été généré à partir de contenu publié le",
        }
    },
    "de": {
        "name": "German",
        "suffix": "-de",
        "labels": {
            "narrative_title": "Erzählung",
            "overview": "Überblick",
            "content_narrative": "Erzählung",
            "key_takeaways": "Wichtige Erkenntnisse",
            "chapter_summary": "Kapitelzusammenfassung",
            "generated_note": "Diese Erzählung wurde aus Inhalten generiert, die am folgenden Datum veröffentlicht wurden:",
        }
    },
    "ja": {
        "name": "Japanese",
        "suffix": "-ja",
        "labels": {
            "narrative_title": "ナラティブ",
            "overview": "概要",
            "content_narrative": "ナラティブ",
            "key_takeaways": "重要なポイント",
            "chapter_summary": "章の要約",
            "generated_note": "このナラティブは以下の日付に公開されたコンテンツから生成されました：",
        }
    },
    "ko": {
        "name": "Korean",
        "suffix": "-ko",
        "labels": {
            "narrative_title": "내러티브",
            "overview": "개요",
            "content_narrative": "내러티브",
            "key_takeaways": "핵심 요점",
            "chapter_summary": "장별 요약",
            "generated_note": "이 내러티브는 다음 날짜에 게시된 콘텐츠에서 생성되었습니다:",
        }
    },
    "pt": {
        "name": "Portuguese",
        "suffix": "-pt",
        "labels": {
            "narrative_title": "Narrativa",
            "overview": "Visão Geral",
            "content_narrative": "Narrativa",
            "key_takeaways": "Pontos Principais",
            "chapter_summary": "Resumo dos Capítulos",
            "generated_note": "Esta narrativa foi gerada a partir de conteúdo publicado em",
        }
    },
    "id": {
        "name": "Indonesian",
        "suffix": "-id",
        "labels": {
            "narrative_title": "Narasi",
            "overview": "Ikhtisar",
            "content_narrative": "Narasi",
            "key_takeaways": "Poin-Poin Penting",
            "chapter_summary": "Ringkasan Bab",
            "generated_note": "Narasi ini dihasilkan dari konten yang diterbitkan pada",
        }
    },
}


def run(cmd):
    print(">", " ".join(cmd))
    subprocess.run(cmd, check=True)


def get_video_info(url: str) -> dict:
    out = subprocess.check_output(
        ["yt-dlp", "-J", url],
        text=True,
    )
    data = json.loads(out)
    return {
        "id": data.get("id"),
        "title": data.get("title") or "Untitled",
        "channel": data.get("channel") or data.get("uploader") or "Unknown",
        "webpage_url": data.get("webpage_url") or url,
    }


def parse_timestamp(ts: str) -> float:
    """Parse timestamp string (HH:MM:SS, MM:SS, or seconds) to seconds."""
    if ts is None:
        return None

    ts = ts.strip()
    if not ts:
        return None

    # If it's already a number (seconds)
    try:
        return float(ts)
    except ValueError:
        pass

    # Parse HH:MM:SS or MM:SS format
    parts = ts.split(":")
    if len(parts) == 3:
        h, m, s = parts
        return int(h) * 3600 + int(m) * 60 + float(s)
    elif len(parts) == 2:
        m, s = parts
        return int(m) * 60 + float(s)
    else:
        raise ValueError(f"Invalid timestamp format: {ts}")


def format_timestamp_for_ffmpeg(seconds: float) -> str:
    """Format seconds to HH:MM:SS.mmm for ffmpeg."""
    if seconds is None:
        return None
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    return f"{h:02d}:{m:02d}:{s:06.3f}"


def download_video(url: str, video_id: str) -> Path:
    """Download video file and persist it locally."""
    MEDIA.mkdir(exist_ok=True)
    target = MEDIA / f"{video_id}.%(ext)s"

    # Check if video already exists
    existing = list(MEDIA.glob(f"{video_id}.*"))
    video_exts = [".mp4", ".mkv", ".webm", ".avi", ".mov"]
    existing_videos = [p for p in existing if p.suffix.lower() in video_exts]

    if existing_videos:
        print(f"Video already exists: {existing_videos[0]}")
        return existing_videos[0]

    # Download best quality video+audio
    run([
        "yt-dlp",
        "-f", "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best",
        "--merge-output-format", "mp4",
        "-o", str(target),
        url
    ])

    candidates = list(MEDIA.glob(f"{video_id}.*"))
    videos = [p for p in candidates if p.suffix.lower() in video_exts]
    if not videos:
        raise FileNotFoundError("No video file created by yt-dlp")
    return videos[0]


def download_audio(url: str, video_id: str) -> Path:
    """Download audio file and persist it locally."""
    MEDIA.mkdir(exist_ok=True)
    target = MEDIA / f"{video_id}_audio.%(ext)s"

    # Check if audio already exists
    existing = list(MEDIA.glob(f"{video_id}_audio.*"))
    audio_exts = [".wav", ".mp3", ".m4a", ".aac", ".ogg"]
    existing_audio = [p for p in existing if p.suffix.lower() in audio_exts]

    if existing_audio:
        print(f"Audio already exists: {existing_audio[0]}")
        return existing_audio[0]

    run(["yt-dlp", "-x", "--audio-format", "wav", "-o", str(target), url])
    candidates = list(MEDIA.glob(f"{video_id}_audio.*"))
    wavs = [p for p in candidates if p.suffix.lower() == ".wav"]
    if not wavs:
        raise FileNotFoundError("No WAV file created by yt-dlp")
    return wavs[0]


def normalize_audio(
    input_path: Path,
    video_id: str,
    start_at: Optional[float] = None,
    end_at: Optional[float] = None
) -> Path:
    """Normalize audio and optionally trim based on start/end times."""
    # Create output filename with trim info if applicable
    suffix = ""
    if start_at is not None or end_at is not None:
        start_str = f"{int(start_at or 0)}"
        end_str = f"{int(end_at)}" if end_at else "end"
        suffix = f"_{start_str}-{end_str}"

    out = WORK / f"{video_id}_16k{suffix}.wav"

    # Build ffmpeg command
    cmd = ["ffmpeg", "-y", "-i", str(input_path)]

    # Add trim parameters if specified
    if start_at is not None:
        cmd.extend(["-ss", format_timestamp_for_ffmpeg(start_at)])

    if end_at is not None:
        if start_at is not None:
            # Duration from start point
            duration = end_at - start_at
            cmd.extend(["-t", format_timestamp_for_ffmpeg(duration)])
        else:
            # End time from beginning
            cmd.extend(["-to", format_timestamp_for_ffmpeg(end_at)])

    # Add audio normalization parameters
    cmd.extend(["-ac", "1", "-ar", "16000", str(out)])

    run(cmd)
    return out


def extract_video_clip(
    input_path: Path,
    video_id: str,
    start_at: Optional[float] = None,
    end_at: Optional[float] = None
) -> Optional[Path]:
    """Extract a video clip if trimming is requested."""
    if start_at is None and end_at is None:
        return None  # No trimming needed

    start_str = f"{int(start_at or 0)}"
    end_str = f"{int(end_at)}" if end_at else "end"
    out = MEDIA / f"{video_id}_clip_{start_str}-{end_str}.mp4"

    if out.exists():
        print(f"Video clip already exists: {out}")
        return out

    cmd = ["ffmpeg", "-y", "-i", str(input_path)]

    if start_at is not None:
        cmd.extend(["-ss", format_timestamp_for_ffmpeg(start_at)])

    if end_at is not None:
        if start_at is not None:
            duration = end_at - start_at
            cmd.extend(["-t", format_timestamp_for_ffmpeg(duration)])
        else:
            cmd.extend(["-to", format_timestamp_for_ffmpeg(end_at)])

    cmd.extend(["-c", "copy", str(out)])

    run(cmd)
    return out


def transcribe(audio_path: Path, language: Optional[str] = None) -> tuple[list[dict], str]:
    """
    Transcribe audio file using Whisper.

    Args:
        audio_path: Path to the audio file
        language: Language code (e.g., 'en', 'zh') or None for auto-detection

    Returns:
        Tuple of (transcript segments, detected language code)
    """
    model = WhisperModel(
        "large-v3-turbo",
        device="cpu",
        compute_type="int8",
    )

    segments, info = model.transcribe(
        str(audio_path),
        language=language,  # None enables auto-detection
        vad_filter=True,
        word_timestamps=False,
        beam_size=5,
    )

    # Get detected language from info
    detected_language = info.language
    language_probability = info.language_probability

    print(f"Detected language: {detected_language} (confidence: {language_probability:.1%})")

    rows = []
    for seg in segments:
        text = (seg.text or "").strip()
        if text:
            rows.append({
                "start": round(float(seg.start), 1),
                "end": round(float(seg.end), 1),
                "text": text,
            })
    return rows, detected_language


def chunk_transcript(segments: list[dict], max_chars: int = 1800) -> list[dict]:
    chunks = []
    cur = []
    cur_len = 0

    for seg in segments:
        seg_len = len(seg["text"])
        if cur and cur_len + seg_len > max_chars:
            chunks.append({
                "start": cur[0]["start"],
                "end": cur[-1]["end"],
                "text": "\n".join(x["text"] for x in cur)
            })
            cur = []
            cur_len = 0
        cur.append(seg)
        cur_len += seg_len

    if cur:
        chunks.append({
            "start": cur[0]["start"],
            "end": cur[-1]["end"],
            "text": "\n".join(x["text"] for x in cur)
        })

    return chunks


def ollama_generate(model: str, prompt: str) -> str:
    r = requests.post(
        "http://127.0.0.1:11434/api/generate",
        json={
            "model": model,
            "prompt": prompt,
            "stream": False,
        },
        timeout=600,
    )
    r.raise_for_status()
    return r.json()["response"]


def summarize_chunk(model: str, chunk: dict) -> dict:
    prompt = f"""
你是一个严谨的中文内容总结助手。
请根据下面这段中文转录内容，输出 JSON，不要输出任何额外解释。

要求：
1. 保持原意，不要编造。
2. 输出字段必须是：
{{
  "title": "这一段的小标题",
  "summary": "这一段的2到4句摘要",
  "takeaways": ["要点1", "要点2", "要点3"]
}}

转录内容：
{chunk["text"]}
""".strip()

    raw = ollama_generate(model, prompt)

    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError(f"Chunk summary is not valid JSON:\n{raw}")

    return json.loads(m.group(0))


def summarize_global(model: str, title: str, chapter_summaries: list[dict]) -> dict:
    chapter_text = []
    for i, ch in enumerate(chapter_summaries, 1):
        chapter_text.append(
            f"章节{i}\n标题：{ch['title']}\n摘要：{ch['summary']}\n要点：{'；'.join(ch['takeaways'])}"
        )

    prompt = f"""
你是一个严谨的中文总结助手。
请根据下面多个章节摘要，输出 JSON，不要输出任何额外解释。

输出字段必须是：
{{
  "summary": "整支视频的4到7句摘要",
  "takeaways": ["全片要点1", "全片要点2", "全片要点3", "全片要点4", "全片要点5"]
}}

视频标题：{title}

章节摘要：
{chr(10).join(chapter_text)}
""".strip()

    raw = ollama_generate(model, prompt)
    m = re.search(r"\{.*\}", raw, re.S)
    if not m:
        raise ValueError(f"Global summary is not valid JSON:\n{raw}")

    return json.loads(m.group(0))


def sec_to_mmss(x: float) -> str:
    x = int(x)
    m = x // 60
    s = x % 60
    return f"{m:02d}:{s:02d}"


def generate_narrative(model: str, title: str, chapters: list[dict], transcript_text: str, language: str = "en") -> str:
    """Generate a narrative in the specified language from chapter summaries.

    Args:
        model: Ollama model name
        title: Content title
        chapters: List of chapter summaries
        transcript_text: Original transcript text for context
        language: Language code (e.g., 'en', 'zh', 'es')

    Returns:
        Generated narrative text in the specified language
    """
    lang_config = LANGUAGES.get(language, LANGUAGES["en"])
    lang_name = lang_config["name"]

    chapter_content = []
    for i, ch in enumerate(chapters, 1):
        chapter_content.append(
            f"Chapter {i}: {ch['title']}\n"
            f"Summary: {ch['summary']}\n"
            f"Key points: {'; '.join(ch['takeaways'])}"
        )

    prompt = f"""
You are a skilled writer and storyteller. Based on the following chapter summaries and transcript excerpts, write a compelling, flowing narrative.

IMPORTANT: Write the entire narrative in {lang_name}. The output must be entirely in {lang_name}.

Requirements:
1. Write in a narrative style that flows naturally and engages the reader
2. Weave the key themes and ideas into a cohesive story
3. Include relevant illustrations, stories, or examples mentioned in the content
4. Make it engaging and meaningful
5. Use transitions to connect different sections smoothly
6. The narrative should be approximately 1500-2500 words
7. Do NOT include any JSON formatting or metadata - just write the narrative text directly
8. Write ENTIRELY in {lang_name}

Title: {title}

Chapter Summaries:
{chr(10).join(chapter_content)}

Sample Transcript Excerpts (for context and details):
{transcript_text[:3000]}

Write the narrative now in {lang_name}:
""".strip()

    return ollama_generate(model, prompt)


def build_narrative_markdown(
    meta: dict,
    chapters: list[dict],
    summary: dict,
    narrative: str,
    language: str = "en"
) -> Path:
    """Build narrative markdown file for a specific language."""
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)))
    lang_config = LANGUAGES.get(language, LANGUAGES["en"])
    tpl = env.get_template("narrative.md.j2")

    rendered = tpl.render(
        title=meta["title"],
        url=meta["webpage_url"],
        channel=meta["channel"],
        video_id=meta["id"],
        executive_summary=summary["summary"],
        narrative=narrative,
        takeaways=summary["takeaways"],
        labels=lang_config["labels"],
        chapters=[
            {
                "start": sec_to_mmss(ch["start"]),
                "end": sec_to_mmss(ch["end"]),
                "title": ch["title"],
                "summary": ch["summary"],
            }
            for ch in chapters
        ],
        date=datetime.now().strftime("%Y-%m-%d"),
    )

    slug = slugify(meta["title"])[:80] or meta["id"]
    out = OUTPUT / f"{slug}-narrative{lang_config['suffix']}.md"
    out.write_text(rendered, encoding="utf-8")
    return out


def build_markdown(meta: dict, transcript: list[dict], chapters: list[dict], summary: dict):
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)))
    tpl = env.get_template("summary_page.md.j2")

    rendered = tpl.render(
        title=meta["title"],
        url=meta["webpage_url"],
        channel=meta["channel"],
        video_id=meta["id"],
        summary=summary["summary"],
        takeaways=summary["takeaways"],
        chapters=[
            {
                "start": sec_to_mmss(ch["start"]),
                "end": sec_to_mmss(ch["end"]),
                "title": ch["title"],
                "summary": ch["summary"],
            }
            for ch in chapters
        ],
        transcript=transcript,
    )

    slug = slugify(meta["title"])[:80] or meta["id"]
    out = OUTPUT / f"{slug}.md"
    out.write_text(rendered, encoding="utf-8")
    return out


def parse_args():
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Process YouTube videos and generate multilingual narratives.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_local.py 'https://youtube.com/watch?v=VIDEO_ID'
  python run_local.py 'https://youtube.com/watch?v=VIDEO_ID' --start-at 5:30
  python run_local.py 'https://youtube.com/watch?v=VIDEO_ID' --start-at 5:30 --end-at 1:30:00
  python run_local.py 'https://youtube.com/watch?v=VIDEO_ID' --language en
  python run_local.py 'https://youtube.com/watch?v=VIDEO_ID' -l zh
  python run_local.py 'https://youtube.com/watch?v=VIDEO_ID' --output-languages en,zh
  python run_local.py 'https://youtube.com/watch?v=VIDEO_ID' -o en,zh,es,ja

Timestamp formats:
  - Seconds: 330, 5400.5
  - MM:SS: 5:30, 90:00
  - HH:MM:SS: 1:30:00, 2:15:30

Transcription language codes (for --language):
  - en: English
  - zh: Chinese (Mandarin)
  - yue: Cantonese
  - ja: Japanese
  - ko: Korean
  - es: Spanish
  - (auto-detect if not specified)

Output language codes (for --output-languages):
  - en: English (default)
  - zh: Chinese
  - es: Spanish
  - fr: French
  - de: German
  - ja: Japanese
  - ko: Korean
  - pt: Portuguese
  - id: Indonesian
        """
    )

    parser.add_argument(
        "url",
        help="YouTube video URL to process"
    )
    parser.add_argument(
        "--start-at", "-s",
        dest="start_at",
        type=str,
        default=None,
        help="Start time for transcription (e.g., '5:30', '1:30:00', or '330' seconds)"
    )
    parser.add_argument(
        "--end-at", "-e",
        dest="end_at",
        type=str,
        default=None,
        help="End time for transcription (e.g., '1:30:00', '90:00', or '5400' seconds)"
    )
    parser.add_argument(
        "--model", "-m",
        type=str,
        default="qwen2.5:7b",
        help="Ollama model to use for summarization (default: qwen2.5:7b)"
    )
    parser.add_argument(
        "--skip-video",
        action="store_true",
        help="Skip downloading the video file (only download audio)"
    )
    parser.add_argument(
        "--skip-narrative",
        action="store_true",
        help="Skip generating narratives"
    )
    parser.add_argument(
        "--language", "-l",
        type=str,
        default=None,
        help="Language code for transcription (e.g., 'en', 'zh', 'ja'). If not specified, language is auto-detected."
    )
    parser.add_argument(
        "--output-languages", "-o",
        dest="output_languages",
        type=str,
        default="en",
        help="Comma-separated language codes for output narratives (e.g., 'en', 'en,zh', 'en,zh,es'). Default: en. Supported: en, zh, es, fr, de, ja, ko, pt, id"
    )

    return parser.parse_args()


def main():
    args = parse_args()

    # Parse timestamps
    start_at = parse_timestamp(args.start_at)
    end_at = parse_timestamp(args.end_at)

    # Validate timestamps
    if start_at is not None and end_at is not None and start_at >= end_at:
        print(f"Error: start-at ({args.start_at}) must be less than end-at ({args.end_at})")
        sys.exit(1)

    model_name = args.model

    # Create directories
    WORK.mkdir(exist_ok=True)
    OUTPUT.mkdir(exist_ok=True)
    MEDIA.mkdir(exist_ok=True)

    # Get video info
    meta = get_video_info(args.url)
    print(f"\nProcessing: {meta['title']}")
    print(f"Video ID: {meta['id']}")

    if start_at is not None or end_at is not None:
        start_str = format_timestamp_for_ffmpeg(start_at) if start_at else "00:00:00"
        end_str = format_timestamp_for_ffmpeg(end_at) if end_at else "end"
        print(f"Trimming: {start_str} to {end_str}")

    # Download video (unless skipped)
    if not args.skip_video:
        print("\nDownloading video...")
        video_path = download_video(args.url, meta["id"])
        print(f"Video saved: {video_path}")

        # Extract video clip if trimming
        if start_at is not None or end_at is not None:
            print("\nExtracting video clip...")
            clip_path = extract_video_clip(video_path, meta["id"], start_at, end_at)
            if clip_path:
                print(f"Video clip saved: {clip_path}")

    # Download and process audio
    print("\nDownloading audio...")
    raw_audio = download_audio(args.url, meta["id"])
    print(f"Audio saved: {raw_audio}")

    print("\nNormalizing audio" + (" and trimming..." if start_at or end_at else "..."))
    audio = normalize_audio(raw_audio, meta["id"], start_at, end_at)

    print("\nTranscribing audio...")
    if args.language:
        print(f"Using specified language: {args.language}")
    else:
        print("Language: auto-detecting...")

    transcript, detected_language = transcribe(audio, language=args.language)
    (WORK / f"{meta['id']}_transcript.json").write_text(
        json.dumps(transcript, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    chunks = chunk_transcript(transcript, max_chars=1800)

    chapter_results = []
    for chunk in chunks:
        s = summarize_chunk(model_name, chunk)
        chapter_results.append({
            "start": chunk["start"],
            "end": chunk["end"],
            "title": s["title"],
            "summary": s["summary"],
            "takeaways": s["takeaways"],
        })

    global_summary = summarize_global(model_name, meta["title"], chapter_results)

    (WORK / f"{meta['id']}_chapters.json").write_text(
        json.dumps(chapter_results, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (WORK / f"{meta['id']}_summary.json").write_text(
        json.dumps(global_summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    # Build standard summary markdown
    out = build_markdown(meta, transcript, chapter_results, global_summary)
    print(f"\nSummary output: {out}")

    output_files = [f"  - Summary: {out}"]

    # Generate narratives unless skipped
    if not args.skip_narrative:
        # Parse and validate output languages
        output_langs = [lang.strip().lower() for lang in args.output_languages.split(",")]
        invalid_langs = [lang for lang in output_langs if lang not in LANGUAGES]
        if invalid_langs:
            print(f"Warning: Unknown output language(s): {', '.join(invalid_langs)}")
            print(f"Supported languages: {', '.join(LANGUAGES.keys())}")
            output_langs = [lang for lang in output_langs if lang in LANGUAGES]

        if not output_langs:
            print("No valid output languages specified. Using English (en) as default.")
            output_langs = ["en"]

        # Prepare transcript text for narrative generation
        transcript_text = "\n".join([seg["text"] for seg in transcript])

        # Generate narrative for each requested language
        for lang_code in output_langs:
            lang_name = LANGUAGES[lang_code]["name"]
            print(f"\nGenerating {lang_name} narrative...")

            narrative = generate_narrative(model_name, meta["title"], chapter_results, transcript_text, lang_code)
            (WORK / f"{meta['id']}_narrative_{lang_code}.txt").write_text(narrative, encoding="utf-8")

            out_path = build_narrative_markdown(meta, chapter_results, global_summary, narrative, lang_code)
            print(f"{lang_name} narrative: {out_path}")
            output_files.append(f"  - {lang_name} Narrative: {out_path}")

    # Print summary
    print(f"\n{'='*50}")
    print("Done! Generated files:")
    for f in output_files:
        print(f)

    print(f"\nMedia files stored in: {MEDIA}/")
    print(f"Working files stored in: {WORK}/")


if __name__ == "__main__":
    main()

