# Horizonte Downloader 0.9.10.1 — candidata de teste

Correção incremental sobre v0.9.10-candidate, preservada em v0.9.10.1-prechange. Não é aprovação humana. As instalações anteriores, seus arquivos e registros foram preservados.

## Usar a candidata

Abrir [Horizonte 0.9.10.1](dist/HorizonteDownloader-0.9.10.1/Abrir%20Horizonte%200.9.10.1.cmd). Sem instalador novo ou reinstalação de modelos. O conjunto reutiliza as dependências e os modelos existentes desta máquina; preserve o projeto.

Pasta da extensão a selecionar em Carregar sem compactação no Brave:

```text
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.9.10.1\companion\extension
```

Recarregar uma extensão que ainda aponta para a pasta antiga mantém a versão antiga. O ID foi preservado; um perfil separado permite manter as extensões de recuperação de mesmo ID. O host QA exclusivo com.horizonte.downloader.qa091001 já foi registrado. Nenhum nome de host anterior foi substituído. Plano e comparação em checkpoints/v0.9.10.1/registration-applied.json.

## Correções e causas

A largura nominal aprovada da 0.9.9.2 era 380 CSS px (570 pixels com escala de 150%). A regra max-width:379px da 0.9.10 aplicava width:100% durante a negociação de tamanho do popup, permitindo seu colapso intrínseco. Agora html/body fixam 380 CSS px com as medidas anteriores; rolagem natural permanece disponível em telas pequenas/zoom.

A mistura vinha de uma navegação que apenas expandia opções, separada do seletor de resultado, e de um fallback que selecionava download quando não havia transcrição. Baixar/Transcrever agora alternam telas sem enviar tarefas. Iniciar download e Iniciar transcrição são comandos explícitos. A tela vazia de transcrição apresenta só as opções; uma tarefa acompanhada usa um único card, que muda de progresso para resultado. Não existe Última transcrição nem fallback de download.

Cada tela apresenta somente seus estados, ações e feedback. Respostas tardias ficam vinculadas à atividade que as iniciou e não mudam a navegação. Os recibos, workers, progresso e persistência existentes continuam separados. Motores, modelos, IPC, protocolo, ID da extensão, bandeja e inicialização silenciosa foram preservados. Alterações Python só identificam a versão nova; a lógica do Native Messaging Host permanece igual.

## Evidências

- 41 regressões Python do Companion e 4 do host passaram. 20 testes JS de transporte/fonte passaram.
- 24 layouts: seis estados em português, inglês, espanhol e alemão. Nenhum excedeu 600 CSS px de altura nas condições normais testadas; scroll continua disponível em janela pequena. Navegação não envia trabalho; transcrição vazia não usa download como fallback.
- Integração real no Brave: documento original do popup em aba de perfil separado → host → EXE compilado → motores reais, com áudio PT e mídia HTTP locais. Transcrição simples e avançada, operações simultâneas nas duas ordens, PIDs distintos, progresso independente, fechamento/reabertura, janela oculta, ambas as ordens de conclusão e falhas isoladas passaram. Ver [resultados](checkpoints/v0.9.10.1/brave-real.json).
- Copiar gravou o texto integral no clipboard e o hash bateu com o projeto salvo. Abrir no Horizonte carregou o projeto correto sem inferência; Abrir pasta abriu o diretório real. Download reproduziu e abriu sua pasta/resultado. Regressão de vídeo/playlist/Mix e playlist RSS finita passaram.
- Popup NATIVO da barra aberto programaticamente com chrome.action.openPopup: largura automática real 380, altura 530, conteúdo 380×530, sem scrollbar, conectado à candidata oculta. Não foram impostas métricas ao alvo nativo. Ver [medição](checkpoints/v0.9.10.1/native-popup.json).
- Uma compilação do app e uma do host. SHA-256 do EXE: 428812f864e7f24059802112e984e7200e64520474a2eb0708427ca11f2c1370. Fontes conferidas contra o manifesto compilado após os testes.

## Capturas reais

As capturas abaixo usam tarefas reais na candidata, não resultados simulados:

- [Baixar antes](checkpoints/v0.9.10.1/download-before.png), [durante](checkpoints/v0.9.10.1/parallel-download.png), [concluído](checkpoints/v0.9.10.1/download-completed.png).
- [Transcrever antes](checkpoints/v0.9.10.1/transcription-before.png), [durante, após reabertura](checkpoints/v0.9.10.1/transcribing-after-popup-reopen.png), [concluído](checkpoints/v0.9.10.1/transcription-completed.png).
- [Popup nativo na barra](checkpoints/v0.9.10.1/native-toolbar-popup.png).

## Limites e entrega

Pendente validação visual humana e clique físico no ícone para conferir activeTab no perfil pessoal. O popup nativo foi aberto por API. Chrome/Edge e extração pública nova do YouTube não foram repetidos nesta correção; não confundir testes HTTP locais com extração pública. A limitação anterior de recibo interrompido após retomada manual continua documentada na 0.9.10.

A fila entregue está limpa. Registros/projetos dos testes ficam em qa-state-validation-20261021; exportações permanecem em qa-state/exports. Destinos iniciais da candidata: Downloads/Horizonte Downloader QA 0.9.10.1 e sua subpasta Transcrições.

Arquivos de produção: companion/extension/popup.html, popup.css, popup.js, messages.js e manifest.json; identificação em app/ui.py, app/interface.py, app/background.py, app/companion_bridge.py e companion/native_host.py. Suporte: scripts de build, guard do registro QA, verificadores e documentação. Lista completa em checkpoints/v0.9.10.1/changed-files.json.

Checkpoint final: v0.9.10.1-candidate. Não recompilar/reutilizar o mesmo número para uma entrega diferente. Sem mudanças no perfil pessoal do Brave durante os testes.
