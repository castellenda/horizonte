# Horizonte Downloader 0.9.10.2 — candidata de teste

A aba Baixar agora apresenta contexto de vídeo, playlist ou Mix; formato MP4/MKV/MP3/M4A e uma ação de execução contextual. Baixar/Transcrever ficam imediatamente abaixo do cabeçalho como navegação com indicador discreto verde-menta. A tela Transcrever, os resultados e os workers existentes foram preservados. Esta é uma candidata técnica para avaliação, sem aprovação humana.

## Abrir e carregar o Companion

Pasta da candidata:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10.2
```

Abrir pelo arquivo **Abrir Horizonte 0.9.10.2.cmd**. No Brave, Carregar sem compactação deve selecionar:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10.2\companion\extension
```

Recarregar uma extensão ainda vinculada à pasta antiga mantém aquela versão. O ID mngcnjnknimoicjclmkmmkphgekjpepb permanece igual; use um perfil separado para manter outra versão de mesmo ID disponível. O assistente da candidata mostra a pasta correspondente ao novo executável.

Host QA próprio: **com.horizonte.downloader.qa091002**. Apenas esse nome novo foi registrado em seis chaves/vistas. Produção, .qa, .qa0992, .qa0910 e .qa091001 foram comparados antes/depois e preservados. Não há instalador novo, reinstalação de modelos ou duplicação dos ambientes. Dependências imutáveis reutilizadas; advanced-runtime.json aponta aos modelos/ambientes já existentes. Preserve a pasta do projeto.

## Alterações e causas

**URL:** a fonte manual e sua flag de edição existiam apenas na memória do popup, descartada ao fechá-lo. A consulta da aba também limpava a seleção quando os metadados ficavam indisponíveis durante mudanças de foco. Agora sourceDraft persiste URL selecionada, modo manual, título/contexto e limite; downloadFormat persiste a preferência. URL da aba consultada, rascunho selecionado e referências das tarefas são separados. Fonte manual só é substituída por edição explícita ou Usar aba atual. Página temporariamente indisponível não apaga a seleção. Os resultados continuam ligados aos respectivos IDs, mesmo quando a página muda.

**Faixa clara inferior:** o CSS anterior deixava a raiz transparente e os controles/scrollbars nativos sem tema escuro. Isso permitia uma área clara durante ajustes de altura. A correção pinta a raiz e define color-scheme dark. Esta identificação é uma inferência do CSS e do comportamento de redimensionamento; as capturas antigas não permitem provar o frame transitório original. Nas medições novas, não houve overflow horizontal; não foi aplicado overflow:hidden global. Oito capturas de popup nativo no Brave/Edge tiveram zero pixels brancos nas duas linhas inferiores, incluindo a troca entre as telas.

**Contexto conservador:** apenas hosts exatos do YouTube/YouTu.be e rotas compatíveis são tratados como coleções. Vídeo exige ID de 11 caracteres. Playlists tradicionais usam identificadores reconhecíveis PL/UU/LL/FL/UL/OLAK5uy_; Mix usa RDMM ou identificador RD válido junto a um vídeo. start_radio=1 isolado não cria Mix e não reclassifica PL. Identificação inconclusiva preserva o vídeo atual; não inventa lista nem executa download para descobrir o contexto. Não foram adicionadas permissões de leitura ampla ou scraping da página.

**Formato:** o seletor web envia format e download_type; Mix envia também mix_limit. Background, validação do protocolo v1, Native Messaging/IPC e ponte da GUI transportam esses campos até a cópia da política por tarefa. Escolher outro formato não muda tarefas anteriores nem os controles principais do app. MP4/MKV e MP3/M4A utilizam o planejador, remux/extração/conversão e FFmpeg existentes. Áudio não mostra resolução de vídeo. Não há promessa de recodificação sem perdas.

