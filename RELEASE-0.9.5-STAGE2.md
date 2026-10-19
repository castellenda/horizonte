# Horizonte Downloader 0.9.5 — candidata de integração avançada

Integração incremental sobre a prova de conceito aprovada 6194bc8. O layout responsivo, o texto como prioridade, a marca, o anel e os botões existentes foram preservados. Sem alteração de Companion, motores de download, FFmpeg, CUDA, dependências estáveis ou instalação anterior. Nenhum instalador novo.

## Uso

Na aba Transcrever, selecione o arquivo ou analise o link como antes. Ative **Identificar locutores** e/ou **Incluir timecodes**, opcionalmente informe a quantidade esperada (zero = automático). **Processar trecho** aceita HH:MM:SS e conserva o tempo do arquivo original. Analisar não inicia a transcrição. Com as duas opções desligadas, o motor simples não passa pelo alinhamento ou pelo pyannote.

Após concluir: selecione o participante para renomear, ouvir até oito segundos ou unir grupos. Posicione o cursor na fala e use **Corrigir fala**; parágrafos agrupados permitem escolher a fala original ou o parágrafo inteiro. **Desfazer revisão** restaura a revisão anterior. **Salvar alterações** conserva as revisões; **Abrir resultado** reabre JSON sem inferência. As opções de locutores/timecodes no texto também controlam a cópia; o aviso Copiado! existente não foi alterado. Exportar permite TXT, JSON estruturado, SRT e VTT. Não sobrescreve outros arquivos/resultado de outro ID.

O resultado mantém texto, segmentos, palavras, horários, candidatos e sobreposições originais. Nomes/uniões/correções ficam numa camada separada com histórico. Há cópia original imutável e hash no diretório do projeto. IDs são locais à gravação; não são identidades reais ou biometria entre arquivos. Não implementamos hipóteses de nomes sem evidência. Parágrafos consecutivos são agrupados apenas para leitura, sem apagar segmentos ou tempos. O texto usa um único editor, inclusive em gravações longas.

## Executável e runtime

Pasta de teste: `dist/HorizonteDownloader-0.9.5-stage2`. Executável `HorizonteDownloader-0.9.3.exe`, Product/FileVersion **0.9.5.0**. O nome histórico é mantido pela compatibilidade existente, não indica código 0.9.3. Estado e IPC próprios em candidate-state; não registra outro host nem substitui o aplicativo estável.

`advanced-runtime.json` aponta para este workspace e reutiliza data/diarization-095/env, modelos autorizados e o Python original .venv. A interface e o modo simples são compilados; o avançado delega ao runtime isolado já validado. Esta candidata foi preparada para **esta máquina**, sem copiar mais de 8 GB de runtime. Não é distribuição autônoma para outro PC. Não mover/apagar os recursos referenciados. Recursos ausentes produzem aviso claro e não impedem o modo simples. Inferência offline, sem consultar token/cookies/sessões.

O alinhador presente e validado é **português**. Detecção automática do áudio PT funciona; outro idioma de áudio no modo avançado informa essa limitação. Os quatro idiomas da interface continuam disponíveis, e a transcrição simples mantém seu suporte anterior.

## Validação e desempenho

Resultados e números finais em checkpoints/v0.9.5-stage2/validation.json. Evidências brutas, imagens e projetos ficam em data/integration-095 (ignorados no Git). Suíte unitária, teste Qt da fonte e teste Qt do executável são registrados separadamente. Não houve consultas públicas de mídia nem novos downloads de modelos. O original do podcast é somente leitura.

A amostra de podcast usa apenas 05:00–10:00 do episódio, não o episódio inteiro. Vozes sintéticas têm referências de frases; a contagem e a comparação com a PoC não provam DER/WER humano. Sobreposição mantém erros conhecidos. Revisão de qualidade por uma pessoa continua necessária. Abertura do player foi validada por produção real da amostra e confirmação da chamada ao Windows, não por escuta humana. Screenshots/Qt validam responsividade lógica; monitores físicos/DPI variados não foram exercitados nesta etapa.

