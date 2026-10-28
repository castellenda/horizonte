# Horizonte Downloader RC6 — primeira execução macOS

**Revisão vigente: macOS r3 — ASR simples com MLX/Metal, fallback CPU e controles de processamento corrigidos. Relatório e limites na seção r3 ao final.**

**Atualização vigente: macOS r2 — Companion Brave, IA simples/avançada CPU e áudio CoreAudio testados. Veja a seção “Atualização macOS r2” ao final; ela substitui as pendências já resolvidas do registro inicial.**

Data: 27/10/2026, America/Sao_Paulo.

**Resultado: a interface original RC6 abriu no macOS ARM64 e o percurso local de downloads foi exercitado com sucesso.** É execução pelo fonte, não `.app` empacotado nem distribuição aprovada. A RC6 é uma candidata integrada; não foi encontrada edição Core separada. “Core” nesta etapa descreve o subconjunto de interface/downloads testado, sem remover a tela ou os recursos de IA existentes.

## Integridade e preservação

O único pacote localizado continua sendo `(macOS) Horizonte Downloader-20261027T213605Z-1-001.zip` de Downloads, 48.939.602 bytes, SHA-256 `e8d5adb2415b36a9a958de082ea6e714a630180ea6a1c6a82c7a6ed69c3f1bcc`. Não foi recebido SHA-256 externo Windows. CRC de todas as entradas passou; a estrutura do ZIP foi achatada durante etapa de transferência não identificada. O ZIP recebido **não é estruturalmente fiel** ao manifesto original e não passou a ser declarado íntegro por conveniência.

Foi possível recuperar a árvore fiel por evidência independente dentro do próprio pacote: `history/Horizonte-RC6-complete.bundle`. O bundle passou `git fsck --full`, e a tag RC6 resolve para `c055597b6dd456bf133fbb8e2177fe09dcf87a0c`. Todos os **755 arquivos versionados** desse commit coincidem com os hashes do manifesto transferido, incluindo os dois CMD ausentes da pasta achatada. Os demais recursos foram mapeados pelo SHA-256 e restaurados nos caminhos exatos de `SHA256SUMS.txt`, sem escolher arquivos por semelhança de nome.

Antes de qualquer adaptação, os **909 arquivos listados no manifesto foram conferidos 909/909** na cópia recuperada, além do próprio SHA256SUMS.txt, totalizando 910 arquivos de conteúdo do backup. As verificações comprovam consistência com os metadados recebidos; não substituem um hash externo confiável do Windows. `logs/RC6_RECOVERY.json` registra a recuperação. Os hashes originais no manifesto não foram atualizados para esconder as mudanças posteriores de portabilidade.

Originais em Downloads e `backup/RC6-recebido-20261027/` permaneceram intactos. A cópia em backup permanece somente leitura. Não foram modificados projeto Windows, ZIP, branch/tag RC6 ou histórico anterior. Nenhum remoto foi configurado: a origem local criada no clone foi removida. O repositório possui somente configurações locais de segurança; hooks estão desativados na cópia de trabalho.

## Cópia de trabalho e checkpoint inicial

- Projeto: `/Users/castellen/Developer/Horizonte-Downloader/source/RC6-macos`.
- Branch local: `macos/rc6-port`.
- Base original: `c055597b6dd456bf133fbb8e2177fe09dcf87a0c` / `v1.0.0-rc6`.
- Checkpoint criado antes das alterações: `macos-rc6-original-20261027`.
- Histórico completo recebido foi mantido no clone local; nenhuma versão anterior foi usada para substituir arquivos RC6.
- Arquivos extras `docs/`, `history/`, `tests/fixtures/` e `SHA256SUMS.txt` vieram da recuperação do pacote, não de modificações do usuário. Permanecem preservados e são identificados pelos hashes originais. Payloads e fixtures não são adicionados indiscriminadamente a commits novos.

O verificador original `tools/check_checkpoint.py` foi inspecionado e executado antes das alterações: os 754 hashes de fonte/build que ele examina coincidiram e tag/HEAD eram RC6; o resultado geral foi FAIL apenas por arquivos extras não rastreados restaurados do backup. Isso foi investigado, não contornado apagando recursos ou reescrevendo o manifesto.