**Mix:** máximo 10/20/50/100, com 20 inicial. O limite chega ao extrator existente (playlistend/playlist_items) e também limita o consumo do iterador lazy. Repetição de identidade encerra a enumeração para evitar ciclos. Lista vazia, erro ou retorno sem lista não são convertidos em sucesso fictício. Itens privados/indisponíveis mantêm sua informação e são excluídos da transferência pela fila de playlist já existente. Erros de itens continuam usando o tratamento e os manifests originais. A quantidade é um máximo de itens enumeráveis, sem garantia de disponibilidade.

## Validação e evidências

| Verificação | Resultado |
|---|---|
| Interface em quatro idiomas | 24 estados de layout + contextos vídeo/playlist/Mix; topo da navegação invariável, largura 380 CSS px |
| Transporte JS | 23 casos aprovados, incluindo formato, limites e recibo novo ao mudar formato |
| Eventos de fonte | 7 casos aprovados: SPA, aba, edição manual, Usar aba atual e metadados temporariamente indisponíveis |
| Quatro formatos reais | MP4/MKV com vídeo+áudio; MP3/M4A somente áudio; extensão, faixas e verificação conferidas por FFprobe |
| Percurso compilado completo | Popup → background → host → IPC → política da tarefa → worker/FFmpeg → arquivo/histórico, no Brave |
| Mix controlado 10/20 | Enumerou no máximo 10/20; um item indisponível em cada lista; 9/19 arquivos M4A reais verificados pela fila existente |
| Mix 50/100 | Extrator/iterador limitados em testes controlados e limites transportados até a tarefa persistida, sem downloads públicos em massa |
| Playlist e recuperação | Playlist RSS finita concluiu; políticas/escopos preservados; falhas/itens indisponíveis/estado cobertos pelas regressões da fila existente |
| URL persistida | URL manual e formato sobreviveram ao fechamento/reabertura do documento real do popup em outro contexto |
| Transcrição e simultaneidade | Simples e avançada PT reais, workers distintos, ambas as ordens e conclusões, popup fechado/reaberto, janela oculta e falhas isoladas passaram |
| Resultado | Reprodução, pasta e abertura do download; cópia integral, projeto correto e pasta da transcrição, sem nova inferência |
| Popup nativo Brave e Edge | Aberto programaticamente por API; quatro contextos, navegação na mesma posição, sem excesso horizontal ou faixa branca |
| Suíte Python ampla | 414 execuções: 412 aprovadas, 1 skip, 1 falha visual histórica do anel, reproduzida identicamente na 0.9.10.1 |

A primeira execução isolada de alguns testes Qt apresentou diferenças de estilo e falhas no descarte do clipboard fora de tela; a repetição com backend Windows e estilo Fusion de produção passou nesses casos. Dois testes tinham expectativas literais de versão 0.9.10; foram atualizados para conferir coerência com o manifesto e passaram. O teste restante mede 1,5 px de desvio no anel contra tolerância de 1 px; o mesmo teste falha da mesma forma no checkpoint anterior. Nenhum ajuste no anel/player foi feito nesta atualização.

Os quatro formatos foram exercitados com HLS local que declara codecs reais. Um HTTP MP4 bruto sem metadados de áudio foi recusado pelo planejador existente para extração de áudio; não alteramos o motor para inventar uma faixa ausente do catálogo. Nenhuma chamada repetitiva ao YouTube foi usada. A enumeração de Mix foi controlada, com transferências locais reais; não equivale à validação de disponibilidade de um Mix público.

## Capturas reais

Os formulários abaixo foram capturados em popup nativo conectado, com URLs de contexto inseridas manualmente e resultados reais de mídia local. Os vídeos públicos identificados por URLs sintéticas não foram baixados.

- [Vídeo isolado](checkpoints/v0.9.10.2/native-video.png).
- [Playlist](checkpoints/v0.9.10.2/native-playlist.png).
- [Mix](checkpoints/v0.9.10.2/native-mix.png).
- [Transcrever preservado](checkpoints/v0.9.10.2/native-transcription.png).
- [Concorrência: download](checkpoints/v0.9.10.2/parallel-download.png) e [transcrição](checkpoints/v0.9.10.2/parallel-transcription.png).

