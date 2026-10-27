"""Open the verified final file using Windows shell actions, without shell interpolation."""
import os
import subprocess
import sys
from pathlib import Path


def checked_file(path):
    file = Path(path).resolve()
    if not file.is_file():
        raise FileNotFoundError('O arquivo foi movido ou excluído. Ele não está mais no local em que foi salvo.')
    return file


def reveal_file(path, runner=None):
    file = checked_file(path)
    if sys.platform == 'darwin':
        return (runner or subprocess.Popen)(['/usr/bin/open', '-R', str(file)])
    if runner is None and os.name=='nt':
        from .explorer import reveal
        return reveal(file)
    explorer = Path(os.environ.get('SystemRoot', 'C:/Windows')) / 'explorer.exe'
    return (runner or subprocess.Popen)([str(explorer), '/select,', str(file)])
