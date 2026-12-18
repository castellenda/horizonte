# Horizonte Downloader 0.9.1 — candidata portátil

Implementado sobre 61ed832 (0.9), sem novo instalador nem alteração de yt-dlp, FFmpeg, Whisper ou extratores. Versões anteriores preservadas. Aplicativo e host: FileVersion 0.9.1.0; extensão 0.9.1, mesmo ID mngcnjnknimoicjclmkmmkphgekjpepb e as mesmas quatro permissões.

- Configurações: início automático do Companion vem ativado e persiste. Pausa manual prevalece. Itens recebidos com opção desligada aguardam comando manual, sem interromper o worker ativo ou furar FIFO. Abrir no Horizonte continua sem analisar/baixar. Abrir o app sozinho não inicia a fila antiga.
- Card: acompanha somente o último identificador enviado, separado da página atual. O estado/progresso vem da fila e do worker real; etapas sem percentual usam indicador indeterminado. Consulta a cada dois segundos (cinco em estados finais) apenas com popup visível; fechar desconecta o canal nativo, sem parar o app.
- Conclusão: ações usam IDs, histórico verificado e existência/tamanho da mídia. Abrir pasta seleciona o arquivo; Reproduzir usa a associação do Windows. Playlist concluída oferece pasta, sem reproduzir diretório. Arquivos ausentes são informados. Repetir cria análise nova pelo fluxo existente, com recibo durável que impede duplicação do mesmo pedido. Sem repetição automática de erros de plataformas.

## Validação executada

- Suíte completa: 202 casos, 201 aprovados/um skip. Depois, 27 testes Companion aprovados, incluindo comandos por ID e pastas de playlists.
- HTTP próprio, fonte: oito estados reais, dois arquivos verificados; preferência, fila ativa, minimização, pausa, erro/cancelamento e histórico após reinício.
- Brave + host + EXE compilados: progresso renderizado, fechar/reabrir popup, fila serial, arquivo verificado, Abrir pasta/Reproduzir enviados ao Windows, erro, cancelamento, retry idempotente, reinício e rejeição de caminhos arbitrários. Três arquivos no histórico do ensaio isolado.
- Inicialmente fechado: envio via Native Messaging iniciou o EXE normal e concluiu a mídia HTTP local. Teste autorizado com proteção seletiva: fila e SQLite originais restaurados automaticamente e SHA-256 conferidos; três registros originais intactos. Nenhum download público.
- Edge: Native Messaging e um download HTTP local até conclusão verificada aprovados. Abertura nativa do popup ainda requer teste manual.
- Chrome instalado: não carregou a extensão pelo argumento --load-extension no perfil isolado; ativação manual e ensaio nesse navegador pendentes. Não foram usadas políticas nem alteradas configurações de segurança.
- Interação nativa com a barra de extensões do Brave: checagem final pendente. Os ensaios automatizados renderizaram o mesmo popup.html em aba quando a API de abertura do popup falhou; não se trata de aprovação de clique humano.

## Usar a candidata

Feche o Horizonte anterior. Execute dist/HorizonteDownloader-0.9.1/HorizonteDownloader-0.9.1.exe, preservando _internal e companion na mesma pasta. O host desta pasta já foi registrado em HKCU para Brave/Chrome/Edge. Em brave://extensions, clique Recarregar na extensão existente; ela pode continuar usando companion/extension na raiz do projeto. Para uma carga nova, selecione dist/HorizonteDownloader-0.9.1/companion/extension (contém manifest.json). Se mover o portátil, Configurações → Preparar extensão para navegador registra o host do novo local.

Dados da família 0.9 continuam no mesmo LocalAppData/Horizonte Downloader 0.9, preservando histórico/fila/preferências. Nenhum serviço permanente, cookies ou credenciais foi adicionado. O modo manual --companion-flow-check é limitado a HTTP próprio, tem janela identificada como teste, dados isolados e expira automaticamente; não é o fluxo normal nem fica ativo após o ensaio.

Arquivos principais: app/companion_bridge.py, app/companion_tasks.py, app/queue_view.py, app/download_queue.py, app/interface.py, companion/protocol.py, companion/native_host.py e companion/extension/{background.js,popup.html,popup.css,popup.js,messages.js,manifest.json}. Main/ui/traduções/builds receberam identificação 0.9.1 e suporte de QA. Evidências locais em data/companion-0.9.1; resumo/hash em checkpoints/v0.9.1/validation.json. Candidata técnica; aprovação do usuário e testes manuais pendentes acima.
