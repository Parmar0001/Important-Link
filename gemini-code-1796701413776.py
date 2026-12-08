import os
import zipfile
import py_compile
import shutil

print("CWD:", os.getcwd())

project_dir = "streamtube_python315"
if os.path.exists(project_dir):
    shutil.rmtree(project_dir)

os.makedirs(os.path.join(project_dir, "static"), exist_ok=True)

# 1. requirements.txt
requirements_txt = """fastapi>=0.115.0
uvicorn[standard]>=0.32.0
yt-dlp>=2026.1.1
httpx>=0.27.0
pydantic>=2.9.0
"""

# 2. .gitignore
gitignore_txt = """# Python 3.15 virtual environment
.venv315/
venv/
.venv/

# Bytecode & compiled caches (prevents cpython-310 / cpython-315 mismatch)
__pycache__/
*.py[cod]
*$py.class
*.cpython-*.pyc

# Logs & OS files
*.log
.DS_Store
Thumbs.db
"""

# 3. start_server.sh
start_server_sh = """#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

echo "=================================================="
echo "  StreamTube - Python 3.15.2 + FastAPI + yt-dlp   "
echo "=================================================="

# 1. Clean stale cpython-310 / mismatched bytecode files
echo "[1/5] Cleaning stale .pyc caches (cpython-310, etc.)..."
find "$PROJECT_DIR" -maxdepth 3 -type f -name "*.cpython-310.pyc" -delete 2>/dev/null || true
find "$PROJECT_DIR" -maxdepth 3 -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true

# 2. Locate Python 3.15 (or 3.15.2)
PYTHON_BIN=""
CANDIDATES=(
  "${PYTHON315_BIN:-}"
  "python3.15"
  "$HOME/.pyenv/shims/python3.15"
  "/opt/homebrew/bin/python3.15"
  "/usr/local/bin/python3.15"
  "/usr/bin/python3.15"
  "python3"
  "python"
)

for cand in "${CANDIDATES[@]}"; do
  if [ -n "$cand" ] && command -v "$cand" >/dev/null 2>&1; then
    VER=$("$cand" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}")' 2>/dev/null || echo "")
    FULL_VER=$("$cand" -c 'import sys; print(f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}")' 2>/dev/null || echo "")
    if [ "$VER" = "3.15" ]; then
      PYTHON_BIN="$(command -v "$cand")"
      echo "[2/5] Found Python $FULL_VER at: $PYTHON_BIN"
      break
    fi
  fi
done

if [ -z "$PYTHON_BIN" ]; then
  echo "ERROR: Python 3.15 (3.15.2) was not found in PATH."
  echo "Installed python3 version: $(python3 --version 2>/dev/null || echo 'none')"
  echo "Please install Python 3.15.2 (e.g., 'pyenv install 3.15.2' or 'brew install python@3.15')"
  echo "Or run with: ALLOW_FALLBACK_PYTHON=1 ./start_server.sh"
  if [ "${ALLOW_FALLBACK_PYTHON:-0}" = "1" ] && command -v python3 >/dev/null 2>&1; then
    PYTHON_BIN="$(command -v python3)"
    echo "WARNING: Falling back to $("$PYTHON_BIN" --version)"
  else
    exit 1
  fi
fi

# 3. Create or repair .venv315 environment
VENV_DIR="$PROJECT_DIR/.venv315"
if [ -d "$VENV_DIR" ]; then
  if ! "$VENV_DIR/bin/python" -c 'import sys; assert sys.version_info[:2] == (3, 15)' >/dev/null 2>&1; then
    echo "[3/5] Existing .venv315 is broken or wrong Python version. Recreating..."
    rm -rf "$VENV_DIR"
  fi
fi

if [ ! -d "$VENV_DIR" ]; then
  echo "[3/5] Creating .venv315 environment with $PYTHON_BIN..."
  "$PYTHON_BIN" -m venv "$VENV_DIR"
else
  echo "[3/5] Using existing valid .venv315 environment."
fi

# Activate .venv315
# shellcheck disable=SC1091
source "$VENV_DIR/bin/activate"

# 4. Install/upgrade dependencies & latest yt-dlp (fixes format extraction errors)
echo "[4/5] Installing FastAPI & upgrading yt-dlp to latest..."
python -m pip install --upgrade pip setuptools wheel --quiet
python -m pip install --upgrade -r requirements.txt --quiet
python -m pip install --upgrade yt-dlp --quiet

echo "      Active Python : $(python --version) ($(which python))"
echo "      yt-dlp version: $(python -m yt_dlp --version)"
if command -v ffmpeg >/dev/null 2>&1; then
  echo "      FFmpeg        : $(ffmpeg -version | head -n 1)"
else
  echo "      FFmpeg        : NOT FOUND (Direct & Proxy streams will work; install ffmpeg for 1080p+ remuxing)"
fi

# 5. Launch FastAPI server
HOST="${HOST:-127.0.0.1}"
PORT="${PORT:-8000}"
echo "[5/5] Starting StreamTube FastAPI Server at http://${HOST}:${PORT} ..."
exec python -m uvicorn main:app --host "$HOST" --port "$PORT" --reload
"""

