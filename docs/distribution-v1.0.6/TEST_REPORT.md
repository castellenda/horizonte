# Relatório de testes — Horizon Downloader macOS v1.0.6 (24/11/2026)

## v1.0.6
- Visual novo (canvas "Janela única", "Configurações (janela única)" e "Companion (estilo novo)"): abas no topo, Baixar e
  Imagens em conversa, painel da fila, Histórico em galeria (por dia, busca, filtros, selo "novo"), Configurações v2,
  Companion v2, tokens de cor novos, "Reduzir animações".
- A tela de Baixar anterior continua no app (mesmos controles e regras); a conversa só a conduz, então análise, fila,
  trecho (recodificado = corte exato), playlists e formato manual seguem iguais.
- Testes: `tests/test_v106.py` (19) + contratos ajustados (índice da aba Baixar, lista da fila na tela anterior,
  paleta nova, larguras sem a barra lateral, versão 1.0.6). Suíte do Linux por arquivo: tudo passa, exceto os 2 antigos
  já conhecidos que travam o Qt offscreen (iguais na 1.0.5). Testes do Companion em Node: 8/8.

## v1.0.5
- Companion/YouTube: o player b485e332 quebrou a solução do desafio "n" no yt-dlp 2026.10.26 (formatos sumiam →
  "Requested format is not available"). yt-dlp 2026.11.23 testado 12/12 no runtime do app; o worker reanalisa uma vez
  quando o formato planejado some (mesmo tipo/formato/teto).
- Tela Imagens (YouTube e Instagram), Companion "Baixar imagens", filtro do Histórico, início estilo IA em Baixar e
  Transcrever, "Limpar tudo" na lista.
- Testes: `tests/test_v105.py`, `tests/test_v105_images.py` (23) e `tests/test_v105_hero.py` (5). Suíte do Linux por
  arquivo: só falhas de tempo sob carga (passam isoladas). No Mac, dentro do pacote: validação ok, test_v105*, test_v104,
  test_v081 ok, test_r6_revisao só os 2 testes que exigem PIL. Links reais no Mac: 3 YouTube (todos os tamanhos), carrossel
  do Instagram com 10 fotos e carrossel com 3 vídeos reconhecidos. Usada instalada pelo usuário (candidatas 001 a 009).

## v1.0.4
- Redesign aprovado no canvas "Horizonte — Redesign": Configurações, card de Baixar, fila, tela de transcrição
  (coluna de tempo/locutor, player "Ouvir trecho" em uma linha, revisão nas abas da esquerda), Companion com trecho e
  tema sincronizado, sons de conclusão, modo rosa escondido.
- Corte de trecho: falha intermitente "ffmpeg exited with code 8" reproduzida no Mac (recusa do YouTube, não a
  minutagem); o worker tenta de novo até 3 vezes com endereços novos.
- Testes: suíte completa no Linux (as únicas falhas são o mesmo teste antigo dependente de ordem, iguais à base);
  `tests/test_v104.py` (20). No Mac: validação isolada do pacote ok, `test_v104` 20/20 dentro do pacote, `test_r4_clip`
  ok, `test_r6_revisao` só com os 2 testes que exigem PIL; assinatura ok. Usada como teste instalada (candidatas 003 a 006).

## v1.0.3
- Marca nova (logo aprovado em SVG com degradê; ícone do Mac no grid da Apple; ícones do Companion).
- Animações padronizadas (opção A): uma linha de 3 px na borda inferior do card na fila, na transcrição e no Companion;
  percentual real enche a linha, sem percentual uma luz verde corre, conclusão pisca uma vez, falha fica vermelha;
  "Reduzir movimento" do macOS respeitado.
- Etapa pós-download escondida (sem "Processando"); no corte, a etapa FFmpeg anterior ao download continua visível.
- Opções de "Somente áudio" no mesmo lugar das de vídeo.
- Correção de estabilidade: a medição do layout podia receber um objeto de estilo inválido do PySide (visto nos testes
  dentro do pacote); agora usa o estilo do aplicativo como reserva.
- Testes: suíte completa no Linux (609 passaram; as 9 falhas restantes são um mesmo teste dependente de ordem, iguais à
  base). No Mac: validação isolada do pacote (inicialização, download, CPU, MLX, Companion, dados preservados) ok;
  `test_r6_revisao` 3× dentro do pacote (só os 2 testes que exigem PIL, ferramenta de desenvolvimento, não rodam) e
  `test_r4_clip` ok; auditoria de 896 binários (mínimo macOS 14.0) ok.

## v1.0.2
- Vídeos verticais: a resolução ("p") passa a ser o lado menor da imagem em todo o app (lista, escolha automática,
  fila, Companion, verificação, corte). Antes, num Short 1080×1920, "360p" baixava 144×256 e "1080p" baixava 608×1080.
- Shorts: análise, opção "Selecionar trecho" e corte antes de baixar verificados com um Short público real no Mac.
- A barra lateral não mostra mais "TESTE" na versão distribuída.

## Base herdada da v1.0.1

Base: candidata R6 (Git `macos-v1.0.1-r6-experimental`). Equipamento: MacBook Pro M5 Pro, 24 GB, macOS 27.2.

## Compatibilidade
- Auditoria de todos os 896 binários nativos do aplicativo: nenhum exige mais que macOS 14.0; todos ARM64; nenhuma
  dependência fora do pacote; assinatura ad hoc válida (`codesign --verify --deep --strict`). Na v1.0, 197 exigiam macOS 27.
- Não foi possível testar fisicamente em um Mac com macOS 14, 15 ou 26 nem em M1–M4: a compatibilidade é garantida pela
  auditoria dos binários e pelo uso das distribuições oficiais, não por um teste nesses sistemas.

## Testes no aplicativo empacotado, com Homebrew e código-fonte bloqueados (sandbox)
- Inicialização e diagnóstico dos três ambientes.
- Download real do YouTube (360p, AV1 + AAC), com o desafio do YouTube resolvido pelo Node incluído; verificação/decodificação sem erros.
- Download local controlado com verificação.
- Transcrição em GPU Apple (MLX, float16) e em CPU (int8), arquivos TXT e SRT válidos.
- Transcrição avançada com identificação de locutores (CPU): dois locutores detectados no áudio de teste.
- Conexão do Companion pelo host nativo do aplicativo.
- Dados e preferências do usuário inalterados durante os testes.

## Suíte de testes da R6 executada dentro do aplicativo empacotado (Python, Qt 6.9.3 e FFmpeg do pacote)
- 619 testes. As diferenças em relação ao ambiente de desenvolvimento foram todas explicadas: comparações de caminho
  `/var` × `/private/var` do macOS e testes que exigem a identidade de candidata ou ferramentas de desenvolvimento que
  não acompanham o produto. Os mesmos módulos falham igualmente no ambiente de desenvolvimento do Mac.
- Defeito real encontrado e corrigido: cortar um trecho a partir da transcrição não funcionava em nenhuma versão
  empacotada (o processo de corte não era aceito pelo lançador). Agora os 9 testes de corte passam dentro do pacote.

## Limitações conhecidas
- Sem notarização da Apple: na primeira abertura é preciso liberar em Ajustes do Sistema > Privacidade e Segurança
  (passo a passo no LEIA-ME).
- Somente Macs com chip Apple. Transcrição avançada exige memória adicional; Macs com 8 GB não foram testados.
- Downloads dependem das regras e da disponibilidade de cada plataforma.
