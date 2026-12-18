# Horizonte Downloader 0.9.10.3 — candidata de teste

As cinco correções foram implementadas. Esta é uma candidata técnica para avaliação, sem aprovação humana nem substituição da instalação estável.

## Pasta correta para usar

Executável final:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10.3-final\HorizonteDownloader-0.9.10.3.exe
```

Abra também pelo arquivo **Abrir Horizonte 0.9.10.3.cmd** na mesma pasta. No Brave, selecione **Carregar sem compactação** e informe:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10.3-final\companion\extension
```

Confirme **0.9.10.3** no gerenciador de extensões. Recarregar uma extensão vinculada a uma pasta anterior continua carregando aquela pasta. O ID permanece mngcnjnknimoicjclmkmmkphgekjpepb; versões com o mesmo ID precisam de perfis separados para coexistir. O assistente do executável final aponta para sua própria pasta.

Use a pasta com sufixo **-final**. A pasta dist/HorizonteDownloader-0.9.10.3 contém a compilação de validação preservada, que revelou a regressão da seleção manual; não é a entrega final.

## Causas e correções

| Componente | Causa investigada | Resultado |
|---|---|---|
| Rolagem | Mix acrescentava controles, aviso extenso e ações empilhadas ao conteúdo que já se aproximava do limite de 600 CSS px. Títulos longos aumentavam a altura. | Quantidade e formato compartilham uma linha no Mix; ações secundárias compartilham uma linha em coleções; aviso secundário abre detalhes e mensagens de aceite duplicadas cedem lugar ao card real. Largura de 380 px, fontes e botões preservados. Sem esconder o conteúdo por overflow global. |
| Áudio | A escolha automática seguia a preferência do extrator sem aplicar uma política explícita de faixa original. Isso foi reproduzido com metadados controlados; a causa do vídeo público específico não foi confirmada. | Preferência explícita de áudio, quando fornecida, precede a original identificável. Português de Portugal e brasileiro permanecem distintos. Qualidades da faixa correta são mantidas. A lista manual conserva faixas alternativas e uma escolha manual explícita continua valendo. |
| Idioma | O fluxo anterior aceitava o idioma da primeira transcrição de bloco, que podia começar sem diálogo. | Até cinco regiões limitadas são examinadas com o Whisper/VAD existentes. Exige fala e consistência; silêncio e evidência inconclusiva produzem mensagem clara. Idioma manual e checkpoint salvo são respeitados. O avançado continua restrito a português e não cai silenciosamente no simples. |
| Locutor | A atualização reconstruía o documento, reposicionava o cursor e podia agrupar a fala com a vizinha após a mudança de identificação. | Clique aplica imediatamente; botão de confirmação removido. IDs, documento original, timestamps e limites são preservados. Segmentos atribuídos não são reagrupados. Seleção, destaque e âncora de leitura são restaurados considerando que a rolagem do editor é medida em linhas. Pode trocar novamente, salvar, reabrir e desfazer. |
| Formatos | O select nativo não seguia os estados visuais do Companion. | Dropdown escuro sobreposto, ícones de vídeo/áudio, sigla, confirmação e verde-menta. Quatro formatos, clique, teclado, Escape, clique fora e retorno do foco. A lógica de conversão existente é reutilizada. |

Quando os metadados não identificam uma original confiável, o fallback conserva a escolha do extrator. Isso **não garante** a mesma faixa que o navegador está reproduzindo. O idioma de reconhecimento manual também não deve ser confundido com escolha de faixa de áudio. Não foi criada uma nova tela de preferências.

Diagnósticos separam idioma solicitado para reconhecimento, idioma detectado, campo de idioma da mídia e IDs/idiomas das faixas efetivamente selecionadas. Os registros novos não incluem cookies ou tokens. Metadados devolvidos pelo extrator podem refletir sua normalização ou seleção preliminar; o arquivo final é a evidência efetiva. Uma retomada conserva o idioma já salvo; uma nova tarefa permite reavaliar a detecção inicial.

