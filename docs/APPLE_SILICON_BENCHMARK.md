# RC6 macOS r3 — benchmark Apple Silicon

Data: 27/10/2026, America/Sao_Paulo. MacBook Pro M5 Pro, 24 GiB, macOS 27.2, ARM64. Benchmark local, sem métricas inventadas de energia/temperatura/utilização da GPU.

## Amostra e método

Mesmo arquivo nos dois backends: tests/fixtures/installed-rc6/two.wav, 51,2013125 segundos, português, duas vozes TTS sintéticas da fixture RC6. Referência textual em two.reference.json; não é corpus de fala natural ou anotação humana de palavras. WER calculado por distância de edição de palavras com NFC/minúsculas e sem pontuação.

CPU: faster-whisper 1.2.1 / CTranslate2 4.8.3, Whisper large-v3-turbo original RC6, execução INT8, 7 threads, beam_size=5, condition_on_previous_text=False. MLX: mlx-whisper 0.4.3 / MLX 0.32.4 / mlx-metal 0.32.4, GPU Metal real Device(gpu, 0), Whisper large-v3-turbo FP16, greedy/temperature=0, condition_on_previous_text=False. A versão MLX não implementa beam search; portanto a comparação não tem parâmetros/precisão numérica idênticos.

Ambos utilizam o Silero VAD original do faster-whisper; o adaptador MLX aplica a mesma coleta de fala e SpeechTimestampsMap para restaurar os tempos originais após remover silêncio. Pesos são conversões distintas da arquitetura Turbo; o CT2 original não foi substituído. MLX usa mlx-community/whisper-large-v3-turbo, revisão a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb, 1.613.977.612 bytes de weights.safetensors, SHA-256 951ed3fc1203e6a62467abb2144a96ce7eafca8fa77e3704fdb8635ff3e7f8a6. Config de 268 bytes; origem/hashes completos em MLX_MODEL_MANIFEST.json.

Uma primeira inferência e duas repetições com modelo já carregado no mesmo processo. “Fria” significa primeiro uso desse objeto/worker, incluindo inicialização pertinente; não significa disco, driver ou sistema operacional sem caches. Não limpamos caches nem alteramos o gerenciamento do macOS. Os benchmarks foram executados antes dos testes de regressão concorrentes.

## Resultados medidos

| Indicador | CPU | MLX |
| --- | --- | --- |
| Carga do modelo | 0,983 s | 0,065 s no worker; inicialização completa do worker 0,660 s |
| Primeira inferência/pipeline | 6,500 s | 3,561 s de inferência; 3,706 s com VAD/IPC |
| Total primeira execução, incluindo carga/inicialização | 7,483 s | 4,366 s |
| Quente 1 | 6,624 s | 0,669 s com VAD/IPC |
| Quente 2 | 7,105 s | 0,671 s com VAD/IPC |
| Média quente comparada | 6,865 s | 0,670 s |
| CPU de processo nas repetições quentes | 692% / 667% | 30,5% / 30,1%, controlador + worker |
| Pico RSS | 2,300 GB no processo | 1,853 GB no worker; 0,142 GB no controlador |
| Pico alocado pelo runtime MLX | Não aplicável | 2,568 GB |
| WER contra referência sintética | 0% nas três execuções | 0% nas três execuções |
| Timestamps | Verificados dentro da duração e ordenados | Verificados dentro da duração e restaurados após VAD |
| Utilização GPU (%) | Não medida | Não medida; dispositivo Metal confirmado |
| Energia/Joules, temperatura e ventoinhas | Não medidos | Não medidos |

Redução média do tempo quente medido: **90,24%**, cerca de 10,25× neste caso sintético. Não generalizar para qualquer áudio. CPU% usa 100% por núcleo, a partir de tempo de CPU de processo/tempo de parede; não representa porcentagem do Mac inteiro. RSS e memória do alocador MLX são contadores diferentes de memória unificada e não devem ser somados como se fossem reservas independentes. A redução de tempo e de CPU foi observada; economia de energia, menor temperatura ou ausência de ventoinhas não foram demonstradas.

Resultados completos, segmentos e texto: logs/rc6-r3-benchmark/cpu-baseline.json, mlx-comparison.json e summary.json. Ferramentas reproduzíveis: tools/benchmark_cpu_macos.py e tools/benchmark_mlx_macos.py, usando a .venv original para manter a camada VAD e comunicar com o runtime MLX isolado.

## Execução pela interface e arquivo longo

Mesma fixture local: CPU 7,40 s e MLX 2,38 s no controlador real, incluindo criação do processo e exportação; não é o mesmo escopo do benchmark de modelo quente. URL HLS própria, idioma automático: 2,53 s, português detectado e TXT/SRT válidos. Áudio português repetido de 360 s: 6,13 s, dois blocos, 70 segmentos, uma carga de backend e interface responsiva. Esses casos ampliam a validação de execução, não comprovam precisão em gravações naturais longas.

Aceleração foi integrada apenas ao ASR simples. Alinhamento e diarização avançados mantêm os motores CPU RC6, sem inferência de compatibilidade MLX para esses recursos.

## Fontes

- Apple MLX Whisper: https://github.com/ml-explore/mlx-examples/tree/main/whisper
- Release mlx-whisper: https://pypi.org/project/mlx-whisper/0.4.3/
- Modelo: https://huggingface.co/mlx-community/whisper-large-v3-turbo/tree/a4aaeec0636e6fef84abdcbe3544cb2bf7e9f6fb
