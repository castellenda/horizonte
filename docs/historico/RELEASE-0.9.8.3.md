# Horizonte Downloader 0.9.8.3

Candidata pontual sobre `37d9152` / `v0.9.8.2-candidate`. Uma compilação incremental de código; nenhum instalador.

## Ajustes entregues

- Os três checkboxes de Locutores e timecodes foram substituídos por switches compactos: texto à esquerda, interruptor à direita, verde-menta ativo, cinza/azul desativado e círculo branco. Mesmos valores, sinais e opções do job/retomada; teclado e habilitação dos campos dependentes preservados.
- Barra do player reage a clique e arraste. Durante o arraste, relógio e waveform mostram a posição escolhida; o áudio pausa temporariamente, e o seek real é confirmado uma vez ao soltar. Retoma se já estava tocando e permanece parado se estava pausado. Cliques fora dos limites são limitados à mídia disponível no modo atual: seleção, contexto ou contínuo. Horários são absolutos, com offset do áudio correto. Avanço normal usa o relógio MCI real.
- Botão Pausar agora usa duas barras vetoriais; estados parado/pausado usam Play. Parar conserva o vermelho; os botões têm largura e altura equivalentes, com rótulo menor semanticamente equivalente quando necessário em painel estreito.
- Tempo decorrido/Tempo estimado aproximados do status, espaçamento 4px e fonte 12px, preservando cálculos, anel 72px e barras. Selecionar fala removido da interface; segmentos internos continuam disponíveis para a lógica existente.
- Fala selecionada mostra o timecode completo em azul-claro itálico, identificação colorida e texto. Fundo e borda permanecem neutros, inclusive ao focar o editor. O destaque de seleção continua somente no texto central.
- Definir locutor usa participantes reais, seus nomes e cores. Clicar num nome prepara a escolha; só Aplicar correção de locutor grava a atribuição. Usa a camada `edits.assignments` por IDs das falas selecionadas, mantém timestamps, texto, candidatos e sobreposição originais, marca revisão pendente e permite salvar/reabrir/exportar/desfazer. Manter indefinido disponível. Nenhuma IA é repetida.
- Participantes detectados continuam em campos pequenos e editáveis: 1 inteiro, 2 lado a lado, 3 em 2+1, 4 em 2×2. Só a largura reduzida empilha; mais participantes continuam acessíveis por rolagem.

Não houve mudança de esquema: resultados anteriores continuam compatíveis e a lógica interna das uniões antigas foi preservada. Pesquisa, copiar, exportar, navegação, logo e barra lateral mantidos.

**Limite explícito:** atribuições são por fala/segmento original. Uma seleção parcial de palavras continua editável, mas não pode mudar silenciosamente o locutor do restante da fala; nesse caso o painel orienta usar Timecode completo antes da atribuição. Tempos sem alinhamento confiável não são inventados.

## Arquivos modificados

Produção: `app/switch.py`, `app/review_timeline.py`, `app/speaker_assignment.py` (novos); `app/advanced_controls.py`, `app/review_player.py`, `app/transcription_review.py`, `app/transcription_layout.py`, `app/visuals.py`, `app/interface.py`, `app/ui.py`; `translations/review.tsv` e catálogos `.ts/.qm` de inglês, espanhol e alemão.

QA: `app/review_check_0983.py`, `tests/test_review_0983.py`, `tools/visual_check_0983.py` (novos); `app/review_check_096.py`, `app/review_check_0982.py`, `tests/test_review_0981.py`, `tests/test_ui_v02.py`, `tests/test_installer_093.py`. Também documentação, manifesto de build, CHECKPOINT e `checkpoints/v0.9.8.3`.

## Testes executados