## Evidências dos testes

- **Locutores:** mesma âncora vertical de 513 px antes e após três trocas; seleção e limites de grupos preservados; salvamento, reabertura, desfazer e sobreposição aprovados. Fixture em widgets Qt reais, sem IA nova.
- **Idioma:** Whisper/VAD reais reconheceram português desde o início e após 55 s de introdução instrumental sintetizada ou silêncio; distinguiram inglês e recusaram silêncio sem fala. Evidência conflitante foi recusada pelo teste de consenso. Amostras de fala sintetizadas, não o vídeo de The Last of Us.
- **Restrição avançada:** worker real recusou inglês e áudio inconclusivo sem gerar transcrição simples de substituição; escolha manual em português concluiu.
- **Faixas:** HTTP, yt-dlp, FFmpeg e verificação de PCM reais com metadados controlados. Original de 440 Hz permaneceu nos quatro formatos; preferência pt-PT produziu 660 Hz; pt-BR explícito na extração para transcrição produziu 880 Hz. Cada execução final usou nomes novos. A seleção manual alternativa tem regressão específica.
- **Coleções:** enumeração de Mix controlada com limites 10/20, um item indisponível e 9/19 transferências M4A reais concluídas pela fila sequencial existente. Transporte de limites 10/20/50/100 e playlist RSS local aprovados no Companion.
- **Interface:** 72 combinações de estado, contexto, título e idioma; maior altura de conteúdo 593 CSS px. Popup nativo ativo no Brave/Edge com título longo: vídeo 539, playlist 563, Mix 575 e transcrição 553 px. Pode haver arredondamento de 1 px no documento sob escala de 150% do Windows; não houve barra visível ou corte de ações nas capturas.
- **Menu nativo:** abertura, limites do overlay, teclado e foco aprovados no Brave e Edge; Escape e clique fora também aprovados no teste de DOM em navegador. Capturas nativas reais abaixo.
- **Concorrência:** a compilação de validação executou ASR, alinhamento e diarização reais com downloads nos dois sentidos de início; workers com PIDs diferentes, progressos separados, fechamento/reabertura do popup, execução oculta e falhas independentes. Cópia Unicode de 280.664 caracteres conferiu por SHA-256 e o projeto original do teste foi restaurado.
- **Executável final:** novos downloads MP4/MKV/MP3/M4A pelo menu, todos disponíveis em suas tarefas; restauração dos projetos salvos, cópia completa, início discreto com app encerrado, janela oculta e restrição de idioma aprovados. Resultados de IA foram reutilizados porque os workers de IA não mudaram com a correção final da seleção manual. Player nativo, velocidades, waveform, seleção, exportação e desfazer passaram novamente na compilação final.
- **Fila limpa:** depois do arquivamento, host compilado respondeu CONNECTED por IPC real com janela oculta, fila e histórico vazios. O aplicativo foi encerrado ao terminar.
- **Regressão:** 428 execuções de casos Python: 426 passaram, 1 pulado e 1 falha visual histórica do centro do anel (1,5 px versus tolerância de 1 px), já reproduzida no baseline. Dois testes sensíveis a estilo/foco passaram na repetição isolada. Contratos JavaScript: 23; eventos de fonte: 7.

## Capturas

- [Mix no popup nativo final](data/companion-09103/brave-native-release/native-mix.png).
- [Dropdown aberto no popup nativo final](data/companion-09103/brave-native-release/native-format-menu.png).
- [Editor antes da atribuição, fixture Qt](data/companion-09103/speaker/before.png) e [após Locutor 2, mesma posição](data/companion-09103/speaker/speaker_02.png).
- [Revisão na compilação final](data/companion-09103/final-frozen-review/ux0983-pt_BR-1672-review.png).

Os caminhos acima são relativos à raiz do projeto; as evidências completas estão em data/companion-09103. Fixtures de composição não foram apresentadas como downloads públicos. Os popups nativos foram abertos por API com emulação de página ativa, sem simular o clique físico na barra.