Cancelamento validado na passagem para alinhamento, seguido de retomada sem recalcular o ASR. Interrupção no meio de um kernel Community-1 não foi medida; não prometemos parada instantânea da GPU. Áudio preparado e checkpoints avançados são retidos localmente para revisão/retomada; somente os temporários de extração do fluxo original são limpos. Considerar esse espaço ao processar gravações extensas.

## Modelos e distribuição

Whisper Turbo original, WhisperX 3.8.6, pyannote.audio 4.0.7 e Community-1 já autorizados; nenhuma reinstalação. Proveniências e hashes permanecem nos manifestos da etapa 1. Licenças declaradas nessas cópias: WhisperX BSD-2-Clause, pyannote.audio MIT, alinhador PT Apache-2.0 e Community-1 CC-BY-4.0. Aceite pessoal do modelo não é liberação automática de todo um instalador. Redistribuição futura precisa montar runtime privado versionado, atribuições e avisos de bibliotecas/modelos, conferir condições e resolver a barreira de fontes correspondentes existente. Não distribuir caches de credenciais nem exigir configuração manual do Hugging Face do usuário final. Nenhum token está no código, logs, Git ou candidata.

## Componentes alterados

- app/advanced_engine.py e app/advanced_runtime.py: adaptador local, descoberta de recursos e eventos, com backends existentes.
- app/transcription_project.py: documento editável/exportações sobre dados originais preservados.
- app/advanced_controls.py, transcription_layout.py e transcription_view.py: opções, participantes, revisão e integração QProcess.
- app/transcription.py: somente captura opcional do idioma detectado para o caminho avançado; parâmetros Whisper inalterados.
- experiments/diarization095/backends.py e pipeline.py: opções de trecho/contagem/idioma e encaminhamento de progresso/cache, sem novo algoritmo.
- app/i18n.py, traduções, versão visual, bootstrap da candidata, build incremental e testes/checkpoints.

A aprovação humana da integração e uma distribuição independente ficam para a próxima etapa. Os checkpoints/tag da PoC e da 0.9.4 permanecem recuperáveis.

## Números desta execução

264 testes unitários aprovados; um ignorado por ser exclusivo de Python 3.10.0/3.10.1. Dez cenários completos no EXE, dois reexecutados no EXE final após ajuste de tradução; oito combinações de idioma/tamanho em cada bateria visual.

| Cenário no EXE | Tempo total (s) | Locutores estimados |
|---|---:|---:|
| simple | 5.26 | — |
| two | 25.12 | 2 |
| single | 24.03 | 1 |
| three | 25.27 | 3 |
| overlap | 27.00 | 2 |
| timecodes-only | 14.72 | 0 |
| long | 37.67 | 2 |
| two-cpu | 38.91 | 2 |
| cancel-resume | 27.98 | 2 |
| podcast | 40.20 | 2 |

Tempos totais incluem análise, cargas, processos e exportação; não são somente inferência. Amostra de 51,20 s: simples 5.26 s e avançado GPU 25.12 s. Pico RSS amostrado por etapa: 3.22 GiB; GPU inteira: 5088 MiB (inclui outros processos). Na reconferência do EXE final, árvore completa UI+adapter+workers: 2.30 GiB RSS somado, com páginas compartilhadas possivelmente contadas mais de uma vez.

Sete comparações reais contra a PoC: texto, quantidade de palavras, atribuições após permutação de IDs, sobreposição/ambiguidade e todos os tempos comparados idênticos (diferença máxima 0 s), inclusive CPU e podcast com offset de +300 s. Isso preserva também os erros já conhecidos. Podcast: 130 segmentos, 789 palavras, dois locutores estimados. Interface respondeu a cada ~50 ms; maior intervalo observado na bateria completa: 0.141 s. Teste adicional renderizou 10.000 falas sem criar widgets por fala.
