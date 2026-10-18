# Horizonte Downloader 0.8.2 — executável com correções Vimeo/prévia

18/10/2026. Recompilação autorizada pelo usuário, base 94d9d43, incluindo a correção de prévia 5089a72. Branch build/0.8.2-vimeo-fix; checkpoint v0.8.2-vimeo-fix-candidate, pendente de validação do usuário.

Executável novo: `dist/HorizonteDownloader-0.8.2-vimeo-fix/HorizonteDownloader-0.8.2.exe`, mantendo `_internal` junto. FileVersion 0.8.2.0, 16.444.122 bytes, SHA-256 `ce9a6c0c3ad70360d84f850d73947ac0f8def5ca8416c9d45543661d1d00845b`. O EXE anterior em dist/HorizonteDownloader-0.8.2 permanece com hash c7eba51a82edc01fb01260dea9546012fc534d9c50c0554d57404d77bc8e6aa4. Nenhum instalador foi gerado ou executado.

Inclui normalização conservadora fi=pl/fe=sh compartilhada entre análise/fila/transcrição, reutilização de metadados no queued_download e limpeza/invalidação da prévia com descarte de resultados atrasados. As alterações de produção são as já validadas no relatório VIMEO-URL-NORMALIZATION-0.8.2.md. Nesta recompilação, app/layout_check.py recebeu apenas verificações opcionais no modo offline; o comportamento normal do aplicativo não foi alterado. O helper de integração passou a aceitar caminhos separados para relatórios/capturas.

Build incremental por tools/build_code_update.py em uma pasta nova; PyInstaller compilou o código-fonte e conferiu que os inputs não mudaram durante a compilação. Os 2.009 recursos imutáveis (4.403.349.739 bytes) são os mesmos arquivos NTFS da distribuição anterior; traduções são cópias independentes e conferem com a fonte. Sem duplicação de modelo/ambiente, atualização de dependências, alteração de Python/PATH global ou segurança.

## Validação do novo pacote

- EXE e fingerprint de todas as fontes de produção conferem com build-source-manifest.json; executável anterior preservado por hash.
- Runtime real, com PATH contendo somente System32: yt-dlp 2026.08.19, EJS 0.8.0 e hashes dos scripts compatíveis, Node v24.19.0 com probe offline e extensão nativa de impersonação configurada sem requisição de rede.
- GUI real do EXE: seis grupos de regressão offline Vimeo/prévia e sete seletores, janela 1366×768 PT-BR, sem chamadas de rede. Captura de falha inspecionada: thumbnail e metadados anteriores ausentes. A mesma inspeção passou na fonte antes da compilação. Não é certificação de DPI nativo ou aprovação visual pelo usuário.
- Workers do novo EXE: download individual HTTP próprio e playlist RSS de dois itens verificados, filtros durante transferência; quatro workers sem sobreposição, três registros de histórico. Sem teste público de Vimeo/YouTube/X nesta recompilação.
- A validação pública já feita na fonte permanece em VIMEO-URL-NORMALIZATION-0.8.2.md: URLs com e sem fi/fe retornaram metadados e 22 formatos iguais, download 360p de 13.197.689 bytes decodificado integralmente. Não foi repetida no novo EXE.
- Suíte local anterior: 172 testes, 171 aprovados/um skip. As funções de produção permaneceram iguais; inspeção offline adicional e integração empacotada são as verificações novas. Não houve nova inferência Whisper, instalação/desinstalação ou testes públicos dos demais provedores.

Dados novos: data/vimeo-fix-build/{build.log,runtime.json,resources.json,queue.json,frozen/report.json}; captura GUI em data/vimeo-fix-build/frozen/preview-error.png e QA de fila em qa/0.8.2-vimeo-fix/queue-frozen.png. Resumos versionados em checkpoints/v0.8.2-vimeo-fix. Não confundir essa pasta nova com o executável anterior sem correções nem com o instalador antigo.