## Preservação, arquivos e checkpoint

Host exclusivo **com.horizonte.downloader.qa091003**, registrado para o executável na pasta final. Os 36 registros/vistas de produção e QA anteriores foram comparados antes/depois e permaneceram iguais. A 0.9.10.2 mantém o SHA-256 ab1063fe1bce89ef0ea4b7c64513b2c959ad82611ec20a09bd440fd7cc7e480e. Sem instalador novo, modelos novos ou ambientes duplicados.

Foram necessárias duas compilações do aplicativo: a de validação e a final que corrigiu a remoção das alternativas manuais encontrada na auditoria. Ambas foram preservadas. O host foi compilado uma vez. Nenhuma alteração de código de produção ocorreu após a compilação final; seus fingerprints foram conferidos.

SHA-256 final: **1cc9fe01ce1455f820aec4bea5cd8e7bdd35dd2cc28c18639ddf08cbc1a61486**.

Arquivos principais: app/speaker_assignment.py e transcription_project.py; audio_tracks.py, catalog.py, worker.py, queue_view.py e encaminhamentos de preferências; speech_language.py, transcription.py, advanced_engine.py e o backend existente; popup.html/css/js, format-picker.js e messages.js; traduções, versões e ferramentas de build/registro/teste. Lista completa em checkpoints/v0.9.10.3/changed-files.json.

Branch **fix/0.9.10.3-stability**. Segurança **v0.9.10.3-prechange**, código validado em a5723be, revisão final **v0.9.10.3-final-prebuild** / 87d525f e entrega **v0.9.10.3-candidate**. Não reutilizar este número em outra entrega.

Fila entregue limpa; registros/projetos de testes preservados em **qa-state-validation-20261021-final** dentro da pasta final. Exportações novas continuam em qa-state/exports; exportações da primeira validação continuam na pasta original. Projetos arquivados e originais imutáveis foram conferidos. Destinos iniciais: Downloads/Horizonte Downloader QA 0.9.10.3 e subpasta Transcrições. Preserve o workspace indicado em advanced-runtime.json, que contém os ambientes/modelos existentes.

## Pendências e limites

O vídeo específico de The Last of Us e a seleção pública de múltiplas faixas no YouTube não foram reproduzidos. Não se atribui a causa desse caso apenas ao título PT-BR nem se declara teste público concluído. Chrome, clique físico na barra e ações externas de player/Explorer nesta rodada ficam pendentes; abertura do projeto e cópia foram testadas.

Um teste com a mesma mídia genérica/mesmo identificador em vários formatos expôs reutilização de basename: remux para MKV pode consumir o MP4 intermediário com aquele nome. A entrega dos quatro formatos foi validada com IDs distintos, confirmando todos os resultados acessíveis. Essa limitação de colisão do motor existente foi documentada, sem ampliar esta atualização para refatorar o mecanismo de nomes.

Títulos excepcionalmente extensos, erros longos, telas menores e zoom alto ainda podem exigir rolagem natural; conteúdo essencial permanece acessível. A auditoria histórica global continua parcial: o relatório anterior registrava seis referências ausentes; o inventário atual encontrou 47 (5 da 0.9.8.5, 20 da 0.9.9.1, 1 da 0.9.9 e 21 da 0.9.9.2). Não foi estabelecido o momento nem a causa da diferença. Esta atualização não emitiu comandos de exclusão ou movimentação dessas pastas. Todos os hashes esperados foram preservados, sem ocultar as ausências. Isso não demonstra ausência das instalações separadas em Programs. A falha histórica do anel também permanece documentada, sem modificar uma área fora do escopo.

Consulte checkpoints/v0.9.10.3/validation.json, build.json, registration-final-applied.json, delivery-state.json e artifact-audit.json. As novas propostas de layout da aba Baixar permanecem fora desta versão.
