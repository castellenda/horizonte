# Horizonte — Windows

Mesmo código do Mac. O que é só do Windows está aqui:

| Arquivo | Para quê |
|---|---|
| `requirements-windows.txt` | dependências do app no Windows |
| `build_windows.py` | gera a pasta do app (PyInstaller) em `dist/Horizonte-Downloader-<versão>/` |
| `horizonte-windows.iss` | instalador (Inno Setup), por usuário, sem pedir administrador |

## Jeito fácil: GitHub Actions

O arquivo do robô fica em `plataformas/windows/github-actions-windows.yml`. Para ativar, ele precisa estar em
`.github/workflows/windows.yml` — essa pasta só pode ser criada pelo dono do repositório no site do GitHub
(*Add file → Create new file*, nome `.github/workflows/windows.yml`, colar o conteúdo e *Commit*).


Todo envio para a `main` que mexe no app gera um instalador novo e publica na Release de teste
**"Horizonte para Windows <versão> — teste"** (aba *Releases* do repositório). Também dá para rodar à mão em
*Actions → Windows → Run workflow*. Baixe todos os arquivos da Release para a mesma pasta e abra o `.exe`.

## Gerar no próprio PC

```powershell
py -3.12 -m venv .venv
.venv\Scripts\pip install -r plataformas\windows\requirements-windows.txt
# coloque em bin\: ffmpeg.exe, ffprobe.exe, node.exe   (e, para transcrever, o modelo em models\whisper-turbo\)
.venv\Scripts\python plataformas\windows\build_windows.py
```

## Diferenças desta fase

- **Dados próprios:** a 1.0.6.1 guarda tudo em `%LOCALAPPDATA%\Horizonte Downloader Candidates\v1.0.6.1` — o RC6 instalado continua intocado.
- **Transcrição:** Whisper Turbo pelo CTranslate2, na CPU (e na GPU NVIDIA quando o pacote de GPU estiver presente — próxima etapa).
- **Locutores (separação de vozes):** ainda não empacotado no Windows.
