# Horizonte Downloader 0.9.8.4 — candidata de teste

Atualização pontual sobre `8170e07` / `v0.9.8.3-final`, preservada também em `v0.9.8.4-prechange`. Branch `fix/0.9.8.4`. Sem instalador.

## Alterações

- Timecode azul-claro e itálico em linha própria; locutor e corpo da fala na linha seguinte, em texto corrido. Locutor indefinido aparece em cor neutra, sem a lista de candidatos. `[Sobreposição]` permanece antes dos dois-pontos. Candidatos, IDs, palavras alinhadas, timestamps e documento original permanecem intactos.
- Fala selecionada tem timecode acima do locutor, editor escuro com borda discreta e ação Corrigir fala. Removidos Timecode completo e Manter indefinido; Selecionar fala continua ausente. O clique no timecode central conserva seleção/reprodução do intervalo completo, inclusive após selecionar palavras.
- Definir locutor aparece quando há uma fala indefinida. Nomes e cores reais dos participantes, botões lado a lado quando cabem e confirmação explícita. A escolha não altera dados até Aplicar. A atribuição afeta somente IDs selecionados e conserva texto, tempos, sobreposição, salvar/reabrir/exportar/desfazer. Sem escolha, o estado indefinido permanece original.
- Orientações para seleções sem alinhamento agora indicam clicar no timecode central. Traduções de inglês, espanhol e alemão atualizadas.

A quebra de linha altera exclusivamente a apresentação. Exportações mantêm os formatos existentes e os dados técnicos. Offsets UTF-16 permitem selecionar/corrigir palavras com emoji e acentos sem deslocar as falas.

## Arquivos modificados

Produção: `app/transcription_project.py`, `app/transcription_review.py`, `app/speaker_assignment.py`; versão em `app/ui.py` e `app/interface.py`; `translations/review.tsv` e catálogos `.ts/.qm` de inglês, espanhol e alemão.

Validação: `tests/test_review_0984.py`, `tools/visual_check_0984.py`; diagnóstico nativo `app/review_check_0983.py`; expectativas de controles/versão em `tests/test_review_097.py`, `test_review_0981.py`, `test_review_0983.py`, `test_ui_v02.py`, `test_installer_093.py`. Documentação AGENTS/PROJECT_STATE/BUILD/TESTS, manifesto de build e checkpoints.

Player, timeline, switches, configuração de downloads, motores, modelos, Companion e Native Messaging não foram modificados. Nenhuma versão anterior excluída ou sobrescrita.

## Capturas reais antes da compilação

Qt executando a fonte, com resultado já salvo aberto somente para leitura. Mesmo trecho da referência: 00:12:01.683–00:12:03.820. Os participantes estão apenas pré-selecionados para mostrar a ação Aplicar; nenhuma atribuição foi salva no projeto do usuário.

- [Grande, 1672×1040](data/review-0984/prebuild-presented/pt_BR-1672-review.png).
- [Média, 1100×800](data/review-0984/prebuild-presented/pt_BR-1100-review.png), [detalhes com rolagem](data/review-0984/prebuild-presented/pt_BR-1100-review-details.png).
- [Compacta, 850×650](data/review-0984/prebuild-presented/pt_BR-850-review.png), [editor e atribuição](data/review-0984/prebuild-presented/pt_BR-850-review-details.png), [texto](data/review-0984/prebuild-presented/pt_BR-850-text.png).

As primeiras capturas reais nos três tamanhos foram apresentadas no chat antes da compilação. Quatro idiomas e escalas Qt 100/125/150% conferidos; em tamanhos menores os controles continuam acessíveis por rolagem/abas existentes.

## Validação

