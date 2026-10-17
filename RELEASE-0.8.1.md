# Horizonte Downloader 0.8.1 — candidata à validação visual

Atualização incremental sobre a 0.8 funcional (`v0.8-candidate`, 7f3a3ed), na branch update/0.8.1. O checkpoint aprovado 0.7, a candidata 0.8 e suas distribuições permanecem preservados. Sem novo backup integral, dependências, mudanças de segurança ou novos motores.

## Mudanças

Baixar agora tem uma entrada principal Adicionar à fila, colagem de vários links, preferências compactas e lista central de vídeos/playlists. A análise e seleção manual são opcionais e recolhíveis. Linhas mostram título/ícone, qualidade/formato, status, progresso somente ativo e ação contextual para remover/cancelar/abrir. A fila mantém pausa, limpeza de finalizados e retomada de playlist por manifesto. Outras opções não aparece. Preferências são copiadas no momento da inclusão, inclusive durante outro download.

Transcrever tem seletores compactos proporcionais ao conteúdo e agrupados à esquerda; URL e Analisar link continuam na mesma linha completa em notebook. Painel inferior menor, ações principais alinhadas e linha secundária compacta Abrir pasta/Detalhes da operação. Quatro idiomas, ícones, cores, logomarca e ilustração lateral preservados.

Arquivos principais: app/interface.py, app/ui.py, app/queue_view.py, app/download_queue.py, app/transcription_view.py, app/theme.py, translations/ e configuração de build/instalador. worker.py, transcription.py, catálogo, formatos, FFmpeg, Whisper, modelo, GPU, armazenamento e identidade não foram alterados.

## Validação executada

- 135 testes: 134 aprovados, um ignorado por compatibilidade de CPython.
- Quatro idiomas, três tamanhos (incluindo 1366x768), escalas Qt 100/125/150%; entrada, preferências e início da fila visíveis em notebook; fila preenchida em 36 combinações.
- Telas Baixar/Transcrever do executável compilado comparadas por pixels com o código em quatro idiomas, 100/150%.
- Workers compilados: filas de 2/3/4 links, colagem de um/múltiplos links, adição durante transferência, remoção, cancelamento/avanço, erro HTTP/continuidade, pausa, MP4/MKV/MP3, seleção opcional de formato, playlist RSS de dois vídeos. 41 workers sem sobreposição, 20 arquivos no histórico.
- Transcrição real por link e arquivo, em código e worker compilado: TXT/SRT, cancelamento/retomada sem repetir bloco salvo, limpeza de temporários, original preservado, navegação e idioma durante operação.
- Pacote sem Python/FFmpeg externos no PATH. 2.111 arquivos de recursos idênticos ao manifesto 0.8, sem alterações inesperadas. EXE 0.8 preservado por SHA-256.
- Instalador: EXE/catálogos extraídos e conferidos por hash; GUI extraída conferida nos quatro idiomas a 100/150%. Isso não equivale ao ciclo completo de instalação.

Falhas corrigidas: sobreposição de texto nas linhas da fila; expectativa antiga do título 0.8 no teste. Sockets locais bloqueados pelo sandbox passaram em repetição autorizada, sem alterar segurança.

## Pendências e limites

Uma página HTML5 com dois vídeos falhou no caminho de playlist existente do extrator genérico; não foi aprovada nem corrigida nesta atualização de interface. A playlist RSS real com duas mídias HLS passou. Provedores públicos, Windows limpo, instalação/reinstalação/desinstalação completas, reprodução manual, WER formal e transcrição de várias horas permanecem pendentes. Diálogo nativo de arquivo e abertura de pasta tiveram seleção/despacho simulados; inferência/downloads foram reais. Pacote candidato sem assinatura; fontes correspondentes FFmpeg/Qt para redistribuição pública continuam pendentes. Imagens de referência não foram anexadas: o layout segue o prompt textual.

## Artefatos

Executável: `dist/HorizonteDownloader-0.8.1/HorizonteDownloader-0.8.1.exe`. Manter a pasta _internal inteira ao lado.

Instalador: `distribuicao-0.8.1/HorizonteDownloader_Setup_0.8.1.exe` e os dois .bin da mesma pasta. Total: 2.992.969.676 bytes (2,99 GB). Versão do binário: 0.8.1.0. Nomes/AppId/pasta de instalação próprios, sem substituir 0.8.

Checkpoint de entrega: v0.8.1-candidate. Evidências: checkpoints/v0.8.1/validation.json. Bundle incremental de fontes: ../backups/Git-checkpoint-0.8.1/HorizonteDownloader-0.8.1.bundle; recuperação testada no relatório ao lado. O bundle permanece no C: e não contém recursos pesados/dados pessoais.

Leia AGENTS.md, PROJECT_STATE.md, BUILD.md e TESTS.md antes da próxima atualização. A entrega continua candidata até aprovação visual do usuário; nenhuma tag aprovada foi movida.
