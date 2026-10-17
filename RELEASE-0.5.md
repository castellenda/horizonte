# Horizonte Downloader 0.5

Interface baseada na referência e histórico persistente implementados incrementalmente sobre a 0.4. Executável e instalador compilados. O instalador é candidato para validação local: instalação e auditoria de redistribuição ainda pendentes.

## Caminhos e preservação

- Projeto: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.5`.
- Executável: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.5\dist\HorizonteDownloader-0.5\HorizonteDownloader-0.5.exe`. Mantenha `_internal` junto dele.
- Pasta do instalador: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.5\distribuicao`.
- Instalador: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.5\distribuicao\HorizonteDownloader_Setup_0.5.exe`.
- Tamanho: 159,787,554 bytes (152.39 MiB).
- SHA-256: `87172ba0e131ed7b0ccd3cbe18d666b58b3cf45c9185c40e8ba5cbc7ef7f0c84`.
- Backup completo da 0.4: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\backups\HorizonteDownloader-0.4-before-0.5-20261016-223657\project-complete.zip` (4,338,063,591 bytes).

Hashes do executável e instalador originais 0.4 iguais aos registrados no backup. Original e backup preservados. Dependências, binários de bin e módulos centrais de fila, rotas Vimeo, progresso, caminhos e integração de subprocessos permanecem iguais à 0.4. Lista completa de arquivos alterados no JSON.

## Alterações

`app/storage.py` mantém a tabela legada e cria histórico independente em SQLite. Só grava após verificação completa e arquivo final existente. Campos: ID, título, plataforma, URL original, data/hora, nome e caminho absoluto final, formato real, altura obtida do FFprobe, tamanho e tipo vídeo/áudio. Eventos repetidos não duplicam registros. Não importa nem varre downloads anteriores.

`app/ui.py` usa os novos módulos interface/theme/visuals/history_view/thumbnails/presentation. Navegação Baixar/Histórico/Configurações/Sobre mantém o processo de download ativo. Abrir arquivo/pasta usa o resultado final; arquivos movidos ou excluídos desabilitam essas ações. Baixar novamente reanalisa a URL original; remover exclui somente o registro e nunca a mídia. Configurações continuam no diretório de dados do usuário.

`catalog.py` acrescenta metadados de apresentação; `worker.py` os encaminha após sucesso; `verification.py` expõe a altura real. Seleção de formatos, FFmpeg e verificação existentes preservados. Prévia de miniatura opcional, assíncrona, limitada em bytes/tempo e com cache local; falha não impede download. Cartão de áudio reutiliza controles existentes; legendas e exportação de miniatura desativadas como Em breve. Opções avançadas e playlists preservadas.

## Capturas e comparação visual

São capturas reais de widgets Qt. O teste local usa conteúdo próprio de três segundos com cartela de teste e metadados de apresentação declarados pelo ensaio; extração, transferência, FFmpeg e worker compilado reais. As capturas públicas TikTok não usam fixture de metadados.

A referência 1448×1086 inclui aproximadamente 38 px de moldura superior; a captura do conteúdo usa 1448×1048. Comparação visual: navy/mint, hierarquia, sidebar e alinhamento dos cartões próximos à referência. Medidas reais: sidebar 258 px; prévia x=288/y=207/1121×385; progresso x=288/y=612/1121×254; outras opções em y=886. Permanecem diferenças de tipografia, moldura nativa, arte original da marca/montanha e pequenos espaçamentos. Os cartões futuros ficam acinzentados por requisito. Não se declara cópia pixel a pixel.

- [Baixar](qa/0.5/download-complete.png)
- [Histórico no executável compilado](qa/0.5/history-frozen-application.png)
- [Histórico vazio](qa/0.5/history-empty.png)
- [Arquivo ausente](qa/0.5/history-missing-file.png)
- [Configurações](qa/0.5/settings.png)
- [Download público TikTok](qa/0.5/public-tiktok-complete.png)
- [Histórico público](qa/0.5/public-history.png)
- [1280×900](qa/0.5/window-1280x900.png), [1000×740](qa/0.5/window-1000x740.png), [850×680](qa/0.5/window-850x680.png).

## Testes executados

- 94 testes aprovados; um não aplicável ao Python 3.12; nenhuma falha final. Histórico persistente, deduplicação, arquivo movido/ausente, remoção preservando mídia, título longo Unicode, navegação durante operação, erros, miniaturas opcionais com cache/timeout/limite.
- Transferências HTTP locais reais: 4K/1080p/720p, MP4/MKV, áudio original/MP3, merge/remux FFmpeg, decodificação completa e comparação dos pacotes de vídeo para detectar recodificação.
- Playlists locais: múltiplos vídeos/subconjunto/ordem/numeração/resoluções diferentes/indisponível/falha individual/cancelamento/retomada/arquivo verificado não repetido. Fixtures X/Pornhub e Vimeo exercitam regressões existentes e não equivalem a novos downloads públicos desses sites.
- Worker compilado real via QProcess, subsistema Windows GUI, progresso/erro/cancelamento sem falso sucesso, histórico reaberto pelo EXE. Navegação durante transferência não interrompe o processo. Três tamanhos menores sem overflow horizontal; ações acessíveis por rolagem quando necessário.
- TikTok público: download completo pelo worker compilado, MP4 HEVC+AAC, altura real 1920, 1.949.118 bytes, decodificação sem erros, timestamps iniciais iguais e registro persistente da URL original. Miniatura externa não carregou; fallback funcionou. O erro de console ao imprimir título Unicode ocorreu no relatório do ensaio, após salvar resultado e capturas; não na aplicação. Impressão do ensaio corrigida sem repetir o download já aprovado.
- Análises públicas aprovadas: Vimeo (até1080), TikTok (até1920) e Instagram Reels (até1280). Tentativas não aprovadas: YouTube, vídeo indisponível; X, amostra antiga com HTTP500 Domain Not Found; XVideos, HTTP404; Pornhub, vídeo desativado. Somente TikTok teve novo download público completo nesta sessão. Resultados/URLs no JSON; não foram alterados extratores para contornar essas falhas.
- Pacote com PATH somente System32: GUI, worker, FFmpeg/FFprobe/Node incluídos e destino persistente aprovados. Impersonação nativa disponível,38 alvos; não é teste de rede de todos eles. 1402 arquivos do payload conferidos por tamanho/SHA-256 e ausência dos caminhos privados procurados. 246 objetos de código compilado sem co_filename privado.

## Instalador e limitações

Inno Setup compilou o instalador em português brasileiro, por usuário em LocalAppData, menu Iniciar, atalho opcional e desinstalador. Setup foi executado no diretório de teste e copiou o payload, mas falhou com exit4 / Erro5 criando o menu Iniciar e a chave HKCU de desinstalação. Houve rollback automático. A mensagem de remoção bem-sucedida no log pertence ao rollback, não ao teste do desinstalador. Atalhos, reinstalação e desinstalação não foram aprovados. Nenhuma permissão ou proteção foi alterada.

Dependências incluídas e mantidas da 0.4: Python3.12.14, PySide6/Qt/Shiboken6.12.0, yt-dlp2026.8.19, curl_cffi0.16.3/CFFI2.1.1, Node24.19.0/yt-dlp-ejs0.8.0, FFmpeg/FFprobe N-127564-g3c92f003c7-20261015, certifi, requests, urllib3, idna, charset-normalizer, Mutagen e Cryptodomex. Build com PyInstaller6.22.3 e Inno Setup6.7.3. Não requer Python ou FFmpeg externos.

Não houve Windows limpo, reprodução perceptiva de sincronismo nem abertura visual em reprodutor/Explorer; testes verificam caminhos e estados dos botões. Instalador sem assinatura digital; SmartScreen poderá mostrar aviso de aplicativo não reconhecido.

Auditoria de redistribuição ainda aponta textos LGPL-3.0/GPL-2.0 e fontes correspondentes de FFmpeg/bibliotecas estáticas/Qt pendentes. Avisos disponíveis acompanham o candidato. Não é liberação para redistribuição pública. Consulte release-report-0.5.json para resultados completos.