## Ambiente utilizado

macOS 27.2, build 26B123, Apple M5 Pro, 24 GiB. Python, Node, FFmpeg e FFprobe são ARM64; Python em execução confirmou `arm64`. Espaço disponível no diagnóstico final: aproximadamente 801 GiB.

| Ferramenta | Versão / caminho |
| --- | --- |
| CLT / SDK | CLT 27.0, `/Library/Developer/CommandLineTools` e `SDKs/MacOSX.sdk` |
| Git / Homebrew | Apple Git 2.54.0; Homebrew 7.0.11 |
| Python usado | 3.12.16, `/opt/homebrew/bin/python3.12` |
| Ambiente isolado | `source/RC6-macos/.venv/bin/python` |
| Node usado por EJS | 24.22.1, `/opt/homebrew/opt/node@24/bin/node` |
| FFmpeg / FFprobe | 9.0.2, `/opt/homebrew/bin/ffmpeg` e `/opt/homebrew/bin/ffprobe` |
| Deno | 2.9.8, já instalado; não foi imposto ao runtime RC6 que usa Node |

Instalados nesta execução: Python 3.12 e Node 24 pelo Homebrew com dependências transitivas. Python Windows observado era 3.12.14 e Node 24.19.0; no Mac foram usadas as revisões estáveis disponíveis das mesmas séries, registradas explicitamente. Python 3.11 anterior e Python Apple foram preservados. Não foram instalados Rosetta ou Xcode completo.

Bibliotecas instaladas **somente na .venv**, com versões centrais iguais à RC6 e constraints do lock original: PySide6-Essentials 6.12.0, shiboken6 6.12.0, yt-dlp 2026.8.19, yt-dlp-ejs 0.8.0, curl_cffi 0.16.3. Dependências resolvidas: brotli 1.2.1, certifi 2026.2.25, cffi 2.1.1, charset-normalizer 3.5.2, idna 3.10, mutagen 1.48.1, pycparser 3.0, pycryptodomex 3.24.1, requests 2.32.4, urllib3 2.5.0 e websockets 17.3. Todos vieram de wheels; `pip check` passou. Brotli/websockets não estavam fixados no lock Windows examinado e foram resolvidos pelos extras solicitados no requirements original; o snapshot macOS registra suas versões.

Não foram instalados PyInstaller (nenhum build solicitado), faster-whisper/CTranslate2, PyTorch, WhisperX, pyannote, modelos ou novos backends de IA nesta execução. A transcrição importa seu motor sob demanda e continua pendente; não foi removida nem simulada.

## Auditoria dos componentes reais

- Inicialização fonte: `main.py`; produção empacotada: `entry/production.py`. Interface: `app/ui.py` → `app/interface.py`, tema/assets existentes e `transcription_view.py`.
- Downloads: `app/worker.py`, `catalog.py`, `playlists.py`, `playlist_queue.py`, `verification.py`, yt-dlp/FFmpeg. Fila persistente: `download_queue.py`; controlador Qt/QProcess: `queue_view.py`.
- Histórico e preferências: SQLite em `app/storage.py`. Recursos visuais: `assets/`; traduções `translations/`, quatro idiomas documentados na RC6, sem alterar os catálogos.
- Transcrição simples: `app/transcription.py`, faster-whisper/CTranslate2. Avançada: `advanced_engine.py`, `advanced_runtime.py` e `experiments/diarization095/`, WhisperX/pyannote/Torch. Backend atual CUDA/CPU, sem Metal/MLX implementado.
- Reprodução de revisão: `app/review_audio.py`, waveOut Windows; tempo/atempo em `review_player.py` e `review_tempo.py`.
- Companion: `companion/extension/`, protocolo em `companion/protocol.py`, servidor Qt em `app/companion_bridge.py`, host em `companion/native_host.py`. Registro `companion/install.py` usa winreg; transporte de cliente em `companion/windows.py` continua Win32 fora da adaptação de identidade.
- Build Windows: `.spec`, `tools/build_code_update.py`, `build_companion.py`, `package_advanced_runtime.py`, Inno/CMD/PowerShell. Nenhum desses scripts de instalação/build foi executado. Não existem alvos Core/AI separados implementados nesta RC6.

