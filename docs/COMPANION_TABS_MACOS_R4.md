# Horizonte Downloader RC6 macOS r4 — Companion

## Causa comprovada

O Brave carrega a pasta correta source/RC6-macos/companion/extension, ID mngcnjnknimoicjclmkmmkphgekjpepb. Não era uma cópia antiga. O storage continha sourceDraft.manual=true, URL http://127.0.0.1:8876/owned-fixture.mp4 e título 127.0.0.1. O último envio tinha uma referência própria para a mesma origem, já falhada. Nenhum endereço de fixture existe como padrão no produto.

O popup restaurava o título do rascunho como Página atual e retornava antes de atualizá-lo quando havia entrada manual. Além disso, a consulta lastFocusedWindow retornou lista vazia com DevTools focado, conservando uma origem automática antiga. O botão antigo Usar aba atual funcionou no popup real sobre o YouTube: isso foi observado antes da correção e não foi classificado como falha inexistente.

## Correção implementada

- Novo companion/extension/tab-source.js consulta a janela normal do popup; em janela auxiliar usa a última janela normal, seguida de tabs.query com active e windowId. Sem página acessível retorna ausência, nunca outra URL inventada.
- popup.js mostra a página real no cabeçalho independentemente do rascunho manual. URLs automáticas antigas não são restauradas como entrada. URLs manuais persistem até Usar aba atual. O último envio permanece na seção da tarefa. Antes de enviar, a aba é consultada novamente; respostas atrasadas são descartadas. Sem URL utilizável, o campo automático fica vazio e o envio desabilitado. Escolha de playlist permanece ao reabrir a mesma página.
- app/companion_transcription.py usa device=auto no macOS para pedidos do Companion, preservando a seleção da janela. O modo simples prefere MLX com alternativa CPU; locutores/alinhamento continuam CPU. Windows mantém o comportamento anterior.

HTML/CSS, controles, manifest, permissões, service worker, chave/ID, protocolo, modelos, motores de download, MLX e advanced_engine permanecem iguais à r3. Nenhuma dependência instalada. A permissão activeTab existente basta quando o popup é invocado pelo ícone; não foi solicitado acesso amplo ao histórico.

## Validação real

Brave nativo, perfil habitual, popup pelo ícone: captura exata de https://www.youtube.com/watch?v=jNQXAC9IVRw e https://www.youtube.com/@YouTube em duas abas e duas janelas. A URL manual https://example.org/manual-preservado persistiu ao reabrir sobre outra aba, com cabeçalho da página real; Usar aba atual a substituiu explicitamente. Última tarefa continuou independente.

Reinício real por brave://restart: nova guia com campo vazio e envio desabilitado; YouTube com URL correta e host Conectado. Revisão final recarregada e captura conferida novamente.

Download pelo popup: tarefa 26d9fdf64d6849259a53e1a391ca50bb, URL YouTube recebida e estado completed; MP4 real 240p, 533.931 bytes no destino configurado. Conexão do host e recebimento/conclusão da tarefa verificados separadamente.

Transcrições pelo popup antes/depois do reinício: de28753941fd4aa8a2a86d96341a2056 e bceed6177f7844d592ed52fd1bdce94b, device solicitado auto, estado completed, TXT e SRT existentes. Log real do Horizonte: Processamento: mlx / float16. Idioma inglês detectado no vídeo de 19 segundos. Evidências e hashes: logs/RC6_R4_BRAVE_VALIDATION.json.

Teste adicional português com áudio próprio, handler Companion original e QProcess real em dados isolados: janela selecionada CPU, pedido auto, motor mlx, 2,55 s; janela selecionada MLX, pedido auto com locutores e alinhamento, motor cpu, 42,37 s, TXT/SRT/JSON. Ambas as seleções da janela preservadas. Logs de eventos e recibos: logs/rc6-r4-companion-real/results.json. Esse teste cobre o handler/motores; Native Messaging foi coberto separadamente pelo Brave. Servidor efêmero encerrado; sua URL não foi inserida no perfil da extensão.

31 testes automatizados passaram: 8 captura/rascunho, 6 protocolo, 6 fila e 11 transcrição. No ambiente temporário padrão, uma comparação textual /var versus /private/var falhou; reproduzida na r3 sem modificações. Os mesmos seis testes passaram com TMPDIR=/private/tmp, sem alterar o motor nem os testes antigos da fila. Relatórios: logs/RC6_R4_UNIT_TESTS_FINAL.json e logs/RC6_R4_QUEUE_BASELINE.json.

A transcrição aberta pelo usuário antes de reiniciar o Horizonte foi salva pela interface, com confirmação Resultado salvo com as revisões. Histórico não foi apagado. Os envios de teste permanecem identificáveis. Chrome/Edge/Windows físico não foram testados nesta revisão. Sem .app/.dmg.

## Atualizar no Brave

A cópia correta já está recarregada neste Mac. Para atualizar novamente: abrir brave://extensions, localizar Horizonte Downloader Companion com ID mngcnjnknimoicjclmkmmkphgekjpepb e clicar Recarregar nesse cartão. Fechar o popup antigo, selecionar a página e abrir pelo ícone da barra. Não remover/reinstalar nem carregar outra pasta. Abrir popup.html diretamente como aba não concede activeTab para outra página. Um endereço manual desejado permanece preservado; Usar aba atual muda para a página do navegador.

## Backups e checkpoint

Base r3: 3370cf4f6beb220509d446025e5dde56f2975707. Backup antes de editar: backups-rotativos/20261028T031255Z-3370cf4f, 58.706 entradas, restauração PASS. Snapshot SHA-256 13fb2098b255bbf39c353c4c72bffceb1426b43298df71e61e461cc32b8f53e3. Após checkpoint e validação, a rotação preserva esse r3 e remove somente o r2 rotativo validado. ZIP original Windows fora da rotação. Tag incremental macos-rc6-r4-20261028; commit e rotação no relatório final.

## Referências das APIs

https://developer.chrome.com/docs/extensions/reference/api/tabs — consulta e concessão activeTab; https://developer.chrome.com/docs/extensions/reference/api/windows — seleção de janela normal.
