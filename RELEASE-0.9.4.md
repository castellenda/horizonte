# Horizonte Downloader 0.9.4 — candidata visual

Implementação incremental sobre `d5be55c` / `v0.9.3-installer-candidate`; branch `update/0.9.4`. Aprovação visual do usuário pendente. Não iniciada a 0.9.5.

- Histórico: título preservado; Limpar histórico alinhado à linha informativa e redownload com seta circular própria, sem alterar callbacks/confirmação.
- Baixar: removido somente o botão redundante Limpar histórico; demais ações, filtros, ordenação e persistência preservados.
- Transcrever: duas colunas em viewport >=1030 px, organização vertical abaixo disso. Fonte/configurações/ações à esquerda; progresso e texto à direita. Texto com rolagem própria, tamanho de leitura 14 px, cópia acessível e somente conteúdo real do worker.
- Anel amarelo no sentido horário, valor real ou indeterminado sem percentual fictício, centro vertical conferido (diferença máxima 1 px lógico). Barras independentes, áudio verde concluído e transcrição amarela em andamento; verde final somente após confirmação. Erro/cancelamento preservam etapa já concluída.
- Cancelar vermelho discreto com X; apenas um Abrir pasta; Escolher pasta continua separado, com ícone/tooltip nos painéis compactos. Retomar aparece quando há tarefa retomável. Detalhes recolhidos, no canto inferior direito; contexto de erro pode expandi-los. Copiado! e identidade da navegação preservados.

## Validação

- Suíte: 229 casos, 228 aprovados e um skip de CPython antigo não aplicável. Cinco testes finais específicos reexecutados e aprovados; antigo teste de versão atualizado para 0.9.4 e expectativa de transcrição atualizada para amarelo conforme o pedido.
- EXE real: 36 combinações finais, 4 idiomas × 3 janelas × DPI Qt 100/150/200%. Geometria, controles dentro da largura, organização vertical/horizontal, anel e ausência de rolagem horizontal conferidos. Capturas inspecionadas em `data/094-ui/frozen-*`. Erro, cancelamento, conclusão, desconhecido e histórico/baixar também capturados.
- Transcrição real por arquivo local com worker congelado, TXT e SRT, cópia da prévia, mudança de idioma e navegação durante processamento, fonte original preservada. Diálogo de seleção e despacho de pasta simulados por mocks; não são ensaios manuais do Windows.
- Transcrição real por HTTP próprio, cancelamento, bloco salvo, retomada sem repetir bloco, TXT/SRT e limpeza de mídia temporária. Nenhuma consulta pública realizada.
- Preservação por hashes: 29 arquivos de motores, armazenamento, protocolo/bridge, Companion e identidade visual. Host, host_config e manifesto da candidata são idênticos à 0.9.3. Recursos grandes imutáveis reutilizados por links NTFS; sem novos modelos/ambientes.

## Executável e compatibilidade

Pasta:
```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.4
```
Executável:
```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.4\HorizonteDownloader-0.9.3.exe
```
FileVersion **0.9.4.0**, ProductVersion **0.9.4**. Tamanho **16509175 bytes**. SHA-256 `b3faecce39d6bbfd8fe362d0682d1e7f0b3658842b47840af125f0cc0272acb7`.

O nome de arquivo **HorizonteDownloader-0.9.3.exe** foi mantido porque o Native Host existente aceita esse nome estrito. A identificação visível e os metadados são 0.9.4. Não foram modificados o host, a extensão, o ID, o protocolo ou registros. A candidata está em outra pasta: **o Companion já registrado continua apontando para a instalação 0.9.3**, não para esta pasta de avaliação. Não usar Preparar extensão para mudar o registro nesta etapa. A promoção ao caminho instalado deverá ocorrer após aprovação, preservando o caminho esperado pelo host.

Nenhum instalador 0.9.4 gerado. EXE, setup e checkpoint 0.9.3 preservados. Use apenas o aplicativo da candidata para avaliar esta interface, fechando a instância anterior primeiro. Não executar ambas simultaneamente: continuam compartilhando a proteção de instância e os dados da família 0.9.

## Limites e pendências

Aprovação visual manual, Windows 10 e DPI/múltiplos monitores físicos pendentes; DPI testado por emulação Qt. Sem novos ensaios públicos ou ativação de navegadores. O preview usa os metadados já fornecidos pelo worker (título/plataforma/duração); ele não fornece thumbnail nesse evento, e não foi adicionada outra consulta nem imagem fictícia. Valores longos usam tooltip/dropdown e rolagem interna do campo de caminho. Em janelas estreitas há rolagem vertical externa para acessar as seções, além da rolagem própria do texto.

Checkpoint final: tag `v0.9.4-visual-candidate`, commit consultável com `git rev-parse v0.9.4-visual-candidate^{commit}`. Manifesto de código e artefatos conferido; bundle Git pequeno em `..\backups\HorizonteDownloader-0.9.4-visual-candidate.bundle`, sem ambiente/modelos/instalador. Os limites de distribuição já documentados na 0.9.3 continuam válidos.

## Arquivos alterados

- `AGENTS.md`
- `BUILD.md`
- `CHECKPOINT.json`
- `PROJECT_STATE.md`
- `RELEASE-0.9.4.md`
- `TESTS.md`
- `app/history_view.py`
- `app/interface.py`
- `app/queue_view.py`
- `app/transcription_layout.py`
- `app/transcription_view.py`
- `app/ui.py`
- `app/visual_check_094.py`
- `app/visuals.py`
- `build-source-manifest.json`
- `checkpoints/v0.9.4/artifacts.json`
- `checkpoints/v0.9.4/preserved.json`
- `checkpoints/v0.9.4/validation.json`
- `main.py`
- `tests/test_installer_093.py`
- `tests/test_transcription_stage_colors.py`
- `tests/test_ui_v02.py`
- `tests/test_visual_094.py`
- `tools/build_code_update.py`
- `tools/validate_v094_local_ui.py`
- `tools/validate_v094_transcription_url.py`
- `translations/catalog.tsv`
- `translations/horizonte_de.qm`
- `translations/horizonte_de.ts`
- `translations/horizonte_en.qm`
- `translations/horizonte_en.ts`
- `translations/horizonte_es.qm`
- `translations/horizonte_es.ts`
