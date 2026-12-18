# Horizonte Downloader 0.9.3 — candidata de teste

Instalador integrado criado e testado nesta máquina Windows 11 x64. A candidata preserva a 0.9.2 final, incluindo aviso Copiado! junto ao cursor e cores independentes da transcrição. Não é aprovação de distribuição nem validação em Windows limpo.

## Entrega

- Instalador: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\distribuicao-0.9.3\HorizonteDownloader-Setup-0.9.3.exe`.
- Tamanho: **3,001,531,447 bytes** (3.002 GB; 2.795 GiB), um único EXE.
- SHA-256: `14cb43e713b68e91e2b0216b1e5005ca613bd6e59d824246ded8c635b8a66cc8`.
- Arquivo de hash: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\distribuicao-0.9.3\HorizonteDownloader-Setup-0.9.3.exe.sha256`.
- Instruções: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\distribuicao-0.9.3\README-0.9.3-TESTE.md`.
- EXE portátil preservado: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.3\HorizonteDownloader-0.9.3.exe`; SHA-256 `7f73faa30e4e8f159a10c9884712f8476d794d67e44c77c6fd7413235f5a6c67`. Host e aplicativo: FileVersion 0.9.3.0; Companion 0.9.3.
- Ferramentas: PyInstaller 6.22.3 e Inno Setup 6. Reutilização dos recursos imutáveis por links NTFS; catálogos independentes. Sem atualização de yt-dlp, FFmpeg, Whisper ou runtimes.

## Instalação e compatibilidade

- Por usuário, sem elevação; pasta estável `%LOCALAPPDATA%\Programs\Horizonte Downloader`; AppId `HorizonteDownloader.Private`. Dados continuam em `%LOCALAPPDATA%\Horizonte Downloader 0.9`, sem migração. Portáteis e versão instalada 0.6 preservados.
- Menu Iniciar, atalho opcional na área de trabalho e desinstalador Windows. Uma reinstalação repara arquivos e integração. Instalação e remoção exigem fechar aplicativo/host, sem encerrar processos automaticamente.
- Assistente em Configurações → Instalar Companion; instruções em PT-BR, EN, ES e DE. Abre a página do navegador, permite abrir/copiar a pasta e confirma comunicação recebida; não força ativação nem altera políticas.
- ID fixado pela chave pública `manifest.key`: `mngcnjnknimoicjclmkmmkphgekjpepb`. Única origem permitida: `chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/`.
- Manifesto gerado no destino real: `<instalação>\companion\com.horizonte.downloader.json`, apontando para o host instalado. `host_config.json` usa somente `../HorizonteDownloader-0.9.3.exe`, sem dependência de caminho de desenvolvimento.
- Em HKCU, vistas 32 e 64 bits: `Software\Google\Chrome\NativeMessagingHosts\com.horizonte.downloader`, `Software\BraveSoftware\Brave-Browser\NativeMessagingHosts\com.horizonte.downloader` e `Software\Microsoft\Edge\NativeMessagingHosts\com.horizonte.downloader`. Incluída a chave Chrome compartilhada efetivamente usada pelo Brave.
- Desinstalação remove somente arquivos instalados, atalhos e registros ainda apontando para a própria instalação. Mantém mídia, fila, histórico e preferências; registros de outra instalação são preservados.
- Compatibilidade declarada: Windows 10 19045+ / Windows 11 x64. GPU opcional exige driver compatível. Esta candidata não tem assinatura digital.

## Resultados comprovados

- 224 testes locais: 223 aprovados e um skip para versões antigas do CPython não aplicáveis; seis testes focados do instalador reexecutados após conferir a versão.
- Instalação real por usuário, sem privilégios administrativos, em pasta/AppId/atalhos de QA separados. Todos os **2.132 arquivos**, totalizando **4.436.719.737 bytes**, comparados por caminho/tamanho/SHA-256. Aplicativo e host executados com PATH contendo apenas Windows System32, sem Python externo.
- Registro nos três navegadores e ambas as vistas; identidade da extensão; atalhos e desinstalador. Instalação bloqueada com host ativo (código 7), sem terminar o host. Reinstalação reparou um manifesto removido e registro ausente.
- Brave: três arquivos HTTP locais concluídos; FIFO, oito estados, progresso, pausa/início automático, cancelamento, repetição idempotente, reinício da interface, operação minimizada e abertura de URL sem iniciar download. Sete registros de teste e rejeição de caminho arbitrário.
- Edge: um arquivo HTTP local concluído; progresso e sete cores renderizadas; abertura de URL sem iniciar download. Conteúdo da interface do Companion usado em abas de perfis separados; não é teste manual do popup da barra de ferramentas.
- Início a frio: host iniciou o EXE instalado normal e concluiu um arquivo HTTP local. Somente os dois arquivos de estado foram protegidos e restaurados automaticamente; hashes originais conferidos.
- Total desses cenários: **cinco arquivos verificados**, **51 requisições HTTP ao servidor local próprio** (35 Brave + 8 Edge + 8 início a frio), **nenhum teste/download público novo**.
- Desinstalação real concluída sem reiniciar o Windows; arquivos instalados/atalhos/entrada Windows removidos. Registro redirecionado ao portátil foi preservado, demais registros próprios removidos e dados/mídia mantidos.
- Registros anteriores do usuário restaurados em finally nas duas vistas; os dois arquivos de estado permaneceram idênticos por SHA-256. A instalação QA foi removida; a 0.9.3 não substituiu automaticamente o seu portátil.
- No EXE instalado: aviso de cópia nos quatro idiomas, início da animação e ocultação após o fade. Motores, protocolo, interface do Companion e arquivos das duas correções visuais estão idênticos à base, conforme 11 hashes preservados.

