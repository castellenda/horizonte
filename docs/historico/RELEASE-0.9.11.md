# Horizonte Downloader 0.9.11 — candidata de teste

## Pasta de entrega

Use `dist/HorizonteDownloader-0.9.11-final/HorizonteDownloader-0.9.11.exe`, ou o atalho `Abrir Horizonte 0.9.11.cmd` dessa pasta. A pasta sem `-final` contém a compilação de validação, preservada; não é a entrega final. Não foi gerado instalador nem substituída uma instalação anterior.

## Nova aba Baixar

Preparação à esquerda, fila com a maior área ao centro e detalhes à direita. Os divisores são redimensionáveis e preservam o ajuste ao atualizar a fila. Em janelas menores os detalhes podem ser recolhidos; em modo compacto eles ocupam uma área própria, com retorno à fila. Capturas Qt reais do executável em 1672×1000, 1100×800 e 850×650 estão em `checkpoints/v0.9.11`. Os itens dessas capturas são fixtures explícitas para conferir estados e seleção; nenhuma porcentagem é simulada durante o uso normal.

Os padrões de conteúdo, resolução, formato e destino estão disponíveis antes de adicionar links. Permanecem no Store SQLite existente: `download_defaults` guarda conteúdo/formato/limite, e `destination` continua sendo a única preferência global de pasta. Cada tarefa recebe uma cópia independente. Alterar o padrão para MP3 não muda os MKV já enfileirados. Permanecem MP4/MKV e Original/MP3/M4A/OPUS/FLAC, conforme o tipo de conteúdo.

A entrada única aceita um ou vários links por linha, elimina duplicados no mesmo envio e informa a quantidade válida. Enter envia um link; em entrada multilinha, Enter continua a edição e Ctrl+Enter confirma o envio. O botão Adicionar funciona nos dois casos. Após enviar, os links inválidos ficam no campo. Novos links podem ser adicionados durante uma transferência, respeitando a pausa manual e a fila sequencial.

**Analisar é opcional e não adiciona à fila.** Exibe o catálogo no painel direito, com opções individuais e seleção manual existente. O botão de confirmação desse painel usa as escolhas individuais sem modificar os padrões globais. Um limite individual de 2160p não modifica o padrão global de 1080p.

O clique em uma linha apresenta o item correspondente. Tarefas ainda não iniciadas podem receber ajustes individuais; tarefas ativas, retomadas ou concluídas são somente leitura. A edição de uma playlist aguardando preserva exatamente os vídeos selecionados e atualiza sua política de qualidade. Ações existentes de arquivo, pasta, origem, cancelamento, nova tentativa e remoção continuam associadas ao ID correto. Remover um registro mantém o arquivo físico.

## Resolução, fila e preservação

O seletor existente de playlist também é reutilizado na análise individual para interpretar a resolução como teto. Melhor disponível escolhe a maior representação compatível de cada fonte; um teto de 1080p aceita 720p e não ultrapassa 1080p. Combinações incompatíveis são rejeitadas com mensagem, sem upscale nem troca silenciosa de formato. O painel diferencia solicitado e efetivo.

A ordenação visual não muda o FIFO. Filtros, progresso real, pausa da fila, retomada, remoção, limpeza de concluídos e detalhes da operação foram mantidos. Playlists usam o motor e a seleção existentes. Mix exige decisão explícita e limite 10/20/50/100; URLs de rádio sem vídeo identificável não iniciam enumeração ilimitada.

Sidebar e Transcrever foram preservados, exceto a identificação da versão do aplicativo. Os arquivos de motores, catálogo, playlist, tema e transcrição protegidos foram conferidos por hash contra a base. Os arquivos de produto do Companion permanecem byte a byte na **0.9.10.4**. Apenas a configuração do pacote aponta ao host QA exclusivo `com.horizonte.downloader.qa0911`; o host stdlib compatível anterior é reutilizado. Produção e hosts de outras versões não foram alterados.

## Testes e evidências

