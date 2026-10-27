# Horizonte Downloader RC6 — primeira execução macOS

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
