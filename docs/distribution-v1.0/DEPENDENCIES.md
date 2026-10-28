# Dependências e licenças

O bundle inclui CPython 3.12.16, PySide6/Qt 6.12.0, yt-dlp 2026.8.19, yt-dlp-ejs 0.8.0, Node 24.22.1, FFmpeg/FFprobe 9.0.2, MLX Whisper 0.4.3, MLX 0.32.4, faster-whisper/CTranslate2, PyTorch 2.8, WhisperX, TorchCodec, modelos Whisper Turbo CPU/FP16 MLX, alinhamento português e Community-1.

A lista exata por runtime está em Horizon Downloader.app/Contents/Resources/Licenses/PYTHON_DEPENDENCIES.json. Avisos, model cards, atribuição, hashes dos modelos e fontes correspondentes de terceiros estão nessa pasta Licenses. O projeto privado Horizon, histórico Git, cookies, bancos de dados pessoais e ferramentas de desenvolvimento não acompanham o produto.

FFmpeg 7.1.5 usado pelo motor avançado foi recompilado como LGPL 2.1 ou posterior, sem componentes GPL/nonfree, mantendo a versão e ABI. PyAV e Qt conservam suas bibliotecas LGPL. FFmpeg/FFprobe 9.0.2 são executáveis GPL em processos separados; suas fontes e dependências correspondentes estão incluídas. A auditoria do grafo nativo confirmou que as bibliotecas GPL desses executáveis não são ligadas aos módulos Python/Qt do Horizon.

Qt/PySide são usados dinamicamente sob LGPLv3. São permitidas as substituições e a depuração necessárias para exercer os direitos dessas licenças. Alterações locais requerem nova assinatura ad hoc dos componentes alterados e do bundle. Leia os textos completos e receitas anexas, que prevalecem sobre este resumo.

Diarização Community-1: CC-BY-4.0; modelo obtido com acesso autorizado e fornecido pelo proprietário. Os pesos permanecem inalterados e a atribuição/model card estão incluídos. Alinhamento português: Apache-2.0. Whisper/MLX: MIT. Credenciais Hugging Face não acompanham a distribuição.