## Adaptações mínimas aplicadas

| Arquivo | Mudança específica de macOS |
| --- | --- |
| `companion/windows.py` | Identidade local `uid:<UID>` no Mac, preservando SID no Windows. Permite a instância única e o servidor QLocalServer já existentes; não implementa o host externo Native Messaging |
| `app/paths.py` | Dados em `~/Library/Application Support/Horizonte Downloader`, destino padrão `~/Downloads/Horizonte Downloader`, overrides de teste preservados; nomes de ferramentas sem `.exe` e fallback Homebrew local |
| `app/runtime.py` | Descoberta de Node ARM64 empacotado, Homebrew Node 24 ou PATH do processo, mantendo EJS/Node e o comportamento Windows |
| `app/desktop.py` | Revelar arquivo no Finder por `open -R`, com argumentos separados e validação de arquivo preservada |
| `requirements-macos-core.txt` e lock macOS | Perfil de dependências para primeira execução fonte de interface/downloads; não cria outra edição do produto nem altera o lock Windows |

Não foram modificados visual, cores, layout, versão 1.0.0 RC6, regras de seleção, worker de download, esquema de histórico, protocolo, IDs da extensão ou motor de transcrição. O aviso Qt sobre a fonte Segoe UI ausente foi registrado; a interface usa fallback do sistema e não foi redesenhada.

## Testes realmente executados

1. **Primeira tentativa com fonte original:** falhou com `OSError: Windows required`, originado na identidade SID usada pela instância única. Log `logs/RC6_FIRST_LAUNCH.txt`.
2. **Interface após adaptação:** janela Cocoa real visível, ícone de tray ativo, captura real em `logs/rc6-macos-ui-test/RC6-primeira-interface-macOS.png`. Sem mock de interface.
3. **Navegação:** Baixar, Histórico, Configurações, Sobre e Transcrever renderizaram; capturas em `logs/rc6-core-integration-02/`. Isso não valida transcrição/IA.
4. **Downloads reais pela fila e QProcess originais:** MP4 e MKV por HTTP local; MP3 e M4A por HLS local com codecs declarados. Mídia sintética gerada para os testes, servidor limitado a 127.0.0.1. Quatro saídas finalizadas, verificadas pela RC6 e novamente decodificadas com FFmpeg; quatro registros no histórico.
5. **Fila/persistência:** tarefa mantida pendente durante pausa; cancelamento de worker durante transferência real com status cancelled e sem falso histórico; erro HTTP 404 com status failed; URL `file:` recusada; preferências e quatro registros de histórico sobreviveram à recriação da janela/Store. Fixture original do teste permaneceu intacta.
6. **Ciclo de vida real `main.py`:** inicialização, segunda invocação retornando à mesma instância, ocultação mantendo processo, restauração da janela oculta e encerramento normal com código zero passaram. Evidência `logs/rc6-lifecycle-test/results.json`.
7. **Diagnóstico offline do runtime:** bibliotecas nativas curl_cffi, alvos de impersonação disponíveis, hashes dos scripts EJS e versão esperada 0.8.0, execução Node com permission probe e localização FFmpeg/FFprobe passaram. Isso não testa rede de impersonação, desafio YouTube ou sites públicos.
8. **Testes originais:** `test_planning.py`: 10/10 passaram (formatos/DRM/resolução/URL/persistência). `test_download_0911.py`: 8 testes, 1 passou, 1 falhou e 6 deram erro. A mesma falha e os mesmos seis erros foram reproduzidos no commit original RC6 extraído em diretório temporário, sem adaptação. Referem-se a contratos antigos como `download_workspace` e `QInputDialog` ausentes. Não foram removidos, corrigidos artificialmente nem declarados aprovados.
9. **Primeiro ensaio de mídia:** áudio a partir de MP4 direto com metadados desconhecidos foi recusado pela política existente. O ensaio está preservado em `logs/rc6-core-integration/results.json`; o segundo usa HLS com codecs declarados. Não houve mudança do seletor para aprovar o teste.

