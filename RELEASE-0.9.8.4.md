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

Resultados finais, hashes e checkpoint registrados após o ensaio do executável em `checkpoints/v0.9.8.4/validation.json` e `artifacts.json`.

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

Checkpoint de entrega: `v0.9.8.4-candidate`. Uma única compilação incremental, sem novos ambientes, dependências ou modelos. Política permanente de versões mantida em AGENTS.md; versões anteriores ficam preservadas, e exclusões dependem de autorização humana.
