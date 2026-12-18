# Horizonte Downloader 0.3 — compilação para validação

16/10/2026. Atualização incremental da versão 0.2. **Código, executável e instalador gerados; os testes reais de plataformas e a instalação completa permanecem pendentes. Não é uma aprovação para redistribuição pública.**

## Caminhos

Executável (manter a pasta inteira e `_internal`):

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.3\dist\HorizonteDownloader-0.3\HorizonteDownloader-0.3.exe
```

Pasta para pegar o instalador:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.3\distribuicao
```

Arquivo: `HorizonteDownloader_Setup_0.3.exe`, **159.703.029 bytes (152,30 MiB)**. SHA-256: `a020ec56ac7b66941e3b2d9d7f0c003548739fa4afc270cd0ceb4bc03a6df852`.

## Implementação

- Extratores nativos do yt-dlp continuam identificando as URLs, sem allowlist por site, login automático ou coleta de cookies.
- Correção da seleção MP4 para codecs explicitamente desconhecidos quando o contêiner da origem é MP4/M4A. Codecs conhecidos incompatíveis continuam rejeitados; não há recodificação de vídeo para forçar compatibilidade. A verificação das faixas e decodificação do arquivo final permanece obrigatória.
- Faixas de áudio MP4 com codec desconhecido podem ser combinadas às faixas de vídeo pelo FFmpeg. Isso contempla o padrão de metadados observado nos testes externos do X.
- Publicações com vários vídeos representadas como playlist/multi_video utilizam a fila existente, seleção por posição nativa e validação do ID retornado, evitando baixar o primeiro vídeo repetidamente.
- FFmpeg incluído é informado ao yt-dlp desde a análise, na obtenção dos metadados de cada item e no download. FFprobe e decodificação completa permanecem no fluxo de verificação.
- curl_cffi, extensão CFFI e dependências nativas incluídos no PyInstaller. Cada extrator decide quando usar impersonação; ela não é forçada globalmente sobre YouTube ou outros sites.
- Node.js e yt-dlp-ejs incluídos para o motor JavaScript do yt-dlp, com caminho interno ao pacote.
- Avisos recuperáveis, incluindo manifestos HTTP 410 com outros formatos disponíveis, ficam nos detalhes e não impedem análise bem-sucedida. Falhas definitivas de extração continuam produzindo erro.
- Identificação visual e recursos Windows atualizados para 0.3. Interface, cores, controles, opções avançadas, progresso e botões preservados.

## Dependências incluídas

| Componente | Versão |
|---|---|
| Python x64 | 3.12.14 |
| PySide6 Essentials / Qt / Shiboken | 6.12.0 |
| yt-dlp | 2026.8.19 |
| curl_cffi | 0.16.3 |
| CFFI | 2.1.1 |
| certifi | 2026.2.25 |
| requests / urllib3 | 2.32.4 / 2.5.0 |
| Mutagen / PyCryptodomex | 1.48.1 / 3.24.1 |
| yt-dlp-ejs | 0.8.0 |
| Node.js | 24.19.0 |
| FFmpeg / FFprobe | N-127564-g3c92f003c7-20261015 |
| PyInstaller (compilação) | 6.22.3 |
| Inno Setup (compilação) | 6.7.3 |

As demais bibliotecas constam em `requirements.lock.txt`. Não é necessário Python, Node ou FFmpeg externos para executar o aplicativo. A origem dos pacotes de compilação foi o cache e as instalações locais; não houve instalação global de dependências. A distribuição estável mais recente do yt-dlp consultada foi 2026.08.19: https://github.com/yt-dlp/yt-dlp/releases/tag/2026.08.19 . FFmpeg/FFprobe foram preservados do build já testado de 15/10; uma atualização remota não pôde ser obtida nesta sessão. Brotli Python e websockets opcionais não foram acrescentados ao pacote offline; os cenários desta versão não usam WebSocket.

## Testes executados

