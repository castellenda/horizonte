# Horizonte Downloader 0.7 — entrega de validação

Atualização incremental da 0.6: origem URL/arquivo local na transcrição, quatro idiomas de interface e ajustes pontuais de responsividade. Whisper Turbo, downloader, playlists, tema, logo e bibliotecas foram preservados. Não há edições Core/AI nesta versão.

## Validação executada

- 117 testes unitários: 116 aprovados, um ignorado por não se aplicar à versão do CPython.
- Quatro idiomas, cinco páginas e três tamanhos de janela, em escalas Qt 100%, 125% e 150%. Executável final comparado ao código-fonte por pixels.
- Dez formatos locais: MP4, MKV, MOV, WEBM, AVI, MP3, WAV, M4A, FLAC e Opus. GPU FP16, CPU int8 e alternativa automática de CPU. Arquivos originais preservados por SHA-256.
- Cancelamento, retomada de blocos confirmados, TXT/SRT, nomes Unicode, arquivos inválidos/sem áudio e origem alterada. Transcrição offline e áudio de duas horas (fixture repetida), concluído em aproximadamente 131 segundos nesta RTX 4090.
- Interface responsiva com QProcess real: arquivo local e URL servida por HTTP local, cancelamento/retomada e troca de idioma durante a operação. Títulos, caminhos e transcrições não são traduzidos.
- Regressões locais de downloads, 4K/1080p/720p, MP4/MKV/áudio, FFmpeg, verificação, playlists e histórico. Não equivalem a novos testes públicos de cada provedor.
- Python e FFmpeg externos removidos do PATH dos testes do pacote; executável, ferramentas de mídia, 38 alvos de impersonação e persistência do destino verificados.
- Executável e catálogos extraídos do instalador final e comparados por hash ao build atual; interface do executável extraído conferida em quatro idiomas a 100% e 150%.

## Instalação e limites

Instalação completa bloqueada pelas restrições deste ambiente: Erro 5 ao criar os atalhos e registrar a desinstalação em HKCU. O instalador reverteu a tentativa, removeu o executável de teste e preservou o arquivo de download usado como sentinela.

Consulte `installer_lifecycle` no relatório JSON para o resultado exato. Não se declara instalação, atalhos ou desinstalação aprovados quando bloqueados pelo ambiente. Não foi disponibilizado Windows limpo nem RTX 2060. Seleção nativa de arquivo e abertura de pasta tiveram despacho automatizado; não houve avaliação manual de reprodução audiovisual ou medição formal de precisão.

O instalador é candidato para validação local, sem assinatura digital. A revisão de fontes correspondentes de FFmpeg/Qt para redistribuição pública permanece pendente, como na auditoria herdada. Não desative as proteções do Windows.

## Preservação e arquivos

Backup completo da 0.6: 18.323 arquivos, arquivo deduplicado de 13.862.040.155 bytes, CRC e SHA-256 de todos os blobs verificados. Código, executável aprovado e cinco partes dos instaladores da 0.6 novamente conferidos por hash. A 0.5 e as experiências no E não foram alteradas.

As seis alterações de módulos existentes concentram-se em `history_view.py`, `interface.py`, `transcription.py`, `transcription_view.py`, `ui.py` e `visuals.py`. Novo `i18n.py`, catálogos Qt e testes específicos. Ferramentas de compilação e validação foram adaptadas para 0.7. A lista completa comparada à base está no JSON. Componentes de download, seleção, fila, verificação, armazenamento e runtime mantêm os hashes da base.

O diretório de dados conserva o nome legado `Horizonte Downloader 0.6` para aproveitar preferências, histórico e checkpoints. Instalação 0.7 e seus atalhos têm identificação separada. Downloads e dados não são alvos de exclusão pelo desinstalador.

Pasta do instalador: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\distribuicao`

Executável: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7\dist\HorizonteDownloader-0.7\HorizonteDownloader-0.7.exe`

Mantenha o setup .exe e os dois .bin juntos. Para uso portátil, mantenha o executável ao lado de toda a pasta `_internal`. Tamanhos e hashes estão em `release-report-0.7.json` e `distribuicao/BUILD.json`.
