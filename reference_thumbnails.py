"""Local video and audio reference previews. No Qt player or provider calls required."""
import math
import re
import subprocess
from pathlib import Path
from continuation import ffmpeg


def reference_key(path):
    p = Path(path).resolve()
    s = p.stat()
    return str(p), s.st_size, s.st_mtime_ns


def duration_label(seconds):
    if seconds is None or not math.isfinite(seconds) or seconds <= 0:
        return '— s'
    # Keep fractional lengths visible; do not imply an exact whole-second match.
    return f'{seconds:.2f}'.rstrip('0').rstrip('.') + 's'


def read_video_reference(key):
    """Return PNG bytes and container duration (seconds), even if only one is available."""
    try:
        path = key[0]
        result = subprocess.run(
            [ffmpeg(), '-hide_banner', '-nostdin', '-i', path,
             '-map', '0:v:0', '-an', '-frames:v', '1', '-vf',
             'scale=272:168:force_original_aspect_ratio=decrease',
             '-f', 'image2pipe', '-vcodec', 'png', '-threads', '1', 'pipe:1'],
            capture_output=True, timeout=12, check=False,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        data, stderr = result.stdout, result.stderr
    except subprocess.TimeoutExpired as exc:
        data, stderr = b'', exc.stderr or b''
    except (OSError, RuntimeError, ValueError):
        return b'', None
    return (data if data.startswith(b'\x89PNG\r\n\x1a\n') else b''), _duration_from_stderr(stderr)


def _duration_from_stderr(stderr):
    match = re.search(rb'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', stderr)
    if not match:
        return None
    h, m, s = map(float, match.groups())
    duration = h*3600 + m*60 + s
    return duration if duration > 0 and math.isfinite(duration) else None


def read_audio_reference(key):
    """Probe audio metadata only, retaining the same result shape as video previews."""
    try:
        result = subprocess.run(
            [ffmpeg(), '-hide_banner', '-nostdin', '-i', key[0]],
            capture_output=True, timeout=12, check=False,
            creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        stderr = result.stderr
    except subprocess.TimeoutExpired as exc:
        stderr = exc.stderr or b''
    except (OSError, RuntimeError, ValueError):
        return b'', None
    if not re.search(rb'Stream .*Audio:', stderr):
        return b'', None
    return b'', _duration_from_stderr(stderr)