# 4. start_server.bat (Windows helper)
start_server_bat = """@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo ==================================================
echo   StreamTube - Python 3.15.2 + FastAPI + yt-dlp
echo ==================================================

del /s /q *.cpython-310.pyc >nul 2>&1

set "PY_CMD="
py -3.15 -c "import sys; assert sys.version_info[:2]==(3,15)" >nul 2>&1
if %errorlevel%==0 (
    set "PY_CMD=py -3.15"
) else (
    python -c "import sys; assert sys.version_info[:2]==(3,15)" >nul 2>&1
    if %errorlevel%==0 (
        set "PY_CMD=python"
    )
)

if "%PY_CMD%"=="" (
    echo ERROR: Python 3.15.2 not found. Install Python 3.15.2 and ensure 'py -3.15' or 'python' works.
    pause
    exit /b 1
)

if not exist ".venv315\\Scripts\\python.exe" (
    echo Creating .venv315 environment...
    %PY_CMD% -m venv .venv315
)

call .venv315\\Scripts\\activate.bat
python -m pip install --upgrade pip
python -m pip install --upgrade -r requirements.txt
python -m pip install --upgrade yt-dlp

echo Starting StreamTube at http://127.0.0.1:8000 ...
python -m uvicorn main:app --host 127.0.0.1 --port 8000 --reload
"""