## Pendências — não confundir com testes aprovados

- Ativação manual e popup real da barra de ferramentas nos três navegadores; detecção da aba atual nesse contexto. A automação inicial do popup falhou por timeout; a interface foi validada em abas. O teste Chrome não foi executado nesta revisão.
- Abrir pasta/Reproduzir retornaram FILE_OPENED. O foco do Explorer retornou false; confirmação manual do foco e da reprodução audiovisual permanece pendente. Não houve mudança fora do escopo para forçar o foco.
- Máquina Windows limpa/segundo computador, Windows 10 e GPU/driver diferente. Não havia VM de teste disponibilizada nesta sessão. Sem nova inferência Whisper completa ou repetição de testes públicos: dependências e modelo preservados e conferidos.
- **Antes de enviar a um amigo:** `installer/license-audit.json` continua com `corresponding_sources_complete=false` e `ready_for_distribution=false`. A revisão/reunião das fontes correspondentes FFmpeg/Qt/PySide6 já pendente no projeto não foi declarada concluída. O pacote foi gerado com `--candidate`, sem remover essa barreira.

## Checkpoint e recuperação

- Base 0.9.2 finalizada: commit `cc39491dd2e43b7656c0e013f4d14dbbe8029e96`, tag `v0.9.2-source-checkpoint`. Branch nova: `update/0.9.3`.
- Candidata final: tag `v0.9.3-installer-candidate`; commit obtido por `git rev-parse v0.9.3-installer-candidate^{commit}`. Manifesto na raiz e evidências em `checkpoints/v0.9.3`. Bundle Git pequeno em `..\backups\HorizonteDownloader-0.9.3-installer-candidate.bundle`; não contém modelos, ambiente ou instalador. Aprovação final depende do usuário e das pendências acima.

## Arquivos atualizados

- `AGENTS.md`
- `BUILD.md`
- `PROJECT_STATE.md`
- `README-0.9.3-TESTE.md`
- `RELEASE-0.9.3.md`
- `TESTS.md`
- `app/companion_assistant.py`
- `app/companion_bridge.py`
- `app/companion_flow_check.py`
- `app/interface.py`
- `app/ui.py`
- `build-source-manifest.json`
- `checkpoints/v0.9.3/artifacts.json`
- `checkpoints/v0.9.3/validation.json`
- `companion/extension/manifest.json`
- `companion/extension/messages.js`
- `companion/install.py`
- `companion/native_host.py`
- `installer/HorizonteDownloader-0.9.3.iss`
- `installer/installer-info-0.9.3.txt`
- `tests/test_installer_093.py`
- `tools/build_code_update.py`
- `tools/build_companion.py`
- `tools/build_installer.py`
- `tools/validate_companion_browser_093.mjs`
- `tools/validate_companion_closed_093.py`
- `tools/validate_installer_093.py`
- `translations/catalog.tsv`
- `translations/horizonte_de.qm`
- `translations/horizonte_de.ts`
- `translations/horizonte_en.qm`
- `translations/horizonte_en.ts`
- `translations/horizonte_es.qm`
- `translations/horizonte_es.ts`
- `CHECKPOINT.json` — manifesto final da candidata.

Referências técnicas: [Inno Setup: instalação por usuário](https://jrsoftware.org/ishelp/topic_admininstallmode.htm), [fechamento de aplicações](https://jrsoftware.org/ishelp/topic_setup_closeapplications.htm), [ID estável da extensão](https://developer.chrome.com/docs/extensions/reference/manifest/key), [COM no Inno Setup](https://github.com/jrsoftware/issrc/blob/main/ISHelp/isx.xml).
