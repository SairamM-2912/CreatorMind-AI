import json
import logging
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def is_ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None


def inspect_uploaded_media(file_bytes: bytes, filename: str) -> dict[str, Any]:
    """
    Inspect permitted user-uploaded media using ffprobe/ffmpeg when available.
    Returns metadata (duration, format, audio streams) without modifying or fabricating data.
    """
    if not is_ffmpeg_available():
        return {
            "ffmpeg_available": False,
            "filename": filename,
            "size_bytes": len(file_bytes),
            "note": (
                "FFmpeg is not installed in the current runtime environment. "
                "Provide a transcript or script text for full Content X-Ray analysis."
            ),
        }

    suffix = Path(filename).suffix or ".mp4"
    with tempfile.NamedTemporaryFile(suffix=suffix, delete=True) as tmp:
        tmp.write(file_bytes)
        tmp.flush()
        try:
            proc = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "quiet",
                    "-print_format",
                    "json",
                    "-show_format",
                    "-show_streams",
                    tmp.name,
                ],
                capture_output=True,
                text=True,
                timeout=20,
                check=True,
            )
            probe = json.loads(proc.stdout)
            fmt = probe.get("format", {})
            streams = probe.get("streams", [])
            return {
                "ffmpeg_available": True,
                "filename": filename,
                "size_bytes": len(file_bytes),
                "duration_seconds": float(fmt["duration"]) if "duration" in fmt else None,
                "format_name": fmt.get("format_name"),
                "has_audio": any(s.get("codec_type") == "audio" for s in streams),
                "has_video": any(s.get("codec_type") == "video" for s in streams),
            }
        except Exception as exc:
            logger.warning("ffprobe failed for %s: %s", filename, exc)
            return {
                "ffmpeg_available": True,
                "filename": filename,
                "size_bytes": len(file_bytes),
                "error": f"Could not inspect media: {exc}",
            }
