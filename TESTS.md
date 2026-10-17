# Testes proporcionais e evidências

Base 0.7: 117 testes, 116 aprovados e um ignorado por versão de CPython não afetada. A configuração Git/documental não modifica o aplicativo: hashes das entradas compiladas serão conferidos e a recuperação Git testada; não repetir inferência de duas horas nem compilar novamente por isso.

## Comando unitário (PowerShell, raiz)

```powershell
$env:PYTHONIOENCODING='utf-8'
$env:TEMP="$PWD\data\test-temp"
$env:TMP=$env:TEMP
New-Item -ItemType Directory -Force -Path $env:TEMP | Out-Null
$env:QT_QPA_PLATFORM='offscreen'
$env:QT_QPA_FONTDIR='C:/Windows/Fonts'
.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Para foco, use `-p test_v07.py` ou outro arquivo da matriz, sem repetir toda a suíte a cada edição. Confira o código de saída; a linha OK sozinha em log antigo não comprova o estado atual.

| Alteração | Verificação inicial | Quando ampliar |
|---|---|---|
| Docs/Git/exclusões | check_checkpoint.py, git diff --check, staged diff, exclusões e restauração do bundle | divergência de código/configuração, arquivo necessário fora do Git |
| Layout/navegação/idioma | test_ui_v02.py, test_v05.py, test_v07.py; tools/validate_v07_ui.py | três escalas e executável congelado se mudou layout/catálogos |
| Seleção de formato/worker | test_planning.py, test_v02.py, test_v03.py; tools/validate_v02.py | download local real, merge/decode e cenários públicos autorizados |
| Playlist/fila | test_playlists.py, test_playlist_ui.py; tools/validate_playlists.py | cancelamento/retomada e mistura de resoluções/indisponíveis |
| Histórico/destino | test_v05.py, test_distribution.py | SQLite real isolado, reinício e ações de caminho final |
| Transcrição/arquivo local | test_v06.py, test_v07.py; tools/validate_v07_local_ui.py | pipeline real nos formatos afetados, cancelamento/retomada; GPU/CPU se runtime mudou |
| yt-dlp/provedores | test_v03.py, test_v04.py e teste público do provedor afetado | não confundir fixtures com internet/autenticação real |
| Dependência/PyInstaller/Inno | test_build_compat.py, test_distribution.py; tools/check_distribution.py | executável compilado, recursos, instalação/reinstalação/desinstalação e máquina limpa quando disponível |

## UI/DPI e executável

```powershell
$env:QT_SCALE_FACTOR='1'  # repetir 1.25 e 1.5 quando layout mudar
.venv\Scripts\python.exe tools/validate_v07_ui.py
.venv\Scripts\python.exe tools/validate_v07_frozen_ui.py
.venv\Scripts\python.exe tools/validate_v07_local_ui.py --frozen "$PWD\dist\HorizonteDownloader-0.7\HorizonteDownloader-0.7.exe"
.venv\Scripts\python.exe tools/check_distribution.py
```

As ferramentas têm nomes/caminhos de versão 0.7 e precondições específicas; leia apenas a ferramenta pertinente antes de executá-la. Vários integradores dependem de fixtures externas em data e não funcionam só com um clone Git. Não baixar/criar dados pesados para uma mudança não relacionada. Documentar fixture/procedência necessária quando ampliar esses testes.

## Evidência da base e limites

Resumo versionado: checkpoints/v0.7/validation.json. Relatório completo local (não versionado): release-report-0.7.json. Logs/capturas ficam fora do Git em data/qa e *.log.

- Real: dez formatos de arquivo local; GPU FP16/CPU int8/alternativa automática; corrupção/sem áudio; identidade do original; cancelamento/retomada; TXT/SRT e UTF-8; tarefa longa de 7200 s, fixture de fala repetida (~131 s nesta RTX 4090).
- Real: quatro idiomas × três tamanhos × cinco páginas; escalas Qt 100/125/150%; pixels fonte/congelado; worker QProcess e navegação/troca de idioma durante trabalho.
- Real: download e playlists com HTTP local, FFmpeg encode/merge/probe/decode, hashes de pacotes, histórico, runtime incluído sem Python/FFmpeg no PATH e 38 alvos de impersonação.
- Real: EXE e catálogos extraídos do setup final, hashes e UI em quatro idiomas a 100/150%. Extração reutilizou recursos da distribuição canônica; não equivale a instalação integral aprovada.
- Bloqueado: instalação real extraiu os recursos mas reverteu por Erro 5 nos atalhos/HKCU deste ambiente. Não aprovados reinstalação/desinstalação, atalhos via Explorer ou Windows limpo. Não enfraquecer segurança para fazer teste passar.
- Não executado: novos downloads públicos de cada provedor na 0.7, RTX 2060, avaliação perceptual/manual de reprodução e WER formal. Escolha nativa de arquivo teve seleção simulada; abertura de pasta teve despacho simulado.

## Registrar nova validação

Após teste relevante, registrar comando, data, ambiente, resultado e limitações; associar evidência ao commit/artefato efetivamente testado. Mudanças posteriores podem invalidar somente os resultados afetados. Não mover uma tag aprovada para um build diferente. Criar evidência compacta nova para cada checkpoint; não sobrescrever o resumo histórico da 0.7.

## Importação inicial no Git

O diff inicial inclui avisos de whitespace já existentes em módulos e avisos de licença da base (linhas vazias finais e espaços finais). Eles foram registrados em data/git-initial-whitespace.log; não se formatou código nem textos de licença para ocultá-los. Os arquivos novos de continuidade passam em diff --check. `.gitattributes` preserva bytes exatos (inclusive CRLF), evitando que um clone altere fontes/catálogos e invalide os hashes. Nas próximas alterações, conferir somente o diff incremental.