# 5. main.py (FastAPI + yt-dlp resilient resolver + proxy + FFmpeg remux + static frontend)
main_py = '''import asyncio
import logging
import os
import re
import shutil
import subprocess
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
import yt_dlp
from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
)
logger = logging.getLogger("streamtube")

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"

VIDEO_ID_RE = re.compile(r"^[a-zA-Z0-9_-]{11}$")
YOUTUBE_URL_RE = re.compile(
    r"(?:youtu\\.be/|youtube\\.com/(?:watch\\?v=|embed/|v/|shorts/|live/))([a-zA-Z0-9_-]{11})"
)


def extract_video_id(raw: str) -> str:
    raw = raw.strip()
    if VIDEO_ID_RE.match(raw):
        return raw
    match = YOUTUBE_URL_RE.search(raw)
    if match:
        return match.group(1)
    raise HTTPException(status_code=400, detail=f"Invalid YouTube video ID or URL: {raw}")


def cleanup_stale_bytecode() -> None:
    """Remove leftover cpython-310 bytecode files if switching from Python 3.10 to 3.15."""
    pycache = BASE_DIR / "__pycache__"
    if pycache.exists():
        for f in pycache.glob("*.cpython-310.pyc"):
            try:
                f.unlink()
                logger.info("Removed stale bytecode: %s", f.name)
            except OSError:
                pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    cleanup_stale_bytecode()
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    logger.info("StreamTube Backend Ready | Python %s | Executable: %s", py_ver, sys.executable)
    logger.info("yt-dlp version: %s | FFmpeg: %s", yt_dlp.version.__version__, bool(shutil.which("ffmpeg")))
    yield


app = FastAPI(
    title="StreamTube API",
    description="YouTube Clone powered by Python 3.15.2, FastAPI, and resilient yt-dlp extraction",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _base_ydl_opts(extra_opts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    opts: Dict[str, Any] = {
        "quiet": True,
        "no_warnings": True,
        "nocheckcertificate": True,
        "geo_bypass": True,
        "retries": 3,
        "fragment_retries": 3,
        "socket_timeout": 15,
        # Flexible format selector: NEVER fails due to rigid itag/mp4-only locks
        "format": "best[acodec!=none][vcodec!=none]/best[ext=mp4]/best/bv*+ba/b",
    }
    if extra_opts:
        opts.update(extra_opts)
    return opts


def _extract_with_fallback(url: str, extra_opts: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """
    Resilient yt-dlp extractor that solves:
    'ERROR: [youtube] <id>: Requested format is not available. Use --list-formats'
    by cascading through flexible format rules and YouTube player clients.
    """
    attempts: List[Dict[str, Any]] = [
        # Attempt 1: Default client with flexible progressive + adaptive fallback
        _base_ydl_opts(extra_opts),
        # Attempt 2: Android + Web client fallback (bypasses SABR/web-only format gaps)
        _base_ydl_opts({
            **(extra_opts or {}),
            "extractor_args": {"youtube": {"player_client": ["android", "web"]}},
        }),
        # Attempt 3: iOS + TV embedded fallback + completely unconstrained format
        _base_ydl_opts({
            **(extra_opts or {}),
            "format": "best/bv*+ba/b",
            "extractor_args": {"youtube": {"player_client": ["ios", "tv_embedded", "web"]}},
        }),
    ]

    last_error: Optional[Exception] = None
    for idx, opts in enumerate(attempts, start=1):
        try:
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(url, download=False)
                if info:
                    return info
        except Exception as exc:
            last_error = exc
            logger.warning("yt-dlp extraction attempt %d failed for %s: %s", idx, url, exc)

    raise RuntimeError(f"All yt-dlp extraction fallbacks failed: {last_error}")


def _pick_streams(info: Dict[str, Any]) -> Dict[str, Any]:
    """
    Inspects extracted info and returns:
    - direct_url: single muxed progressive stream URL (if available)
    - video_url & audio_url: separate adaptive streams (for FFmpeg live remuxing)
    - formats: clean list of available formats for the UI quality picker
    """
    formats = info.get("formats") or []
    progressive_streams = []
    video_only_streams = []
    audio_only_streams = []
    clean_formats = []

    for f in formats:
        f_url = f.get("url")
        if not f_url:
            continue
        vcodec = f.get("vcodec") or "none"
        acodec = f.get("acodec") or "none"
        ext = f.get("ext") or ""
        height = f.get("height") or 0
        fps = f.get("fps") or 0
        tbr = f.get("tbr") or 0
        protocol = f.get("protocol") or ""

        has_video = vcodec != "none"
        has_audio = acodec != "none"

        label_parts = []
        if height:
            label_parts.append(f"{height}p{int(fps) if fps and fps > 30 else ''}")
        elif has_audio and not has_video:
            label_parts.append(f"Audio ({int(f.get('abr') or tbr)}kbps)")
        else:
            label_parts.append(f.get("format_note") or f.get("format_id") or "Stream")

        if ext:
            label_parts.append(ext.upper())
        if has_video and has_audio:
            label_parts.append("Direct (A+V)")
        elif has_video:
            label_parts.append("Video-Only")
        elif has_audio:
            label_parts.append("Audio-Only")

        clean_formats.append({
            "format_id": f.get("format_id"),
            "ext": ext,
            "height": height,
            "fps": fps,
            "tbr": round(tbr, 1) if tbr else None,
            "vcodec": vcodec,
            "acodec": acodec,
            "has_video": has_video,
            "has_audio": has_audio,
            "protocol": protocol,
            "label": " • ".join(label_parts),
            "url": f_url,
        })

        if has_video and has_audio and protocol in ("https", "http", "m3u8", "m3u8_native"):
            progressive_streams.append((height, 1 if ext == "mp4" else 0, tbr, f))
        elif has_video and not has_audio and protocol in ("https", "http"):
            video_only_streams.append((height, 1 if ext == "mp4" else 0, tbr, f))
        elif has_audio and not has_video and protocol in ("https", "http"):
            audio_only_streams.append((1 if ext in ("m4a", "mp4") else 0, f.get("abr") or tbr, f))

    progressive_streams.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    video_only_streams.sort(key=lambda x: (x[0], x[1], x[2]), reverse=True)
    audio_only_streams.sort(key=lambda x: (x[0], x[1]), reverse=True)

    direct_url = None
    direct_ext = "mp4"
    direct_height = None
    http_headers = info.get("http_headers") or {}

    if progressive_streams:
        best_prog = progressive_streams[0][3]
        direct_url = best_prog.get("url")
        direct_ext = best_prog.get("ext") or "mp4"
        direct_height = best_prog.get("height")
        http_headers = best_prog.get("http_headers") or http_headers
    elif info.get("url") and (info.get("acodec") != "none" or not video_only_streams):
        direct_url = info.get("url")
        direct_ext = info.get("ext") or "mp4"
        direct_height = info.get("height")

    # Cap adaptive video at 1080p for fast live FFmpeg muxing
    capped_video = [v for v in video_only_streams if v[0] <= 1080] or video_only_streams
    best_video = capped_video[0][3] if capped_video else None
    best_audio = audio_only_streams[0][2] if audio_only_streams else None

    return {
        "direct_url": direct_url,
        "direct_ext": direct_ext,
        "direct_height": direct_height,
        "video_url": best_video.get("url") if best_video else None,
        "video_height": best_video.get("height") if best_video else None,
        "audio_url": best_audio.get("url") if best_audio else None,
        "http_headers": http_headers,
        "formats": clean_formats,
    }


def _format_video_card(entry: Dict[str, Any]) -> Dict[str, Any]:
    vid = entry.get("id") or ""
    thumbnails = entry.get("thumbnails") or []
    thumb = (
        entry.get("thumbnail")
        or (thumbnails[-1].get("url") if thumbnails else None)
        or (f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg" if vid else "")
    )
    return {
        "id": vid,
        "title": entry.get("title") or "Untitled Video",
        "channel": entry.get("uploader") or entry.get("channel") or "YouTube Creator",
        "channel_id": entry.get("channel_id") or "",
        "duration": entry.get("duration"),
        "duration_string": entry.get("duration_string") or "",
        "view_count": entry.get("view_count"),
        "upload_date": entry.get("upload_date") or "",
        "thumbnail": thumb,
        "url": f"https://www.youtube.com/watch?v={vid}",
    }


@app.get("/")
async def serve_frontend():
    index_file = STATIC_DIR / "index.html"
    if index_file.exists():
        return FileResponse(str(index_file))
    return JSONResponse({"message": "StreamTube FastAPI backend is running. Place frontend in ./static/index.html"})


@app.get("/api/health")
async def health_check():
    py_ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    return {
        "status": "connected",
        "service": "StreamTube FastAPI Backend",
        "python_version": py_ver,
        "python_executable": sys.executable,
        "is_python_315": sys.version_info[:2] == (3, 15),
        "yt_dlp_version": yt_dlp.version.__version__,
        "ffmpeg_available": bool(shutil.which("ffmpeg")),
    }


@app.get("/api/search")
async def search_videos(
    q: str = Query(..., min_length=1, description="Search query or YouTube URL"),
    limit: int = Query(12, ge=1, le=25),
):
    # If user pasted a direct YouTube link/ID into the search box, fetch that video directly
    try:
        vid = extract_video_id(q)
        info = await asyncio.to_thread(
            _extract_with_fallback,
            f"https://www.youtube.com/watch?v={vid}",
        )
        return {"query": q, "results": [_format_video_card(info)]}
    except HTTPException:
        pass

    search_target = f"ytsearch{limit}:{q}"
    opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": "in_playlist",
        "skip_download": True,
    }
    try:
        def _run_search():
            with yt_dlp.YoutubeDL(opts) as ydl:
                return ydl.extract_info(search_target, download=False)

        data = await asyncio.to_thread(_run_search)
        entries = (data or {}).get("entries") or []
        results = [_format_video_card(e) for e in entries if e and e.get("id")]
        return {"query": q, "results": results}
    except Exception as exc:
        logger.error("Search failed for '%s': %s", q, exc)
        raise HTTPException(status_code=502, detail=f"Search failed: {exc}")


@app.get("/api/stream/{video_id}")
async def get_stream_info(
    video_id: str,
    format_id: Optional[str] = Query(None, description="Optional specific yt-dlp format_id"),
):
    vid = extract_video_id(video_id)
    yt_url = f"https://www.youtube.com/watch?v={vid}"

    extra_opts: Dict[str, Any] = {}
    if format_id:
        # Even if a specific format_id is requested, append fallback so yt-dlp never crashes
        extra_opts["format"] = f"{format_id}/best[acodec!=none][vcodec!=none]/best"

    try:
        info = await asyncio.to_thread(_extract_with_fallback, yt_url, extra_opts)
    except Exception as exc:
        logger.error("Stream extraction failed for %s: %s", vid, exc)
        raise HTTPException(status_code=502, detail=f"Stream extraction failed: {exc}")

    streams = _pick_streams(info)
    ffmpeg_ok = bool(shutil.which("ffmpeg"))

    # Determine the safest playable URLs for the browser <video> element
    proxy_url = f"/api/proxy/{vid}" + (f"?format_id={format_id}" if format_id else "")
    remux_url = f"/api/remux/{vid}" if (ffmpeg_ok and streams["video_url"] and streams["audio_url"]) else None

    # Recommended playback order:
    # 1. If a progressive direct stream exists -> proxy_url (avoids browser CORS/IP issues) & direct_url
    # 2. If only separate DASH video+audio exist & FFmpeg is installed -> remux_url
    if streams["direct_url"]:
        recommended_url = proxy_url
        playback_mode = "direct_proxied"
    elif remux_url:
        recommended_url = remux_url
        playback_mode = "ffmpeg_remux"
    else:
        raise HTTPException(
            status_code=422,
            detail="No browser-compatible stream found for this video. Install FFmpeg to mux adaptive streams.",
        )

    return {
        "id": vid,
        "title": info.get("title") or "Untitled",
        "description": info.get("description") or "",
        "channel": info.get("uploader") or info.get("channel") or "Unknown Channel",
        "view_count": info.get("view_count"),
        "like_count": info.get("like_count"),
        "duration": info.get("duration"),
        "upload_date": info.get("upload_date"),
        "thumbnail": info.get("thumbnail") or f"https://i.ytimg.com/vi/{vid}/maxresdefault.jpg",
        "playback_mode": playback_mode,
        "recommended_url": recommended_url,
        "direct_url": streams["direct_url"],
        "proxy_url": proxy_url,
        "remux_url": remux_url,
        "direct_height": streams["direct_height"],
        "hd_height": streams["video_height"],
        "ffmpeg_available": ffmpeg_ok,
        "formats": streams["formats"],
    }


@app.get("/api/proxy/{video_id}")
async def proxy_direct_stream(
    video_id: str,
    request: Request,
    format_id: Optional[str] = Query(None),
):
    """
    Proxies the extracted direct stream with full HTTP Range (seeking) support,
    solving browser CORS, Referer, and 403 Forbidden issues on googlevideo.com URLs.
    """
    vid = extract_video_id(video_id)
    yt_url = f"https://www.youtube.com/watch?v={vid}"
    extra_opts = {"format": f"{format_id}/best[acodec!=none][vcodec!=none]/best"} if format_id else None

    try:
        info = await asyncio.to_thread(_extract_with_fallback, yt_url, extra_opts)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Direct stream extraction failed: {exc}")

    streams = _pick_streams(info)
    target_url = None
    if format_id:
        for f in streams["formats"]:
            if f["format_id"] == format_id:
                target_url = f["url"]
                break
    target_url = target_url or streams["direct_url"]

    if not target_url:
        raise HTTPException(status_code=404, detail="No single-file direct stream available; use /api/remux/{video_id}")

    headers = {
        "User-Agent": streams["http_headers"].get(
            "User-Agent",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/131.0.0.0 Safari/537.36",
        ),
        "Accept": "*/*",
        "Referer": "https://www.youtube.com/",
    }
    if "range" in request.headers:
        headers["Range"] = request.headers["range"]

    client = httpx.AsyncClient(follow_redirects=True, timeout=30.0)
    req = client.build_request("GET", target_url, headers=headers)
    upstream = await client.send(req, stream=True)

    response_headers = {}
    for h in ("content-type", "content-length", "content-range", "accept-ranges"):
        if h in upstream.headers:
            response_headers[h] = upstream.headers[h]
    response_headers.setdefault("accept-ranges", "bytes")

    async def stream_bytes():
        try:
            async for chunk in upstream.aiter_bytes(chunk_size=65536):
                yield chunk
        finally:
            await upstream.aclose()
            await client.aclose()

    return StreamingResponse(
        stream_bytes(),
        status_code=upstream.status_code,
        headers=response_headers,
        media_type=upstream.headers.get("content-type", "video/mp4"),
    )


@app.get("/api/remux/{video_id}")
async def remux_hd_stream(video_id: str):
    """
    Live-muxes separate 1080p video + audio streams into fragmented MP4 via FFmpeg
    when YouTube does not offer a high-res progressive stream.
    """
    if not shutil.which("ffmpeg"):
        raise HTTPException(status_code=501, detail="FFmpeg is not installed on the server.")

    vid = extract_video_id(video_id)
    yt_url = f"https://www.youtube.com/watch?v={vid}"

    try:
        info = await asyncio.to_thread(_extract_with_fallback, yt_url)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Stream extraction failed: {exc}")

    streams = _pick_streams(info)
    v_url = streams["video_url"]
    a_url = streams["audio_url"]

    if not v_url or not a_url:
        raise HTTPException(status_code=404, detail="Separate video/audio streams not available for remuxing.")

    cmd = [
        "ffmpeg",
        "-loglevel", "error",
        "-reconnect", "1",
        "-reconnect_streamed", "1",
        "-reconnect_delay_max", "5",
        "-i", v_url,
        "-i", a_url,
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-movflags", "frag_keyframe+empty_moov+default_base_moof",
        "-f", "mp4",
        "pipe:1",
    ]

    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )

    async def iter_ffmpeg():
        try:
            assert proc.stdout is not None
            while True:
                chunk = await proc.stdout.read(65536)
                if not chunk:
                    break
                yield chunk
        finally:
            if proc.returncode is None:
                proc.kill()
                await proc.wait()

    return StreamingResponse(iter_ffmpeg(), media_type="video/mp4")
'''

