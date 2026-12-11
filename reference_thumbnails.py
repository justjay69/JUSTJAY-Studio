"""Local video reference previews. No Qt player or provider calls required."""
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
    match = re.search(rb'Duration: (\d+):(\d+):(\d+(?:\.\d+)?)', stderr)
    duration = None
    if match:
        h, m, s = map(float, match.groups())
        duration = h*3600 + m*60 + s
        if duration <= 0 or not math.isfinite(duration):
            duration = None
    return (data if data.startswith(b'\x89PNG\r\n\x1a\n') else b''), duration
