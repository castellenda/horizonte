# Variante experimental — integração e reprodutibilidade

Base imutável: ebefabb, branch original feature/ai-cuts-engine. Worktree experimental: experiment/ai-cuts-editorial-review. ai_cuts foi preservado byte a byte. Nada nesta branch é uma versão nova do Horizon.

Use o mesmo Python instalado em shared/ai-cuts/runtime/bin/python. Substitua somente `-m ai_cuts` por `-m ai_cuts_experiment` para avaliar a variante. Mesmos argumentos (JSON/SRT/stdin, model, count, min/max-duration, window-chars, timeout, resources), mesmos códigos de saída e mesmo JSON schema_version=1. Não há novos argumentos ou campos obrigatórios na saída. stdout contém apenas resultado final; stderr mistura eventos JSON e possíveis logs de bibliotecas, devendo ser drenado concorrentemente.

Finder e Critic são etapas sequenciais do mesmo modelo selecionado; nenhum segundo modelo é carregado. Ranker é função determinística sobre notas editoriais provisórias (context + development + 2*closure). Não há probabilidade/confidence calculada; confidence permanece null.

Finder percorre janelas com sobreposição limitada a 50% do orçamento serializado quando o overlap temporal não cabe. Esse limite melhora avanço, mas NÃO garante cobertura de toda história atravessando a borda. Uma fala maior que orçamento é erro explícito. Validador herdado confere IDs, timestamps finitos, duração, falas parcialmente sobrepostas, título/justificativa e estrutura. Regra experimental adicional rejeita lacunas sem transcrição >3s; pausas legítimas podem ser rejeitadas. Não é análise acústica.

Revisão v1 (preservada em benchmarks/editorial/variant_v1.py): Finder livre por IDs e Critic via vizinhos externos. Nos logs o Critic atribuiu resultados externos ao corte, portanto esse caminho foi rejeitado.

Revisão v2: enumera intervalos determinísticos válidos por início/finais, para reduzir aritmética e cópia dos IDs exemplificados pelo prompt; o Critic recebe somente segmentos do corte e deve copiar integralmente a última fala em ending_text, além de citar os três IDs. Texto final copiado é verificado, mas a semântica de reason ainda pode inventar conclusões. Notas inteiras 0..4; todos os critérios devem atingir >=3. Há até uma repetição por etapa inválida. Não há fallback que aprove cortes quando o crítico falha.

Ranker ordena todos os aprovados, rejeita qualquer interseção temporal e similaridade de conjuntos de 4-gramas >=0.65. Isso identifica repetição lexical, sem garantir dedupe por paráfrase. Critic revisa no máximo 24 candidatos distribuídos ao longo da fonte; orçamento excedido gera warning. Proximidade lexical não prova equivalência de assunto. Finder pode não gerar candidato relevante e Critic não pode recuperá-lo.

Deadline e cancelamento seguem a implementação original: timeout cooperativo entre janelas/chamadas e durante streaming; não interrompe imediatamente carga/prefill nativo. Integrador deve usar subprocesso, drenar stdout/stderr, aplicar tempo externo, SIGTERM, aguardar e kill/reap se necessário. finally descarrega modelo, sincroniza e limpa cache; saída libera o processo. Não executar 4B/8B ou dois jobs simultaneamente sem uma política externa de memória.

## Reprodução

- `python -m unittest discover -s tests -p 'test_ai_cuts*.py'`: regressões original + experimental, sem GPU.
- `python benchmarks/editorial/create_corpus.py`: gera fixtures sintéticas e anotações prévias.
- Runtime existente: `python benchmarks/editorial/compare.py`: matriz 3 casos × 2 modelos × 2 variantes, sequencial, preserva JSON e logs. Fazer cópia do diretório de resultados antes de repetir.
- `python benchmarks/editorial/compare_real.py`: depende de work/private-editorial/real_authorized.json e da autorização da fonte; dados reais ficam fora do Git. Não buscar vídeos nem retranscrever.
- `python benchmarks/editorial/lifecycle.py`: cancelamento e timeout de ambos os CLIs.
- Resultados da v1 estão separados dos da v2. v1 usa variant_v1.py e os mesmos fixtures; para reproduzi-la, apontar run no worker para esse módulo. Não executar scripts de repositórios externos.

## Limites de medição

Tempo inclui importações, carga, geração e descarga do processo, uma execução por célula; não é benchmark estatístico. pico MLX é resetado depois da carga e mede inferência, não pico transitório de carregar pesos; RSS é pico do processo medido por resource no macOS (bytes). Não somar MLX e RSS, pois memória unificada pode ser contabilizada nas duas medidas. Janelas limitadas por caracteres não são garantia de tokens: herdamos teto de 8192 tokens com resposta. Mapa de intervalos pode crescer quadraticamente em segmentos por janela; nova revisão deve limitar custo e garantir orçamento de tokens antes do Finder. Qualidade, validade estrutural e consumo são medidas diferentes.