Resultados completos: `logs/rc6-core-integration-02/results.json` (ok=true) e `logs/rc6-lifecycle-test/results.json` (ok=true). Os testes de HTTP local não comprovam acesso a YouTube/Vimeo, playlists públicas ou todos os extratores. Não foram testados cancelamento durante conversão FFmpeg, consumo prolongado, sleep/wake ou desempenho de IA.

## Como abrir agora

Na raiz de desenvolvimento, abrir `Abrir Horizonte RC6.command` pelo Finder executa o fonte verdadeiro com o ambiente isolado. É um atalho de desenvolvimento via Terminal, **não um aplicativo .app final**. Alternativamente:

```sh
cd ~/Developer/Horizonte-Downloader/source/RC6-macos
.venv/bin/python main.py
```

Os dados normais usam Application Support; os testes foram isolados em `logs/` e não aparecem como histórico de uso normal. Fechar a janela pode ocultá-la na bandeja, conforme comportamento RC6; usar “Sair completamente” para encerrar.

## Pendências e próximos passos

- **IA simples:** validar wheels nativos das versões RC6, instalar somente no ambiente adequado e restaurar Whisper Turbo pela revisão/hash do `MODEL_RESTORE_INVENTORY.json`. Testar CPU primeiro, consumo de memória, cancelamento e exportação. CUDA não é utilizável no Mac.
- **IA avançada:** avaliar matriz ARM64 de WhisperX, Torch/torchaudio/torchcodec, pyannote e alinhador PT em ambiente separado. Community-1 exige condições/acesso do proprietário. Não baixar usando tokens do backup nem trocar para MLX/Metal sem comparação de compatibilidade/precisão/desempenho.
- **Áudio de revisão:** implementar e testar backend macOS preservando relógio real, buffers limitados, Unicode, seek, pausa, offsets e atempo; waveOut atual não funciona no Mac. Não silenciar a funcionalidade nem criar relógio fictício.
- **Companion externo:** adaptar transporte cliente/registro winreg para macOS, manifestos por navegador, host ARM64, caminhos e instalação/reparo com proteção de outros proprietários. UID/Qt local e instância única passaram; conexão navegador→host→app ainda não foi testada nem registrada.
- **Downloads públicos e robustez:** testar provedores permitidos, playlists/Mix reais, etapas de cancelamento envolvendo processos filhos, permissões macOS e suspensão, sem confundir resultados locais com cobertura universal.
- **Build:** ainda não há `.app`, `.dmg`, ZIP distribuível ou assinatura. PyInstaller e packaging macOS serão outra etapa; sem assinatura paga, ad hoc não equivale a Developer ID/notarização.

Estado atual: **primeira execução fonte e downloads locais funcionais; portabilidade parcial, não pronta para distribuição ou IA/Companion completos.**

## Checkpoint técnico desta execução

Tag local planejada ao concluir a revisão: `macos-rc6-source-run-20261027`, na branch `macos/rc6-port`. É checkpoint de execução fonte, não nova versão ou aprovação de distribuição. O commit efetivo e a verificação do bundle incremental constam em `logs/RC6_MACOS_CHECKPOINT.json`.


# Atualização macOS r2 — Companion, IA e áudio — 27/10/2026

**Estado atual: Companion real no Brave, transcrição simples/avançada em CPU e reprodução de revisão nativa validados nos testes descritos abaixo.** Esta seção substitui as pendências resolvidas do relatório anterior; não é uma aprovação de distribuição. Identificação visual RC6 preservada, sem nova edição Core/AI ou alteração do layout. Checkpoint de desenvolvimento: macos-rc6-r2-20261027.

## Proteção e backup