| Cenário | Resultado e limite |
|---|---|
| Suíte automatizada | 56 testes executados: 55 passaram e 1 dispensado por testar uma falha exclusiva do Python 3.10.0/1 |
| Regressão de mídia individual | Seis cenários locais passaram: 4K, 1080p, 720p, escolha manual MKV, M4A original e MP3 |
| Preservação do vídeo | Nos quatro cenários locais de vídeo individual, payload codificado permaneceu idêntico; combinação/remux sem recodificação |
| Playlists | Múltiplos vídeos, seleção parcial, diferentes resoluções, falhas por item, MP3, numeração, cancelamento e retomada passaram com mídia local |
| Formatos de codecs desconhecidos | Testes de seleção e transferências locais reais em 240p e 480p passaram com áudio, vídeo e decodificação sem erros |
| Publicação com múltiplos vídeos | Fixture processada pelo yt-dlp; seleção do segundo item baixou o ID/título corretos, numeração 0002 e vídeo/áudio combinados |
| Sincronismo nos testes locais adicionais | Diferença de início das faixas de 0 s; sincronismo perceptivo não foi validado em reprodução |
| HTTP 410 recuperável | Aviso simulado seguido de metadados válidos preservou a análise; nenhum falso erro definitivo |
| Roteamento Pornhub / x.com / twitter.com | Reconhecimento dos extratores nativos validado sem rede |
| GUI compilada, versão e ícone | Renderização offscreen e inspeção visual passaram, sem redesenho |
| Dependências independentes | GUI, worker, FFmpeg/FFprobe, Node e diagnóstico de impersonação executados com PATH contendo apenas System32, sem PYTHONHOME/PYTHONPATH externos |
| Impersonação no EXE | curl_cffi e extensão nativa carregaram, perfil Chrome foi configurado pela biblioteca nativa e o yt-dlp listou alvos disponíveis. Isso não comprova uma sessão TLS remota bem-sucedida |
| FFmpeg/FFprobe no pacote | Codificação H.264/AAC sintética, inspeção e decodificação completas passaram |
| Destino persistido | Pasta de teste persistiu entre duas execuções do EXE |
| Abrir arquivo/pasta e cancelamento | Regressões automatizadas passaram; aparência do Explorer e player externo não confirmadas |
| Análises reais YouTube, Pornhub e X no EXE | Tentativas executadas e falharam por DNS (getaddrinfo/curl erro 6). Não houve catálogo ou download real validado nesta sessão |
| XVideos, links privados/removidos e autenticação real | Não validados remotamente nesta etapa por bloqueio de rede; credenciais não foram utilizadas |
| Instalação/reinstalação/desinstalação e atalhos | Teste de ciclo de instalação interrompido antes de executar o Setup: acesso negado ao consultar o Registro, necessário para preservar uma instalação existente |
| Windows limpo | Não disponível; teste com PATH isolado não equivale a outro computador limpo |

As fixtures substituem apenas os metadados de plataforma. Transferências locais, processamento do yt-dlp, seleção, FFmpeg, FFprobe e verificação usam código real. Não são testes reais de Pornhub ou X. Os testes externos relatados pelo usuário no PowerShell não foram atribuídos ao aplicativo.

## Instalador e Erro 5

Instalação por usuário (`PrivilegesRequired=lowest`), padrão em LocalAppData/Programs, menu Iniciar do usuário, atalho opcional, desinstalador e dados/downloads separados. A pasta de uma instalação anterior não é reutilizada automaticamente e a gravação na pasta escolhida é verificada antes de copiar arquivos.

Essas mudanças reduzem falhas ao herdar um destino protegido. Não removem políticas de segurança do Windows e não garantem resolver qualquer causa de Erro 5. O erro relatado em outro computador precisa ser conferido por instalação real; o ambiente desta sessão também restringe Registro e menu Iniciar. Nenhuma permissão ou proteção foi alterada.

O Setup não tem assinatura digital; o SmartScreen pode apresentar aviso. Não foi implementado contorno de proteção.

## Backup e privacidade

Backup integral 0.2, **4.854.304.493 bytes**, com hashes conferidos do executável e instalador:

```
C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\backups\HorizonteDownloader-0.2-before-0.3-20261016-153011\project-complete.zip
```

O projeto original `4k-downloader`, executáveis e instalador 0.2 foram preservados. O trabalho foi feito em `4k-downloader-0.3`. O payload veio da área limpa do PyInstaller e não inclui bancos pessoais, downloads, logs, cookies ou sessões. Relatórios com caminhos locais e URLs de teste não são incluídos no instalador.

## Pendências para aprovação final

- Validar os links reais de Pornhub em duas resoluções e X com áudio/vídeo, além da regressão dos sites, em um Windows com rede disponível.
- Instalar, reinstalar e desinstalar no Windows normal, conferir atalhos e preservação de downloads/AppData.
- Concluir avisos e disponibilidade dos fontes correspondentes das dependências para redistribuição, conforme `installer/license-audit.json`. Os textos GPLv2/LGPLv3 e os fontes completos seguem pendentes; os avisos disponíveis estão na pasta de licenças. O instalador foi compilado como candidato local, com esse estado registrado.

Evidências: `tests-v03.log`, `validation-single-v03.log`, `validation-playlists-v03.log`, `validation-compatibility-v03.log`, `data/compatibility-0.3/report.json`, `data/installer-package-check/result.json`, `data/installer-package-check/runtime.json`, `data/public-platform-attempts/report.json`, `build-v03.log`, `build-inno-v03.log` e `test-installer-v03.log`.
