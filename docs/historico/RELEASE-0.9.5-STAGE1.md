# 0.9.5 — etapa 1: resultado técnico parcial

Foi implementado e executado um protótipo isolado. **O critério de sucesso completo ainda não foi atingido: a diarização automática não está aprovada.** A versão funcional do aplicativo continua 0.9.4, sem qualquer alteração de interface, motores, Companion, executáveis ou instaladores.

O protótipo chama o reconhecimento Whisper Turbo existente, aplica alinhamento WhisperX em português, associa intervalos/locutores e exporta TXT/JSON. Cancelamento e retomada preservaram o SHA-256 e a data do ASR, sem retranscrever. IDs de locutor são separados de nomes confirmados e hipóteses; renomeação é propagada sem ASR. Palavras sem alinhamento ficam sem tempos; não há confiança percentual inventada.

## Resultados locais reais

As vozes são **TTS sintético do Windows**, com referências conhecidas, não conversas naturais. A alternativa WeSpeaker usa embeddings públicos, VAD e agrupamento sem número fixo de pessoas. Ela **não substitui o Community-1** e não detecta sobreposição.

| Amostra | Duração | Locutores reais → estimados | Erros de palavras / referência |
|---|---:|---:|---:|
| Uma voz, GPU | 23,27 s | 1 → 3 | 0 / 38 |
| Duas vozes, GPU e CPU | 51,20 s | 2 → 7 | 0 / 77 |
| Três vozes, PT + EN, GPU | 59,79 s | 3 → 8 | 17 / 94 |
| Sobreposição, GPU | 23,27 s | 2 → 7 | 20 / 57 |
| Áudio repetido, GPU | 406,11 s | 2 → 7 | 5 / 616 |

O reconhecimento permanece intacto; a avaliação mista PT/EN foi executada com idioma pt e não demonstra qualidade multilíngue. O erro da fala sobreposta também não é uma avaliação de ASR multicanal. A alternativa fragmentou uma mesma voz e foi reprovada. Não houve ajuste do número de pessoas para forçar um resultado esperado.

Execuções finais com 51,20 s em português: 77/77 palavras alinhadas, texto ASR preservado e intervalos dentro da gravação. Tempos incluindo importação/carga do modelo em cada processo:

| Etapa | GPU | CPU |
|---|---:|---:|
| Whisper Turbo atual, reutilizado | 2,43 s | 7,84 s |
| Alinhamento | 7,82 s | 9,22 s |
| Alternativa de diarização | 8,35 s | 8,16 s |
| Pipeline completo, parede | 21,77 s | 28,38 s |

Pico amostrado de RSS da árvore de processo: 2,03 GB na execução GPU e 2,30 GB na CPU. Pico amostrado **da GPU inteira**: 4.808 MiB, incluindo outros processos; não é VRAM exclusiva do protótipo. Não há ground truth humano por palavra para afirmar erro temporal absoluto ou ganho de precisão. Os timestamps originais do Whisper permanecem no JSON para comparação.

19 testes unitários aprovados, seis execuções preliminares, duas finais e teste real de cancelamento/retomada. O áudio de 406 s é repetido e não valida conversas naturais longas. Nenhuma consulta ao YouTube, compilação ou instalador.

## Dependências e acesso pendente

Ambiente experimental isolado: 8,41 GB; alinhador PT: 1,262 GB; embeddings WeSpeaker: 26,65 MB. Turbo original de 1,618 GB reutilizado sem cópia. PyTorch 2.8.0/cu128 reconheceu RTX 4090/24 GB; Python 3.12.14, WhisperX 3.8.6 e pyannote.audio 4.0.7, com pip check aprovado. TorchCodec não decodifica com as bibliotecas atuais; envio de áudio PCM como tensor funcionou sem modificar o FFmpeg.

Community-1 ainda não foi baixado nem executado: a [origem oficial](https://huggingface.co/pyannote/speaker-diarization-community-1) exige aceite pelo titular da conta. Pesos/configuração principais publicados somam 32,82 MB. Licença declarada CC-BY-4.0; biblioteca pyannote MIT, WhisperX BSD-2-Clause, alinhador PT Apache-2.0 e WeSpeaker CC-BY-4.0. Detalhes, fontes, avisos e procedimento seguro de preparação em experiments/diarization095/README.md. Nenhuma credencial foi lida ou armazenada. Esta verificação não libera redistribuição de um instalador.

## Arquivos e continuidade

Código e comandos: experiments/diarization095. Testes: tests/test_diarization095.py. Evidências compactas: checkpoints/v0.9.5-stage1. Exemplos reais TXT/JSON do teste sintético ficam em data/diarization-095/runs/final-two-cuda, excluídos do Git. Mostram explicitamente as ambiguidades da alternativa reprovada.

Checkpoint experimental sobre 66c0d5d / v0.9.4-visual-candidate; preservação verificada em preserved.json. Não há integração com a interface ainda. Próximo passo necessário: cópia local autorizada do Community-1 e uma gravação natural local autorizada; repetir os testes de diarização CPU/GPU/sobreposição e revisar tempos por amostragem humana antes de integrar os controles funcionais às duas colunas.