- **355 testes na suíte geral: 354 aprovados, 1 ignorado** (shim exclusivo de CPython 3.10.0/3.10.1). Duração 310,161 s; `data/review-0984/unit.log`.
- Antes da compilação: 69 regressões de revisão e 9 casos da nova suíte aprovados. Contratos de linha/offsets UTF-16, emoji/acentos/multilinha, busca, copiar tudo, seleção livre/intervalo, controles ausentes, atribuição para ambos os locutores e documento imutável.
- **Fonte e EXE real aprovados** com áudio nativo: clique/arraste, pausa/retomada, relógio/offset/contexto/contínuo, reprodução do intervalo completo e seleção livre. PCM comparado byte a byte no podcast e na seleção real 103.711–108.909. Seek no EXE a 7.215 ms observado em 7.283 ms após espera de 100 ms; pausa estável dentro de 5 ms. Todos os flags ux097/ux0981/ux0982/ux0983 e o contrato novo ux0984 passaram.
- Atribuição para participantes renomeados α/β, confirmação explícita, somente a fala selecionada, outra indefinida intacta, sobreposição/candidatos/texto/tempos preservados, salvar/reabrir e exportar TXT/SRT/VTT/JSON, desfazer. Sem atribuição, indefinido mantido.
- Quatro idiomas × três janelas nas escalas Qt 100/125/150%; diagnóstico nativo também percorreu a matriz existente de quatro tamanhos. Hash do resultado do usuário permaneceu `ee50910d25de495dbe81726edb615a17605cc1dc1a4f37209eb7015f1a7fe469`.
- Uma compilação de código (~78 s), **2.009 arquivos imutáveis por links NTFS**, 111 catálogos independentes. FileVersion/ProductVersion/OriginalFilename corretos. Fontes conferidas contra o manifesto após compilar; EXEs 0.9.8.2/0.9.8.3 mantêm seus hashes.

Evidências em `checkpoints/v0.9.8.4/validation.json`, `build.json` e `artifacts.json`. Capturas do próprio EXE: [atribuição e formato novo com fixture local](data/review-0984/frozen/ux0983-pt_BR-1672-review.png), [reprodução nativa com Pausar](data/review-0984/frozen/player-playing-pause.png), [seleção parcial do resultado existente](data/review-0984/frozen/real-partial-alignment.png).

Testes desta etapa reutilizam resultados/áudio existentes, com cópias isoladas para edição. Não foi executada nova inferência de Whisper/WhisperX/Community-1 nem feito acesso ao YouTube. Os motores permanecem na base validada 0.9.8.3. Suíte local verifica também dependências e download normal por servidor local.

Pendências: aprovação visual e perceptiva do usuário, monitores/DPI físicos e Windows limpo. Escalas de DPI foram emuladas pelo Qt; a candidata usa os ambientes desta máquina, não é um instalador para terceiros.

## Abrir a candidata

Pasta:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.8.4
```

Abra **Abrir Horizonte 0.9.8.4.cmd**. Executável:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.8.4\HorizonteDownloader-0.9.8.4.exe
```

Checkpoint de entrega: `v0.9.8.4-final`. Uma única compilação incremental, sem novos ambientes, dependências ou modelos. Política permanente de versões mantida em AGENTS.md; versões anteriores ficam preservadas, e exclusões dependem de autorização humana.

SHA-256 do EXE: `f10455588bd32e176dcea743540b5ac3ad9290d21b1c028e57c85708351c1225`. Fonte em `ca4abde` / `v0.9.8.4-source-review`. Checkpoint de entrega imutável `v0.9.8.4-final` e bundle incremental contra `v0.9.8.3-final`. Sem exclusão de builds; ausências históricas já registradas no inventário anterior permanecem documentadas, sem restaurar ou excluir artefatos antigos.

Nota do inventário final: cinco referências da pasta `dist/HorizonteDownloader-0.9.7` estão ausentes (EXE, SHA, launcher, README e runtime). Nenhum comando desta tarefa excluiu essa pasta; momento e causa da ausência não determinados. Hashes originais mantidos em `unavailable_historical_artifacts`. A tag `v0.9.8.4-candidate` permanece imutável; `v0.9.8.4-final` registra o inventário atualizado, com o mesmo EXE testado. Versões 0.9.8.2/0.9.8.3/0.9.8.4 conferidas intactas.
