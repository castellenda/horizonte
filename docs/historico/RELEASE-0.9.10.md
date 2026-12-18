# Horizonte Downloader 0.9.10 — candidata QA

Download e transcrição iniciados pelo Companion agora podem executar simultaneamente. A fila de downloads continua sequencial, e há uma única transcrição ativa por instância, incluindo a iniciada na aba Transcrever. Os workers, identificadores, recibos, progresso, erros e resultados são separados. Nenhum motor de download ou IA foi duplicado.

Esta é uma candidata técnica para avaliação, não uma versão aprovada pelo usuário. A 0.9.9.2 permanece como recuperação e a 0.9.8.5 como instalação estável.

## Usar a candidata

Pasta:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10
```

Abrir pelo arquivo **Abrir Horizonte 0.9.10.cmd**. Não foi criado instalador.

Para preservar a extensão atual, use um perfil separado do Brave. Em `brave://extensions`, ative Modo do desenvolvedor, escolha Carregar sem compactação e selecione:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10\companion\extension
```

O assistente em Configurações também mostra esse caminho e verifica o alvo QA. O host exclusivo `com.horizonte.downloader.qa0910` já está registrado nesta máquina. O mesmo ID de extensão foi preservado: `mngcnjnknimoicjclmkmmkphgekjpepb`. Um perfil separado evita substituir a extensão de recuperação de mesmo ID.

A fila entregue está limpa. O destino inicial QA é `Downloads/Horizonte Downloader QA 0.9.10`, com a subpasta Transcrições; pode ser alterado pelo aplicativo. Os registros dos testes foram arquivados em `qa-state-validation-20261021`; a mídia exportada permanece em `qa-state/exports`. Os projetos arquivados foram conferidos após ajustar somente seus caminhos próprios.

A candidata reutiliza dependências por links NTFS e os ambientes/modelos existentes via `advanced-runtime.json`. Preserve a pasta do projeto. Esse conjunto não é um pacote autossuficiente para outro computador.

## Comportamento implementado

- **Baixar | Transcrever**, com dimensões iguais. O primeiro clique em Transcrever abre opções compactas; somente Iniciar transcrição envia a tarefa.
- Switches independentes para locutores e timecodes. Ambos desligados usam a transcrição simples; qualquer opção ligada usa o pipeline avançado existente, validado para português.
- Idioma, dispositivo, formato e destino vêm dos controles válidos do aplicativo. O Companion não grava alterações silenciosas nessas preferências. O vídeo individual é usado para transcrever, inclusive quando a página contém parâmetros de playlist/Mix.
- O gerenciador aciona o mesmo `TranscriptionPage.start` e seu QProcess. Download usa o QProcess original da janela e a fila FIFO original. Não há espera de transcrição no agendador de downloads.
- Requisições e estados persistem fora do popup. Fechar o popup ou ocultar a janela não cancela os workers. A saída completa continua usando a confirmação e o encerramento existentes.
- Um seletor compacto alterna o card entre download e transcrição. Referências e recibos separados impedem que uma atividade sobrescreva o progresso da outra. Ações normais de download continuam disponíveis durante o processamento de IA.
- Resultado de transcrição: **Copiar transcrição**, **Abrir no Horizonte**, **Abrir pasta**. Resultado de download: **Reproduzir arquivo**, **Abrir pasta**, **Abrir no Horizonte**. A extensão não mostra reprodução/redownload para transcrições.
- Cópia integral do projeto salvo, incluindo revisões, quebras de linha e opções de locutores/timecodes. Usa snapshot imutável temporário, páginas de 6.000 caracteres Unicode e SHA-256. Só informa sucesso depois da gravação real no clipboard.
- Abrir resultado restaura a janela e carrega o projeto pelo ID, sem iniciar inferência. Abrir pasta usa a exportação real verificada, sem aceitar caminhos enviados pelo navegador.

## Arquitetura, recursos e segurança

O protocolo continua **v1**, com os comandos aditivos `transcribe`, `transcript_status`, `transcript_text`, `transcript_open` e `transcript_reveal`. As novas capacidades são `transcription`, `parallel_activities` e `transcript_chunks`. Entrada de transcrição: URL e duas opções booleanas; os demais valores são definidos pelo aplicativo. Resultados usam IDs, cursor e token de cópia; caminhos arbitrários não são aceitos. Quadros permanecem limitados a 65.536 bytes.

O host mantém verificação de identidade do executável e origem autorizada. Consulta de estado não inicia o aplicativo. Transcrever e copiar um resultado podem iniciá-lo oculto; Abrir no Horizonte restaura a janela. Os pedidos de download e transcrição possuem recibos distintos também no armazenamento da extensão.

Foi adicionada somente a permissão `clipboardWrite`, necessária à cópia assíncrona integral. Não foi adicionada leitura de clipboard ou acesso amplo a páginas.

FFmpeg e os motores existentes continuam em processos próprios. Os temporários de transcrição usam UUID e diretório por tarefa; a fila de download mantém seus arquivos e verificações originais. Foram executados processos reais concomitantes, sem colisão de temporários ou cancelamento cruzado. Não foram instalados modelos, dependências ou ambientes, nem foi criado bloqueio global de downloads durante IA. Não se trata de um benchmark de limites máximos de CPU/GPU.

## Arquivos alterados

Produção: `app/companion_transcription.py` adiciona recibos/estados e ações sobre projetos; `app/transcription_view.py` expõe eventos do worker existente e uma entrada externa sem gravar preferências; `app/companion_bridge.py` encaminha os comandos; `companion/protocol.py` e `native_host.py` validam/transportam os novos dados. Os arquivos em `companion/extension/` implementam os controles e a apresentação.

A única alteração em `app/transcription.py` inclui a thumbnail já fornecida pela análise nos metadados; reconhecimento, extração e modelos permanecem iguais. `app/transcription_review.py` descarta botões de locutores vinculados ao projeto anterior ao trocar resultados, corrigindo a abertura de um projeto simples depois de um avançado. Título, Sobre e bandeja identificam 0.9.10.

Suporte: observador QA opt-in, testes, ferramentas de build/registro QA, documentação e checkpoints. A lista completa está em [changed-files.json](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/changed-files.json).

## Testes e evidências

| Verificação | Resultado |
|---|---|
| Transcrição iniciada antes e depois do download | Workers reais distintos, sem interrupção; [Brave](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/brave-workers.json) e [fonte](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/source-parallel-initial.json) |
| Cada operação conclui enquanto a outra continua | Confirmado nas duas ordens |
| Falha de download / falha de transcrição | A outra operação continuou e concluiu |
| Popup fechado/reaberto com as duas tarefas | Mesmos IDs recuperados, workers mantidos |
| Janela oculta e início discreto | Confirmado pelo processo principal, IPC e workers, não apenas pela bandeja |
| Simples PT e três combinações avançadas | Whisper/alinhamento/Community-1 reais com fala PT local de 51,2 segundos; seis projetos concluídos na fonte |
| Idioma avançado conhecido incompatível | Rejeitado antes de criar worker |
| Cópia integral / projeto específico / pasta | Confirmados no Brave e Edge, com resultado original restaurado após os testes |
| Cópia extensa | **280.664 caracteres, 47 partes**, hash do clipboard igual ao texto completo; Edge instrumentado e Brave sem instrumentação |
| Reabrir resultado com aplicativo encerrado | Inicialização oculta para copiar; abertura explícita restaura sem reprocessar |
| Playlists/Mixes | URLs YouTube normalizadas com fila pausada e canceladas sem extração pública; playlist RSS local real concluída |
| Regressão de revisão no EXE | Edição, locutores, exportação, desfazer, busca, intervalos, MCI/velocidades e 16 capturas de janela/idioma aprovados |
| Layout | 36 fixtures nos quatro idiomas, 239–590 px de altura a 380 px; rolagem acessível em janela pequena |
| Preservação | Registros anteriores idênticos e hashes de **49 artefatos anteriores** conferidos |

Suíte Python: 398 execuções; 395 aprovadas, uma ignorada e duas expectativas antigas de versão corrigidas. Os dois módulos afetados passaram nas 11 execuções seguintes. Houve ainda 20 casos JS e sete eventos de navegação simulados. Fixtures de layout/transportes estão identificados separadamente e não são apresentados como testes reais de Native Messaging.

Os testes de integração detectaram e corrigiram antes da entrega: controles de locutores de um projeto anterior e uma importação dinâmica incompatível com o worker MV3 do navegador. A correção MV3 e os textos de fallback foram atualizados como assets externos; os mesmos binários compilados foram mantidos. Tentativas interrompidas por sincronização da automação e reutilização de download verificado foram preservadas como evidência, seguidas por verificações dos resultados existentes, sem repetir a inferência desnecessariamente.

Uma tentativa inicial de cópia extensa expirou sem causa estabelecida. As verificações seguintes passaram no Edge e no Brave sem instrumentação, com hash real do clipboard. Não houve alteração no motor para obter esses resultados.

Relatório consolidado: [validation.json](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/validation.json). A regressão final está em [review-final.json](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/review-final.json). Um fixture histórico específico da 0.9.8.4 não existe mais; seu teste PCM por IDs antigos não foi recriado nem marcado como executado.

## Capturas

Capturas reais da janela principal, apresentadas antes da compilação: [grande](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/main-source-1672.png), [média](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/main-source-1100.png) e [compacta](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/main-source-850.png).

Abaixo, documentos reais do Companion no navegador, conectados ao host e ao EXE compilados. A automação abriu o documento do popup em uma aba de perfil separado; não simula um clique físico no ícone da barra.

![Opções reais do Companion](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/real-options.png)

![Download e transcrição com estados separados](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/real-parallel-download.png)

![Resultado real de transcrição](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/real-transcription-completed.png)

## Limites e pendências

- Chrome não carregou automaticamente a extensão descompactada no perfil de teste. Não foram alteradas proteções do navegador. Comunicação real validada no Brave e Edge.
- Clique físico no popup da barra e concessão de activeTab no perfil pessoal não foram automatizados.
- Não foi feita nova extração pública YouTube nesta rodada; os motores e restrições existentes foram preservados. Os testes reais de mídia usaram servidor HTTP próprio e arquivos locais.
- Avançado continua validado para português. Inglês avançado, tradução, transcrição em lote, nova fila de transcrições e atualizador permanecem fora do escopo.
- Após saída completa/cancelamento, a retomada continua pelo aplicativo. Não há retomada automática no Companion; o recibo antigo pode conservar o estado interrompido mesmo após uma retomada manual. Os projetos e exportações continuam acessíveis pelo Horizonte.

## Build, checkpoint e preservação

Uma compilação do aplicativo e uma do host pequeno, sem novo instalador e sem reconstruir componentes pesados. FileVersion **0.9.10.0**, produto/interface/Companion **0.9.10**. Fonte compilada e assets externos têm hashes separados em [build.json](C:/Users/phcbr/.codex/.chatgpt-projects/g-p-6ad214a114a0819185dfaec94162adb7/4k-downloader-0.7/checkpoints/v0.9.10/build.json).

SHA-256 do EXE: `f496348af4a583033afbab1c65bcf8a4cd0d3c1d46a5fa21be5c70fbbead12ac`.

Base `v0.9.9.2-final` preservada em `v0.9.10-prechange`; checkpoints intermediários `v0.9.10-source-integration` e `v0.9.10-prebuild`. Checkpoint final **v0.9.10-candidate**, branch `feature/0.9.10-companion-transcription`. Não reutilizar 0.9.10 para outra entrega; mudanças futuras exigem nova versão.

Nenhum registro estável ou QA anterior foi substituído; apenas `.qa0910` foi criado nas vistas de usuário dos três navegadores. Manifesto: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10\companion\com.horizonte.downloader.qa0910.json`. Executável do host: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10\companion\HorizonteCompanionHost.exe`. Aplicativo: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10\HorizonteDownloader-0.9.10.exe`.

0.9.9.2 é recuperação; 0.9.8.5 permanece estável. A 0.9.9.1 já é tecnicamente superada, mas nenhuma versão deve ser apagada automaticamente. Qualquer exclusão futura exige autorização do usuário. Não há aprovação humana presumida.
