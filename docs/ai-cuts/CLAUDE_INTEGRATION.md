# Motor editorial independente — contrato v1

Implementação em `ai_cuts`, sem imports do aplicativo. Base isolada `713e9f3` registra os arquivos versionados presentes da R4 mais seus módulos Python novos; não representa build ou promoção da R4. Repositório principal e candidata originais não foram editados.

## Chamada

Usar o Python existente `/Users/castellen/Developer/Horizonte-Downloader/shared/ai-cuts/runtime/bin/python`, cwd da branch feature/ai-cuts-engine:

```sh
"/Users/castellen/Developer/Horizonte-Downloader/shared/ai-cuts/runtime/bin/python" -m ai_cuts entrada.json --model light --count 3 --min-duration 25 --max-duration 180 --timeout 600
```

`advanced` seleciona 8B; `light`, 4B. Não instalar dependências. Não copiar runtime/modelos para candidata ou app. `--resources` aponta apenas para instalação local com catalog.json. Inferência offline, trust_remote_code=False, nenhum download programado.

Entrada UTF-8: lista de `{start: segundos, end: segundos, text: string}` ou `{segments: [...]}`; SRT por extensão .srt; `-` recebe JSON pelo stdin. Segundos absolutos da mídia original; tempos finitos, positivos/zero, ordenados. Sobreposição de falas é aceita, mas cortes que atravessam falas parcialmente são rejeitados. IDs internos são índices normalizados, não IDs persistidos do Horizon.

Adaptador R4: extrair `project['document']['segments']`, usando start/end e texto efetivo revisado (consultar `app/transcription_project.py` para resolver revisões). Não enviar projeto inteiro, caminhos pessoais nem mídia. `project['source']` fica no chamador. Limites são por segmento; tempo por palavra não é utilizado neste motor.

Stdout contém um objeto JSON final; stderr contém progresso JSON por janela e mensagens de bibliotecas. Ler ambos concorrentemente para evitar bloqueio. schema_version=1; status=ok/partial/error/cancelled; suggestions lista. Cada sugestão tem title, start, end, reason, confidence=null e structure.beginning/middle/end, cada parte com segment_id/start/end/text copiados da entrada. O intervalo é contínuo: os três marcadores não são uma montagem de falas.

Saída parcial é válida, pode conter zero sugestões e warnings. Nunca preencher artificialmente a quantidade solicitada. Exit 0=resultado válido (inclusive partial), 1=erro, 130=cancelamento. Erros de argumentos do argparse usam exit 2 e stderr, sem JSON. O chamador deve validar exit e schema antes de consumir resultados. Uma exceção catastrófica/GPU kill pode terminar sem JSON.

Cancelar com SIGTERM/SIGINT, aguardar até 10 segundos e aplicar kill se necessário; sempre wait/reap. `--timeout` é cooperativo durante geração e entre janelas; o chamador deve aplicar limite externo para carga/prefill ou chamada nativa bloqueada. Em cancelamento não consumir sugestões parciais. finally descarrega modelo/cache; saída do subprocesso libera todo o espaço de memória do processo. Uma tarefa MLX por vez no integrador evita concorrência de memória; este CLI não gerencia a fila global.

Após revisão humana, intervalo pode alimentar `transcript_clip.new_job` para arquivo local ou `download_record` para URL, respeitando validações de origem e tarefa da R4. Download arredonda início para baixo e fim para cima em segundos inteiros. Corte local usa milissegundos. Não importar UI para rodar o motor. A integração permanece tarefa posterior do Claude.

## Estratégia e limites

Janelas limitadas por caracteres e também checadas em 8192 tokens incluindo resposta; sobreposição temporal tenta cobrir a duração máxima, limitada pelo orçamento da janela. Cada janela pode ter uma segunda tentativa se JSON/semântica inválidos. Falhas são relatadas, sem heurística se passando por IA. Segmento maior que orçamento é erro explícito: dividir upstream. Histórias maiores que janela podem perder contexto. Transcrição máxima 20M caracteres; SRT não suporta marcações extras após timestamp.

Sugestões são selecionadas em ordem de janelas/resposta, sem ranking global de qualidade; interseções são descartadas estritamente. Conteúdo repetido em intervalos distintos não tem deduplicação semântica. Quantidade máxima 50, até oito candidatos por janela. Títulos e justificativas são gerados, não fatos verificados. Contexto/instruções maliciosas recebem isolamento por prompt, sem garantia contra prompt injection. Validação de estrutura garante origem/ordem e não qualidade narrativa; revisar antes de exportar. Nenhuma avaliação com transcrição pessoal, podcast ou vídeo externo nesta etapa.
