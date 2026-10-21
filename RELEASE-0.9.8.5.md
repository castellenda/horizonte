# Horizonte Downloader 0.9.8.5 — candidata de teste

Atualização incremental sobre `37e4bb7` / `v0.9.8.4-final`, preservada em `v0.9.8.5-prechange`. Branch `fix/0.9.8.5`. Uma candidata, sem instalador ou nova inferência.

## Alterações

- Parar foi substituído pelo seletor compacto **1× / 1,5× / 2×**, no mesmo lugar e com a mesma altura. Menu dark com seleção verde-menta. Interrupção/descarregamento internos continuam disponíveis.
- Ouvir trecho alterna para Pausar com duas barras vetoriais e para Continuar após pausar. Pausa guarda a posição nativa exata, inclusive nas velocidades aceleradas. Velocidade mantida ao selecionar outro trecho durante a sessão, padrão inicial 1×.
- Sem contexto e Contexto +2s têm fonte/peso/altura coerentes com Ouvir trecho e larguras iguais entre si. A lógica de contexto não mudou.
- Waveform original, relógio, clique/arraste, seleção de palavras, intervalo completo, contexto e reprodução contínua usam tempos da mídia original. Velocidade nunca altera projeto, IDs, alinhamento ou timestamps.
- Novos rótulos traduzidos em português, inglês, espanhol e alemão. O separador decimal acompanha o idioma mesmo sem redimensionar a janela.

## Compatibilidade do áudio

O MCI waveaudio existente rejeitou o comando direto de velocidade no teste nativo. A [documentação da Microsoft](https://learn.microsoft.com/en-us/windows/win32/multimedia/adjusting-speed--volume--and-zoom) descreve essa limitação. QtMultimedia não faz parte do runtime atual; não foi adicionado.

O FFmpeg já incluído gera variantes temporárias do trecho com `atempo`, mantendo tonalidade. O [filtro oficial usa WSOLA](https://www.ffmpeg.org/doxygen/7.1/af__atempo_8c.html). O áudio acelerado é tocado pelo mesmo dispositivo MCI. O relógio nativo da variante é convertido para o intervalo original pela duração PCM efetiva; não existe avanço simulado por temporizador.

O primeiro uso de uma velocidade prepara uma variante local e pode causar uma breve pausa. A posição é preservada, sem voltar ao início; variantes prontas são reaproveitadas somente no trecho atual e removidas ao trocar/fechar. Cancelar uma preparação aguarda a liberação do arquivo antes de descartá-lo. Nenhum modelo ou ambiente Python é copiado.

## Arquivos modificados

Produção: `app/review_player.py`; novo `app/review_tempo.py`; identificação de versão em `app/ui.py` e `app/interface.py`; `translations/review.tsv` e catálogos `.ts/.qm` de inglês, espanhol e alemão.

QA: novos `app/review_check_0985.py`, `tests/test_review_0985.py`, `tools/visual_check_0985.py`; adaptações nos helpers `app/review_check_096.py`, `app/review_check_0983.py`, `tools/visual_check_098.py`, `visual_check_0983.py`, `visual_check_0984.py`, testes de versão e `test_review_0981.py`. Documentação e manifestos/checkpoints atualizados.

Motores, modelos, segmentação, busca, atribuição/edição de locutores, exportação, histórico, downloads, Companion e Native Messaging permanecem na base existente.

## Testes

- Suíte geral: **364 casos, 363 aprovados e 1 ignorado**, 244,353 s. Skip exclusivo de CPython 3.10.0/3.10.1; runtime atual Python 3.12. Log `data/review-0985/unit.log`.
- Após o ajuste de geometria: **87 casos de revisão aprovados**. Dez casos específicos finais aprovados, incluindo alteração de idioma sem resize, posição nativa de pausa/continuação e mapeamento de seek em 2×. Logs `targeted-approved.log` e `speed-unit-final.log`.
- Diagnóstico da fonte: `data/review-0985/source-verified/validation.json`. Áudio real em 1×/1,5×/2×, duração de parede, tom 220 Hz preservado, troca ao tocar/pausar, contexto +2s nas três velocidades, clique/arraste, waveform/relógio, retenção da velocidade e fechamento durante preparação. Regressões de revisão anteriores aprovadas.
- Comparação PCM exata no podcast salvo e seleção real 103.711–108.909, sem reprocessar IA. Projeto atual da 0.9.8.4 aberto somente para leitura, hash `5fc24991742cc52ef73f4a2225da4f42674bf7baf47481f9a79ee09b04f30695` preservado.
- Quatro idiomas × três janelas em escalas Qt 100/125/150%. Nenhuma requisição pública. Não houve reinstalação de dependências.

Resultados do executável, medições finais e SHA serão registrados em `checkpoints/v0.9.8.5/validation.json` e `artifacts.json` após o ensaio da candidata.

## Capturas reais antes da compilação

Qt executando a fonte sobre o resultado já salvo; nenhuma alteração aplicada ao projeto do usuário.

- [Grande](data/review-0985/prebuild-approved-1/pt_BR-1672-review.png).
- [Média](data/review-0985/prebuild-approved-1/pt_BR-1100-review.png), [detalhes com rolagem](data/review-0985/prebuild-approved-1/pt_BR-1100-review-details.png).
- [Estreita](data/review-0985/prebuild-approved-1/pt_BR-850-review.png), [detalhes com rolagem](data/review-0985/prebuild-approved-1/pt_BR-850-review-details.png).
- [Menu real de velocidades](data/review-0985/prebuild-approved-1/speed-menu.png).

## Pendências e preservação

Faltam avaliação visual/auditiva do usuário, ensaio em monitores/DPI físicos e Windows limpo. Pitch foi medido com tom de teste; percepção da voz natural depende da avaliação humana. Escalas de DPI foram emuladas por Qt.

O inventário inicial encontrou 15 referências já ausentes das versões 0.9.8/0.9.8.1/0.9.8.2. Nenhum comando desta tarefa as excluiu; hashes históricos são preservados e as ausências documentadas no checkpoint. A base 0.9.8.4 foi conferida intacta. Nenhuma versão foi sobrescrita ou excluída nesta atualização.

Sem execução em segundo plano, atualização automática, novos modelos ou alterações no Companion. O checkpoint fica preparado para a futura 0.9.9, que exige novo pedido.

## Abrir a candidata

Abra **Abrir Horizonte 0.9.8.5.cmd** na pasta:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.8.5
```

Executável:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.8.5\HorizonteDownloader-0.9.8.5.exe
```

Checkpoint de entrega: `v0.9.8.5-candidate`. Usa os ambientes/modelos já disponíveis nesta máquina via `advanced-runtime.json` e estado separado em `candidate-state`; não é instalador portátil para terceiros.