# 6. static/index.html
index_html = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>StreamTube — Python 3.15.2 + FastAPI + yt-dlp</title>
  <link rel="stylesheet" href="/static/style.css" />
</head>
<body>
  <!-- Top Navbar -->
  <header class="navbar">
    <div class="nav-left">
      <div class="logo" onclick="loadHome()">
        <span class="logo-icon">▶</span>
        <span class="logo-text">Stream<strong>Tube</strong></span>
      </div>
    </div>

    <form class="search-bar" id="searchForm">
      <input
        type="text"
        id="searchInput"
        placeholder="Search YouTube or paste Video URL / ID (e.g. 96jN2OCOfLs)..."
        autocomplete="off"
      />
      <button type="submit" title="Search">🔍</button>
    </form>

    <div class="nav-right">
      <button id="statusBadge" class="status-badge connecting" onclick="checkServerHealth()" title="Click to re-check Python 3.15.2 connection">
        <span class="dot"></span>
        <span id="statusText">Connecting Python 3.15.2...</span>
      </button>
    </div>
  </header>

  <!-- Category Pills -->
  <nav class="chips-bar" id="chipsBar">
    <button class="chip active" data-query="trending tech music 2026">All</button>
    <button class="chip" data-query="lofi hip hop beats">Music</button>
    <button class="chip" data-query="python fastapi programming tutorial">Coding</button>
    <button class="chip" data-query="4k nature documentary hdr">4K &amp; HDR</button>
    <button class="chip" data-query="gaming highlights 2026">Gaming</button>
    <button class="chip" data-query="science space documentary">Science</button>
    <button class="chip test-id-btn" onclick="playVideo('96jN2OCOfLs')">Test ID: 96jN2OCOfLs</button>
  </nav>

  <!-- Main Layout -->
  <main class="container">
    <!-- Active Player View -->
    <section id="playerSection" class="player-section hidden">
      <div class="player-primary">
        <div class="video-wrapper">
          <video id="videoPlayer" controls autoplay playsinline></video>
          <div id="playerOverlay" class="player-overlay hidden">
            <div class="spinner"></div>
            <p id="overlayMessage">Extracting stream via yt-dlp...</p>
          </div>
        </div>

        <div id="errorBanner" class="error-banner hidden"></div>

        <h1 id="videoTitle" class="video-title">Loading title...</h1>

        <div class="video-meta-bar">
          <div class="channel-info">
            <div class="avatar" id="channelAvatar">S</div>
            <div>
              <div class="channel-name" id="channelName">Channel</div>
              <div class="video-stats" id="videoStats">0 views</div>
            </div>
          </div>

          <div class="player-controls-bar">
            <label class="control-group">
              <span>Mode:</span>
              <select id="streamModeSelect">
                <option value="proxy">Proxy Direct (Recommended)</option>
                <option value="direct">Raw Direct URL</option>
                <option value="remux">FFmpeg HD Remux</option>
              </select>
            </label>

            <label class="control-group">
              <span>Format:</span>
              <select id="formatSelect">
                <option value="">Auto Best Available</option>
              </select>
            </label>

            <a id="downloadBtn" class="btn-secondary" href="#" download>⬇ Download</a>
          </div>
        </div>

        <div class="description-box" id="descriptionBox">
          <p id="videoDescription"></p>
        </div>
      </div>

      <aside class="related-sidebar">
        <h3>Up Next</h3>
        <div id="relatedList" class="related-list"></div>
      </aside>
    </section>

    <!-- Video Grid -->
    <section id="feedSection" class="feed-section">
      <div id="feedHeader" class="feed-header">
        <h2 id="feedTitle">Recommended Videos</h2>
        <span id="ytdlpVersionTag" class="meta-pill">yt-dlp ready</span>
      </div>
      <div id="videoGrid" class="video-grid"></div>
    </section>
  </main>

  <script src="/static/app.js"></script>
