# 0.9.5 — autenticação e validação Community-1

O login foi confirmado com `hf auth whoami` no ambiente isolado, e o acesso ao Community-1 foi validado. `huggingface_hub` 0.36.2 e `hf.exe` já estavam instalados: nenhum pacote, Python global ou PATH global precisou ser alterado. O comando não era encontrado no PowerShell porque a pasta Scripts desse ambiente não estava no PATH da sessão.

O usuário inseriu seu token numa janela local com campo de senha. O login usa a biblioteca oficial e o cache dedicado do usuário, fora do projeto; não utiliza o Git credential helper. Token nunca foi colocado em código, argumentos de processo, relatórios ou logs. A confirmação de acesso contém somente estados/booleanos. A inferência continua local/offline, sem precisar da credencial nos workers.

## Modelo e correção

Foram baixados 32.832.557 bytes de arquivos oficiais de `pyannote/speaker-diarization-community-1`, revisão `3533c8cf8e369892e6b79ff1bf80f7b0286a54ee`. Pesos e arquivos têm hashes em `data/diarization-095/models/community-1/provenance.json`, reproduzidos no novo checkpoint compacto. Licença declarada CC-BY-4.0; uso autorizado pelo titular da conta. Pesos e cache de autenticação permanecem fora do Git.

Uma falha surgiu no primeiro teste: os hooks do pyannote enviam contadores NumPy `int64`, incompatíveis diretamente com JSON. A correção converte apenas os contadores do backend experimental para números Python. Um teste específico foi acrescentado. Nenhum arquivo de `app/`, modelo Turbo, FFmpeg, Companion ou dependência estável foi alterado.

## Testes

20 testes unitários passaram. Seis execuções completas Community-1 foram realizadas com os arquivos sintéticos locais já autorizados, sem forçar o número de pessoas:

| Amostra | Dispositivo | Vozes da referência → grupos estimados |
|---|---|---:|
| Uma voz, 23,27 s | GPU | 1 → 1 |
| Duas vozes com retorno, 51,20 s | GPU | 2 → 2 |
| Três vozes, PT + EN, 59,79 s | GPU | 3 → 3 |
| Sobreposição, 23,27 s | GPU | 2 → 2 |
| Repetição de 406,11 s | GPU | 2 → 2 |
| Duas vozes, 51,20 s | CPU | 2 → 2 |

A contagem correta não prova atribuição perfeita. Houve um erro na métrica de locutor majoritário por frase no exemplo sobreposto; no teste com três vozes uma frase interceptou mais de um grupo. Os testes sem sobreposição tiveram zero erro nessa métrica majoritária. Essa métrica usa limites de frases TTS e não equivale a DER. ASR misto PT/EN e sobreposição continuam sujeitos aos erros registrados no checkpoint inicial; Community-1 não reescreve texto.

Em 51,20 s sintéticos: Whisper Turbo 2,50 s/GPU ou 8,27 s/CPU; alinhamento 8,14 s/GPU ou 9,03 s/CPU; Community-1 9,34 s/GPU ou 15,25 s/CPU. Tempos incluem importação/carga de modelo em processos separados. A alternativa WeSpeaker anterior não será promovida: havia produzido sete grupos para duas vozes.

## Podcast autorizado

Arquivo local: episódio Pedro Paulo, Flow News #076, duração aproximada 1h25min18s. Foi analisado **somente o intervalo 05:00–10:00**, convertido em áudio mono 16 kHz na área experimental. SHA-256 do original conferido antes/depois; vídeo não foi alterado nem copiado integralmente. Nenhum download público de mídia ou consulta ao YouTube foi realizado.

- 300 s de áudio; dois locutores estimados; 130 segmentos e 789 palavras com intervalos.
- 17 segmentos marcados com ambiguidade/sobreposição, para revisão humana.
- Reconhecimento: 6,89 s; alinhamento: 14,98 s; Community-1: 11,17 s.
- Pico amostrado de RSS por árvore de processo: 1,88 GB. Pico amostrado da GPU inteira: 4.553 MiB, incluindo outros processos; não é VRAM exclusiva do modelo.
- Texto do ASR preservado na associação/exportação. Intervalos por palavra verificados dentro dos 300 s. Não há transcrição humana ou marcação temporal de referência para medir WER, DER ou precisão absoluta no podcast.

TXT/JSON para revisão ficam em `data/diarization-095/runs/podcast-pedro-paulo-gpu/Pedro Paulo - teste 05m00-10m00.*`. Estes arquivos usam o tempo do episódio original, iniciando em 05:00. Os `transcript.*` internos permanecem relativos ao recorte. Nomes são apenas Locutor 1/2; não atribuímos identidades reais às vozes nem sugerimos nomes como confirmados.

## Estado e próximos passos

O critério técnico da prova de conceito foi demonstrado: Whisper Turbo + alinhamento + Community-1 + associação + TXT/JSON funcionam isoladamente, com vozes distintas em referências conhecidas e uma amostra natural. Qualidade da conversa natural ainda requer revisão humana, especialmente nas sobreposições. O cancelamento/retomada anterior preservou ASR; não foi executado novo cancelamento no meio da inferência Community-1, e não há promessa de interrupção imediata de kernel GPU.

Novo checkpoint de fonte sobre `ed6218f`; checkpoint/tag inicial preservados. O app continua 0.9.4, sem integração visual, novo EXE ou instalador. As pendências de distribuição/licenças anteriores não foram alteradas. A futura integração deve usar o esquema de locutores por ID e revisão, preservando TXT/SRT simples e o layout aprovado.
