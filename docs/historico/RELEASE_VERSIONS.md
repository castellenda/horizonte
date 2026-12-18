# Política atual — versões principais e correções

Versões principais: 0.9.8, 0.9.9 etc. Correções: 0.9.8.1, 0.9.8.2 etc. Nunca reutilizar uma versão entregue; atualizar interface, EXE/metadados, diretório e checkpoint. FileVersion tem sempre quatro campos: 0.9.9.0 para principal, 0.9.8.1 para correção. Esta atualização é exclusivamente 0.9.8.1, com a 0.9.8 preservada, sem novo instalador/Companion. As demais regras de preservação e exclusão mediante autorização continuam válidas.

# Política de entregas do Horizonte Downloader

0.9.8: estabilização incremental sobre a 0.9.7, com diretório/EXE próprios e capturas apresentadas antes da compilação final. A 0.9.7 permanece como recuperação, sem autorização para excluir qualquer versão. Sem novo instalador ou Companion.

Toda entrega ao usuário, de teste ou distribuição, recebe versão sequencial inédita. A 0.9.6 sucede a 0.9.5; versões futuras não reutilizam 0.9.6 para binários diferentes. Revisões internas anteriores à primeira entrega podem ser compiladas durante a validação, mas somente o artefato final identificado por hash é entregue.

Interface, nome e metadados do EXE e artefatos devem concordar. Cada entrega tem pasta própria e commit/tag identificáveis. Instalador e Companion recebem nova versão apenas quando modificados, mantendo IDs/protocolos. Não renomear um EXE novo como versão antiga para satisfazer um host legado; uma integração nova exige adequação e testes explícitos.

Nenhuma versão ou checkpoint anterior será apagada ou sobrescrita automaticamente. Caches, Python, modelos e dependências imutáveis devem ser reutilizados; não criar cópias integrais repetidas. Exclusão de qualquer build exige autorização humana prévia.

## Situação das candidatas anteriores

- 0.9.5-transcription-review: preservada como base de recuperação; sucedida pela 0.9.6 para os novos testes de revisão.
- 0.9.5-url-fix e 0.9.5-stage2: candidatas antigas, obsoletas para testar a revisão atual; preservadas para histórico/recuperação. Nenhuma exclusão autorizada.
- 0.9.4 e instalação 0.9.3: referências anteriores preservadas; esta etapa não substitui instalador, Companion ou registro.
- 0.9.6: candidata de teste incremental desta entrega; aprovação humana pendente. Sem instalador novo.

Não implementar execução em segundo plano ou atualização automática nesta etapa.

## 0.9.7

Candidata incremental de UX da transcrição; pasta/EXE/identificação e checkpoint próprios. Sucede a 0.9.6 para novos testes desta tela, mantendo-a como recuperação. Nenhuma versão foi apagada; nenhum instalador/Companion atualizado. Qualquer correção entregue depois desta deve usar 0.9.8 ou próximo número sequencial autorizado, sem reaproveitar 0.9.7.