</body>
</html>
"""

# 7. static/style.css
style_css = """* {
  box-sizing: border-box;
  margin: 0;
  padding: 0;
}

:root {
  --bg: #0f0f0f;
  --surface: #181818;
  --surface-hover: #272727;
  --border: #2e2e2e;
  --text: #f1f1f1;
  --text-muted: #aaaaaa;
  --accent: #ff0033;
  --green: #2ba640;
  --amber: #f59e0b;
}

body {
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
  background-color: var(--bg);
  color: var(--text);
  min-height: 100vh;
}

.navbar {
  position: sticky;
  top: 0;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 24px;
  background: rgba(15, 15, 15, 0.95);
  backdrop-filter: blur(10px);
  border-bottom: 1px solid var(--border);
}

.logo {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  font-size: 1.25rem;
  user-select: none;
}

.logo-icon {
  background: var(--accent);
  color: white;
  padding: 3px 9px;
  border-radius: 8px;
  font-size: 0.9rem;
}

.search-bar {
  display: flex;
  flex: 1;
  max-width: 620px;
}

.search-bar input {
  flex: 1;
  background: #121212;
  border: 1px solid var(--border);
  border-right: none;
  border-radius: 20px 0 0 20px;
  padding: 10px 16px;
  color: var(--text);
  font-size: 0.95rem;
  outline: none;
}

