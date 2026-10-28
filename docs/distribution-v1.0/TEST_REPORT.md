# Validação — 28/10/2026

Base preservada: RC6 macOS r4, commit 280165923f24b468da061784f77d3875971af264. Nome público Horizon Downloader macOS v1.0; identificadores RC6/Companion e diretórios persistentes mantidos.

Equipamento real: MacBook Pro M5 Pro ARM64, 24 GB, macOS 27.2. Versão mínima exigida pelo conjunto binário: macOS 27.0.1. Somente ARM64; sem Rosetta. M1–M4, 8 GB e instalação realmente limpa não foram testados.

Testes executados no aplicativo empacotado:
- Diagnóstico dos runtimes e importações nativas com leitura de Homebrew e do projeto-fonte bloqueada.
- Downloads reais de mídia controlada em MP4, MKV, MP3 e M4A, verificação/decodificação, fila sequencial, pausa, cancelamento, erro 404/URL inválida, persistência de histórico/configurações.
- Playlist controlada de dois vídeos: downloads verificados e retomada sem regravar arquivos. A descoberta HTML5 também foi exercitada. O tratamento de multi_video genérico como itens de playlist é uma limitação já existente na RC6; não foi apresentado como suporte aprovado. Playlist pública do YouTube não foi baixada nesta entrega.
- Interface em português, inglês, espanhol e alemão, três tamanhos (12 layouts), navegação e textos de processamento.
- Arquivo local e URL: CPU, GPU MLX e Automático; português e detecção de idioma; TXT/SRT com tempos válidos; arquivo longo de 360 s; cancelamento durante inferência em aproximadamente 0,33 s, com término dos processos auxiliares verificado.
- Indisponibilidade controlada dos pesos MLX: Automático recorreu a CPU; GPU explícita apresentou erro claro. Pesos restaurados e hash conferido.
- Diarização e alinhamento: inferência real CPU, nove segmentos, alinhamento de palavras e dois locutores na mídia sintética de teste. Repetida com FFmpeg LGPL, sem internet, Homebrew, código-fonte ou Command Line Tools acessíveis (aproximadamente 52 s). Não é uma avaliação de precisão em áudio geral.
- Revisão de áudio em CoreAudio: reprodução, pausa, seek, contexto, caminhos Unicode e velocidades 1×/1,5×/2× com relógio real.
- Instalado em /Applications, Companion configurado pela interface, ID preservado, página real YouTube capturada no Brave, download MP3 concluído e transcrição concluída. Log real: Processamento: mlx / float16; não apenas a escolha solicitada. Resultados e recibos recebidos pelo aplicativo instalado.

Correções durante o empacotamento: inclusão de SDL3 carregada dinamicamente (causa do alerta fatal), configuração OpenSSL interna e encaminhamento correto das opções dos processos auxiliares Python. Também foi adaptada a restauração da janela ao evento de reabertura do Finder/Dock. FFmpeg LGPL é específico da distribuição; o ambiente Windows e os motores originais de desenvolvimento permanecem preservados.

Os testes com isolamento foram feitos neste mesmo Mac, sem remover instalações globais. A assinatura é ad hoc; não há Developer ID ou notarização. Gatekeeper após download e políticas de terceiros não foram validados em outro Mac. Chrome/Edge têm caminhos de registro previstos, sem validação física. Downloads externos podem falhar por autenticação, disponibilidade ou mudanças de plataforma.

Relatórios de integridade dos pacotes, tamanhos, arquitetura, assinaturas e reabertura são fornecidos em VALIDATION.json quando concluídos. As evidências detalhadas ficam no ambiente privado de desenvolvimento; dados pessoais e código-fonte não estão neste pacote.
