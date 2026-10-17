# Horizonte Downloader 0.2 — entrega com playlists

Etapa posterior: empacotamento instalável em preparação, documentado em `INSTALLER-0.2.md`. A entrega de playlists descrita abaixo permanece preservada; não constitui validação do novo instalador.

Data: 16/10/2026. Atualização incremental da arquitetura Python/PySide6, yt-dlp e FFmpeg existente, sem novas dependências.

## Executável

Abra **Abrir.cmd**, na raiz do projeto, ou execute:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader\dist\HorizonteDownloader-0.2-playlists\HorizonteDownloader-0.2.exe
```

Mantenha a distribuição inteira, incluindo `_internal`. A versão visual permanece 0.2.

## Alterações

- Interface escura com seleção simplificada; formatos técnicos e logs em painéis recolhíveis.
- Seleção automática pela qualidade e compatibilidade, sem upscale ou recodificação desnecessária do vídeo; seleção manual preservada para vídeos individuais.
- Detecção de playlists e escolha de escopo quando o link contém vídeo e playlist.
- Lista leve com seleção individual, todos/nenhum e indicação de indisponibilidade conhecida.
- Fila sequencial independente de Qt; metadados completos carregados apenas para o item atual.
- Configurações aplicadas por item. A resolução de playlist é um limite: usa a melhor opção compatível até esse limite.
- Subpasta sanitizada e sem colisões; numeração pela posição original, incluindo lacunas na seleção parcial.
- Progresso individual e geral, erros tratados por item e resumo sem sucesso falso.
- Cancelamento, checkpoints atômicos e retomada da fila mais recente com configurações originais. Arquivos verificados são pulados após conferir tamanho e SHA-256; arquivos modificados são preservados.
- Abrir arquivo final e Abrir pasta. No modo individual, o comando pede ao Explorer para selecionar o arquivo; em playlists, abre o diretório da fila.
- Inspeção com ffprobe e decodificação completa com FFmpeg preservadas.

## Backups preservados

Versão 0.1 completa, com hash do executável conferido:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\backups\HorizonteDownloader-0.1-20261016-131141
```

Código e distribuição 0.2 anterior à extensão de playlists:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\backups\HorizonteDownloader-0.2-before-playlists-20261016-135005
```

As distribuições anteriores e os downloads existentes foram preservados. Não foram alteradas permissões ou configurações de segurança.

## Validação

| Cenário | Resultado e limite |
|---|---|
| Seleção, compatibilidade, UI, progresso, caminhos, fila e regressões | 41 testes automatizados passaram; controles Qt exercitados offscreen |
| Vídeo individual 2160p, 1080p e 720p | Transferências locais reais, combinação e verificação passaram; em 1080p escolheu fonte 50 FPS em vez de 25 FPS |
| Seleção manual MKV, áudio M4A e MP3 | Passaram nos seis cenários de mídia individual |
| Preservação do vídeo e alinhamento | Payload codificado preservado nos quatro cenários de vídeo individual; diferença de início das faixas de 0 s e decodificação completa sem erros |
| Playlist com múltiplos vídeos e resoluções distintas | Três vídeos verificados em 720p/1080p/2160p; falha de outro item não interrompeu a fila |
| Seleção parcial e limite de resolução | Itens 3 e 5 produziram 1080p e 720p sob limite 1080p; nomes 0003 e 0005 preservaram a ordem |
| Playlist somente áudio | Três saídas MP3 verificadas, sem faixa de vídeo; item indisponível não interrompeu os demais |
| Cancelamento durante transferência e retomada | Interrupção real de transferência local, parcial preservado; retomada pulou o item verificado sem extrair metadados ou baixar novamente |
| Estado persistente e recuperação | Testados checkpoints, retomada de pendentes, arquivos modificados preservados, trava concorrente e recuperação após encerrar processo real |
| Organização e colisões | Pasta sanitizada, sufixo de colisão e numeração original validados |
| URL inválida e falha de download | Erros exercitados sem falso sucesso; comunicação com subprocesso e recuperação da interface validadas |
| Pacote Windows | GUI renderizada, IPC do worker e binários FFmpeg/ffprobe empacotados conferidos |
| Abrir arquivo e pasta | Despacho dos comandos e caminhos finais testados; chamadas externas interceptadas nos testes de UI |
| Extração pública e download HTTP | Não validados: rede da sessão bloqueada, inclusive socket HTTP local (WinError 10013) |
| Retomada HTTP por intervalo, destaque visual do Explorer e reprodução perceptiva | Não confirmados nesta sessão |

Os testes de mídia geram fontes sintéticas locais. Somente a extração de metadados de plataforma recebe fixtures; transferências locais pelo yt-dlp, seleção, combinação, remux, conversão e verificação usam o código real. Isso não comprova extração de playlists públicas, disponibilidade real de vídeos privados ou sincronismo perceptivo em vídeos longos.

Evidências locais:

- `tests-playlists.log`: 41 testes automatizados.
- `validation-playlists.log` e `data/playlist-validation-0.2/report.json`: fila e mídia local.
- `validation-single-after-playlists.log` e `data/validation-0.2/report.json`: regressão dos seis cenários individuais.
- `build-playlists.log`: compilação PyInstaller.
- `data/package-check-0.2-playlists/result.json` e `window.png`: conferência da distribuição final.

O build usa uma área de preparação e copia os arquivos compilados, preservando dados e mídia já existentes. A correção de compatibilidade de Python 3.10.0/1 é aplicada somente em memória durante a compilação; não altera o Python global.
