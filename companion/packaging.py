"""Prepare an extension for the same host namespace as its application."""
import json
import re
import shutil
from pathlib import Path
from .protocol import HOST_NAME


def host_for_config(config):
    qa=config.get('qa') is True
    name=config.get('qa_host')
    if name is None:return HOST_NAME+('.qa' if qa else '')
    if not qa or not isinstance(name,str) or not re.fullmatch(re.escape(HOST_NAME)+r'\.qa(?:[0-9]{4,8})?',name):
        raise ValueError('QA_HOST_CONFIG')
    return name


def target_source(qa=False,host_name=None):
    name=host_for_config({'qa':qa,**({'qa_host':host_name} if host_name is not None else {})})
    return "export const host=" + json.dumps(name) + ";\n"


def prepare_extension(source, destination, *, qa=False, host_name=None):
    source, destination = Path(source), Path(destination)
    if source.resolve() == destination.resolve():
        raise ValueError('Extension source must remain unchanged')
    shutil.copytree(source, destination, dirs_exist_ok=True)
    (destination/'native-target.js').write_text(target_source(qa,host_name), encoding='utf-8')
    manifest = json.loads((destination/'manifest.json').read_text(encoding='utf-8'))
    if qa:
        manifest['name'] = 'Horizonte Downloader Companion QA'
    (destination/'manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')


def validate_target(extension, *, qa=False, host_name=None):
    text = (Path(extension)/'native-target.js').read_text(encoding='utf-8')
    if text.strip() != target_source(qa,host_name).strip():
        raise ValueError('EXTENSION_HOST_MISMATCH')
