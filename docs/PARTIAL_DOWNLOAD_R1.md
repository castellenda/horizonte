# Horizon Downloader macOS v1.0.1-r1 — candidata experimental

## Preservação e localização

Candidata: `~/Developer/Horizonte-Downloader/candidates/macos-v1-0-1-r1/`. Instalação aprovada `/Applications/Horizon Downloader.app` permanece 1.0.0. Bootstrap e logs também usam namespace experimental próprio. A candidata usa dados próprios em `~/Library/Application Support/Horizonte Downloader Candidates/v1.0.1-r1`, respeitando DOWNLOADER_DATA explícito. Não registrar o Companion experimental como host padrão. Sem promoção, alteração de dependências ou cópia dos modelos. Backup RC6 original e recuperação r4 preservados. Base Git e identidade da instalação constam de candidate.json.

## Interface e validação

Na tela de downloads, Tipo de download inicia em Vídeo completo. Selecionar trecho mostra Início, Fim e duração automática, em MM:SS ou HH:MM:SS. Exige vídeo individual YouTube analisado e duração conhecida: 0 ≤ início < fim ≤ duração. Adicionar à fila captura preferências e o intervalo. Links em lote/playlists não herdam intervalos. Histórico mostra intervalo; Baixar novamente restaura-o e cria nova identidade ao adicionar. Menu da fila oferece Retomar trecho para falhos/cancelados; mantém identidade e preferências.

## Identidade, persistência e publicação

Cada tarefa possui UUID de 128 bits, URL e ID do vídeo, início/fim/duração e preferências de resolução/formato/áudio/destino. A fila persiste o UUID; recuperação após interrupção transforma running em pending sem trocar identidade. Repetição concluída cria UUID novo. Identidades duplicadas em manifesto são rejeitadas. Registro independente em partial-downloads/UUID.json; lease por tarefa impede execução duplicada.

Temporários: download-temporary/partial/UUID, com marcador de proprietário e fingerprint das preferências. Não se usa somente URL/ID do vídeo. Nome final inclui título, ID do vídeo, intervalo e UUID completo. A publicação usa link atômico de arquivo já verificado, sem sobrescrever; outro volume usa staging exclusivo no destino e link atômico após fsync. Cancelamento limpa somente temporários/staging com identificação correspondente; arquivos estranhos são preservados. Recibo SHA-256 permite recuperar publicação já concluída sem sobrescrita. Cleanup não segue symlinks externos.

Histórico recebe somente coluna nullable partial_json; registros completos antigos permanecem válidos e sem minutagem. Downloads completos seguem o caminho legado.

## Estratégia de corte

Reutiliza app.worker, yt-dlp e FFmpeg existentes. download_ranges configura o intervalo; before_dl confirma ID/duração/intervalo e exige downloader FFmpeg. Se o transporte não for suportado, falha sem trocar para downloader integral. Sem fallback silencioso e sem baixar vídeo completo para depois cortá-lo. FFmpeg recebe seek/duração de entrada; bytes de rede podem exceder a duração proporcional devido a probes, segmentos, GOP e buffers. Não há garantia de economia proporcional de banda. Fixture 4K de GOP longo chegou a ler aproximadamente o tamanho da fonte; isso é limitação de transporte/seek, sem execução de rota integral alternativa.

Para obter início preciso entre quadros-chave, esta primeira candidata recodifica vídeo SDR para H.264 CRF18/preset fast e áudio AAC 192 kbit/s. A recodificação consome CPU e não é sem perdas; preserva dimensões/fps e contêiner escolhido. Áudio isolado é cortado com recodificação no codec de transporte compatível e convertido pelo pós-processador existente. Isso evita preroll Opus observado no teste real; pode haver geração adicional com perdas. HDR é rejeitado até validação específica, sem conversão silenciosa de cores. Nenhum mecanismo MLX ou de transcrição foi alterado.

ffprobe verifica duração/dimensões/faixas e diferença de timestamps A/V; FFmpeg decodifica o arquivo inteiro. Diferença de duração ou A/V acima de 150 ms impede publicação. Esse limite é uma proteção temporal, não uma alegação de sincronismo perceptivo em qualquer vídeo.

## Testes executados

116 testes automatizados aprovados: identidade, nomes, duplicação, retomada, cancelamento individual, proteção de diretórios/symlinks, histórico aditivo, UI, formatos, fila legada, Companion/protocolo existente e gerência de ambientes. Comando: `QT_QPA_PLATFORM=offscreen TMPDIR=/private/tmp PYTHONPATH=.:tests PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m unittest tests.test_partial_download tests.test_partial_interface tests.test_planning tests.test_v08 tests.test_playlists tests.test_v05 tests.test_environment_management tests.test_context_download_09102`.

Integrações explícitas: tools/macos/validation/partial_r1_local.py (mídia própria 720p e MP4/MKV/MP3/M4A/WAV), partial_r1_4k.py (4K SDR MP4/MKV), partial_r1_cancel.py (cancelar um worker/FFmpeg, outro concluir, retomar mesmo UUID), partial_r1_youtube.py (link autorizado pelo usuário). Estes testes fazem mídia/rede real e devem ser executados explicitamente; não são mocks do transporte FFmpeg. Somente o catálogo da fixture HTTP própria recebe metadados controlados no teste; o extractor genérico não conhece sua duração.

YouTube autorizado msDUOx00g90, 899 s: intervalo 00:05–00:10, MP4 720p e 1080p com duração 5,000 s e diferença inicial A/V 0,000 s; MP3 5,000 s. Esse vídeo não oferece 4K. Fixture SDR própria 2160p: MP4 5,000 s, MKV 5,021 s. Testes locais em áudio tiveram desvios de milissegundos. Evidências JSON e logs ficam em logs/macos-v1-0-1-r1. Comparação automatizada do primeiro quadro no corte de 5 s: PSNR 46,23 dB contra o quadro correto e aproximadamente 16,95–16,98 dB contra os quadros vizinhos ±1/30 s. Não há validação perceptiva humana declarada.

O teste histórico test_download_0911 tem 1 falha e 6 erros também na base estável: espera atributos de interface e controles de Mix ausentes nessa base. Não foi alterado nem usado como aprovação. TMPDIR=/private/tmp elimina a discrepância de alias /var versus /private/var do teste de histórico. Nenhum teste Windows foi executado.

## Pendências / r2

Validação humana da interface e reprodução dos trechos; casos HDR/DRM/live não aprovados; protocolo sem FFmpeg falha de forma segura; validar legendas/formatos incomuns, longos trechos e fontes especiais; Windows pendente. Avaliar futura otimização de recodificação e perdas de áudio sem relaxar precisão. Nenhum controle novo no Companion, nenhuma transcrição por intervalo, preview player, edição local ou múltiplos intervalos na mesma tarefa. Dois intervalos são duas tarefas independentes.

A reconstrução incremental reutiliza apenas o bundle experimental já validado, conferindo sua identidade, ancestralidade Git e preservação da instalação, sem nova cópia. O .app experimental será construído pelo gerenciador somente após checkpoint Git limpo e validado isoladamente. Não gerar novo DMG/ZIP, instalar ou promover automaticamente. Evidência da build e relatório final ficam fora do código versionado para não alterar o HEAD usado na compilação.
