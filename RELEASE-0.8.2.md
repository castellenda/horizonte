# Horizonte Downloader 0.8.2 — candidata para avaliação

Tela Baixar reorganizada conforme references/0.8.2/download-layout.png, preservando logomarca, montanhas, paleta e ícones existentes. A prévia com imagem original, título/tooltip, autor, duração, plataforma e tamanho conhecido está novamente integrada às preferências. Dados retornados pela análise e o cache de imagens são reutilizados; redesenhar a lista não dispara nova análise. A resolução dos endereços de mídia pelo motor no momento do download permanece necessária e inalterada.

Fila compacta com thumbnails em cache, checkboxes, status/progresso e ações por registro. Ativo no topo; seletor Recentes primeiro/Ordem de execução muda só a apresentação. A execução continua sequencial e FIFO. A seleção é desmarcada ao trocar de filtro. Remoção múltipla protege o ativo; Limpar concluídos mantém falhas/cancelados e não altera o histórico. Limpar histórico pede confirmação e remove somente a tabela de histórico, preservando configurações e arquivos. Playlists continuam agrupadas pelo mecanismo existente, com itens internos sequenciais.

Os seletores nativos usam lista vertical com altura de item e limite de opções, eliminando a apresentação de uma única opção com faixas vazias. A correção abrange Baixar, Transcrever e Configurações. A tela Transcrever recebeu apenas o componente de seleção compartilhado; o pipeline Whisper não mudou.

## Arquivos envolvidos

- Composição e gerenciamento: app/interface.py, app/ui.py, app/queue_view.py, app/download_queue.py, app/history_view.py, app/storage.py.
- Seletores/apresentação: app/selectors.py, app/theme.py, app/transcription_view.py, app/playlists.py (somente metadados da prévia).
- Versão/build: main.py, HorizonteDownloader-0.8.2.spec, installer/HorizonteDownloader.iss, installer/version_info.txt, tools/build_exe.py, tools/build_code_update.py, tools/build_installer.py, build-source-manifest.json e traduções.
- Verificação: app/layout_check.py (modo offline, sem rede), testes de gerenciamento e helpers validate_v082_*.py. Referência e pedido preservados em references/0.8.2.

## Validação executada

- 151 testes: **150 aprovados e um ignorado**. Incluem identidade/seleção, proteção do ativo, FIFO versus ordem visual, remoção/limpeza, confirmação, persistência, preservação de arquivos/configurações e uso de metadados sem chamar o extrator. Mouse nos sete seletores aprovado.
- Fonte e EXE: 27 combinações cada, quatro idiomas, janelas 1920×1080 e 1366×768, Qt 100/125/150%; janela adicional 850×600 em três escalas. **189 inspeções de menus por artefato**, com opções simultâneas, teclado e geometria dentro da tela virtual. Referência comparada visualmente; não se promete igualdade de pixels com um mockup.
- Novo EXE: integração HTTP local com **41 workers sem sobreposição**, download individual, lotes, adição/remoção durante transferência, falha e continuação, cancelamento, pausa/continuação, MP3, MKV e playlist própria com dois itens verificados; 20 registros de histórico.
- Novo EXE: Whisper real por arquivo local e por HTTP local, TXT/SRT, original preservado, navegação/idioma durante execução, cancelamento e retomada sem repetir blocos salvos.
- Instalador gerado do EXE verificado, com diagnóstico offline das dependências e manifesto de payload. **2.009 recursos imutáveis idênticos** à base e reutilizados por links NTFS; 4.403.349.739 bytes sem duplicação. Catálogos são independentes. Motores, lock de dependências, FFmpeg, Node/EJS, GPU e modelo preservados.

## Artefatos e limites

- Executável: dist/HorizonteDownloader-0.8.2/HorizonteDownloader-0.8.2.exe, SHA-256 `c7eba51a82edc01fb01260dea9546012fc534d9c50c0554d57404d77bc8e6aa4`. Manter _internal ao lado.
- Instalador: distribuicao-0.8.2/HorizonteDownloader_Setup_0.8.2.exe e seus dois .bin, todos juntos; 2.993.001.104 bytes. Não foi instalado automaticamente. Versão binária 0.8.2.0, AppId/pasta próprios.
- Checkpoint: v0.8.2-candidate, branch update/0.8.2; entregas anteriores preservadas. Aprovação visual do usuário ainda pendente.

Nenhum teste novo no YouTube, cookie ou autenticação nesta revisão. O usuário relatou que a 0.8.1 voltou a funcionar; não se atribui causa comprovada ao bloqueio anterior. Testes públicos finais permanecem pendentes. Escalas são emulação Qt; validação nativa das escalas do Windows e instalação em Windows limpo permanecem pendentes. Diálogo de arquivo/abertura de pasta foi simulado nos testes; os workers, processamento de mídia e inferência foram reais. Sem nova extração completa/ciclo de instalação do setup. Mantidas as pendências de assinatura e fontes correspondentes para redistribuição pública.

Correções adicionais verificadas antes da entrega: foco no topo para itens recentes mesmo após rolar a lista até o fim, ativo visível após atualização e identificação 0.8.2 no texto do instalador.