Antes das alterações, revisão aba42aa, checkpoint macos-rc6-r2-prechange-20261027 e backup completo restaurável em `/Users/castellen/Developer/Horizonte-Downloader/backups-rotativos/20261027T220001Z-aba42aa0`. Foram verificadas 6154 entradas, snapshot ZIP, manifesto, bundle Git, restauração em pasta temporária e imports da venv restaurada. O original RC6 em backup/ não foi alterado. Política e ferramenta automática para as próximas atualizações: docs/BACKUP_POLICY.md e tools/backup_macos.py. Não há rotativo anti-anterior; portanto nenhum backup antigo será removido nesta primeira rotação.

## Companion

Causa: só havia adaptação UID/servidor Qt. Faltavam manifestos macOS, executável do host, configuração de desenvolvimento, transporte cliente QLocalSocket e verificação de identidade fonte. O host original exigia .exe, SID/pipes Win32 e winreg.

Implementados companion/macos.py e macos_transport.py; dispatch macOS no host original; UID/namespace baseado no caminho canônico real de dados; identidade verificada por entrypoint e interpretador fonte (ou executável real em modo bundle); framing/protocolo/ID mngcnjnknimoicjclmkmmkphgekjpepb e host com.horizonte.downloader preservados. stdio do navegador não é herdado pela GUI. O host é um launcher restrito para a venv ARM64, com origem autorizada validada pelo host original; nenhum serviço de rede foi aberto.

Manifestos por usuário em BraveSoftware/Brave-Browser/NativeMessagingHosts e Google/Chrome/NativeMessagingHosts, sob ~/Library/Application Support. Executável/configuração em ~/Library/Application Support/Horizonte Downloader/companion. O instalador preserva registros anteriores, rejeita outros proprietários/symlinks e oferece preparação pelo assistente existente. Edge não está instalado e sua pasta estava indisponível; a seleção foi limitada a navegadores existentes. Compatibilidade de esquema preparada para Chrome/Edge, mas apenas Brave foi exercitado. Modo .app/--native-host foi encaminhado nos entrypoints, porém empacotamento .app continua não testado.

Testes: frames reais ping→APP_CLOSED; open→OPENED/connected; ping→CONNECTED. Popup verdadeiro do Brave exibiu Conectado. Link de mídia sintética servido em 127.0.0.1 foi enviado no popup, baixado e mostrou Concluído no card real. Depois de encerrar a instância ociosa pelo menu macOS, o host voltou a observar APP_CLOSED, abriu a revisão nova e reconectou (logs/RC6_R2_RECONNECTION.json). Não é uma indicação baseada apenas em existência de processo. Registro e conexão no Chrome/Edge e cold start de .app futuro permanecem não testados.

## Transcrição simples

Mesmos faster-whisper 1.2.1/CTranslate2 4.8.3, PyAV 17.1.0 e Whisper Turbo da RC6. Instalados wheels ARM64 na .venv. Peso Turbo restaurado pela revisão 0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf; model.bin SHA-256 e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da conferido. Metadados/tokenizer existentes reutilizados. Não foi trocado para MLX/Metal.

Teste real na interface com fala sintética própria em português: arquivo local de 12,64 s em 4,27 s; link HLS local de 13,98 s em 4,66 s, ambos com 3 segmentos e texto correspondente à referência sintética, TXT/SRT, timestamps válidos, cancelamento real e 209/233 heartbeats de interface. Resultado: logs/rc6-r2-asr-02/results.json. Não equivale a benchmark de áudio natural, arquivos longos ou todos os sites. O primeiro harness esperava a lista UI de caminhos de exportação, mas a RC6 a troca pelo projeto de revisão; corrigiu-se o harness para examinar os eventos reais do worker, sem alterar o motor para aprovar o teste.

## Transcrição avançada

Ambiente separado data/diarization-095/env/bin/python: mesmas versões RC6 WhisperX 3.8.6, pyannote.audio 4.0.7, torch/torchaudio 2.8.0, torchvision 0.23.0, torchcodec 0.7.0, transformers 4.57.6. Constraints Windows preservados em arquivo separado, removendo somente o sufixo CUDA dos wheels torch. Snapshots de dependências em requirements-macos*.lock.txt. Não foram instalados pacotes globalmente.

