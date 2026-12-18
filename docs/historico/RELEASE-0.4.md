# Horizonte Downloader 0.4

Atualização incremental da 0.3. Executável e instalador compilados para validação local. A liberação para redistribuição permanece pendente da revisão de fontes/licenças e dos testes completos de instalação.

## Arquivos

- Executável: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.4\dist\HorizonteDownloader-0.4\HorizonteDownloader-0.4.exe` (mantenha `_internal` ao lado).
- Instalador: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.4\distribuicao\HorizonteDownloader_Setup_0.4.exe`.
- Tamanho do instalador: 159,715,785 bytes (152.32 MiB).
- SHA-256 do instalador: `7d1e343f2710df4caa7519c90f8141b7408300d9602410424777b71e614da61c`.
- Backup completo 0.3: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\backups\HorizonteDownloader-0.3-before-0.4-20261016-213909\project-complete.zip` (3,158,688,515 bytes).
- Os hashes do executável e instalador originais 0.3 continuam iguais aos do backup. Os instaladores anteriores foram preservados.

## Implementação

`app/vimeo.py` resolve metadados pelos extratores nativos do yt-dlp: tenta a URL original e só usa player.vimeo.com para o erro conhecido do cliente web em um endereço público simples. URLs com hash, query, fragmento, caminhos de coleções ou player direto permanecem intactas. HTTP 401/403/404 não ativa esse fallback. Uma falha 503 admite uma repetição no mesmo endereço, com espera cancelável; no máximo três chamadas de extração combinando fallback e repetição. Cada socket de extração tem timeout de 15 segundos e as repetições internas do extrator são desativadas nessa etapa. O orçamento existente de repetição do download é preservado (três tentativas adicionais por transferência/fragmento).

`app/worker.py` usa o mesmo fluxo para análise, metadados da fila e download. Resolve a rota antes de iniciar a transferência: falhas de download, conversão ou verificação não fazem outro download por uma URL alternativa. Cabeçalhos fornecidos ao motor são preservados. A URL original e a rota efetiva ficam disponíveis no catálogo/diagnóstico.

`app/catalog.py` preserva faixas que o yt-dlp declara explicitamente como áudio via audio_ext/vcodec=none, mesmo sem codec informado. Não inventa AAC nem áudio em uma faixa de vídeo. A seleção automática/avançada, o FFmpeg, o remux e a verificação existentes são reutilizados. Avisos de XML/MPD não invalidam formatos HLS utilizáveis.

`tools/build_exe.py` usa --windowed. O console anterior era criado pelo próprio executável --console e escondido tardiamente; esse ocultamento tardio foi removido de main.py. `app/worker_stdio.py` restaura apenas os pipes redirecionados do worker, sem criar console e sem descartar erros. QProcess, JSON por linha, logs e cancelamento são preservados. taskkill usa CREATE_NO_WINDOW; FFprobe/verificação já usavam essa opção, e o yt-dlp usa STARTUPINFO/SW_HIDE em seus subprocessos FFmpeg.

Tema, cores, botões, disposição, ícone, formatos e arquitetura de fila não foram redesenhados. Não houve implementação adicional para XVideos Red ou mudança de extratores dos sites existentes.

## Dependências efetivas

Python 3.12.14; yt-dlp 2026.8.19; PySide6/Qt e Shiboken 6.12.0; curl_cffi 0.16.3; CFFI 2.1.1; yt-dlp-ejs 0.8.0; Node 24.19.0; FFmpeg e FFprobe N-127564-g3c92f003c7-20261015. As dependências da 0.3 foram mantidas, sem atualização desnecessária. O pacote também inclui certifi, requests, urllib3, idna, charset-normalizer, Mutagen, Cryptodomex e bibliotecas nativas necessárias. PyInstaller 6.22.3 e Inno Setup 6.7.3 foram usados na compilação. Versões adicionais estão em requirements.lock.txt e no diagnóstico.

## Testes executados

- 68 testes unitários/interface aprovados; um teste exclusivo do desassemblador Python 3.10 foi dispensado em Python 3.12; nenhuma falha final.
- Transferências locais reais: 4K, 1080p, 720p, MP4, MKV, áudio original e MP3; combinação de faixas, decodificação completa e igualdade dos pacotes de vídeo antes/depois do remux.
- Playlists locais: subconjunto selecionado, ordem/numeração, resoluções diferentes, indisponível, erro individual, cancelamento durante transferência, retomada parcial e não repetição de arquivos verificados.
- Fixtures compatíveis com metadados de X/Pornhub: codecs desconhecidos, duas resoluções e seleção correta do segundo vídeo de uma publicação; transferências/FFmpeg reais locais. Isso não equivale a download real desses sites nesta sessão.
- Vimeo local: original/fallback, MP4 720/1080, MKV, MP3 e transferência HLS real por HTTP local com aviso opcional de MPD. Testes simulam autenticação/privacidade, URLs com hash/parâmetros, 503, falha de transferência e cancelamento.
- Pacote compilado: subsistema Windows GUI (PE=2); janela renderizada; QProcess real com worker compilado; erro estruturado e traceback; transferência real HTTP local; progresso; FFmpeg/verificação; cancelamento real sem conclusão indevida; botões de abertura habilitados após conclusão.
- PATH limitado a System32, sem Python/FFmpeg externos: interface, worker, FFmpeg/FFprobe/Node incluídos e persistência do destino aprovados. Impersonação nativa e 38 alvos disponíveis no executável. Não é um teste de rede de impersonação nem substitui Windows limpo.
- 1402 arquivos do payload conferidos por tamanho e SHA-256; executável do payload idêntico ao executável final. Ícone e requirements.lock iguais aos da 0.3. Configuração do Inno mantém instalação por usuário, diretório em LocalAppData, menu Iniciar, atalho opcional e desinstalador, sem alteração de permissões ou exclusão de downloads.

Análises reais pelo executável (resoluções são alturas reais, sem arredondar 1228p para 1440p):

| Vimeo ID | Resultado observado |
| --- | --- |
| 826026805 | Formatos obtidos: 240, 360, 540, 720, 1080p |
| 1043674568 | Formatos obtidos: 240, 360, 720, 1080, 1228p |
| 76979871 | Formatos obtidos: 270, 360, 540, 720p |
| 1091024797 | Vimeo respondeu HTTP 401. O vídeo pode estar indisponível ou exigir autorização; nenhum acesso será contornado. |
| 1134754448 | Formatos obtidos: 240, 360p |
| 1175849012 | Formatos obtidos: 240, 360, 720, 1080p |

Downloads completos reais do Vimeo 826026805, feitos pelo executável final:

| Cenário | Resultado | Codecs/erro |
| --- | --- | --- |
| 1080-auto-mp4 | Aprovado | av1, aac |
| 720-manual-h264-mp4 | Aprovado | h264, aac |
| audio-mp3 | Aprovado | mp3 |

Os arquivos aprovados foram inspecionados com FFprobe e totalmente decodificados com FFmpeg. A resolução real também foi conferida. Os testes de vídeo registram timestamps iniciais de áudio/vídeo; isso não é avaliação perceptiva de sincronismo. Os arquivos de mídia dos testes ficam em data e não integram o instalador.

## Limitações

Instalação/reinstalação/desinstalação e abertura por atalhos não foram executadas: o acesso à chave de registro HKCU foi negado na pré-checagem, antes de iniciar Setup. Esse WinError 5 do ambiente de teste não é um resultado de execução do instalador. Abertura efetiva em reprodutor/Explorer e seleção visual do arquivo não foram verificadas interativamente nesta sessão; há testes de lógica e estados dos botões.

Não houve Windows limpo, reprodução perceptiva nem novos downloads públicos de YouTube, playlists YouTube, XVideos, Pornhub e X nesta atualização. Os testes locais desses fluxos e a integração de dependências foram executados. Tentativas externas podem variar por proxy, disponibilidade e restrições do provedor; uma tentativa inicial encontrou bloqueio de proxy, enquanto os resultados acima são os observados nas tentativas concluídas.

O link 1175849012 retornou formatos nesta sessão; o tratamento de 503 foi validado com simulação, sem declarar um 503 real aprovado. O link 1091024797 respondeu 401 e não foi considerado um download aprovado.

O instalador não é assinado; SmartScreen pode apresentar aviso. A auditoria de redistribuição ainda aponta textos LGPL-3.0/GPL-2.0 e fontes correspondentes de FFmpeg/dependências estáticas/Qt pendentes. Os avisos disponíveis foram incluídos. Por isso o resultado é um candidato para validação local, não uma liberação final para redistribuição pública. Nenhuma proteção de segurança foi alterada.

Consulte release-report-0.4.json para resultados estruturados e tools/ para reprodução dos testes. O projeto original 0.3 e seu backup não foram editados.
