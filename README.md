# Horizonte Downloader 0.7

Atualização incremental da versão 0.6: transcrição de URL ou arquivo local, interface em português brasileiro, inglês, espanhol e alemão e ajustes de responsividade. Downloader, playlists e modelo Whisper Large-v3 Turbo preservados. Não há separação Core/AI nesta versão.

## Executar

Abra `dist/HorizonteDownloader-0.7/HorizonteDownloader-0.7.exe`, mantendo toda a pasta `_internal` ao lado. Python, Qt, yt-dlp, FFmpeg/FFprobe, modelo e bibliotecas GPU estão incluídos. Não depende de Python externo nem do disco E. NVIDIA é opcional; CPU é alternativa.

## Transcrever

Selecione URL ou arquivo local. Para arquivo local, use Escolher arquivo, confira nome/duração, idioma, processamento e destino. MP4, MKV, MOV, WEBM, AVI, MP3, WAV, M4A, FLAC e Opus são aceitos quando contêm áudio decodificável. O original não é modificado nem copiado integralmente; apenas blocos temporários são preparados. Não usa yt-dlp para abrir arquivos locais. O modelo é fornecido no pacote e funciona offline com arquivos locais.

O pipeline existente mantém blocos de 300 segundos, checkpoints, cancelamento, retomada e exportação TXT/SRT. A retomada exige a mesma origem e configuração; se o arquivo local mudou, a retomada é recusada. O bloco não confirmado pode ser refeito. TXT/SRT são completos; a prévia é limitada a 250.000 caracteres. Nenhuma promessa de precisão perfeita ou velocidade fixa.

## Idioma e dados

Configurações permite alternar imediatamente entre quatro idiomas. A seleção é persistida. Títulos externos, caminhos e transcrições não são traduzidos. A pasta de dados continua usando o nome legado `%LOCALAPPDATA%/Horizonte Downloader 0.6`, intencionalmente, para aproveitar histórico, preferências e checkpoints existentes. O instalador 0.7 tem registro e atalhos separados e não substitui a 0.6 durante a validação.

## Instalador

Mantenha `HorizonteDownloader_Setup_0.7.exe` e **todos os arquivos .bin** juntos. O executável pequeno inicia a instalação; o conteúdo está nos arquivos .bin. Instalação por usuário, sem exigir administrador. Downloads e AppData não são removidos pelo desinstalador.

Consulte RELEASE-0.7.md e release-report-0.7.json para resultados e limitações efetivamente observados. Pacote sem assinatura digital. A revisão de fontes correspondentes para redistribuição de componentes de terceiros continua pendente; o pacote é candidato para validação local.

## Reproduzir a compilação

Use o ambiente isolado Python 3.12 e `requirements.lock.txt`. `tools/compile_translations.py` gera os catálogos Qt. `tools/build_exe.py` coleta uma distribuição completa; `tools/build_code_update.py` recompila o código com os recursos já auditados e preservados. `tools/build_installer.py --candidate` verifica hashes do código/executável e empacota diretamente a distribuição canônica usando Inno Setup 6. Não reutiliza uma pasta de payload antiga. Não altera o Python global.
