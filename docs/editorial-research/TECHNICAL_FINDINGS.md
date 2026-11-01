# Pesquisa de seleção editorial — referências fixadas

Fontes baixadas exclusivamente para leitura estática, fora do Horizon, em `work/research`. Nenhum script dos projetos foi executado; nenhum requisito instalado. Commits e hashes de cada arquivo estão em SOURCE_MANIFEST.json. O timestamp do GitHub reflete o estado observado na coleta, não uma versão publicamente aprovada pelo Horizon.

| Projeto | Commit | Licença raiz verificada | Titular no arquivo |
|---|---|---|---|
| [AutoClip](https://github.com/Gutsken/Autoclip/tree/5d0eac36fa615b79dd2104083bf273a96f8d68bb) | 5d0eac36fa615b79dd2104083bf273a96f8d68bb | MIT | 2026 Jad Ghazi |
| [Azelia Clips](https://github.com/anju2246/azelia-clips/tree/ebc1d5c4b23bd22a4a8a8d00d0ae71d5d7421b90) | ebc1d5c4b23bd22a4a8a8d00d0ae71d5d7421b90 | MIT | 2025–2026 Inminente Podcast |
| [FunClip](https://github.com/modelscope/FunClip/tree/e728fed0bf61c7a3b1836fd7f1112e1efdd0e5ee) | e728fed0bf61c7a3b1836fd7f1112e1efdd0e5ee | MIT | 2023 Alibaba |

## AutoClip: comportamento no código

- `backend/autoclip/pipeline/highlights.py`: render_window_text marca cada palavra com índice global. build_windows usa 480s com overlap de 60s; LLMProvider recebe janela e retorna índices, não segundos. detect limita concorrência local a 1, hospedadа a 3.
- `providers/base.py`: candidatos validados via Pydantic, início/fim limitados à janela por clamp e retry de formato/schema com erro. Campos editoriais podem ser convertidos para string; nota é coercível/clampada, incluindo frações. Não confundir coerção com evidência editorial.
- `pipeline/transcript.py`: índice recupera tempos das palavras; pontuação sinaliza fim de sentença. O Horizon já fazia equivalente por segmento, com menor granularidade. Não há benefício em trocar timestamp determinístico por tempo gerado.
- `pipeline/boundaries.py`: snap de sentença em raio de 12 palavras; ajuste de duração por fim de frase; silêncio ou padding. Limitações reais: fallback pode aceitar última palavra que cabe sem fim de sentença; refine pode truncar end_s em start_s+max_duration após alinhamento. Portanto a promessa de nunca cortar pensamento tem exceções no próprio código. Não importar esse comportamento.
- `highlights.py`: dedupe de candidatos por IoU de índices >0.4, retém nota maior, repete após refino, ordena nota e corta quantidade. Não rejeita toda interseção temporal; dois cortes podem ter sobreposição abaixo do limiar.
- Identificação temática/qualidade: prompt de hook, independência, payoff e citação memorável. Não há segmentador explícito de tópicos nem crítica separada. Fronteiras linguísticas ajudam a frase, não garantem conclusão narrativa. Dedupe não detecta mesmo conteúdo em tempos diferentes.

## Azelia: comportamento no código

- `packages/clips/curation/agents/finder.py`: sinalizadores textuais, ritmo estimado e estrutura orientam o prompt; chunks de 6000 caracteres com overlap temporal 120s; retorna start_time/end_time em segundos. Dedupe por fração de interseção >0.5 de qualquer intervalo, preferindo o mais longo, não o editorialmente melhor.
- `agents/critic.py`: avaliação separada com contexto e memória opcional de feedback humano. last_response preserva aprovados/rejeitados. CriticResponse.approved_only filtra aprovados na execução normal. Se a chamada falha, retorna objetos NOT approved para revisão; pipeline não os refiltra antes de rank_clips. É uma possibilidade de encaminhar rejeitados no caminho de erro, em vez de garantia de reprovação fechada.
- `agents/ranker.py`: outra chamada atribui dez dimensões e pode gerar captions por corte. Falha devolve nota base 50 e pending_review=True. Não é nota verificada de viralidade. Fonte completa é enviada de novo ao crítico e ranker, diferente da divisão em janelas do Finder: risco de contexto longo no modelo local.
- `curation/pipeline.py`: rejeita end<=start, intervalos curtos extremos e >180s; pode manter fora de faixa pedida como pending_review. Bônus de duração/categoria e ordenação final. Não encontrei nesse caminho uma checagem de timestamps contra limites exatos da transcrição ou dedupe temporal final depois do Ranker. Modelos Pydantic usam floats, não IDs ancorados.
- `signals/structural_analyzer.py` usa palavras indicadoras principalmente em espanhol/inglês, capitalização e pontuação final; não confundir essas regras com detecção semântica de conclusão em português.
- Mudança de assunto fica principalmente no julgamento dos prompts e sinais heurísticos; não há garantia de continuidade semântica. A documentação descreve contexto/fornecedores que variam com configuração; a arquitetura genérica não deve ser presumida equivalente a Qwen MLX offline.

## FunClip: comportamento no código

- `funclip/launch.py` llm_inference envia SRT mais instruções a provedores; AI_clip passa extract_timestamps(LLM_res) ao videoclipper. Não existe Finder→Critic→Ranker nesse caminho.
- `funclip/utils/trans_utils.py`: extract_timestamps extrai padrões [HH:MM:SS,mmm-HH:MM:SS,mmm] por regex. Não prova que horários estão no SRT, nem duração/ordem/finidade em conjunto. proc busca texto normalizado em todas as ocorrências e recupera timestamps; pode devolver mais de uma ocorrência igual, comportamento coberto por tests/test_duplicate_text_matching.py.
- `videoclipper.py`: no caminho textual monta intervalos pelo alinhamento já reconhecido e offsets; no caminho IA usa tempos extraídos e concatena trechos. Clipping de áudio limita índices ao tamanho da mídia; esse clamp não é validação editorial. sort está comentado. Não há classificação, dedupe narrativo, critic ou segmentador temático nesse fluxo.
- Não reaproveitar geração livre de timecodes, reconstrução por string ambígua, persistência com eval nem motores ASR/FFmpeg; incompatíveis com as garantias desejadas.

## Licenças e componentes

Os três módulos editoriais estudados estão cobertos pela licença MIT raiz; FunClip traz também cabeçalho MIT em trans_utils.py. Atribuição/copyright e texto de permissão devem acompanhar cópias substanciais. Licença raiz não cobre automaticamente dependências, fontes, modelos ou marcas. AutoClip menciona fontes Anton/Inter sob SIL OFL, mas árvore fixada só contém LICENSE raiz; não foi obtida autorização de redistribuição de fontes a partir dessa alegação. Pyannote, pesos, SDKs, FFmpeg e serviços externos requerem análise própria de licença/termos antes de qualquer incorporação.

Inventários pyproject.toml/requirements.txt foram lidos: AutoClip traz faster-whisper, MediaPipe, APIs e extras WhisperX; Azelia traz provedores, DB, UI e extras ASR/visão; FunClip traz FunASR, Torch, MoviePy, provedores e Gradio. Não foi feita auditoria completa da cadeia transitiva e dos binários. Resultado: componentes inteiros NÃO liberados para incorporação por esta pesquisa. Nenhuma dependência, fonte, modelo ou trecho de código externo foi incorporado. Reimplementamos somente as ideias de ancoragem por ID, crítica separada e ordenação/deduplicação. O módulo experimental usa a biblioteca padrão e o runtime Qwen/MLX previamente instalado (catálogo/licenças existentes preservados). As licenças integrais estudadas são guardadas junto do manifesto para rastreabilidade, sem alegar aprovação jurídica de distribuição.
