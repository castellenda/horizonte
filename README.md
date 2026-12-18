# Horizonte Downloader

Baixa vídeos, músicas, playlists e imagens, cria figurinhas para o WhatsApp e transcreve áudio e vídeo — tudo no
seu computador, numa conversa simples: cole o link e escolha o que fazer.

**Versão atual em teste: 1.0.6.1** — macOS e Windows saem do mesmo código.

## O que o app faz

| Ferramenta | Em uma frase |
|---|---|
| **Baixar** | Cole o link (YouTube, Instagram, TikTok, X, Vimeo…) e baixe vídeo, áudio ou só um trecho, na hora ou pela fila. |
| **Figurinha** | Escolha até 5 s do vídeo, enquadre o quadrado e saia com a figurinha pronta para o WhatsApp. |
| **Imagens** | Cole o link de um post e salve as fotos que marcar. |
| **Transcrever** | Link ou arquivo do computador → texto com tempos, locutores, busca, correção e exportação (TXT/SRT…). |
| **Histórico** | Tudo o que foi baixado ou transcrito, com prévia ao passar o mouse. |
| **Companion** | Extensão do navegador que manda o link da aba para o app. |

Primeira vez? Cada ferramenta vazia mostra um tutorial curto; depois, todos ficam no **?** do alto.

## Baixar e instalar

- **Windows:** aba **Releases** → "Horizonte para Windows 1.0.6.1 — teste". Baixe todos os arquivos para a mesma pasta e
  abra o `…-Setup.exe`. Instala por usuário, sem administrador, e não mexe no RC6 que já estiver instalado.
- **macOS:** a versão estável é distribuída em DMG (ver `docs/MACOS_V1_BUILD.md`).

## Como o projeto está organizado

```
app/                   o aplicativo (interface, downloads, transcrição) — compartilhado
companion/             ponte com a extensão do navegador — compartilhado
main.py                ponto de entrada
tests/                 testes automáticos (unittest)
assets/ translations/  ícones e traduções
vendor/                yt-dlp atualizado usado pelo app
plataformas/
  mac/                 o que é só do macOS (MLX, .app/DMG, modo dev)
  windows/             o que é só do Windows (dependências, PyInstaller, instalador Inno Setup)
docs/                  documentação; MACOS_WINDOWS_PARITY.md registra o que muda entre os sistemas
docs/historico/        notas das versões antigas (0.x → RC6, era Windows)
.github/workflows/     o GitHub gera o instalador do Windows sozinho
```

Código de um sistema só fica atrás de `sys.platform == 'darwin'` / `os.name == 'nt'`; o resto vale para os dois.
Uma mudança feita uma vez chega às duas versões.

## Rodar a partir do código

```bash
python3.12 -m venv .venv
# macOS
.venv/bin/pip install -r requirements-macos.txt
# Windows
.venv\Scripts\pip install -r plataformas\windows\requirements-windows.txt

python main.py
```

O FFmpeg (e o Node, usado pelo YouTube) precisam estar em `bin/` ou no PATH. Testes:

```bash
QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests -t .
```

## Regras do projeto

Leia `AGENTS.md` antes de mudar algo. Em resumo: nada de mudança na interface sem mockup aprovado, versões
anteriores preservadas, toda diferença entre Mac e Windows registrada em `docs/MACOS_WINDOWS_PARITY.md`.

## Histórico

A linha Windows (0.2 → 1.0.0 RC6) e o port para o Mac estão no histórico do Git — marcos `v1.0.0-rc4` a `v1.0.0-rc6` (lista em `docs/historico/TAGS.md`)
e a branch `macos/rc6-port`.