- Suíte anterior: 428 casos, consolidados com retestes nativos; 427 aprovados e 1 ignorado por condição de build já prevista. Oito contratos novos aprovados: lote, destinos independentes, Mix limitado, edição de playlist e divisores. Total: **435 aprovados e 1 ignorado**.
- 27 cenários Qt passaram na fonte e no executável final: snapshots MKV/MP3, reinício, Enter/Ctrl+Enter, inválidos, duplicados, seis combinações de teto/qualidade, incompatibilidade, análise individual, FIFO, bloqueio de edição, nova tentativa, remoção sem apagar mídia e três tamanhos de janela.
- Worker real com mídia própria em localhost: MKV verificado, metadados, adição durante transferência, pausa manual, retomada FIFO, falha recuperável, nova tentativa com o mesmo ID, cancelamento e conclusão com janela oculta. Histórico foi registrado pelo mecanismo existente.
- Brave isolado → Native Messaging real → primeira compilação: transcrição simples e avançada com modelos existentes, identificação de locutores/alinhamento, downloads nos quatro formatos com FFprobe, workers distintos, conclusão nas duas ordens, falhas independentes e continuidade com popup fechado e aplicativo oculto.
- Executável final: diagnóstico Qt completo e regressão pelo host real reutilizando projetos salvos, sem inferência repetida desnecessariamente. Inclui download real, falha independente, playlist finita, cópia integral, restauração do projeto correto e abertura discreta após encerrar. Os workers são idênticos aos da primeira compilação; a diferença final trata somente edição de playlist e geometria dos divisores.
- Checagem de hashes protege 54 fontes/artefatos anteriores; registro QA anterior também foi comparado. Evidências em `checkpoints/v0.9.11/validation.json`, com separação entre fixtures, contratos simulados e processamento real.

O teste gráfico de popup passou ao executar o clique no ciclo normal de eventos com a janela ativa; não foi acrescentado atraso ao aplicativo. Alguns testes offscreen foram repetidos com o renderizador Windows para eliminar diferenças de foco/teardown do ambiente.

## Compilação e limites

Foram feitas duas compilações incrementais de código: a primeira para validação; a final corrige a preservação da seleção parcial de playlist encontrada na auditoria. Ambas foram preservadas. Uma preparação inicial foi interrompida por restrição a links NTFS antes de compilar. Não houve build de instalador/host, instalação de modelos ou duplicação dos ambientes pesados. Dois componentes pequenos de QtTest já instalados foram vinculados por NTFS exclusivamente para o diagnóstico opt-in empacotado.

Extração pública dos vídeos ilustrados e de Mixes do YouTube não foi repetida. Playlists finitas e mídia local foram processadas realmente; decisões de Mix e limites foram validadas por contratos controlados. Nesta etapa foi usado Brave; Chrome, Edge e gestos físicos no ícone da barra não receberam nova validação. Lançamentos do reprodutor externo e Explorer foram suprimidos no teste automatizado; associação, existência e verificação dos arquivos foram testadas. Validação humana da aparência e do fluxo permanece pendente.

Os registros de QA foram arquivados sem excluir mídias, exportações ou projetos. A entrega usa estado QA próprio e fila limpa. Históricos das instalações anteriores permanecem nas respectivas instalações, sem migração. As referências históricas ausentes já documentadas no checkpoint anterior foram mantidas, sem reconstrução ou exclusão.

## Arquivos e checkpoints

Produto: `app/download_workspace.py` (novo), `app/interface.py`, `app/queue_view.py`, `app/download_queue.py`, `app/ui.py`; identificação de versão em `app/background.py` e `app/companion_bridge.py`; diagnóstico opt-in em `app/download_check_0911.py`, `app/background_check.py` e `main.py`; traduções PT-BR/EN/ES/DE e seus catálogos. Build: habilitação de 0.9.11 em `tools/build_code_update.py`. A lista completa de testes, ferramentas e documentação está no Git e no manifesto de fontes.

Segurança: `v0.9.11-prechange`. Layout/fluxos: `a8908b5`. Pré-build: `v0.9.11-prebuild`. Fonte final compilada: `v0.9.11-final-prebuild` (`dbf89a6`). Entrega: `v0.9.11-candidate`. O ZIP de fontes contém a fonte final compilada; o manifesto registra seus hashes e o SHA-256 do EXE.