.search-bar input:focus {
  border-color: #3ea6ff;
}

.search-bar button {
  background: var(--surface-hover);
  border: 1px solid var(--border);
  border-radius: 0 20px 20px 0;
  padding: 0 20px;
  color: var(--text);
  cursor: pointer;
  font-size: 1rem;
}

.status-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 14px;
  border-radius: 999px;
  border: 1px solid var(--border);
  background: var(--surface);
  color: var(--text);
  font-size: 0.82rem;
  cursor: pointer;
}

.status-badge .dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  background: var(--amber);
}

.status-badge.connected .dot {
  background: var(--green);
  box-shadow: 0 0 8px var(--green);
}

.status-badge.error .dot {
  background: var(--accent);
}

.chips-bar {
  display: flex;
  gap: 10px;
  padding: 12px 24px;
  overflow-x: auto;
  border-bottom: 1px solid var(--border);
}

.chip {
  background: var(--surface-hover);
  color: var(--text);
  border: none;
  padding: 7px 14px;
  border-radius: 8px;
  font-size: 0.88rem;
  cursor: pointer;
  white-space: nowrap;
}

.chip.active, .chip:hover {
  background: var(--text);
  color: var(--bg);
  font-weight: 600;
}

.chip.test-id-btn {
  margin-left: auto;
  background: rgba(62, 166, 255, 0.15);
  color: #3ea6ff;
  border: 1px solid rgba(62, 166, 255, 0.35);
}

.container {
  max-width: 1480px;
  margin: 0 auto;
  padding: 20px 24px;
}

.hidden {
  display: none !important;
}

/* Player Layout */
.player-section {
  display: grid;
  grid-template-columns: 1fr 380px;
  gap: 24px;
  margin-bottom: 32px;
}

@media (max-width: 1024px) {
  .player-section {
    grid-template-columns: 1fr;
  }
}

.video-wrapper {
  position: relative;
  width: 100%;
  aspect-ratio: 16 / 9;
  background: #000;
  border-radius: 12px;
  overflow: hidden;
}

.video-wrapper video {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

.player-overlay {
  position: absolute;
  inset: 0;
  background: rgba(0, 0, 0, 0.78);
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 12px;
}

.spinner {
  width: 36px;
  height: 36px;
  border: 3px solid rgba(255, 255, 255, 0.2);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: spin 0.8s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.error-banner {
  margin-top: 12px;
  padding: 12px 16px;
  border-radius: 8px;
  background: rgba(255, 0, 51, 0.15);
  border: 1px solid var(--accent);
  color: #ff8fa3;
  font-size: 0.9rem;
}

.video-title {
  margin-top: 14px;
  font-size: 1.25rem;
  line-height: 1.4;
}

.video-meta-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  margin-top: 14px;
  padding-bottom: 14px;
  border-bottom: 1px solid var(--border);
}

.channel-info {
  display: flex;
  align-items: center;
  gap: 12px;
}

.avatar {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  background: var(--accent);
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
}

.channel-name {
  font-weight: 600;
}

.video-stats {
  font-size: 0.85rem;
  color: var(--text-muted);
}

.player-controls-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}

.control-group {
  display: flex;
  align-items: center;
  gap: 6px;
  background: var(--surface);
  border: 1px solid var(--border);
  padding: 6px 10px;
  border-radius: 8px;
  font-size: 0.84rem;
}

.control-group select {
  background: transparent;
  color: var(--text);
  border: none;
  outline: none;
  font-size: 0.84rem;
}

.control-group select option {
  background: var(--surface);
}

.btn-secondary {
  background: var(--surface-hover);
  color: var(--text);
  text-decoration: none;
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 500;
}

.description-box {
  margin-top: 14px;
  background: var(--surface);
  padding: 14px;
  border-radius: 10px;
  font-size: 0.88rem;
  color: var(--text-muted);
  white-space: pre-wrap;
  max-height: 150px;
  overflow-y: auto;
}

/* Video Grid */
.feed-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.meta-pill {
  font-size: 0.8rem;
  padding: 4px 10px;
  border-radius: 6px;
  background: var(--surface-hover);
  color: var(--text-muted);
}

.video-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(290px, 1fr));
  gap: 20px;
}

