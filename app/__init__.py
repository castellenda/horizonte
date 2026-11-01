"""Independent desktop media downloader."""


# r5: candidate-local, updated pure-Python dependencies (see vendor/README.md).
# Every process imports this package first (GUI, download, transcription and
# auxiliary `python -m app.*` workers in other environments), so all of them
# get the same yt-dlp. Frozen builds bundle their own dependencies instead.
import sys as _sys
from pathlib import Path as _Path
_vendor = _Path(__file__).resolve().parents[1] / 'vendor'
if not getattr(_sys, 'frozen', False) and _vendor.is_dir() and str(_vendor) not in _sys.path:
    _sys.path.insert(0, str(_vendor))