TorchCodec 0.7 não carrega as bibliotecas FFmpeg 9; foi demonstrada a ausência de libavutil.59. FFmpeg 7.1.5_3 instalado como biblioteca separada, sem linkar/substituir FFmpeg 9 dos downloads. DYLD_FALLBACK_LIBRARY_PATH é definido apenas no processo avançado, que o transmite aos subprocessos. Avisos de classes AVFoundation duplicadas de versões FFmpeg apareceram nos imports; a execução avançada completa passou, mas esse aviso permanece uma limitação do conjunto de dependências original e exige acompanhamento em testes prolongados.

Corrigidos caminhos Scripts/python.exe→bin/python e preservação lexical do executável de venv: resolver o symlink até o Python Homebrew faria perder o ambiente virtual. Runtime exige pesos de diarização apenas quando locutores estão selecionados; timecodes isolados continuam disponíveis sem remover nenhuma função.

O primeiro ZIP diarization-095 continha models/ vazio e arquivos de autenticação; estes não foram extraídos/usados. O models.zip seguinte trouxe os 15 arquivos esperados de alinhamento e Community-1 com SHA-256 iguais ao inventário original. Apenas a lista verificada foi restaurada; caches/credenciais foram ignorados. Nenhuma autenticação/tokens antigos foram lidos. O download público do alinhador interrompido foi rejeitado e seu parcial removido somente após instalar o arquivo completo conferido do ZIP. O ZIP do usuário não foi alterado.

Teste integrado pela interface, com a fixture sintética RC6 two.wav e CPU: 39,71 s, 9 segmentos, 77 palavras alinhadas, 2 clusters de locutor, 1580 heartbeats, TXT/SRT/JSON e projeto persistente. Logs/rc6-r2-advanced/results.json e captura RC6-avancado-macOS.png. Clusters são rótulos locais, não identidades humanas verificadas. Não se declarou qualidade universal de diarização ou equivalência em podcasts longos. Metal/MLX não foram adotados nem benchmarkados; prioridade foi restaurar os motores RC6.

## Revisão de áudio

Backend app/review_audio_macos.py usa QAudioSink/CoreAudio com leitura PCM limitada a 64 KiB por chamada e buffer aproximado de 100 ms. Relógio é QAudioSink.processedUSecs, não um timer fictício. Implementação waveOut continua disponível no Windows. QtMultimedia da mesma versão 6.12 foi adicionado; corrigida a diferença entre enums QAudio e QtAudio observada na versão instalada.

Testes reais: pausa manteve posição em 748 ms; seek com término em 1800 ms; caminho Unicode; contexto +2 s; player/atempo original em 1× (4,09 s para 4 s), 1,5× (2,717 s para 2,667 s) e 2× (2,007 s para 2 s). Posições após 300 ms acompanharam 309/448/601 ms do tempo original. Relatório logs/rc6-r2-audio/results.json. Sem alteração de layout, waveform, semântica de offsets ou controle de velocidade.

## Regressão e limites

Após as correções, repetidos os quatro formatos MP4/MKV/MP3/M4A por workers/QProcess verdadeiros e fontes HTTP/HLS próprias, decodificação FFmpeg, histórico/configurações na reabertura, pausa pendente, cancelamento de transferência, URL inválida e erro HTTP 404: logs/rc6-r2-regression/results.json (ok=true). Testes originais test_planning.py: 10/10; test_companion_protocol.py: 6/6. pip check dos dois ambientes passou. As falhas históricas do test_download_0911 documentadas anteriormente não foram apagadas nem declaradas aprovadas.

Ainda pendentes: testes prolongados/arquivos longos, sleep/wake/troca de dispositivo de áudio, cancelamento durante todos os kernels/conversões, Chrome/Edge reais e aplicação empacotada. Não foi criado .app/.dmg, assinatura ou distribuição. Não se promete aceleração GPU Apple ou acesso universal aos provedores.


# Atualização macOS r3 — MLX e controles de processamento

