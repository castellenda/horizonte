# Horizonte Downloader 0.2 — estado do instalador

16/10/2026. **Candidato de teste compilado; a entrega oficial para redistribuição permanece pendente.**

## Bloqueios

O usuário instalou o Inno Setup oficial 6.7.3 com assinatura validada. O compilador foi localizado e gerou o candidato. A obtenção dos textos GPLv2 e LGPLv3 ainda falhou por `getaddrinfo failed`. O teste de instalação no ambiente restrito falhou com erro 5 ao criar o menu Iniciar e o registro HKCU, e houve reversão dos arquivos instalados.

O preparador independente **Instalar-Inno-Setup.cmd** foi usado para obter o compilador no Windows normal. O preparador baixa Inno Setup 6.7.3 do repositório oficial, exige assinatura Authenticode válida de Pyrsys B.V. antes de executar e instala o compilador apenas para o usuário atual. O CMD é independente de Python e da pasta do projeto. A coleta dos textos de licença será continuada depois da instalação do compilador. Não altera políticas de execução ou permissões, nem desativa proteções.

Após isso, ainda é necessário concluir a conferência e disponibilidade dos fontes correspondentes do FFmpeg GPLv3 e das bibliotecas vinculadas, além dos avisos/fontes Qt/PySide6. O arquivo `installer/license-audit.json` registra a pendência. Links para os projetos não foram tratados como comprovação de cumprimento dessas obrigações. O comando de build final verifica esse estado; candidatos de teste usam nome e pasta separados.

## O que já foi feito

- Backup integral do projeto, incluindo ambiente Python, executáveis, dados e arquivos de mídia existentes, em ZIP sem compressão de 3.282.086.892 bytes. O executável original foi conferido por SHA-256 dentro do backup.
- Caminhos da versão compilada adaptados para dados em AppData e downloads na pasta Downloads real, ambos obtidos pela API Windows Known Folders. Nenhuma configuração pessoal é importada para a distribuição.
- Ícone próprio nas cores existentes, incluído no recurso do EXE e na janela; configuração do mesmo ícone nos atalhos e instalador.
- Recursos de versão Windows identificando Horizonte Downloader 0.2.
- Configuração Inno Setup em português brasileiro, instalação por usuário, escolha de diretório, menu Iniciar, atalho opcional e desinstalador. Essa configuração compilou. O teste de instalação foi iniciado e revertido por acesso negado no ambiente restrito; os atalhos e a instalação completa ainda não foram validados.
- Payload preparado somente a partir da área limpa do PyInstaller, com Python 3.10.0, yt-dlp 2026.8.19, PySide6/Qt e Shiboken 6.12.0, FFmpeg/FFprobe N-127564-g3c92f003c7-20261015, SQLite, OpenSSL e runtimes necessários.
- Manifesto SHA-256 dos arquivos de instalação; inspeção sem bancos pessoais, logs, downloads ou caminhos privados do perfil no payload. Nenhum cookie, sessão ou configuração de navegador foi coletado.
- Textos disponíveis das licenças Python, yt-dlp, PyInstaller e FFmpeg reunidos. A distribuição dos textos Qt recebida no ambiente inclui apenas referência comercial, embora seus metadados declarem opções LGPL/GPL; os textos abertos completos ainda precisam ser reunidos.

Não houve alteração dos algoritmos de seleção/download, playlists ou verificação, nem inclusão de suporte a Vimeo. A disposição e as cores da interface foram preservadas.

## Backup completo

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\backups\HorizonteDownloader-0.2-before-installer-20261016-143039\project-complete.zip
```

Os executáveis e backups anteriores continuam intactos. A compilação para distribuição foi colocada separadamente em `dist/HorizonteDownloader-0.2-installed`, O candidato está em `distribution-test/HorizonteDownloader_Setup_0.2_TESTE.exe` e tem 134.044.809 bytes (127,84 MiB). SHA-256: `8b5cba396d06f06695a8106211c5be0f815338a274e0643667d3ad2f822d4831`.

## Testes efetivamente executados

| Teste | Resultado |
|---|---|
| Regressões e caminhos de distribuição | 46 testes automatizados passaram |
| Abertura da GUI compilada e ícone | Passou, renderização offscreen |
| Ambiente PATH sem Python ou FFmpeg externos | GUI, worker e ferramentas empacotadas funcionaram |
| Comunicação com worker e URL inválida | Passou; erro corretamente reportado |
| FFmpeg e FFprobe empacotados | Codificação H.264/AAC, inspeção das faixas e decodificação de mídia sintética passaram |
| Persistência de destino | Destino de teste persistiu entre duas execuções do EXE |
| Caminho padrão Downloads | Resolvido como pasta real do Windows, fora da instalação |
| Caminhos privados no código empacotado | 164 objetos de código do aplicativo e scripts examinados, sem caminhos privados |
| Compilação Inno Setup | Passou: candidato gerado com dependências completas de execução |
| Instalação | Tentativa executada e revertida: erro 5 no menu Iniciar e no registro HKCU, bloqueados pela sessão |
| Reversão após falha | EXE de teste removido; arquivo de teste fora da instalação preservado |
| Reinstalação, atalhos e desinstalação normal | Não executados após o bloqueio de instalação |
| Preservação de downloads durante desinstalação | Não comprovada por execução; script não possui UninstallDelete e não instala dados de usuário |
| Análise/download YouTube, áudio, resolução, playlist e abertura externa | Não reexecutados nesta etapa por restrição de rede/instalador ausente; os testes anteriores com mídia local não substituem esses cenários |
| Windows limpo sem Python/FFmpeg | Não disponível. PATH isolado não equivale a outra máquina limpa |

Evidências: `tests-installer.log`, `build-installer.log`, `data/installer-package-check/result.json`, `installer/payload-manifest.json` e `installer-license-fetch.log`, `build-inno.log` e `data/installer-lifecycle/20261016-144725/result.json`.

## Próximos passos

1. Concluir avisos e fontes correspondentes das dependências.
2. Executar o candidato já compilado no Windows normal, fora da sessão restrita, para validar a instalação.
3. Validar atalhos, operação, reinstalação e persistência; desinstalar conferindo preservação de mídia e AppData.
4. Gerar `HorizonteDownloader_Setup_0.2.exe` e uma pasta contendo somente o instalador, instruções e avisos/fontes exigidos.

O tamanho do instalador final ainda não pode ser informado porque ele não existe. Não há certificado de assinatura configurado; se distribuído sem assinatura, o SmartScreen poderá alertar que o aplicativo não é reconhecido. Nenhum contorno dessa proteção foi implementado.
