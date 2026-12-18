# Dependências e licenças — Horizon Downloader macOS v1.0.3

Compatível com Macs Apple Silicon (M1 ou mais novo) com macOS 14 (Sonoma) ou posterior. Nenhum componente
nativo do pacote exige mais que macOS 14.0 (auditoria de 896 binários). Não usa Homebrew nem ferramentas do
sistema além do próprio macOS.

Principais componentes incluídos:
- CPython 3.12.10 (python.org), PySide6/Qt 6.9.3 (LGPLv3, uso dinâmico), yt-dlp 2026.10.26, yt-dlp-ejs 0.8.0, Node.js 24.22.1 (nodejs.org).
- FFmpeg/FFprobe 9.0.2 compilados para este pacote como programas estáticos (GPL v3, processos separados), com x264 (GPL),
  LAME (LGPL), Opus e Ogg/Vorbis (BSD), dav1d (BSD) e OpenSSL 3.5.4 (Apache-2.0).
- FFmpeg 7.1.5 LGPL 2.1+ (bibliotecas compartilhadas do motor avançado), sem componentes GPL/nonfree.
- MLX 0.32.4 / MLX Whisper 0.4.3, faster-whisper/CTranslate2, PyTorch 2.8, WhisperX, pyannote.audio, TorchCodec.
- Modelos Whisper Turbo (CPU e MLX FP16, MIT), alinhamento português (Apache-2.0) e Community-1 (CC-BY-4.0,
  pesos inalterados, atribuição e model card incluídos).

A lista exata por ambiente está em Horizon Downloader.app/Contents/Resources/Licenses/PYTHON_DEPENDENCIES.json.
As fontes correspondentes do FFmpeg e das bibliotecas compiladas acompanham o aplicativo em
Contents/Resources/Licenses/third-party-sources. Nenhuma credencial, cookie, banco de dados pessoal ou código-fonte
privado acompanha a distribuição.

Qt/PySide são usados dinamicamente sob LGPLv3: substituições e depuração necessárias para exercer os direitos dessas
licenças são permitidas; alterações exigem nova assinatura ad hoc dos componentes alterados e do pacote.
