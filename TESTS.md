# Testes e evidências — 0.8

Suíte final: **128 testes, 127 aprovados, um ignorado** (compatibilidade exclusiva de versões antigas do CPython). Versão 0.7 e evidências históricas em checkpoints/v0.7 e no Git. Não repetir todo o histórico de validação por mudança documental.

## Início e execução proporcional

```powershell
$env:PYTHONIOENCODING='utf-8'
$env:TEMP="$PWD\data\test-temp"
$env:TMP=$env:TEMP
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
$env:QT_QPA_PLATFORM='offscreen'
$env:QT_QPA_FONTDIR='C:/Windows/Fonts'
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Usar `-p test_v08.py` para estado/controlador da fila; ampliar conforme o risco. Alteração só documental requer checkpoint, diff, exclusões e recuperação, não inferência/instalador. Testes de integração podem depender de fixtures locais em data, excluídas do Git; ler apenas a ferramenta relevante antes de executar.

| Alteração | Testes pertinentes |
|---|---|
| Fila independente | test_v08.py; tools/validate_v08_queue.py (HTTP/HLS próprios, QProcess e verificação reais) |
| Layout/origem/idioma | tools/validate_v08_ui.py, validate_v08_queue_ui.py, validate_v08_frozen_ui.py; test_v07.py |
| Transcrição | test_v06.py/test_v07.py; tools/validate_v08_local_ui.py e validate_v08_transcription_url.py |
| Download/formatos | test_planning.py/test_v02.py/test_v03.py; tools/validate_v08_downloads.py |
| Playlists | test_playlists.py/test_playlist_ui.py; tools/validate_v08_playlists.py |
| Histórico/destino | test_v05.py/test_distribution.py e histórico gerado pela fila real |
| Pacote | tools/check_distribution.py; tools/verify_v08_installer_content.py; teste instalado se ambiente permitir |

Exemplos, após compilar a versão correta:

```powershell
.venv\Scripts\python.exe tools/validate_v08_queue.py --frozen "$PWD\dist\HorizonteDownloader-0.8\HorizonteDownloader-0.8.exe"
$env:QT_SCALE_FACTOR='1'  # repetir 1.25 e 1.5 se layout mudar
.venv\Scripts\python.exe tools/validate_v08_ui.py
.venv\Scripts\python.exe tools/validate_v08_queue_ui.py
.venv\Scripts\python.exe tools/validate_v08_frozen_ui.py
.venv\Scripts\python.exe tools/check_distribution.py
```

## O que foi efetivamente executado

- Fila de 2/3/4 URLs com extração yt-dlp nativa de HLS local e áudio/vídeo em 720p/1080p. Adicionar durante operação, remover aguardando pelo botão, cancelar pelo botão, continuar após cancelamento/HTTP 404, pausar/continuar, enfileirar após análise, MP4/MKV/MP3 e histórico. EXE final: 21 workers sem sobreposição, 17 registros verificados e milhares de eventos de heartbeat.
- Persistência atômica, snapshot das opções, corrupção preservada, recuperação de interrompidos, limpeza sem apagar downloads, limite de lotes, metadados de playlist limitados e pausa sem loop em falha de armazenamento: testes específicos.
- UI real Qt em quatro idiomas × três tamanhos × cinco páginas e escalas 100/125/150%; fila preenchida em mais 36 combinações, botões segmentados clicados, títulos externos preservados. Fonte e GUI congelada comparadas por pixels.
- Regressões locais reais: individual, playlists, 4K/1080p/720p, áudio, seleção manual, FFmpeg e decodificação. Backend de playlist preservado por hash.
- Transcrição local e URL via worker congelado com inferência real, TXT/SRT, arquivo original preservado, navegação e idioma durante operação, cancelamento/retomada sem repetir bloco confirmado. Backend/modelo não mudaram; não houve nova execução de várias horas.
- Pacote com PATH sem Python/FFmpeg externos, ferramentas incluídas e 38 alvos de impersonação. Conteúdo do setup extraído: hashes do EXE/catálogos e GUI comparada nos quatro idiomas a 100/150%.

## Limites e registro futuro

Não foram reexecutados downloads públicos de todos os provedores; fixtures não comprovam internet/autenticação. Sem Windows limpo, reprodução audiovisual manual, RTX 2060 ou WER formal. DPI é emulação Qt. Escolha nativa de arquivo/Explorer tiveram seleção ou despacho simulado. Instalação/reinstalação/desinstalação completas da 0.8 não executadas: sandbox bloqueia atalhos/HKCU e o espaço restante não comporta outra instalação. Não alterar segurança para obter sucesso.

Relatório completo local: release-report-0.8.json; resumo versionado: checkpoints/v0.8/validation.json. Registre comando, ambiente, data, resultado, limitações e vínculo ao commit/artefato. Mudança posterior invalida apenas resultados afetados. Não promova um teste não executado nem um candidato a aprovado.

No primeiro commit foram preservados avisos preexistentes de whitespace das fontes/licenças. .gitattributes preserva bytes/CRLF. Conferir o diff incremental; não formatar o projeto inteiro para ocultar avisos históricos.
