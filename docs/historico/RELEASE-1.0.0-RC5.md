# Horizonte Downloader 1.0.0 RC5 — correção do Companion

24/10/2026. Candidata local, versão numérica 1.0.0.5. **Validação manual no Brave e após reiniciar o Windows pendentes. Não é a V1.0 oficial.**

| Entrega | Caminho exato |
|---|---|
| Instalador principal | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\V1.0-Distribuicao\RC5\HorizonteDownloader-1.0.0-RC5-Setup.exe` |
| Executável instalado e testado | `C:\Users\phcbr\AppData\Local\Programs\Horizonte Downloader 1.0 RC5\HorizonteDownloader-1.0.0.5.exe` |
| Companion RC5 | `C:\Users\phcbr\AppData\Local\Programs\Horizonte Downloader 1.0 RC5\companion\extension` |
| Manifesto de produção | `C:\Users\phcbr\AppData\Local\Programs\Horizonte Downloader 1.0 RC5\companion\com.horizonte.downloader.json` |
| Host de produção | `C:\Users\phcbr\AppData\Local\Programs\Horizonte Downloader 1.0 RC5\companion\HorizonteCompanionHost.exe` |
| Cópia de build preservada | `E:\Automações\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-1.0.0-rc5` |

**Causa:** a RC4 preservava qualquer referência de outra instalação e ocultava a tarefa de preparação, mesmo quando os manifestos antigos não existiam. As referências Chrome/Brave apontavam para a 0.9.2 inexistente no C:; Edge para a 0.9.1 inexistente. O manifesto RC4 não havia sido criado. O host RC4, chamado diretamente, conectava ao processo real; a falha observada ocorria antes do IPC.

**Correção de origem:** o Setup RC5 mantém a preparação disponível e executa o reparador compilado. Ele verifica manifesto, nome, tipo stdio, ID autorizado, host, executável e configuração; salva o estado anterior antes de escrever; repara somente referências inválidas da integração Horizonte. Registros válidos de outra instalação e entradas QA são protegidos. HKLM é inspecionado e preservado. O manifesto é criado com caminhos absolutos da pasta escolhida, sem caminhos de desenvolvimento. Uma falha de gravação aciona restauração dos valores já alterados. Incluídos a opção **Reparar integração do Companion** e um atalho de reparo no menu Iniciar.

| Registro de produção corrigido em HKCU | Resultado |
|---|---|
| `Software\Google\Chrome\NativeMessagingHosts\com.horizonte.downloader` | Manifesto RC5 instalado, conferido nas duas visões |
| `Software\BraveSoftware\Brave-Browser\NativeMessagingHosts\com.horizonte.downloader` | Manifesto RC5 instalado, conferido nas duas visões |
| `Software\Microsoft\Edge\NativeMessagingHosts\com.horizonte.downloader` | Manifesto RC5 instalado, conferido nas duas visões |

Nome: `com.horizonte.downloader`. Origem autorizada: `chrome-extension://mngcnjnknimoicjclmkmmkphgekjpepb/`. Backup inicial efetivamente criado pelo Setup: `C:\Users\phcbr\AppData\Local\Horizonte Downloader 1.0\native-messaging-backups\20261024T173736Z-ce5a2a28db8a412093661e7ca2804125.json`. Os demais registros foram comparados com o inventário anterior e permaneceram iguais.

**Inicialização da RC4:** foi encontrado `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\HorizonteDownloaderRC4`, que iniciaria a RC4 antes da RC5 e disputaria a mesma instância. Somente esse valor foi desativado, após autorização expressa e backup. A consulta ao registro em processo disparado pelo Shell confirmou sua ausência. Houve uma leitura divergente pelo provedor WMI; ela não foi usada como confirmação final. Backups: `E:\Automações\Horizonte Downloader\Projeto-Atual\data\rc5-validation\rc4-autostart-backup.json` e `rc4-autostart-system-backup.json`. Nenhum arquivo da RC4 foi apagado. A RC5 não ganhou início automático silenciosamente: a opção continua desmarcada.

| Teste executado | Resultado |
|---|---|
| Dez testes direcionados de registro | Aprovados: instalação nova, referência ausente, manifesto corrompido, proteção de outra instalação válida, backup indisponível, rollback e visões compartilhadas 32/64 bits |
| Setup real na pasta instalada acima | Código 0; gerou manifesto e reparou automaticamente as seis referências inválidas com backup |
| Host + aplicativo instalado aberto | Resposta CONNECTED; executável C: correto e mesma instância |
| Host + aplicativo iniciado oculto | Resposta CONNECTED com `visible=false`; confirmado por IPC real |
| Início a frio por envio ao host | Aplicativo inicialmente fechado; envio de download iniciou a RC5 discretamente |
| Download e transcrição | Transferência HTTP local real concluída na fila; transcrição real em português concluída na operação correta. Sem mocks nos processos instalados |
| Nova execução fora da identidade de pacote do Codex | Teste lançado pelo Shell normal; GetCurrentPackageFullName retornou 15700 (sem pacote). Download, transcrição, abertura/ocultação e reconexão na mesma instância passaram. PID observado: 39064 |
| Manifesto corrompido na instalação RC5 | Reparado pelo host compilado; conteúdo anterior salvo e executável principal intacto |
| Reinstalação com seis referências de produção ausentes | Setup real com somente a tarefa repaircompanion selecionada: código 0; recriou o registro. Outros registros e QA preservados. Não equivale a Windows/conta limpa |
| Conferência pelo Shell do Windows | As seis referências ficaram válidas no host instalado; HKLM permaneceu ausente para esse nome |
| Preservação | Hash RC4 intacto; 11 arquivos de motores/player/visuais/lógica do Companion comparados com RC4 e idênticos |

**Ainda não executados:** popup real no Brave com RC5 aberta, fechamento da janela para bandeja pelo X, envio pelos botões do popup, fechamento/reabertura do popup e do Brave, e teste após reiniciar o Windows. Também falta Windows/conta realmente limpa. Não houve reinicialização automática. A extensão RC4 carregada no Brave não foi substituída por ferramentas: selecione a pasta RC5 indicada acima e confirme a versão 1.0.0 RC5. A conexão via stdio/IPC não é apresentada como aprovação desses gestos do navegador.

Arquivos principais alterados: `companion/install.py`, `companion/native_host.py`, nova receita `installer/HorizonteDownloader-1.0.0-rc5.iss`, versão do manifesto e identificações de versão em `app/ui.py`, `app/interface.py`, `app/background.py`, `app/companion_bridge.py`. Ferramentas de build e testes foram atualizadas; motores, modelos e layout não foram alterados. O módulo de registro é compilado separadamente no host; não está ligado ao EXE principal. O host preliminar de preparação ficou preservado em Backups/RC5-preflight; somente o host final integra este Setup.

Conjunto completo: **7,397,003,638 bytes / 6.889 GiB**, Setup + cinco `.bin`, todos necessários na mesma pasta. Guia e verificador SHA-256 acompanham o conjunto. Os avisos e fontes correspondentes de terceiros que já estavam pendentes na RC4 continuam sendo condição anterior à redistribuição. Nenhum upload, publicação ou promoção oficial foi realizado.

Checkpoint local: `v1.0.0-rc5`; evidências compactas em `checkpoints/v1.0.0-rc5/validation.json`, logs brutos em `E:\Automações\Horizonte Downloader\Projeto-Atual\data\rc5-validation`. Bundle incremental em `Backups/Git/Horizonte-v1.0.0-rc5.bundle`, dependente do checkpoint RC4 preservado.