Documentos: [integração real](checkpoints/v0.9.10.2/brave-real.json), [formatos/Mixes controlados](checkpoints/v0.9.10.2/formats-and-controlled-mixes.json), [popup Brave](checkpoints/v0.9.10.2/native-brave.json), [popup Edge](checkpoints/v0.9.10.2/native-edge.json), [suíte Python](checkpoints/v0.9.10.2/unit-summary.json), [comparação do anel com baseline](checkpoints/v0.9.10.2/baseline-ring.log), [registro preservado](checkpoints/v0.9.10.2/registration-applied.json).

## Dimensões e pendências

Conteúdo continua com 380 CSS px. Medidas nativas: vídeo 520 px de altura, playlist 575, transcrição 533. Mix com formulário expandido e resultado precisou de 635 px; o navegador limita a janela a 600 e acrescenta rolagem vertical escura (15 px). Conteúdo permanece acessível; a largura interna não foi achatada e não há barra horizontal. Não foi escondido conteúdo para forçar ausência de rolagem.

Pendente Chrome: não carregou automaticamente a extensão sem compactação no perfil isolado; não foi considerado aprovado. Abertura nativa usou API, portanto clique físico na barra/activeTab e clique em outro aplicativo de outro monitor não foram automatizados. A reabertura e persistência do popup foram testadas; validação humana nesses gestos permanece. Extração pública nova de YouTube/Mix não foi repetida. A limitação anterior de recibo interrompido após retomada manual permanece na documentação 0.9.10.

## Artefatos, arquivos e checkpoint

Uma compilação do app e uma do host. SHA-256 do EXE: **ab1063fe1bce89ef0ea4b7c64513b2c959ad82611ec20a09bd440fd7cc7e480e**. Fontes do manifesto compilado foram conferidas após os testes; nenhuma alteração posterior de código de produção. A 0.9.10.1 e a nova candidata passaram na conferência de hashes; nenhum pacote anterior foi sobrescrito por esta atualização.

Alterados: popup.html/css/js, source.js, messages.js e background.js; campos aditivos em companion/protocol.py; política na app/companion_bridge.py; encaminhamento na queue_view.py; limite em worker.py/playlists.py; preservação de limite no retry e apresentação de áudio em companion_tasks.py. Identificação nova nos arquivos de versão da GUI/host/extensão. Suporte: scripts de build/registro QA, testes e documentação. [Lista completa](checkpoints/v0.9.10.2/changed-files.json).

Checkpoints: v0.9.10.2-prechange, v0.9.10.2-context-source, v0.9.10.2-prebuild v0.9.10.2-candidate e auditoria final v0.9.10.2-audited-candidate. Não reutilizar esse número em outra entrega.

Fila entregue limpa. Registros/projetos de teste arquivados em qa-state-validation-20261021; exportações retidas em qa-state/exports. Destinos iniciais: Downloads/Horizonte Downloader QA 0.9.10.2 e subpasta Transcrições. Não foi alterado o perfil pessoal do Brave.

## Observação da auditoria histórica

A verificação global encontrou seis referências antigas ausentes: cinco arquivos da pasta portátil dist/HorizonteDownloader-0.9.8.5 (launcher, advanced-runtime.json, checksum, LEIA-ME e EXE) e o EXE portátil dist/HorizonteDownloader-0.9.9. A causa e o momento da ausência não foram estabelecidos. Esta atualização não executou exclusão ou sobrescrita dessas versões. Os hashes esperados continuam no checkpoint, sem ocultar a pendência. Isso não demonstra que uma instalação separada em Programs esteja ausente.

A 0.9.10.1 preservada e todos os artefatos atuais foram verificados separadamente. As fontes do checkpoint também foram conferidas. Portanto, a candidata tem seus arquivos verificados, mas a auditoria de todo o histórico permanece parcial. Ver artifact-audit.json e historical-artifact-check.json em checkpoints/v0.9.10.2.
