# Horizonte Downloader 0.8 — entrega para validação

Atualização incremental da 0.7 aprovada, na branch update/0.8. O código e os artefatos anteriores são recuperáveis pelo checkpoint v0.7-approved e bundle preservado. Não foi repetido backup integral nem instalada/atualizada dependência.

## Mudanças

- Transcrever: seletor segmentado compacto Link de vídeo/Arquivo local; exibe somente o campo do modo ativo, sem os três rótulos redundantes. Demais opções, pipeline e exportação preservados.
- Configurações: dropdown de idioma limitado a 260 px, card proporcional e linha de destino responsiva. Idioma imediato, pasta e ilustração da sidebar preservados.
- Baixar: Adicionar à fila após análise e painel Adicionar links (um por linha), sem nova aba. Fila sequencial, status/progresso por item, opções copiadas por item, inclusão durante transferência, remoção antes de iniciar, cancelamento com avanço, erro com continuidade, pausa e limpeza de registros finalizados.
- Filas pendentes são preservadas localmente; ao reabrir, precisam de Iniciar fila. Até 100 links por inclusão e 500 registros. Resolução de links ainda não analisados é um teto por vídeo, sem upscale. Formato manual de um vídeo analisado é preservado.

## Testes executados

128 testes: 127 aprovados e um ignorado por versão de CPython não afetada. Layouts em quatro idiomas, cinco páginas e três tamanhos, com escalas Qt 100/125/150%; fila preenchida também conferida em 36 combinações.

Fila real com Qt, QProcess, yt-dlp e mídia HLS própria por HTTP local: 2/3/4 links, adição durante transferência, botão de remoção do item aguardando, botão de cancelamento, próximo automático, erro HTTP seguido de sucesso, pausa/continuação, MP4, MKV e MP3. O teste com EXE compilado iniciou 21 workers sem sobreposição e registrou 17 arquivos verificados no histórico.

Regressões reais locais de download individual, playlist, 4K/1080p/720p, seleção automática/manual, áudio, combinação FFmpeg e decodificação. Transcrição local e URL em worker compilado, TXT/SRT, navegação/troca de idioma durante operação, cancelamento e retomada sem repetir bloco confirmado.

Pacote verificado sem Python/FFmpeg externos no PATH, ferramentas incluídas e 38 alvos de impersonação. EXE e catálogos extraídos do setup final foram comparados por hash e a interface extraída conferida nos quatro idiomas a 100/150%. Versão binária 0.8.0.0.

## Limitações e pendências

Não foram reexecutados downloads públicos dos provedores, teste em Windows limpo, reprodução audiovisual manual ou precisão formal de transcrição. Testes de DPI são renderização Qt. Escolha nativa de arquivo/Explorer tiveram seleção ou despacho simulado. O modelo e o backend de transcrição não mudaram; não repetimos inferência de várias horas.

Instalação/reinstalação/desinstalação completa da 0.8 não foram executadas: este ambiente restringe atalhos/HKCU (Erro 5 já registrado na 0.7) e o espaço restante é insuficiente para outra instalação completa. A extração e execução do conteúdo do instalador passaram; isso não equivale a aprovar seu ciclo completo em outro Windows. Pacote sem assinatura e auditoria de fontes correspondentes FFmpeg/Qt para redistribuição pública ainda pendente.

## Arquivos e caminhos

Principais: app/segmented.py, transcription_view.py, interface.py, download_queue.py, queue_view.py, ui.py, worker.py, i18n.py, theme.py; catálogos Qt, testes específicos e configuração de compilação/instalador. O relatório JSON contém detalhes e evidências. Downloader legado, playlist, verificação, histórico, modelos e runtime foram preservados nos componentes não relacionados.

Executável: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.8\HorizonteDownloader-0.8.exe`

Instalador: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\distribuicao-0.8\HorizonteDownloader_Setup_0.8.exe`

Tamanho dos três arquivos: 2,992,957,561 bytes (~2,99 GB). Mantenha EXE e dois .bin juntos. Para executar sem instalar, mantenha toda a pasta _internal ao lado do EXE. O repositório continua na pasta 4k-downloader-0.7 por continuidade; os novos artefatos são 0.8 e não substituem os da 0.7.

Checkpoint de entrega: v0.8-candidate. A tag v0.7-approved não foi movida. Consulte PROJECT_STATE.md, BUILD.md e TESTS.md antes da próxima atualização.