- Suíte: **346 casos, 345 aprovados e um ignorado** por compatibilidade antiga. Logs em `data/review-0983/unit-final.log`.
- Após os últimos ajustes de disposição, **69 testes de revisão aprovados**; os 11 específicos passaram novamente antes da compilação. Switches por teclado, estados/valores, barra clicável e arrastável, prévia antes de soltar, uma confirmação por gesto, clamping, Pause, seleção livre e integral, nomes/IDs, confirmação explícita, apenas a fala selecionada, outra fala indefinida intocada, sobreposição, nomes renomeados, salvar/reabrir, quatro exportações e desfazer.
- **EXE real, sem remendo:** todos os flags de revisão `ux097/ux0981/ux0982/ux0983` aprovados. Clique em vários pontos, drag em pausa e reprodução, início/fim, contexto 0/2s e contínuo, waveform e relógio real. Um seek a 7.215ms foi observado em 7.279ms após espera de 100ms; pausa verificada estável em menos de 5ms de variação. Comparação PCM exata, limites e offset 300s preservados. Podcast existente e seleção parcial real 103.711–108.909 também conferidos. Ver `data/review-0983/frozen/validation.json`.
- **Fluxos reais no EXE:** URL simples 5,172s; URL avançada 21,297s; arquivo simples 3,063s; arquivo avançado 19,500s; cancelar/retomar 22,765s com cache ASR preservado. Whisper Turbo, alinhamento e Community-1 existentes; mídia HTTP somente em 127.0.0.1. Download normal de 1.638.486 bytes e falha de dependência controlada com estados corretos aprovados. Ver `data/review-0983/flows/validation.json`.
- Quatro idiomas × três janelas em fonte, escalas Qt 100/125/150%; revisão nativa também percorreu quatro idiomas × quatro janelas existentes, além da matriz específica de três tamanhos. Resultado atual da 0.9.8.2 aberto somente para leitura, hash preservado. Nenhuma requisição pública nova.
- Corrigida antes da compilação a expectativa fixa de ocorrências de café no diagnóstico da 0.9.8.2. O diagnóstico agora passou dentro do EXE, sem helper externo ou nova compilação.

Pendentes: sua aprovação visual e perceptiva, monitores/DPI físicos e ensaio em Windows limpo. Não houve instalador nem testes de provedores públicos nesta etapa. As escalas são emulação Qt.

## Capturas reais

Capturas Qt da fonte usando o resultado existente, apresentadas antes da compilação:

- [Grande](data/review-0983/prebuild-final/pt_BR-1672-review.png), [média](data/review-0983/prebuild-final/pt_BR-1100-review.png), [compacta](data/review-0983/prebuild-final/pt_BR-850-review.png).
- [Switches na aba compacta](data/review-0983/prebuild-final/pt_BR-850-settings.png).

Do executável real, com fixtures locais identificadas de QA:

- [Pause vetorial durante reprodução real e timing compacto](data/review-0983/frozen/player-playing-pause.png).
- [Atribuição de locutor e timecode](data/review-0983/frozen/ux0983-pt_BR-1672-review.png), [revisão compacta](data/review-0983/frozen/ux0983-pt_BR-850-review.png).
- [Seleção parcial no resultado real](data/review-0983/frozen/real-partial-alignment.png).
- [Processamento de transcrição real](data/review-0983/flows/processing-transcription.png).

## Candidata, checkpoint e preservação

Pasta:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.8.3
```

Abra **Abrir Horizonte 0.9.8.3.cmd**. Executável:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.8.3\HorizonteDownloader-0.9.8.3.exe
```

FileVersion, ProductVersion, janela e interface: **0.9.8.3**.
SHA-256: `17f1522200f38096989d9468049b7300d8261c0889df5d255bc9ec54f5ae4d95`.

Checkpoint final `v0.9.8.3-final` (candidata original preservada em `v0.9.8.3-candidate`), branch `fix/0.9.8.3`; base preservada em `v0.9.8.3-prechange`, fonte em `v0.9.8.3-source-review`. Uma única compilação, reutilizando 2.009 arquivos imutáveis por links NTFS e catálogos independentes. Nenhuma versão anterior foi sobrescrita ou excluída; EXE 0.9.8.2 conferido por SHA-256. Modelos e ambientes existentes preservados, sem reinstalação/duplicação. A amostra antiga da 0.9.6 já não estava disponível para leitura nesta tarefa; foi usada a amostra equivalente atual da 0.9.8.2, sem restauração ou exclusão de dados. Ausências históricas do manifesto continuam documentadas.

Companion, Native Messaging, histórico e motor de downloads sem mudanças. Sem execução em segundo plano, atualizador ou nova aba do Companion. Candidata usa os ambientes desta máquina via `advanced-runtime.json` e dados separados em `candidate-state`; não é instalador portátil para terceiros.

Nota do inventário: a conferência final encontrou 13 referências ausentes nas pastas históricas `dist/HorizonteDownloader-0.9.5-url-fix`, `dist/HorizonteDownloader-0.9.5-transcription-review` e `dist/HorizonteDownloader-0.9.6`. Os hashes originais foram mantidos em `unavailable_historical_artifacts`. Nenhuma operação desta tarefa excluiu essas pastas ou arquivos, nem os recriou. Tags antigas imutáveis; a 0.9.8.2 e a candidata 0.9.8.3 conferidas não mudaram. O checkpoint final registra o inventário atualizado.