.video-card {
  cursor: pointer;
  border-radius: 12px;
  overflow: hidden;
  transition: transform 0.15s ease;
}

.video-card:hover {
  transform: translateY(-2px);
}

.thumb-wrap {
  position: relative;
  aspect-ratio: 16 / 9;
  background: #1e1e1e;
  border-radius: 12px;
  overflow: hidden;
}

.thumb-wrap img {
  width: 100%;
  height: 100%;
  object-fit: cover;
}

.duration-badge {
  position: absolute;
  bottom: 8px;
  right: 8px;
  background: rgba(0, 0, 0, 0.85);
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.78rem;
  font-weight: 600;
}

.card-body {
  padding: 10px 4px;
}

.card-title {
  font-size: 0.96rem;
  font-weight: 600;
  line-height: 1.35;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.card-meta {
  margin-top: 5px;
  font-size: 0.83rem;
  color: var(--text-muted);
}

/* Related Sidebar */
.related-sidebar h3 {
  margin-bottom: 12px;
  font-size: 1rem;
}

.related-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.related-item {
  display: flex;
  gap: 10px;
  cursor: pointer;
}

.related-item img {
  width: 150px;
  aspect-ratio: 16 / 9;
  object-fit: cover;
  border-radius: 8px;
  flex-shrink: 0;
}

.related-item-title {
  font-size: 0.86rem;
  font-weight: 600;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.related-item-channel {
  font-size: 0.78rem;
  color: var(--text-muted);
  margin-top: 4px;
}
"""

# 8. static/app.js
app_js = """const API_BASE = window.location.origin.startsWith("http")
  ? window.location.origin
  : "http://127.0.0.1:8000";

let currentVideoData = null;
let currentVideosList = [];

function formatViews(num) {
  if (!num) return "YouTube Stream";
  if (num >= 1_000_000) return `${(num / 1_000_000).toFixed(1)}M views`;
  if (num >= 1_000) return `${(num / 1_000).toFixed(1)}K views`;
  return `${num} views`;
}

async function checkServerHealth() {
  const badge = document.getElementById("statusBadge");
  const text = document.getElementById("statusText");
  const ytdlpTag = document.getElementById("ytdlpVersionTag");

  badge.className = "status-badge connecting";
  text.textContent = "Connecting Python 3.15.2...";

  try {
    const res = await fetch(`${API_BASE}/api/health`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();

    badge.className = "status-badge connected";
    text.textContent = `Connected • Python ${data.python_version} • FastAPI`;
    if (ytdlpTag) {
      ytdlpTag.textContent = `yt-dlp ${data.yt_dlp_version} • FFmpeg: ${data.ffmpeg_available ? "ON" : "OFF"}`;
    }
  } catch (err) {
    badge.className = "status-badge error";
    text.textContent = "Backend Offline (Click to Retry)";
    console.error("Health check failed:", err);
  }
}

async function searchVideos(query) {
  const grid = document.getElementById("videoGrid");
  const feedTitle = document.getElementById("feedTitle");
  feedTitle.textContent = `Results for "${query}"`;
  grid.innerHTML = `<p style="color:#aaa;">Searching YouTube via yt-dlp...</p>`;

  try {
    const res = await fetch(`${API_BASE}/api/search?q=${encodeURIComponent(query)}&limit=12`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Search failed");

    currentVideosList = data.results || [];
    renderGrid(currentVideosList);
    renderRelated(currentVideosList);
  } catch (err) {
    grid.innerHTML = `<div class="error-banner">${err.message}</div>`;
  }
}

function renderGrid(videos) {
  const grid = document.getElementById("videoGrid");
  if (!videos.length) {
    grid.innerHTML = `<p style="color:#aaa;">No videos found.</p>`;
    return;
  }

  grid.innerHTML = videos
    .map(
      (v) => `
      <div class="video-card" onclick="playVideo('${v.id}')">
        <div class="thumb-wrap">
          <img src="${v.thumbnail}" alt="${escapeHtml(v.title)}" loading="lazy" />
          ${v.duration_string ? `<span class="duration-badge">${v.duration_string}</span>` : ""}
        </div>
        <div class="card-body">
          <div class="card-title">${escapeHtml(v.title)}</div>
          <div class="card-meta">${escapeHtml(v.channel)} • ${formatViews(v.view_count)}</div>
        </div>
      </div>
    `
    )
    .join("");
}

function renderRelated(videos) {
  const list = document.getElementById("relatedList");
  list.innerHTML = videos
    .slice(0, 8)
    .map(
      (v) => `
      <div class="related-item" onclick="playVideo('${v.id}')">
        <img src="${v.thumbnail}" alt="${escapeHtml(v.title)}" loading="lazy" />
        <div>
          <div class="related-item-title">${escapeHtml(v.title)}</div>
          <div class="related-item-channel">${escapeHtml(v.channel)}</div>
        </div>
      </div>
    `
    )
    .join("");
}

async function playVideo(videoId, formatId = "") {
  const playerSection = document.getElementById("playerSection");
  const overlay = document.getElementById("playerOverlay");
  const overlayMsg = document.getElementById("overlayMessage");
  const errorBanner = document.getElementById("errorBanner");
  const videoEl = document.getElementById("videoPlayer");

  playerSection.classList.remove("hidden");
  errorBanner.classList.add("hidden");
  overlay.classList.remove("hidden");
  overlayMsg.textContent = `Resolving stream for ${videoId} with fallback yt-dlp...`;
  window.scrollTo({ top: 0, behavior: "smooth" });

  try {
    const query = formatId ? `?format_id=${encodeURIComponent(formatId)}` : "";
    const res = await fetch(`${API_BASE}/api/stream/${encodeURIComponent(videoId)}${query}`);
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Failed to resolve stream");

    currentVideoData = data;
    document.getElementById("videoTitle").textContent = data.title;
    document.getElementById("channelName").textContent = data.channel;
    document.getElementById("channelAvatar").textContent = (data.channel || "S")[0].toUpperCase();
    document.getElementById("videoStats").textContent = `${formatViews(data.view_count)} • Mode: ${data.playback_mode}`;
    document.getElementById("videoDescription").textContent = data.description || "No description provided.";

    // Populate available formats dropdown (solves --list-formats visually)
    const formatSelect = document.getElementById("formatSelect");
    formatSelect.innerHTML = `<option value="">Auto Best Available</option>`;
    (data.formats || []).forEach((f) => {
      const opt = document.createElement("option");
      opt.value = f.format_id;
      opt.textContent = `[${f.format_id}] ${f.label}`;
      if (f.format_id === formatId) opt.selected = true;
      formatSelect.appendChild(opt);
    });

    // Set playback mode selector
    const modeSelect = document.getElementById("streamModeSelect");
    if (data.playback_mode === "ffmpeg_remux") {
      modeSelect.value = "remux";
    } else {
      modeSelect.value = "proxy";
    }

    applySelectedSource();
  } catch (err) {
    errorBanner.textContent = `Stream Error: ${err.message}`;
    errorBanner.classList.remove("hidden");
    videoEl.removeAttribute("src");
  } finally {
    overlay.classList.add("hidden");
  }
}

function applySelectedSource() {
  if (!currentVideoData) return;
  const videoEl = document.getElementById("videoPlayer");
  const mode = document.getElementById("streamModeSelect").value;
  const downloadBtn = document.getElementById("downloadBtn");

  let src = currentVideoData.recommended_url;
  if (mode === "direct" && currentVideoData.direct_url) {
    src = currentVideoData.direct_url;
  } else if (mode === "proxy" && currentVideoData.proxy_url) {
    src = `${API_BASE}${currentVideoData.proxy_url}`;
  } else if (mode === "remux" && currentVideoData.remux_url) {
    src = `${API_BASE}${currentVideoData.remux_url}`;
  } else if (src && src.startsWith("/")) {
    src = `${API_BASE}${src}`;
  }

  videoEl.src = src;
  videoEl.play().catch(() => {});
  downloadBtn.href = `${API_BASE}${currentVideoData.proxy_url || currentVideoData.recommended_url}`;
}

function loadHome() {
  document.getElementById("playerSection").classList.add("hidden");
  document.getElementById("videoPlayer").pause();
  searchVideos("trending tech music 2026");
}

function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

document.getElementById("searchForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const q = document.getElementById("searchInput").value.trim();
  if (!q) return;
  searchVideos(q);
});

document.getElementById("streamModeSelect").addEventListener("change", applySelectedSource);

document.getElementById("formatSelect").addEventListener("change", (e) => {
  if (currentVideoData) {
    playVideo(currentVideoData.id, e.target.value);
  }
});

document.querySelectorAll(".chip[data-query]").forEach((chip) => {
  chip.addEventListener("click", () => {
    document.querySelectorAll(".chip").forEach((c) => c.classList.remove("active"));
    chip.classList.add("active");
    searchVideos(chip.dataset.query);
  });
});

// Initialize on page load
checkServerHealth();
setInterval(checkServerHealth, 15000);
searchVideos("trending tech music 2026");
"""

# 9. README.md
readme_md = """# StreamTube — Python 3.15.2 + FastAPI + yt-dlp

A full-stack YouTube clone web application with a resilient FastAPI + `yt-dlp` backend built specifically for **Python 3.15.2**.

## What Was Fixed

1. **Python 3.15.2 & `.venv315` Setup (`start_server.sh` & `start_server.bat`)**:
   - Automatically detects `python3.15` (via `PATH`, `pyenv`, or Homebrew), validates `.venv315`, recreates it if corrupted, and upgrades `pip` + `yt-dlp`.
2. **`main.cpython-310` vs `main.cpython-315` Bytecode Conflict**:
   - Both `start_server.sh` and `main.py` automatically purge stale `*.cpython-310.pyc` bytecode caches so Python 3.15.2 compiles clean `main.cpython-315.pyc` files.
3. **`Connecting Python 3.15.2...` Stuck Status**:
   - FastAPI serves the frontend directly at `http://127.0.0.1:8000/` with CORS enabled and a live `/api/health` endpoint reporting the exact Python `3.15.2` version, `yt-dlp` version, and FFmpeg status.
4. **`yt-dlp` Direct Stream Error (`Requested format is not available`)**:
   - Replaced rigid format strings with a 3-stage cascading fallback (`best[acodec!=none][vcodec!=none]/best[ext=mp4]/best/bv*+ba/b`) + multi-client fallback (`default` -> `android,web` -> `ios,tv_embedded,web`).
   - Added `/api/proxy/{video_id}` (with HTTP Range seeking) to prevent browser CORS/403 issues, and `/api/remux/{video_id}` (FFmpeg live muxer) when YouTube only offers separate DASH video + audio tracks.

## Quick Start

### Linux / macOS
```bash
chmod +x start_server.sh
./start_server.sh