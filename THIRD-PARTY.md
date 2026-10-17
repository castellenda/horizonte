# Componentes externos

Este projeto é uma implementação independente e não inclui código ou recursos do 4K Video Downloader+.

- Python: https://www.python.org/ — licença PSF.
- PySide6 / Qt: https://www.qt.io/qt-for-python — LGPLv3/GPLv3/comercial, conforme os módulos. Empacotamento dinâmico padrão do PyInstaller. Preserve avisos e a possibilidade de substituir bibliotecas Qt.
- yt-dlp: https://github.com/yt-dlp/yt-dlp — Unlicense; dependências podem ter licenças próprias.
- FFmpeg/ffprobe: https://ffmpeg.org/ — o pacote BtbN GPL usado pelo instalador requer os avisos e obrigações GPL pertinentes na redistribuição. Build e instruções: https://github.com/BtbN/FFmpeg-Builds . O ZIP original verificado fica em .downloads e a procedência/checksum em bin/provenance.json.
- PyInstaller: https://pyinstaller.org/ — GPL com exceção para o bootloader.

Antes de distribuir publicamente um pacote binário, reúna os textos de licença e a oferta de fontes correspondentes às versões efetivamente instaladas. Esta versão é destinada ao teste local do proprietário. Não redistribua o pacote como se esta nota substituísse as obrigações das dependências.


## Transcrição 0.6

Whisper Large-v3 Turbo, conversão CTranslate2 do repositório mobiuslabsgmbh/faster-whisper-large-v3-turbo (redireciona atualmente para dropbox-dash/faster-whisper-large-v3-turbo). Revisão exata e hashes em models/model-manifest.json. Modelo incluído, sem download de primeiro uso. Licença declarada MIT; licença original OpenAI incluída em third-party/transcription.

faster-whisper 1.2.1 e CTranslate2 4.8.3: MIT. PyAV 17.1.0 e seus componentes FFmpeg, ONNX Runtime, NumPy, tokenizers, Hugging Face Hub e dependências: avisos exatos coletados das distribuições instaladas em installer/licenses. A auditoria de fontes correspondentes permanece pendente.

Runtime NVIDIA copiado dos pacotes cuBLAS CUDA12 12.9.2.10, cuDNN CUDA12 9.27.0.42 e NVRTC12 12.9.86, sem instalar CUDA globalmente. Licenças NVIDIA incluídas em third-party/transcription e installer/licenses/transcription. Somente DLLs de runtime acompanham o aplicativo; o driver NVIDIA não é incluído. Computadores sem GPU usam CPU. A verificação de redistribuição completa continua registrada em installer/license-audit.json.
