"""Prepare an extension for the same host namespace as its application."""
import json
import shutil
from pathlib import Path
from .protocol import HOST_NAME


def target_source(qa=False):
    return "export const host=" + json.dumps(HOST_NAME + ('.qa' if qa else '')) + ";\n"


def prepare_extension(source, destination, *, qa=False):
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        raise ValueError('Extension source must remain unchanged')
    shutil.copytree(source, destination, dirs_exist_ok=True)
    (destination/'native-target.js').write_text(target_source(qa), encoding='utf-8')
    manifest = json.loads((destination/'manifest.json').read_text(encoding='utf-8'))
    if qa:
        manifest['name'] = 'Horizonte Downloader Companion QA'
    (destination/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def validate_target(extension, *, qa=False):
    text = (Path(extension)/'native-target.js').read_text(encoding='utf-8')
    if text.strip() != target_source(qa).strip():
        raise ValueError('EXTENSION_HOST_MISMATCH')
