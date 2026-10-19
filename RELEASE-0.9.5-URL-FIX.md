# 0.9.5 — correção da regressão de transcrição por URL

Base: a028639 / v0.9.5-stage2-integration-candidate. Branch fix/0.9.5-url-runtime. Não há novas funcionalidades, instalação de pacotes ou instalador.

## Causa confirmada

Na 0.9.4, a página chama o próprio EXE com `--transcribe-worker`, que executa app/transcription.py e importa o yt-dlp incluído no pacote. Esse caminho simples continuou igual na 0.9.5. Com opções avançadas, a 0.9.5 inicia **data/diarization-095/env/Scripts/python.exe -m app.advanced_engine**. O adaptador chamava extract_audio nesse processo, antes de delegar as etapas seguintes. O ambiente experimental contém Torch/WhisperX/pyannote, mas não contém yt_dlp. Arquivos locais não passavam pela importação, por isso os testes locais da integração não detectaram a regressão.

Verificação direta: find_spec('yt_dlp') retorna None nesse ambiente. No Python original **.venv/Scripts/python.exe**, o módulo é carregado de **.venv/Lib/site-packages/yt_dlp/__init__.py**, versão de código **2026.08.19**. O diagnóstico do EXE também importou essa versão, com EJS 0.8.0, scripts conferidos, curl nativo e Node v24.19.0. Portanto a causa era seleção do processo para extração avançada, não ausência do yt-dlp no empacotamento nem falha da plataforma.

O PID da tentativa mostrada no print não foi fornecido; não foi inventado. No teste da candidata compilada corrigida, o subprocesso que efetivamente extraiu a URL foi PID **17500**, executando o Python original .venv. Caminho absoluto, PID e caminho do módulo foram recebidos desse subprocesso e registrados nos detalhes/evidências do teste. PIDs são transitórios.

## Correção

- **app/transcription_source.py**: subprocesso pequeno para extração de URL no ambiente original, usando exatamente extract_audio e extraction_options existentes; encaminha progresso, metadados, cancelamento e erros. Confere as dependências nesse próprio processo e valida que o arquivo resultante está na pasta temporária da tarefa.
- **app/advanced_engine.py**: delega somente a extração por URL; processamento local, Whisper, alinhamento e Community-1 permanecem nos caminhos anteriores. Sucesso de etapa agora é explícito no evento, e traceback fica nos detalhes.
- **app/transcription_view.py**: informar CPU/GPU não conclui etapa alguma; só uma preparação realmente bem-sucedida fica verde. Erro inicial marca extração como Falhou e mantém transcrição Aguardando. Valores reais e estado indeterminado são preservados. Mensagem técnica de importação fica nos detalhes, com explicação compreensível na área principal. O anel durante extração acompanha o percentual real informado.
- **app/integration_check_095.py**, **tests/test_advanced_ui.py** e traduções: casos locais por URL, falha controlada, download normal e regressão dos estados. Manifesto de build/checkpoint atualizado.

Não foram alterados app/transcription.py, parâmetros de reconhecimento, modelos, dependências estáveis/experimentais, yt-dlp, Companion, Native Messaging, histórico ou implementação do gerenciador de downloads. Nenhum pacote foi instalado, nem no Python global nem nos ambientes existentes.

## Testes executados

Fonte Qt e **executável corrigido**, cada um com estado próprio e mídia sintética existente de 51,20 segundos:

| Fluxo real no EXE | Resultado | Tempo aproximado |
|---|---|---:|
| Transcrição simples por URL HTTP local | TXT/SRT concluídos | 3,75 s |
| Transcrição avançada por URL HTTP local | Dois locutores, timecodes e TXT/SRT/JSON | 19,98 s |
| Transcrição simples por arquivo local | TXT/SRT concluídos | 2,67 s |
| Transcrição avançada por arquivo local | Dois locutores e timecodes | 18,56 s |
| Download normal pela aba Baixar | WAV de 1.638.486 bytes, verificado por FFmpeg/ffprobe | Aprovado |
| Dependência ausente, induzida somente no QA | Falhou/0% na extração; Aguardando/0% na transcrição; detalhes técnicos preservados | Aprovado |

Os testes por URL usaram um servidor real **somente em 127.0.0.1**, com yt-dlp e transferências reais, sem simular o extrator. Os testes avançados executaram os modelos existentes. A falha de dependência foi provocada apenas no teste por redirecionamento controlado ao ambiente experimental que não tem yt-dlp; a configuração da candidata entregue aponta para o ambiente correto. O servidor local pode registrar conexões de sondagem fechadas pelo extrator; os casos concluíram e seus resultados foram verificados.

**266 testes unitários aprovados e um ignorado**, este exclusivo de CPython 3.10.0/3.10.1. Verificação de imports no ambiente ML confirmou Torch 2.8.0+cu128, torchaudio 2.8.0+cu128, WhisperX 3.8.6, pyannote.audio 4.0.7 e CUDA disponível. Os imports e a execução de alinhamento/diarização passaram sem reinstalação. O caminho existente continua usando PCM/tensor, sem depender de decodificação TorchCodec. Recursos opcionais não usados pelo pipeline não foram reconfigurados.

**Zero solicitações públicas ao YouTube**. Estes testes comprovam a correção de importação, a extração por URL, a integração e o EXE; não comprovam disponibilidade atual de um vídeo específico, autenticação ou desafios da plataforma. Não foram lidos cookies, sessões ou tokens. Os limites anteriores de alinhamento em português e de runtime local reutilizado permanecem.

## Candidata e recuperação

Pasta: `dist/HorizonteDownloader-0.9.5-url-fix`. Abra **Abrir Horizonte 0.9.5.cmd**. O EXE conserva o nome legado HorizonteDownloader-0.9.3.exe, com versão de produto 0.9.5. A configuração advanced-runtime.json aponta para este workspace; estado próprio em candidate-state. Feche a candidata anterior antes de testar esta, para distinguir as janelas. Não houve alteração da instalação estável ou registro do Companion.

Evidências completas ficam em data/url-fix-095; resumo e hashes em checkpoints/v0.9.5-url-fix. Tag técnica prevista v0.9.5-url-runtime-fix-candidate, preservando o checkpoint anterior e um bundle incremental de fonte. Candidata ainda depende dos recursos locais existentes e não é uma distribuição independente para outro PC.
