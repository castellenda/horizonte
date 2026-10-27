# Horizonte Downloader 1.0.0 RC6 â€” resoluÃ§Ã£o no Companion

27/10/2026. Nova candidata 1.0.0.6, baseada no checkpoint v1.0.0-rc5 preservado. NÃ£o Ã© a V1.0 oficial.

A linha Formato do arquivo passa a conter resoluÃ§Ã£o e formato lado a lado. O formato mantÃ©m suas coordenadas e dimensÃµes. ResoluÃ§Ã£o: Melhor (padrÃ£o), 2160p, 1440p, 1080p, 720p, 480p, 360p. A escolha Ã© persistida e enviada como altura mÃ¡xima pelo protocolo existente, atÃ© a polÃ­tica jÃ¡ utilizada pelo aplicativo principal. NÃ£o hÃ¡ ampliaÃ§Ã£o de resoluÃ§Ã£o: quando o limite nÃ£o existir, o motor mantÃ©m a escolha disponÃ­vel atÃ© o limite solicitado. MP3/M4A desabilitam o controle e enviam altura nula.

Menus compartilham o componente existente, teclado, clique externo e abertura automÃ¡tica para cima/baixo. Somente um menu fica aberto por vez. No modo Mix, o ajuste Ã© exclusivamente horizontal: mantÃ©m o contador e a mesma altura; a resoluÃ§Ã£o fica compacta para preservar o formato Ã  direita.

| Entrega | Caminho |
|---|---|
| Setup RC6 | `E:\AutomaÃ§Ãµes\Horizonte Downloader\Builds-e-Instaladores\V1.0-Distribuicao\RC6\HorizonteDownloader-1.0.0-RC6-Setup.exe` |
| ExecutÃ¡vel do pacote | `E:\AutomaÃ§Ãµes\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-1.0.0-rc6\HorizonteDownloader-1.0.0.6.exe` |
| Companion correspondente | `E:\AutomaÃ§Ãµes\Horizonte Downloader\Builds-e-Instaladores\Atual\dist\HorizonteDownloader-1.0.0-rc6\companion\extension` |
| InstalaÃ§Ã£o isolada de teste | `E:\AutomaÃ§Ãµes\Horizonte Downloader\Builds-e-Instaladores\Teste-RC6` |
| Captura da linha (renderizaÃ§Ã£o Brave headless com dados de teste) | `E:\AutomaÃ§Ãµes\Horizonte Downloader\Builds-e-Instaladores\V1.0-Distribuicao\RC6\SELETOR-RESOLUCAO.png` |

SÃ£o necessÃ¡rios aplicativo, host e extensÃ£o RC6 em conjunto. O host RC5 nÃ£o aceita o novo campo de resoluÃ§Ã£o; trocar somente a extensÃ£o nÃ£o conclui a atualizaÃ§Ã£o. O ID mngcnjnknimoicjclmkmmkphgekjpepb e o nome de produÃ§Ã£o com.horizonte.downloader permanecem iguais.

A instalaÃ§Ã£o isolada nÃ£o registra Native Messaging: utiliza dados e IPC privados para nÃ£o disputar a RC5 aberta. O Setup mantÃ©m o reparador RC5, inclusive sua proteÃ§Ã£o contra substituiÃ§Ã£o de outro proprietÃ¡rio vÃ¡lido. A migraÃ§Ã£o do vÃ­nculo ativo RC5â†’RC6 Ã© uma aÃ§Ã£o separada: com autorizaÃ§Ã£o, salvar os valores, encerrar a RC5 sem tarefas ativas, usar --unregister no host proprietÃ¡rio RC5 (somente suas entradas) e --repair no host RC6 instalado. NÃ£o apagar chaves manualmente. Os arquivos RC5 ficam preservados. Sem essa troca autorizada, a RC5 continua ativa.

Arquivos funcionais: companion/extension/{popup.html,popup.css,popup.js,format-picker.js,background.js,messages.js}, companion/protocol.py e app/companion_bridge.py. Manifesto, identificaÃ§Ãµes de versÃ£o, receita Inno e ferramentas de build ajustadas para RC6. Motores, modelos, player, registro Native Messaging e demais interfaces nÃ£o foram alterados.

## ValidaÃ§Ã£o

- 15 testes Python de protocolo/fila/registro passaram.
- 23 regressÃµes JavaScript existentes e 32 casos adicionais de transporte passaram.
- 36 comparaÃ§Ãµes de renderizaÃ§Ã£o (quatro idiomas Ã— trÃªs escopos Ã— trÃªs estados) passaram, sem aumento de altura, deslocamento do MP4 ou overflow adicional.
- Menus nas duas direÃ§Ãµes, seleÃ§Ã£o de todas as resoluÃ§Ãµes e formatos, teclado, Escape, clique externo repetido, desabilitaÃ§Ã£o de Ã¡udio e navegaÃ§Ã£o Baixar/Transcrever passaram nos fixtures.
- A captura Ã© real da renderizaÃ§Ã£o do componente, mas usa dados de teste. NÃ£o comprova conexÃ£o do popup habitual no Brave.

Os resultados do instalador e dos downloads reais acompanham checkpoints/v1.0.0-rc6/validation.json apÃ³s conclusÃ£o. Logs brutos em data/rc6-installed-tests; capturas e matriz visual em data/resolution-rc6.

Pendentes: ativaÃ§Ã£o do vÃ­nculo de produÃ§Ã£o com autorizaÃ§Ã£o, validaÃ§Ã£o humana do popup habitual no Brave e apÃ³s reinÃ­cio; nova enumeraÃ§Ã£o pÃºblica de playlist/Mix. Os testes de coleÃ§Ã£o controlada nÃ£o equivalem a enumeraÃ§Ã£o nova no YouTube. As pendÃªncias de licenÃ§as/fontes correspondentes anteriores continuam antes de redistribuiÃ§Ã£o. NÃ£o houve upload ou publicaÃ§Ã£o.
