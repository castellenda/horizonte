"""Run normally on Windows to obtain the official signed build dependency."""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = 'https://github.com/jrsoftware/issrc/releases/download/is-6_7_3/innosetup-6.7.3.exe'


def main():
    compiler_root = ROOT / 'tools-local/InnoSetup6'
    compiler = compiler_root / 'ISCC.exe'
    flags = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
    if not compiler.is_file():
        cache = ROOT / '.downloads'
        cache.mkdir(exist_ok=True)
        download = cache / 'innosetup-6.7.3.exe'
        temporary = download.with_suffix('.part')
        print('Baixando Inno Setup 6.7.3 da distribuição oficial...', flush=True)
        request = urllib.request.Request(URL, headers={'User-Agent': 'Horizonte-Packaging/0.4'})
        with urllib.request.urlopen(request, timeout=120) as source, temporary.open('wb') as output:
            import shutil
            shutil.copyfileobj(source, output)
        # Verify Authenticode before executing downloaded software. No policy changes.
        environment = dict(os.environ, HORIZONTE_COMPILER_INSTALLER=str(temporary))
        command = "$s=Get-AuthenticodeSignature -LiteralPath $env:HORIZONTE_COMPILER_INSTALLER; @{status=$s.Status.ToString();subject=$s.SignerCertificate.Subject} | ConvertTo-Json -Compress"
        result = subprocess.run(['powershell.exe', '-NoProfile', '-Command', command],
                                capture_output=True, text=True, check=True, env=environment,
                                creationflags=flags)
        signature = json.loads(result.stdout)
        if signature['status'] != 'Valid' or 'Pyrsys B.V.' not in (signature['subject'] or ''):
            raise RuntimeError('Assinatura oficial não validada. Nenhum instalador foi executado.')
        temporary.replace(download)
        print('Assinatura validada. Instalando compilador para este usuário...', flush=True)
        subprocess.run([str(download), '/CURRENTUSER', '/VERYSILENT', '/SUPPRESSMSGBOXES',
                        '/NORESTART', '/NOICONS', '/DIR=' + str(compiler_root)],
                       check=True, creationflags=flags)
        if not compiler.is_file(): raise RuntimeError('O compilador não foi encontrado após a instalação.')
    print('Reunindo textos de licença das fontes oficiais...', flush=True)
    subprocess.run([sys.executable, str(ROOT / 'tools/collect_licenses.py'), '--fetch'], check=True, cwd=ROOT)
    print('\nPreparação concluída. Volte à conversa para continuarmos a compilação, os testes de instalação e a revisão dos fontes das dependências.')
    print('O instalador ainda não foi liberado para compartilhar.')


if __name__ == '__main__':
    try: main()
    except Exception as exc:
        print('\nNão foi possível concluir a preparação: ' + str(exc), flush=True)
        raise SystemExit(1)
