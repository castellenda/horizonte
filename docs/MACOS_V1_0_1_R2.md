# Horizon Downloader macOS v1.0.1-r2 — desenvolvimento experimental

Base imutável: macos-v1.0.1-r1-experimental (4e2f85b). Uma candidata de desenvolvimento r2, ambientes/modelos compartilhados por inventário, sem .app/DMG/ZIP novos. A instalação v1.0, o .app r1, original RC6 e recuperação r4 são preservados. R1 passa a checkpoint retido no gerenciador, com seu registro anterior salvo em previous-candidate.json da r2.

## Correções

Thumbnails: o pacote r1 não contém plugins TLS Qt, comprovado por QSslSocket.availableBackends() vazio. O carregador antigo dependia de QNetworkAccessManager, cancelava pedidos ao mudar a prévia, e fila/histórico apenas liam cache. A r2 usa HTTPS verificado da biblioteca padrão Python em até 3 threads, sem desativar certificados, mantendo Qt apenas para decodificar/renderizar. Pedidos do mesmo URL são compartilhados; cache PNG atômico persiste por URL, limite 4 MiB, limites de dimensões/pixels, timeout, proteção de redirecionamento e fallback discreto. Fila e histórico também solicitam imagens ausentes; o teste real pediu uma única thumbnail para os três contextos. Funcionou no runtime r1 existente mesmo sem TLS Qt, carregando apenas o fonte r2 em estado privado, sem alterar/compilar o bundle.

Ficha: URL e catálogo analisados são independentes do campo digitado no topo. Adicionar conserva a ficha, opções e minutagens. Novos cortes recebem UUIDs novos; o motor continua renovando URLs técnicas na execução. Alterar o campo superior preserva a ficha anterior. A ficha envia somente seu próprio URL; a ação superior envia o endereço digitado. Uma análise nova só substitui a ficha ao terminar com sucesso; falha preserva a anterior.

Botão: abaixo da thumbnail, largura correspondente. Verde para configuração válida; cinza Adicionado à fila somente após persistência confirmada. Fingerprint inclui URL, conteúdo, formato, resolução, formato técnico selecionado, idioma/preferência de áudio, destino e intervalo, excluindo UUID aleatório. Retornar a configuração aceita volta a cinza; mudar opções gera configuração nova. Falha/cancelamento liberam nova inclusão. Repetir pelo histórico é uma intenção explícita e desbloqueia repetição com UUID novo. Durante o envio o botão é bloqueado.

Ações superiores: vídeo analisado no campo mostra Analisar novamente, evitando inclusão duplicada. Link novo mantém Adicionar à fila e Analisar link; completo não requer análise manual e não herda minutagens da ficha anterior. Playlists analisadas preservam a inclusão superior e a seleção de itens; lote continua convencional. Não foi criado Novo link.

Layout: Conteúdo | Resolução | Formato | Tipo de download | pasta. Alturas 36 px; larguras por medidas reais do estilo Qt (incluindo área de texto, ícones e seta). Quando necessário a linha inteira fica abaixo da área da thumbnail, preservando a sequência horizontal; em janelas amplas fica ao lado, como a referência Photoshop. Destino continua no controle interno/preferência existente, visível por tooltip e seletor, sem campo de caminho na ficha. Opções avançadas ocultas: objetos, tabela, lógica e configurações mantidos; resolução/conteúdo/formato/áudio básicos continuam acessíveis. A seleção manual detalhada fica temporariamente sem botão visível, conforme solicitado; não foi excluída nem substituída.

## Testes e limites

140 testes automatizados aprovados: cache, deduplicação, fallback/limites, estados/identidade/erros de fila, links independentes, preservação em análises, intervalos, fila/histórico legado, playlists/lotes, segurança do gerenciador e compartilhamento. Comando:

```sh
QT_QPA_PLATFORM=offscreen TMPDIR=/private/tmp PYTHONPATH=.:tests PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m unittest tests.test_thumbnails_r2 tests.test_revision_r2 tests.test_partial_interface tests.test_partial_download tests.test_planning tests.test_v08 tests.test_playlists tests.test_v05 tests.test_environment_management tests.test_context_download_09102
```

Testes reais Qt/QProcess no desenvolvimento: vídeo autorizado msDUOx00g90, dois intervalos 00:05–00:10 e 00:10–00:15 sem nova análise manual (apenas uma análise inicial), repetição do primeiro pelo histórico, áudio MP3 00:15–00:20, download completo de fixture própria pelo botão superior com a ficha antiga preservada. Cinco tarefas concluídas e registradas. Decodificação FFmpeg aprovada em todas. Thumbnails reais na ficha, fila e histórico reaberto, uma requisição HTTPS. Nova análise com HTTP 404 preservou a ficha; análise de outra mídia própria a substituiu corretamente. Cancelamento de um worker/FFmpeg próprio, outro concluir e retomada do cancelado passaram novamente.

Tema aplicado: capturas e medidas de texto/área disponível em 850×700, 1180×850, 1550×1000, em vídeo e áudio Original, sem recorte dos quatro seletores. Títulos/linhas da fila continuam com elipse responsiva existente. Inicialização normal com IPC privado também passou. Testes funcionais são automatizados com widgets reais e arquivos/rede reais, em plataforma Qt offscreen; não equivalem a aprovação humana com mouse ou reprodução perceptiva.

Sem testes Windows, sem mudança no motor Whisper/MLX/diarização, sem nova revisão ponta a ponta do Companion/Brave, sem compilação/distribuição r2. Herda limites de corte r1 (HDR não aprovado, recodificação e tolerância temporal documentadas). Playlists/lotes têm regressão automatizada; não foi baixada uma playlist pública inteira nesta rodada.

## Abrir e continuar

Abrir ../Abrir Horizon Downloader r2.command no Finder. Executa apenas .venv existente e main.py desta candidata, com dados próprios em ~/Library/Application Support/Horizonte Downloader Candidates/v1.0.1-r2. Não copiar para Aplicativos nem registrar o Companion experimental.

Gerenciador da candidata aceita preparar-atualizacao NOVO-ID --versao 1.0.1 --a-partir macos-v1-0-1-r2 para uma próxima revisão expressamente solicitada. Exige checkpoint limpo/testado e inventário compatível, conserva o anterior sem copiar o .app. Não executar agora. Nenhuma promoção está autorizada.

Evidências e relatório final: logs/macos-v1-0-1-r2 e docs/MACOS_V1_0_1_R2_REPORT.md na raiz de desenvolvimento, fora do código, para não alterar o HEAD testado.