**Estado vigente: transcrição simples em GPU Apple MLX realmente executada, CPU preservada como alternativa, interface macOS conferida e recursos avançados revalidados em CPU.** Checkpoint local desta atualização: macos-rc6-r3-20261027. Não houve empacotamento .app/.dmg nem mudança da tag/identidade oficial RC6.

## Proteção antes de alterar

Revisão anterior funcional 14f9d77022ef68356ce6cfba7fd9ad5661529469, checkpoint macos-rc6-r3-prechange-20261027. Backup completo e restauração validados antes de modificar: `/Users/castellen/Developer/Horizonte-Downloader/backups-rotativos/20261028T023201Z-14f9d770`, 39187 entradas, aproximadamente 3,1 GiB compactados. Nome usa UTC; a data local da preparação é 27/10/2026. Inclui venvs CPU/avançada, modelos anteriores, código, documentação, bundle Git e snapshot de estado. SHA-256 de snapshot/manifesto/bundle e teste PASS em BACKUP.json. O backup RC6 Windows em backup/ nunca participa da rotação.

Após o novo checkpoint validado, tools/backup_macos.py finalize mantém esse backup da r2 e elimina somente o rotativo anti-anterior identificado 20261027T220001Z-aba42aa0, mediante reconferência de hashes/ancestralidade/propriedade. Resultado exato e todos os caminhos removidos ficam no journal BACKUP_ROTATION-20261028T023201Z-14f9d770.json em logs/. Nenhum arquivo pessoal, modelo original, Downloads ou dado vivo é alvo da rotação.

## Implementação

- app/asr_backends.py: interface compatível com o restante do ASR RC6 e adaptador MLX isolado. app/mlx_worker.py: modelo FP16 em Metal, uma carga por tarefa e reaproveitamento entre blocos/detecção de idioma. Processamento assíncrono fora do processo Qt e fechamento/terminação limitada do helper ao terminar ou cancelar. Nenhum daemon GPU permanece para reter memória entre tarefas.
- app/transcription.py: seleciona candidatos MLX→CPU no automático macOS, somente MLX na escolha explícita, somente CPU na compatibilidade. Reutiliza extração, identificação de arquivo, língua multi-região, VAD, checkpoints por bloco, TXT/SRT, exportação e retenção de áudio. Falhas recuperáveis repetem apenas o bloco ainda não commitado; não reprocessam blocos completos ou duplicam arquivos. Windows continua usando a seleção CUDA/CPU original.
- Detecção de idioma MLX retorna probabilidades reais do modelo. A confirmação de fala e consenso multi-região originais são mantidos. VAD e restauração dos timestamps usam os componentes já instalados na .venv CPU. Não se inventam progresso, temperatura ou confiança.
- app/transcription_layout.py: opções Automático (Apple Silicon), GPU Apple (MLX), CPU (compatibilidade) somente no Mac. Processamento e destino usam a largura integral da grade; caminho completo aparece em texto simples com quebra de linha, não apenas tooltip. Cores, tipografia, bordas, botões e tema preservados.
- app/transcription_view.py: mostra o backend efetivamente usado. Escolha explícita MLX com opções avançadas incompatíveis gera orientação clara; não faz CPU silenciosa. Automático e CPU mantêm o pipeline avançado original.
- Traduções atualizadas em advanced.tsv e catálogos TS/QM en/es/de; português é a fonte. Novos requisitos/lock MLX são separados dos ambientes anteriores. Modelo e procedência em docs/MLX_MODEL_MANIFEST.json.

Runtime novo: data/mlx-whisper/env, Python 3.12, mlx-whisper 0.4.3, mlx 0.32.4, mlx-metal 0.32.4, torch 2.8.0, numpy 2.5.4 e dependências declaradas no lock. A .venv CPU e o ambiente de diarização não foram atualizados por essa instalação. Os pesos MLX Turbo são distintos do formato CTranslate2; foram instalados em models/whisper-turbo-mlx, sem substituir o Turbo RC6. Para configuração isolada, HORIZONTE_MLX_PYTHON e HORIZONTE_MLX_MODEL podem apontar caminhos explícitos no processo; não há download implícito de modelos durante a transcrição.

