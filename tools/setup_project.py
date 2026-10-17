"""Run normally on Windows to install private dependencies and package the app."""
import hashlib
import json
import shutil
import subprocess
import sys
import urllib.request
import venv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def run(args):
    subprocess.run([str(arg) for arg in args], cwd=ROOT, check=True)


def fetch(url, target):
    request = urllib.request.Request(url, headers={'User-Agent': 'HorizonteDownloader-Setup/0.1'})
    with urllib.request.urlopen(request, timeout=90) as response, target.open('wb') as output:
        shutil.copyfileobj(response, output)


def setup():
    python = ROOT / '.venv' / 'Scripts' / 'python.exe'
    if not python.exists():
        if sys.version_info < (3, 12):
            raise RuntimeError('Execute a preparação com Python 3.12 ou superior.')
        print('Criando ambiente Python exclusivo...', flush=True)
        venv.EnvBuilder(with_pip=True).create(ROOT / '.venv')
    print('Instalando dependências no ambiente do projeto...', flush=True)
    run([python, '-m', 'pip', 'install', '--upgrade', 'pip'])
    run([python, '-m', 'pip', 'install', '-r', ROOT / 'requirements.txt'])
    directory = ROOT / 'bin'
    directory.mkdir(exist_ok=True)
    if not all((directory / name).exists() for name in ('ffmpeg.exe', 'ffprobe.exe')):
        cache = ROOT / '.downloads'; cache.mkdir(exist_ok=True)
        name = 'ffmpeg-master-latest-win64-gpl.zip'
        archive = cache / name
        checksums = cache / 'checksums.sha256'
        base = 'https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/'
        print('Baixando FFmpeg/ffprobe e verificando SHA-256...', flush=True)
        fetch(base + 'checksums.sha256', checksums)
        expected = None
        for line in checksums.read_text(encoding='utf-8').splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[-1].lstrip('*').removeprefix('./') == name:
                expected = parts[0].lower()
        if not expected:
            raise RuntimeError('Checksum do pacote FFmpeg não foi encontrado. Nenhum binário será instalado.')
        fetch(base + name, archive)
        digest = hashlib.sha256()
        with archive.open('rb') as stream:
            for block in iter(lambda: stream.read(1024 * 1024), b''): digest.update(block)
        if digest.hexdigest() != expected:
            raise RuntimeError('SHA-256 do FFmpeg divergiu. Execute novamente para obter o pacote atualizado.')
        with zipfile.ZipFile(archive) as package:
            for executable in ('ffmpeg.exe', 'ffprobe.exe'):
                matches = [item for item in package.namelist() if item.endswith('/bin/' + executable)]
                if len(matches) != 1: raise RuntimeError('Estrutura inesperada no pacote FFmpeg.')
                with package.open(matches[0]) as source, (directory / executable).open('wb') as output:
                    shutil.copyfileobj(source, output)
            licenses = ROOT / 'third-party' / 'ffmpeg'; licenses.mkdir(parents=True, exist_ok=True)
            for item in package.namelist():
                if '/LICENSE' in item.upper() and not item.endswith('/'):
                    (licenses / Path(item).name).write_bytes(package.read(item))
        (directory / 'provenance.json').write_text(json.dumps({'url': base + name, 'sha256': expected}, indent=2), encoding='utf-8')
    for name in ('ffmpeg.exe', 'ffprobe.exe'): run([directory / name, '-version'])
    print('Validando módulos, interface e download local...', flush=True)
    run([python, '-m', 'unittest', 'discover', '-s', 'tests', '-v'])
    run([python, 'tools/smoke_ui.py'])
    run([python, 'tools/integration_local.py'])
    run([python, 'tools/validate_playlists.py'])
    lock = subprocess.check_output([str(python), '-m', 'pip', 'freeze'], cwd=ROOT)
    (ROOT / 'requirements.lock.txt').write_bytes(lock)
    print('Gerando executável Windows...', flush=True)
    run([python, 'tools/build_exe.py'])
    run([python, 'tools/check_distribution.py'])
    output = ROOT / 'dist' / 'HorizonteDownloader-0.3'
    shutil.copytree(ROOT / 'third-party', output / 'third-party', dirs_exist_ok=True) if (ROOT / 'third-party').exists() else None
    shutil.copy2(ROOT / 'THIRD-PARTY.md', output / 'THIRD-PARTY.md')
    print('Executável gerado em: ' + str(output / 'HorizonteDownloader-0.3.exe'), flush=True)
    if '--no-open' not in sys.argv:
        subprocess.Popen([str(output / 'HorizonteDownloader-0.3.exe')], cwd=output,
                         creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))


if __name__ == '__main__':
    try: setup()
    except Exception as exc:
        print('\nPREPARAÇÃO INTERROMPIDA: ' + str(exc), flush=True)
        print('O aplicativo não foi declarado pronto. Consulte o erro acima; nenhuma instalação global foi alterada.')
        raise SystemExit(1)
