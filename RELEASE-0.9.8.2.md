# Horizonte Downloader 0.9.8.2

Candidata de teste sobre `326343c` / `v0.9.8.1-checkpoint`. Uma compilação incremental de código; nenhum instalador.

## Ajustes

- Busca com contador, anterior/próxima, Enter/Shift+Enter, navegação circular e destaque diferente para a ocorrência atual. Índice somente do texto falado, preservando acentos, emoji e posições UTF-16; não conta cabeçalhos nem muda a seleção/áudio da revisão. Correções atualizam o índice.
- Participantes editáveis diretamente por Enter ou perda de foco, com IDs estáveis, desfazer, nomes vazios/obsoletos protegidos e persistência/exportação pela camada de revisões existente. Grade de duas colunas para 2–4 quando há espaço; uma coluna em largura menor e rolagem para quantidades maiores. Renomear/Unir retirados da interface; lógica de união antiga preservada.
- Rótulo Tempo estimado, mantendo cálculo e valores existentes e travessão ao concluir. Anel 72px e barras preservados.
- Seta de retorno vetorial arredondada em retomar/desfazer/timecode completo; baixar novamente mantém ícone semanticamente distinto. Logo e demais componentes preservados.

## Arquivos modificados

Produção: `app/transcript_search.py` (novo), `app/advanced_controls.py`, `app/transcription_review.py`, `app/transcription_layout.py`, `app/transcription_view.py`, `app/visuals.py`, `app/interface.py`, `app/ui.py`; catálogos `translations/review.tsv` e `.ts/.qm` dos três idiomas de tradução.

QA: `app/review_check_0982.py` (novo), `app/review_check_096.py`, `app/review_check_097.py`, `tests/test_review_0982.py` (novo), `tests/test_review_097.py`, `tests/test_transcription_review.py`, `tests/test_installer_093.py`, `tests/test_ui_v02.py`, `tools/visual_check_0982.py` e `tools/validate_packaged_0982.py` (novos). Documentação, manifesto de build, CHECKPOINT e `checkpoints/v0.9.8.2` atualizados.

## Validação

- Suíte final: **335 testes, 334 aprovados e um ignorado** por compatibilidade antiga. Log `data/review-0982/unit-final.log`.
- Busca: uma/várias/zero ocorrências; acentos/emoji; frase entre segmentos; contador, setas e teclado; seleção e contexto de reprodução preservados; índice após correção; 1.500 falas sem alterar o projeto.
- Participantes: 1/2/3/4/7 e 13 detectados, expectativa diferente da detecção, grade/rolagem, nomes semelhantes, Enter/foco, confirmação vazia/obsoleta, salvar/reabrir, TXT/SRT/VTT/JSON, desfazer e uniões de projetos antigos.
- Interface fonte: quatro idiomas × três janelas × escalas Qt 100/125/150%; anel 0/67/100%, estimativa e controles sem cortes. São escalas emuladas, não monitores físicos.
- EXE real: PCM amostra por amostra, relógio MCI, pausa/parada/seek/contexto, seleção por mouse, edição integral/livre, desfazer, salvar/reabrir/exportar, pastas e reabertura; quatro idiomas × quatro tamanhos; áudio do podcast e alinhamento parcial existentes preservados. Relatório `data/review-0982/frozen-final/validation.json`.
- Novos controles também passaram em 11 testes executados sobre os módulos de produção do PYZ da própria candidata, com Python/Qt do ambiente de desenvolvimento. A primeira execução do diagnóstico opcional `ux0982` no EXE parou por expectativa errada do teste (dois café numa amostra com quatro). A expectativa foi corrigida somente em memória no helper externo; os 11 testes e a mesma amostra passaram. O relatório inicial foi preservado, e não se declara que esse diagnóstico embutido passou sem alteração. Nenhuma alteração do EXE nem segunda compilação.

Pendentes: aprovação visual/perceptiva humana e DPI físico/múltiplos monitores. Não repetidos rede pública nem inferência nova; motores e modelos não mudaram. O teste ignorado não é falha de produto.

## Capturas reais

Geradas pelo Qt, com resultados existentes abertos somente para leitura e fixtures identificadas nos testes. Apresentadas antes da compilação:

- [Grande](data/review-0982/prebuild/actual-1672.png), [média](data/review-0982/prebuild/actual-1100.png), [compacta](data/review-0982/prebuild/actual-850.png).
- [Quatro participantes](data/review-0982/prebuild/participants-4.png).
- [Busca e Tempo estimado nos módulos compilados](data/review-0982/packaged/ux0982-pt_BR-1672.png), [participantes](data/review-0982/packaged/participants-4.png). Estas últimas usam o harness de desenvolvimento com código de produção do EXE e dados de teste; não são capturas do processo bootloader.
- [EXE real](data/review-0982/frozen-final/pt_BR-1672.png), [médio](data/review-0982/frozen-final/pt_BR-1100.png), [compacto](data/review-0982/frozen-final/pt_BR-850.png).

## Candidata e preservação

Abrir **Abrir Horizonte 0.9.8.2.cmd**, nesta pasta:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.8.2
```

Nome do EXE, janela, interface e FileVersion/ProductVersion: **0.9.8.2**.

SHA-256: `fd2691a945a12fd441bf4f4ea8db957f8a6850f90fa1ec7a7cf9cd2abefa989c`.

Checkpoint `v0.9.8.2-candidate`, branch `fix/0.9.8.2`; fonte anterior preservada por `v0.9.8.2-prechange`. Reutilizados 2.009 arquivos imutáveis por links NTFS, com traduções independentes. EXE 0.9.8.1 inalterado por SHA-256; nenhuma versão anterior foi sobrescrita/apagada. Ausências históricas já documentadas continuam registradas, sem reconstrução. Companion, modelos e ambientes permanecem preservados. A candidata usa os runtimes existentes nesta máquina e estado isolado em `candidate-state`.
