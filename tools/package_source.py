"""Archive reproducible source only; never include venv, logs, URLs or downloads."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

root = Path(__file__).resolve().parent.parent
target = root.parent / 'HorizonteDownloader-fonte-0.7.zip'
if target.exists():
    raise FileExistsError('Preserve o arquivo existente antes de gerar outro pacote.')
files = [root / name for name in ('main.py', 'requirements.txt', 'README.md', 'THIRD-PARTY.md',
                                 'Preparar-e-abrir.cmd', 'Abrir.cmd', '.gitignore')]
files.extend(root / name for name in ('requirements.lock.txt', 'RELEASE-0.7.md', 'release-report-0.7.json') if (root / name).exists())
files.extend(root / name for name in ('Preparar-instalador.cmd', 'Instalar-Inno-Setup.cmd', 'INSTALLER-0.7.md') if (root / name).exists())
files.extend(root / name for name in ('models/model-manifest.json', 'gpu-runtime/provenance.json'))
files.extend(p for p in (root / 'third-party').rglob('*') if p.is_file() and p.suffix.lower() in ('.txt', '.md', '.json'))
files.extend((root / 'tools').glob('*.ps1'))
files.extend((root / 'assets').glob('*'))
files.extend(p for p in (root / 'installer').rglob('*')
             if p.is_file() and 'payload' not in p.relative_to(root / 'installer').parts)
for directory in ('app', 'tools', 'tests'):
    files.extend((root / directory).glob('*.py'))
files.extend(p for p in (root / 'translations').glob('*') if p.is_file())
files = sorted(set(files))
with ZipFile(target, 'w', ZIP_DEFLATED) as archive:
    for file in sorted(files):
        archive.write(file, 'HorizonteDownloader/' + str(file.relative_to(root)).replace('\\', '/'))
print(target)
