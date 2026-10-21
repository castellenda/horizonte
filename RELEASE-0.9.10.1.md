# Horizonte Downloader 0.9.10.1 — candidata de teste

Base v0.9.10-candidate preservada em v0.9.10.1-prechange. Correção incremental do popup: navegação Baixar/Transcrever separada de ações explícitas, sem fallback de download em tela de transcrição vazia; feedback assíncrono pertence à tela que iniciou a ação. Uma única área de tarefa da tela ativa muda de progresso para resultado. Não existe card Última transcrição.

A largura nominal da 0.9.9.2 era 380 CSS px (570 pixels com escala 150%). A regra max-width:379px da 0.9.10 aplicava width:100% durante a negociação da largura do popup, permitindo colapso intrínseco. Agora html e body fixam 380 CSS px, preservando as medidas anteriores; rolagem natural permanece disponível em telas pequenas/zoom. As capturas de layout são fixtures renderizadas, separadas da evidência de operações reais.

Motores, modelos, workers, protocolo e persistência inalterados. Identidade do aplicativo/host/extensão atualizada. Candidata terá host QA exclusivo .qa091001, estado próprio e dependências reutilizadas. Nenhum registro de produção ou de candidatas anteriores pode ser substituído.

Validação funcional e artefatos: em andamento. Esta não é aprovação humana.
