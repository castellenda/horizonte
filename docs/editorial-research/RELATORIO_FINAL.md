# Horizon — pesquisa e avaliação do motor editorial

**Recomendação: manter o motor original como referência e a revisão v2 como candidata experimental, ainda sem promover integração padrão.** Há melhora nos encerramentos sintéticos, com custo adicional e evidência natural insuficiente. A integração futura pode ser uma prévia revisada por humano; não recomendamos exportação automática ou declaração de IA pronta para uso definitivo.

## 1. Escopo preservado e checkpoint

Base do motor: `ebefabb`; branch de pesquisa `experiment/ai-cuts-editorial-review`. Os dois arquivos de ai_cuts estão idênticos à base e ao worktree original, comprovados em BASELINE_PRESERVATION.json. R4, interface, fila, downloads, Whisper, modelos, instalação e backups protegidos não receberam alterações. Nenhum modelo/dependência, executável ou instalador novo. O commit final e hashes da entrega estão no CHECKPOINT.json que acompanha este relatório.

## 2. Repositórios, commits e licenças

| Projeto | Commit fixado | Licença raiz |
|---|---|---|
| [AutoClip](https://github.com/Gutsken/Autoclip/tree/5d0eac36fa615b79dd2104083bf273a96f8d68bb) | `5d0eac36fa615b79dd2104083bf273a96f8d68bb` | MIT — Jad Ghazi |
| [Azelia Clips](https://github.com/anju2246/azelia-clips/tree/ebc1d5c4b23bd22a4a8a8d00d0ae71d5d7421b90) | `ebc1d5c4b23bd22a4a8a8d00d0ae71d5d7421b90` | MIT — Inminente Podcast |
| [FunClip](https://github.com/modelscope/FunClip/tree/e728fed0bf61c7a3b1836fd7f1112e1efdd0e5ee) | `e728fed0bf61c7a3b1836fd7f1112e1efdd0e5ee` | MIT — Alibaba |

Foram obtidos 312 arquivos selecionados de fonte/documentação/licença (74/182/56), sem executar código externo. Manifesto fixa SHA-256 por arquivo. Detalhamento em TECHNICAL_FINDINGS.md e licenças integrais em licenses/. Licenças de componentes transitivos/modelos/fontes não são automaticamente MIT: nenhuma dessas dependências foi incorporada e esta pesquisa não libera sua redistribuição. Técnicas foram reimplementadas, sem copiar trechos de código ou prompts.

## 3. Técnicas verificadas no código

AutoClip ancora palavras por IDs, faz janelas, refino por sentença/silêncio e ranking por nota. Dedupe usa IoU e admite pequenas interseções; clamp de índices e fallback de fronteira não equivalem a garantia editorial. [Código de seleção](https://github.com/Gutsken/Autoclip/blob/5d0eac36fa615b79dd2104083bf273a96f8d68bb/backend/autoclip/pipeline/highlights.py).

Azelia possui Finder, Critic e Ranker de fato, com sinais heurísticos e memória de feedback. Usa segundos gerados e chamadas extras; crítico/ranker recebem fonte completa, potencialmente longa. O caminho de falha do crítico devolve objetos não aprovados que a pipeline não refiltra antes do ranker. [Pipeline](https://github.com/anju2246/azelia-clips/blob/ebc1d5c4b23bd22a4a8a8d00d0ae71d5d7421b90/packages/clips/curation/pipeline.py).

FunClip usa SRT e provedores LLM, extrai horários por regex ou recupera texto alinhado. Não há crítica/ranking editorial separado nesse fluxo; texto repetido pode gerar várias ocorrências. [Conversão e busca](https://github.com/modelscope/FunClip/blob/e728fed0bf61c7a3b1836fd7f1112e1efdd0e5ee/funclip/utils/trans_utils.py). Não importar geração livre de horários, concatenação indiscriminada ou persistência com eval.

## 4. Experimentos implementados

v1: Finder por janelas, Critic com vizinhos, ranking determinístico e dedupe lexical/temporal. Os resultados revelaram vazamento de contexto: crítico chamou de conclusão algo dito fora do intervalo. Também houve cópia dos IDs de exemplo e falha de duração no trecho real. v1 foi preservada e rejeitada como melhoria geral.

v2: Finder recebe mapa de intervalos válidos, evitando confiar em aritmética de duração do modelo; Critic vê somente o corte e deve reproduzir a última fala literalmente; validador confere essa citação. Ranker usa contexto + desenvolvimento + 2×encerramento, aceita notas >=3/4 em cada dimensão e elimina interseção e repetição lexical. Não foi criado um terceiro agente LLM: ordenar notas não justifica outro modelo/chamada. Um Qwen permanece carregado durante a tarefa; modelos/tarefas são executados sequencialmente.

A saída/CLI mantêm schema_version=1 e códigos do original, incluindo partial, error, cancelled e confidence=null. Extensões são internas e eventos em stderr. EXPERIMENT_CONTRACT.md contém contrato, limites e comandos.

## 5. Corpus e método

Três casos sintéticos: produtividade (130s), entrevista fictícia (360s, incluindo história repetida e transição incompleta), e transcrição sintética com timestamps cobrindo 1800s. O caso longo é esparso e repete três histórias: testa janelas e repetição, mas não equivale a 30 minutos de fala natural. Anotações dos arcos foram fixadas antes da inferência.

O usuário autorizou o projeto `6ed779564a7949609a51dcec88b43e96` da R4: são apenas 60s/30 segmentos de introdução de podcast em português. O texto efetivo foi normalizado sem alterar o projeto; transcrição, logs e resultados reais foram mantidos fora do Git. Nenhuma mídia baixada, transcrita ou enviada a serviço de IA externo.

Cada variante/modelo recebeu o mesmo input e parâmetros em cada caso. Notas do próprio Critic não são rótulos de verdade. Não houve avaliador humano independente: toda avaliação editorial é provisória. Métricas determinísticas de ancoragem e cobertura de referência são separadas da avaliação textual.

## 6. Comparação quantitativa — v2 contra original

“Final explícito” conta a presença de uma frase de resultado/lição da fixture no encerramento; é uma análise posterior, não julgamento humano. “Arco completo” exige incluir todo o intervalo de referência, podendo deixar de contar bons cortes mais curtos.

| Caso | Modelo | Variante | Estado | Cortes | Finais explícitos | Arcos completos | Tempo (s) | Chamadas | Janelas | Pico MLX (GiB) | Pico RSS (GiB) |
|---|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| short | light | original | ok | 1 | 0 | 0 | 4.3 | 1 | 1 | 2.70 | 1.91 |
| short | light | experimental | ok | 1 | 1 | 1 | 13.4 | 3 | 1 | 2.74 | 2.45 |
| short | advanced | original | ok | 1 | 0 | 0 | 5.6 | 1 | 1 | 4.73 | 3.17 |
| short | advanced | experimental | ok | 1 | 1 | 0 | 12.7 | 3 | 1 | 4.78 | 3.24 |
| interview_synthetic | light | original | ok | 2 | 1 | 1 | 5.3 | 1 | 1 | 2.79 | 2.45 |
| interview_synthetic | light | experimental | ok | 2 | 2 | 2 | 18.7 | 4 | 1 | 2.84 | 2.46 |
| interview_synthetic | advanced | original | ok | 2 | 1 | 1 | 7.7 | 1 | 1 | 4.87 | 3.29 |
| interview_synthetic | advanced | experimental | ok | 2 | 2 | 2 | 18.6 | 4 | 1 | 4.91 | 3.16 |
| long_synthetic | light | original | ok | 3 | 2 | 1 | 22.4 | 5 | 4 | 2.84 | 2.45 |
| long_synthetic | light | experimental | partial | 3 | 3 | 2 | 93.1 | 17 | 4 | 2.95 | 2.45 |
| long_synthetic | advanced | original | ok | 3 | 1 | 0 | 26.6 | 4 | 4 | 4.91 | 2.23 |
| long_synthetic | advanced | experimental | ok | 3 | 3 | 3 | 84.3 | 18 | 4 | 5.00 | 3.01 |

| Trecho real autorizado | Variante | Cortes | Estado | Tempo (s) | Chamadas | Pico MLX (GiB) |
|---|---|---:|---|---:|---:|---:|
| light | original | 0 | partial | 5.2 | 2 | 2.82 |
| light | experimental | 0 | partial | 21.6 | 5 | 2.98 |
| advanced | original | 0 | partial | 9.2 | 2 | 4.87 |
| advanced | experimental | 0 | partial | 12.8 | 2 | 5.09 |

Total sintético original: 12 sugestões, 5 com final explícito da fixture, 3 cobrindo arco completo; 71.9s acumulados.

Total sintético experimental: 12 sugestões, 12 com final explícito da fixture, 10 cobrindo arco completo; 240.8s acumulados.

Todos os cortes sintéticos retornados foram revalidados contra os segmentos: 24 estruturas exatas, zero pares sobrepostos e 0 pares lexicamente repetidos. Isso garante origem dos textos/tempos, não precisão acústica, qualidade dos títulos ou veracidade das justificativas. Não foi medido erro de alinhamento contra áudio/ground truth.

### Rodada v1 preservada (sintéticos)

| Variante | Cortes | Finais explícitos da fixture | Tempo total (s) |
|---|---:|---:|---:|
| original | 12 | 5 | 60.9 |
| experimental | 9 | 5 | 100.7 |

Os resultados v1 são anteriores à remoção do contexto externo; não foram sobrescritos.

## 7. Avaliação editorial provisória e problemas

No caso curto, o original termina no erro de notificações, antes do resultado relatado depois; v2 passa a incluir resultado/lição. Na entrevista fictícia, o original corta a padaria antes de saber se funcionou; v2 inclui o resultado mensurável. A entrevista já continha outro arco útil de horta, preservado na v2. Essas melhorias são observáveis nas fixtures, mas foram avaliadas pelo assistente, sem revisão humana cega.

O ganho sintético foi de 5/12 para 12/12 encerramentos explícitos da fixture, com o mesmo total de sugestões (12), mas o tempo acumulado subiu de 71,9s para 240,8s (3,35×). Esses números são uma análise posterior dos sintéticos e não precisão editorial em dados naturais.

A crítica continua falível: copiar corretamente a última fala não prova interpretar corretamente a conclusão. Foram observadas justificativas genéricas como “avaliação específica” no 8B; notas altas podem coexistir com encerramentos fracos. Na v1 houve justificativas que citavam resultados ausentes do intervalo. Não houve falas inventadas nos campos de estrutura retornados, porque são copiados deterministicamente; justificativas/títulos não têm essa garantia.

No trecho real, distinguir abstenção legítima de erro de duração/schema pelos warnings é obrigatório. Zero sugestões após invalid_model_output não demonstra que não existia corte aproveitável. A amostra é uma introdução de 60s e não sustenta conclusão sobre podcasts completos. Na v2, light encontrou dois candidatos: um falhou nos IDs/citação do Critic e outro recebeu reprovação por terminar numa fala inacabada. Advanced repetiu um intervalo de 60s fora do máximo de 45s e foi rejeitado antes do Critic. Portanto esses zeros NÃO comprovam sucesso editorial no conteúdo real. As respostas e warnings exatos estão no pacote privado.

Janelas: teste unitário cobre 1000 segmentos e avanço limitado; caso longo real de inferência atravessa múltiplas janelas. Limitar overlap a metade do orçamento pode perder histórias nas bordas. Mapa de intervalos pode crescer quadraticamente e exceder tokens em transcrições muito densas. Regra de lacuna >3s pode rejeitar pausas legítimas. Dedupe lexical falha com paráfrases. Revisar no máximo 24 candidatos e as notas do mesmo modelo geram vieses.

## 8. Estabilidade, tempo e memória

16 testes automatizados passaram, incluindo os seis originais. Cancelamento SIGTERM e timeout foram executados no original e na revisão v2. O processo retorna cancelled/130 ou error/1 e registra descarregamento. Evidências em stability.json; cache MLX zerado após descarga. O término do subprocesso libera memória residual.

Tempo inclui carga/importações, inferência e descarga. São amostras únicas, sujeitas a aquecimento/cache e variação do Mac; baseline foi repetido nas duas rodadas, sem benchmark estatístico. Pico MLX é de inferência após reset pós-carga; RSS é pico do processo. Não somar as duas medidas de memória unificada. Reuso de modelo sequencial evitou manter 4B e 8B juntos. Não foi testado OOM, alta concorrência ou fechamento da UI.

## 9. Melhorias incorporadas e decisão

As técnicas foram incorporadas somente à candidata isolada ai_cuts_experiment. **Nenhuma alteração foi promovida ao motor original nem ao Horizon.** v1 não mostrou superioridade consistente e foi rejeitada. v2 melhora os exemplos sintéticos, mas ainda não há comprovação de superioridade em entrevistas reais completas ou de benefício/custo aceitável para uso habitual. Portanto não substituímos o padrão por uma arquitetura com mais chamadas.

Este checkpoint mantém: original funcional; código v1 reprodutível; revisão v2; resultados de ambas as rodadas; métricas, limitações e licenças. Os ganhos determinísticos de ancoragem/deduplicação são testáveis; a superioridade editorial do pipeline completo permanece provisória.

## 10. Pendências para Claude e prontidão

Antes de integração padrão: entrevista real completa autorizada, avaliação humana dos pares de cortes (começo/meio/fim, contexto, conclusão e utilidade), limiar de custo/latência, controle de orçamento de tokens/mapa de intervalos, política para pausas e cobertura das bordas. Adicionar testes naturais com histórias sem conclusão, tópicos alternados e repetições parafraseadas.

Para uma prévia experimental futura, Claude pode chamar o subprocesso com o contrato existente e exigir revisão dos intervalos; deve apresentar partial/warnings e permitir cancelar. Download local/URL e validação de origem continuam responsabilidade do Horizon conforme contrato anterior. Não ligar a variante à exportação automática, não promover a R4 e não avançar versão pública com base apenas neste experimento.