## Diagnóstico, desempenho e eficiência

O motor anterior era faster-whisper/CTranslate2, CPU INT8, 7 threads e Turbo RC6. Comparação obrigatória e dados completos em APPLE_SILICON_BENCHMARK.md. Na amostra sintética de 51,2 s: média quente CPU 6,865 s contra MLX 0,670 s, redução de 90,24%; WER sintético 0% em ambos. CPU usa beam search 5/INT8, MLX usa greedy/FP16 porque beam search não é implementado na versão MLX; os parâmetros não são idênticos. Houve queda medida de tempo e uso de CPU, mas não foram medidos energia, temperatura, ventoinhas ou porcentagem de utilização GPU. Não se promete Mac frio ou fanless.

Modelo carregado uma vez por tarefa, inclusive entre os dois blocos do áudio de seis minutos. Não reduzimos arbitrariamente threads/desempenho nem alteramos gerenciamento térmico/energético global. O worker GPU termina após uso/cancelamento, liberando seus recursos; preferimos essa liberação à retenção indefinida de ~GB de memória por um serviço ocioso. FFmpeg e motores de download não foram alterados.

## Testes realizados

- logs/rc6-r3-functional/results.json: CPU local, MLX local, automático por URL e língua detectada pt, TXT/SRT, timestamps, GUI responsiva; automático com modelo MLX ausente caiu em CPU e exportou uma vez; explícito ausente retornou erro sem CPU. Arquivo de seis minutos: dois blocos, 70 segmentos, um evento de carga MLX; cancelamento e guard avançado explícito passaram.
- logs/rc6-r3-faults/results.json: falha recuperável injetada no segundo bloco após primeiro bloco MLX real; fallback CPU, checkpoint [0,1], uma conclusão e dois arquivos de exportação. Cancelamento com arquivo NPY de chamada GPU em andamento levou ~0,35 s e encerrou o helper, sem processo órfão ou marcador done. Não é um resultado falso de inferência: somente a falha foi injetada.
- logs/rc6-r3-ui/results.json: 12 combinações reais (pt/en/es/de × 850×600, 1100×750, 1448×900). Largura requerida dos rótulos medida contra a área útil; campo destino >200 px e caminho completo em label visível; menus capturados. Ramo de construção Windows conferido com os dados auto/cuda/cpu preservados. Não é teste em um Windows físico. Capturas pt_BR-1448.png e pt_BR-popup.png inspecionadas visualmente.
- logs/rc6-r3-regression/results.json: quatro formatos reais MP4/MKV/MP3/M4A, fila, pausa, cancelamento, erro HTTP, persistência de histórico/preferências, reabertura e navegação passaram com mídia própria/HTTP local.
- logs/rc6-r3-advanced/results.json: fluxo avançado original CPU, 9 segmentos, 77 palavras alinhadas, 2 clusters de locutor, TXT/SRT/JSON, 36,06 s e 1437 heartbeats de interface. Nenhum MLX foi forçado na diarização/alinhamento.
- 26 testes originais passaram: planejamento 10, playlists 10 e protocolo Companion 6; pip check dos três ambientes passou. Código de download, playlists, storage e Companion foi comparado byte a byte com a r2 e permaneceu intacto. As falhas históricas antigas continuam documentadas; não foram reclassificadas como aprovadas.

## Limites e próximos passos

Resultados de desempenho/precisão são dessa fixture sintética, não garantem fala natural ruidosa ou arquivos de horas. Inferência longa foi testada com seis minutos repetidos; falta corpus natural mais amplo, tolerância de offsets/timestamps por anotação humana e avaliação de energia com instrumentação confiável. Recursos avançados continuam CPU nesta revisão; acelerá-los exige estudo próprio. Windows físico e .app/.dmg não foram executados/construídos. Nenhuma mudança foi feita no Companion.

Abrir pelo atalho existente Abrir Horizonte RC6.command; usar Automático (Apple Silicon) para preferir MLX com fallback ou GPU Apple (MLX) para exigir o backend. Para locutores/timecodes avançados, usar Automático ou CPU (compatibilidade).
