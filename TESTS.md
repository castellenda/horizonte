# Testes e evidências — 0.8.1

Executado em 17/10/2026 na branch update/0.8.1. Suíte: **135 testes, 134 aprovados e um ignorado** (caso exclusivo de versões antigas do CPython). Evidência compacta: checkpoints/v0.8.1/validation.json. Histórico da 0.8 preservado em checkpoints/v0.8 e no Git.

## Ambiente e execução

Usar o Python existente, sem instalar/atualizar dependências:

```powershell
$env:PYTHONIOENCODING='utf-8'
$env:TEMP="$PWD/data/test-temp"
$env:TMP=$env:TEMP
$env:QT_QPA_PLATFORM='offscreen'
$env:QT_QPA_FONTDIR='C:/Windows/Fonts'
.venv/Scripts/python.exe -m unittest discover -s tests -v
```

Os testes HTTP usam somente mídia própria e 127.0.0.1. O sandbox bloqueou sockets com WinError 10013; a repetição com execução autorizada passou, sem alterar segurança, firewall, PATH global ou dependências. Dados de teste isolados por DOWNLOADER_DATA; não utilizar AppData pessoal.

## O que foi executado

| Área | Ferramenta | Resultado observado |
|---|---|---|
| Regressão | unittest discover, incluindo test_v081.py | 134 aprovados, um skip; histórico, planos/formatos, playlists, fila, diretórios, transcrição, idiomas e miniaturas |
| Entrada unificada | test_v081.py | Colagem de um/múltiplos links; ausência de análise automática ao digitar; preferências copiadas durante download; seleção opcional de playlist preservada; escopos gravados atomicamente; retomada por manifesto |
| Layout | validate_v081_ui.py | Quatro idiomas, 1366x768/1100x800/850x480, escalas Qt 100/125/150%, cinco páginas, notebook mostrando entrada/preferências/início da fila, botões compactos e seletores sem corte |
| Fila preenchida | validate_v081_queue_ui.py | 36 combinações de idioma/tamanho/escala; títulos externos preservados; navegação e origem URL/local |
| Interface compilada | validate_v081_frozen_ui.py | Baixar e Transcrever comparados por pixels com o código, quatro idiomas, 100/150% |
| Downloads reais compilados | validate_v081_queue.py --frozen EXE | 41 workers sem sobreposição; individual; filas 2/3/4 links; inclusão durante transferência; remoção de aguardando; cancelamento com continuidade; HTTP 404 seguido de sucesso; pausa/continuação; MP4/MKV/MP3; análise opcional preservando plano; entrada principal sem análise manual; playlist RSS de dois vídeos na lista central; 20 arquivos no histórico |
| Transcrição local | validate_v081_local_ui.py, com/sem --frozen EXE | Análise e inferência reais; TXT/SRT; hash do original preservado; idioma e navegação durante operação; prévia/cópia de texto; despacho da pasta |
| Transcrição por URL | validate_v081_transcription_url.py, com/sem --frozen | Áudio HTTP próprio, inferência real; cancelamento após bloco salvo; retomada sem repetir bloco; limpeza de temporários; TXT/SRT |
| Pacote portátil | check_distribution_v081.py | Sem Python/FFmpeg externos no PATH; recursos incluídos; codificar/inspecionar/decodificar mídia com FFmpeg/FFprobe; Node e 38 alvos de impersonação; destino persistido |
| Preservação | validation-v081-preservation.json | 2.111 arquivos de recursos idênticos ao manifesto 0.8; só EXE/catálogos alterados; EXE 0.8 original preservado; motores, formatos, armazenamento, dependências e ícone inalterados |
| Instalador | verify_v081_installer_content.py | EXE e catálogos extraídos e comparados por SHA-256; GUI extraída renderizada nos quatro idiomas em 100/150%, pixels correspondentes ao build final; ciclo completo de instalação pendente |

Escalas são emulação Qt, sem alteração do Windows. Seleção nativa de arquivo e despacho de abertura de pasta foram simulados nos testes; a transcrição e os workers não foram simulados. A comparação da tela Transcrever compilada cobre os primeiros 800 pixels lógicos, incluindo formulário e ações; Baixar é comparada integralmente.

## Falhas encontradas e limites

A conferência visual identificou texto duplicado sob os widgets das linhas da fila; corrigido antes do build final. Um teste antigo esperava o título 0.8; atualizado para 0.8.1. Os testes de rede inicialmente falharam pelo bloqueio do sandbox e passaram no ambiente de execução autorizado.

Uma página HTML5 com dois vídeos foi reconhecida como multi_video, mas os itens falharam no pipeline de playlist existente (seleção de entrada não respeitada pelo extrator genérico). Esse caso não foi aprovado nem corrigido nesta atualização de interface; worker.py e playlists.py permanecem idênticos à base. A playlist RSS com duas mídias HLS próprias passou integralmente.

Pendentes: downloads e playlists de provedores públicos; Windows limpo; instalação/reinstalação/desinstalação completas; reprodução audiovisual manual; WER formal; transcrição de várias horas. Mantidas as pendências de assinatura e fontes correspondentes FFmpeg/Qt para redistribuição pública. Imagens de referência não chegaram nesta conversa: layout baseado nas instruções textuais.

Não considerar a versão aprovada pelo usuário automaticamente. Não repetir build/inferência/leituras de vários GB para mudanças apenas documentais.
