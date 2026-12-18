# Registro de paridade — macOS e Windows

Fonte de verdade do Windows: backup original RC6 preservado. Estado em 31/10/2026; nenhum teste ou build Windows foi executado nesta etapa. “Preservado” não significa aprovação nova de comportamento Windows.

| Alteração | macOS | Estado no Windows | Diferença técnica | Testes executados | Pendência |
|---|---|---|---|---|---|
| Aprovação ativa/candidata/recuperação | Ferramentas de ambiente 31/10; produto permanece 1.0.0 | Não implementado nesta etapa | Worktrees, caminhos macOS, clones APFS e assinatura ad hoc | Contratos em projetos temporários; promoção e rollback simulados | Avaliar fluxo próprio Windows, sem copiar caminhos/comandos macOS |
| Reutilização de dependências e modelos | Catálogo de hashes e três ambientes existentes reutilizados | Ambientes privados RC6 preservados, sem inspeção de instalação Windows atual | Links só no desenvolvimento; bundle macOS completo para destinatários | Rejeição de locks diferentes e independência de clones | Manifests próprios por plataforma e versão quando houver novas dependências |
| Eliminação das quatro cópias redundantes | Executada com aprovação explícita em 31/10 | Não aplicável | SSD/APFS; espaço físico medido separado do tamanho das pastas | Hash de todas as cópias antes da autorização; preservação dos pacotes e instalação | Nenhuma exclusão Windows autorizada |
| Empacotamento independente | v1.0.0, CPython/Qt e helpers ARM64 incluídos | RC6 original permanece como recebido | `.app`/DMG/ZIP versus executáveis e instalador Windows | Inicialização e recuperação no M5 Pro | Distribuição Windows e suas licenças exigem avaliação independente |
| Transcrição simples | Automático MLX prioritário, CPU alternativo; comportamento não alterado em 31/10 | CUDA/CPU conforme RC6 recebida; sem novo teste | Metal/MLX versus NVIDIA/CUDA | Inferência real CPU e MLX em 31/10 | Qualquer mudança de comportamento comum exige registro e validação Windows |
| Diarização/alinhamento | CPU; motores e pesos mantidos; FFmpeg7 LGPL no bundle v1.0 | Componentes RC6 preservados | Runtime avançado isolado ARM64; sem CUDA no Mac | Inferência avançada validada na entrega 28/10; arquivos continuam por hash, sem mudança em 31/10 | Repetir regressão avançada quando esse motor/dependências forem alterados |
| Companion e captura da aba | Correção r4 existente, identidade/protocolo mantidos | Incorporação da correção r4 na instalação Windows não verificada | Registro Native Messaging específico de cada sistema | Comunicação real com o host em 31/10; Brave ponta a ponta na entrega anterior | Revisar separadamente necessidade de levar a correção r4 ao Windows |
| Revisão de áudio | Backend CoreAudio existente, inalterado | Backend Windows de referência preservado | CoreAudio versus waveOut | Validação de reprodução/pausa/seek/velocidades na entrega 28/10 | Revalidar cada backend quando houver alteração compartilhada |

Nesta atualização de organização não houve alteração no comportamento compartilhado do downloader nem na interface. Atualizações futuras devem adicionar linhas com nome, versão macOS, estado Windows, diferenças, evidências e pendências; não assumir implementação automática em ambas as plataformas.

## Candidata experimental macOS v1.0.1-r1 — 31/10/2026

| Alteração | macOS | Windows | Evidência / pendência |
|---|---|---|---|
| Trecho de vídeo por Início/Fim | Implementado na candidata isolada; completo continua padrão | Pendente, não instalado nem testado | 720p/1080p no YouTube autorizado; 4K SDR local; registro em PARTIAL_DOWNLOAD_R1.md |
| UUID persistente, fila, retomada e histórico com intervalo | Implementado com schema aditivo | Pendente | Testes automatizados de colisão, retomada e cancelamento individual |
| Temporários e publicação exclusivos por tarefa | Implementado; cancelamento de grupo worker/FFmpeg próprio | Grupo de processos Windows exige validação própria | Teste real de dois workers concorrentes e retomada do cancelado |

A versão aprovada e instalada permanece 1.0.0. A candidata não foi promovida e não representa aprovação de paridade Windows. MLX, diarização, alinhamento e Companion não foram alterados.

## macOS v1.0.1-r2 — experimental

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Thumbnail HTTPS, cache e consumidores | Implementado com TLS Python e cache compartilhado | Implementação Windows pendente | HTTPS real na análise/fila/histórico; testar certificados, imagem e caminhos Windows antes de portar |
| Ficha independente da entrada e botão confirmado | Implementado no fonte r2 | Pendente | Dois cortes sem reanálise, estados por fingerprint, erros/sucesso de nova análise |
| Linha de quatro controles, pasta e ação sob thumbnail | Implementado sem redesign geral | Pendente | Qt real com tema em três larguras; revisar métricas/telas Windows |
| Playlists/lotes/temporários e motores | Fluxos preservados | Não modificado | Regressões, cancelamento/retomada reais; sem novo teste Windows/Whisper |

Módulos compartilháveis: analyzed_card.py, thumbnails.py, controles Qt e armazenamento existente. Dependências específicas: certificados/runtime Python de cada plataforma, métricas Qt, caminhos de estado e seletor nativo. Não copiar caminhos macOS para Windows. Nenhum arquivo da instalação ou backup Windows foi modificado.

## macOS v1.0.6.1 c037 — régua de movimento (canvas "Movimento", aprovado 30/11)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| `app/motion.py`: durações, curvas, distâncias e regras únicas | Implementado; as 29 animações usam a régua | Não modificado | Teste `test_v1061_c037` vigia números soltos; portar o módulo junto com as telas de conversa |
| Entrada dos blocos sem corte (sobe inteiro com fade, desfoque leve simulado) | Implementado em `Block.appear` | Não modificado | Conferir no Windows o desenho do "fantasma" sobre o pai do bloco |
| "Copiado" sem `QGraphicsOpacityEffect` (opacidade da janela) | Implementado | Não modificado | No Windows o efeito antigo funcionava; a opacidade da janela também deve funcionar |

## macOS v1.0.6.1 c038 — pulos das transições (canvas "Fim da transcrição → ferramenta" e "Pulos parte 2", aprovados 01/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Transcrever com uma largura só (sem estreitar em `begin`/`new_conversation`) | Implementado | Não modificado | `test_v1061_c038` |
| Card de carregamento vira o resultado (`Block.morph_into`) e cresce até a caixa (`Expander`); volta encolhendo para o card | Implementado | Não modificado | Conferido em quadros capturados; portar junto com a caixa em camada (c036) |
| "← Voltar à conversa" em verde (`toolPillAccent`) | Implementado | Não modificado | — |
| `swing()`: Trecho (Baixar e Transcrever), "Quantas pessoas falam?" e o player abrem/fecham sem espremer | Implementado | Não modificado | `test_v1061_c038` |
| Troca de abas com fotos sobre fundo opaco (`PageSwap`), sem efeito de opacidade | Implementado | Não modificado | No Windows o fade antigo (efeito) continua; avaliar trocar pelo mesmo `PageSwap` |

## macOS v1.0.6.1 c039 — Transcrever na largura do Baixar até a primeira transcrição (canvas "Transcrever: largura", aprovado 01/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| A conversa do Transcrever começa em `COLUMN` (760, igual ao Baixar) e se alarga (animado) quando a primeira transcrição fica pronta; continua larga com novos links; "Nova conversa" volta à largura do Baixar | Implementado | Não modificado | `test_v1061_c039` |
| Cor da moldura que cresce até a caixa tirada do próprio card (nunca preta) | Implementado | Não modificado | Quadros capturados |

## macOS v1.0.6.1 c040 — Figurinha com som (canvas "Figurinha com som — como fica no app", aprovado 01/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| "Baixar como" vira menu (Vídeo / Áudio / Figurinha); os botões lado a lado continuam por trás, ocultos e ligados à escolha da janela | Implementado | Não modificado | `test_v1061_c040` |
| Modo Figurinha: card com "Como cabe" (Recortar quadrado / Encaixar inteiro) e "Som" (do vídeo, liga/desliga); editor com trecho de 10 s (linha do tempo + início digitável), prévia em loop direto do site (360p, sem baixar), quadrado arrastável e zoom | Implementado (`app/sticker.py`) | Não modificado | `test_v1061_c040`; prévia conferida no Mac (etapa de prova) |
| Ação de worker `preview_stream` (endereço da versão leve do vídeo, nada é baixado) | Implementado | Não modificado | O worker é o mesmo nos dois; só o macOS chama |
| "Criar figurinha": baixa só os 10 s (download de trecho existente, MP4 até 720p) e converte com FFmpeg para MP4 512×512 com som (h264_videotoolbox → libx264 → mpeg4); o trecho intermediário é apagado; "<título> (figurinha).mp4" | Implementado | Não modificado | Conversão real em `test_v1061_c040` e na etapa de prova; no Windows `h264_videotoolbox` não existe e cairia para libx264 |
| Playlist não oferece Figurinha | Implementado | Não modificado | `test_v1061_c040` |

## macOS v1.0.6.1 c041 — Figurinha: prévia que toca e duração de 1 a 10 s (teste da c040, 02/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Prévia: em vez do endereço do site (o YouTube respondia 403 ao player), o worker (`preview_clip`, `app/sticker_preview.py`) baixa uma cópia leve: vídeo inteiro em 240p para vídeos de até 20 min (uma vez; mover a janela é instantâneo), ou 20 s em volta da janela para vídeos maiores; arquivos temporários em `sticker-preview/`, apagados ao sair | Implementado | Não modificado | `test_v1061_c041`; Mac: 3:33 em 9 s, 10:35 em 6 s, 20 s de trecho em 8 s |
| yt-dlp lê `format` ao ser criado: a prévia cria o próprio `YoutubeDL` (mudar depois dava 4K) | Implementado | Não modificado | `test_v1061_c041` |
| Figurinha de 1 a 10 s: pontas da janela puxáveis, fim digitável, chip com a duração; a conversão usa a duração escolhida | Implementado | Não modificado | `test_v1061_c041` |

## macOS v1.0.6.1 c042 — Figurinha: player da prévia e aviso de carregamento (canvas "Figurinha — prévia com controle", aprovado 02/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Um aviso só enquanto a prévia prepara: imagem escurecida, anel que enche com o download (progresso real do yt-dlp, evento `preview_progress`) e gira até o vídeo andar de verdade; some só quando a posição avança | Implementado | Não modificado | `test_v1061_c042` |
| Player discreto embaixo da prévia: tocar/pausar (e barra de espaço), voltar ao início, barrinha do trecho arrastável, tempo, repetir só como símbolo (desligado: toca uma vez e mostra "↺ Tocar de novo"); linha branca na linha do tempo mostra onde a prévia está | Implementado | Não modificado | `test_v1061_c042` |
| Zoom na vertical, à direita da prévia (+ / trilho / −); some em "Encaixar inteiro" | Implementado | Não modificado | `test_v1061_c042` |

## macOS v1.0.6.1 c043 — Personalidade nas figurinhas, trecho quadro a quadro, balão do link com bico (canvas "Figurinha — ajustes finais", aprovado 02/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Sistema de personalidade: `app/personality/` (`message_manager.py` + `messages/sticker_success_messages.json`, 300 frases com id permanente). Uma frase por figurinha criada, sem repetir até usar todas; nova rodada embaralhada que nunca começa pela última; estado em `<dados do app>/personality/state.json` (gravação atômica em segundo plano); escolha protegida para figurinhas simultâneas; banco ausente → "Figurinha criada."; estado corrompido é guardado ao lado (`.broken-…`) e uma rodada nova começa | Implementado | **Pendente de integração** (o módulo é Python puro e não depende de macOS; falta ligar no ponto de sucesso da figurinha do Windows, quando a figurinha existir lá) | `test_v1061_c043` |
| A frase ocupa o balão do Horizonte no lugar do texto antigo; as instruções do WhatsApp foram para "? Como usar no WhatsApp" (dica ao clicar), sem afirmar que o som é preservado | Implementado | Não modificado | `test_v1061_c043` |
| Empacotamento: `tools/macos/build_bundle.py` passa a levar `app/personality` (código compilado + JSON) para o app | Implementado | Não se aplica (empacotamento do Windows é outro) | build da c043 |
| Trecho quadro a quadro na própria barra: janela e pontas andam por quadros (não mais segundos inteiros), a prévia para no quadro escolhido enquanto arrasta, ⌥ arrasta 10× mais devagar, ← → um quadro (Shift: 1 s); tempos com centésimos (0:17.4); o download continua em segundos inteiros e a figurinha corta o quadro exato (`-ss` no FFmpeg da figurinha) | Implementado | Não modificado | `test_v1061_c043` |
| Balão do link (tema atual, cinza com o crescente) com bico no canto inferior direito | Implementado | Não modificado | `test_v1061_c043` |

## macOS v1.0.6.1 c044 — Figurinha de até 5 s; sem a frase embaixo do player (pedido 02/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Duração máxima da figurinha 10 s → 5 s (o WhatsApp só aceita figurinha de vídeo de até 5 s); mínimo continua 1 s; textos atualizados | Implementado | Não modificado | `test_v1061_c040`–`c043` atualizados |
| A frase "Arraste o quadrado para enquadrar · espaço toca e pausa" embaixo do player fica oculta (o widget continua, escondido) | Implementado | Não modificado | `test_v1061_c042` |

## macOS v1.0.6.1 c045 — Transcrição abre sem apagar a conversa; largura do Baixar; barra de cima; balões iguais; 120 Hz (02/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Caixa da transcrição abre com a conversa atrás (30 %, desfocada) e os cards saindo do card da transcrição, um após o outro (`Flight`); voltar faz o caminho inverso (canvas "Transcrição — abrir sem apagar a conversa", opção B) | Implementado | Não modificado | `test_v1061_c038` (atualizado) |
| A conversa do Transcrever fica sempre na largura do Baixar (c039 alargava); a caixa tem a sua largura própria (`BOX_W` 1080) | Implementado | Não modificado | `test_v1061_c039`, `test_v1061_transcribe` (atualizados) |
| Fila e botões redondos sem moldura de foco depois do clique; caneta ("Nova conversa") oculta | Implementado | Não modificado | `test_v1061_c045` |
| Balões iguais: cantos de 16 (como os cards), mesma folga (12/16), mesma altura (34) e letra (13,5); cada um com sua cor e seu bico; meia-lua verde só no do usuário | Implementado | Não modificado | `test_v1061_c045`, `test_v1061_c028` (atualizado) |
| 120 Hz: o painel da Fila desliza como imagens (`Slide`) em vez de mover a lista de verdade; o card arrastado usa uma imagem mais leve e a sombra pronta | Implementado | Não modificado | `test_v1061_c045`; medição no Mac (`diagnostics/animacoes.jsonl`): arraste estava em ~12 ms/quadro |
| Trecho da figurinha em fita (canvas "Figurinha — trecho em fita", aprovado 02/12; referências Netflix/YouTube/WhatsApp): filme aumentado (48 pt por segundo) que corre sob a janela verde fixa; alças nas pontas; duração e quadros dentro da janela; agulha que corre com a prévia e, arrastada, para no quadro; régua de segundos; mapa do vídeo todo; fotos do filme tiradas da prévia leve (1 por segundo) | Implementado | Não modificado | `test_v1061_c045` |
| Tempos em timecode m:ss:ff (como o Premiere), com a taxa de quadros do vídeo (da análise; 30 se não houver); campos aceitam 8:26 ou 8:26:25 | Implementado | Não modificado | `test_v1061_c043`, `test_v1061_c045` |

## macOS v1.0.6.1 c046 — Alças em pílula, player dentro da prévia, prévia rápida, seleção da transcrição (02/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Alças da fita: moldura fina e uma pílula branca no meio de cada lateral, que cresce com o mouse e fica cinza enquanto segurada (canvas "Figurinha — alças da fita", opção C) | Implementado | Não modificado | `test_v1061_c046` |
| Player embaixo da prévia na opção visual A do canvas "Figurinha — player" (escolhida 02/12, no lugar da B): play redondo verde, divisórias finas, voltar ao início, linha do trecho, timecode do vídeo (onde está / fim do trecho), **mudo** (só o som da prévia; o som da figurinha continua na opção Som) e Repetir | Implementado | Não modificado | `test_v1061_c046`, `test_v1061_c042` (atualizado) |
| Etiqueta da agulha: "▶ tocando" só tocando; pausada mostra segundos e quadros | Implementado | Não modificado | `test_v1061_c046` |
| Quadrado da figurinha redimensionado pelos **cantos** (as hastes verdes; as laterais não puxam): o canto oposto fica parado, o canto segurado escurece e o zoom acompanha | Implementado | Não modificado | `test_v1061_c046` |
| Prévia: mexer nos segundos não recomeça mais um download que já cobre o trecho; vídeos de 30 s a 20 min mostram primeiro 20 s em volta do trecho e o vídeo todo chega por trás (nunca cancelado por mudar o trecho) | Implementado | Não modificado | `test_v1061_c046`, `test_v1061_c041` (atualizado) |
| Seleção da transcrição: os cabeçalhos escondidos (horário/locutor) não aparecem mais ao selecionar (`selection-color: none` + paleta sem cor de texto selecionado); seleção azul translúcida; falas tocadas pela seleção ganham barrinha azul e horário aceso na coluna | Implementado | Não modificado | `test_v1061_c046` |
| Caixa da transcrição: a barra de cima (Voltar, título, botões) não esmaece sobre a conversa; some na hora ao voltar | Implementado | Não modificado | revisão visual |
| Modo aberto de desenvolvimento: `dev/horizon-1.0.6.1` roda do código (Python 3.12 do Homebrew + bibliotecas de `builds/dist14/sites`), com dados separados; a build fechada fica para o fim | Ferramenta do Mac | Não se aplica | etapa `setup106dev`; ao fechar, o código de `dev/` volta para `candidates/macos-v1-0-6/source` |
| Trechos e figurinhas fora do YouTube (X, TikTok, Instagram Reels…): sai a trava "somente do YouTube"; na figurinha, sites que não são o YouTube baixam o vídeo inteiro (curto, MP4 até 720p) e a figurinha corta seus segundos dele (busca rápida perto do ponto e corte exato); o vídeo é apagado depois, como o trecho | Implementado | Não modificado | `test_v1061_c046`; sonda no Mac: TikTok e Reels viraram figurinha 512×512 |
| Duração que o site não informa (Reels): medida pelo ffprobe na análise quando possível; senão a prévia baixa o vídeo leve inteiro e a duração vem dele | Implementado | Não modificado | `test_v1061_c046` |
| Figurinha: MP4 e 720p passam a ser aplicados de fato (as duas linhas estavam depois do `return`) | Implementado | Não modificado | `test_v1061_c046` |
| Modo aberto: o atalho passa ao FFmpeg/yt-dlp os mesmos certificados do app instalado (`SSL_CERT_FILE` = certifi, `OPENSSL_CONF`); sem eles o corte do YouTube falhava ("certificate verify failed") | Ferramenta do Mac | Não se aplica | etapa `devcerts046`; corte do YouTube testado |
| Caixa da transcrição: um card de ferramenta nunca encolhe a ponto de ganhar barra de rolagem própria (o texto da transcrição continua rolando por dentro). A altura arrastada para no mínimo do conteúdo; uma coluna apertada não espreme abaixo disso; soltar um card onde ele não caberia inteiro é recusado (volta ao lugar); com a caixa aberta, a janela para de encolher antes disso | Implementado | Não modificado | `test_v1061_c046` |

## macOS v1.0.6.1 c047 — Histórico: luz e prévia ao passar o mouse (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Card do histórico sob o mouse (canvas "Histórico — luz e prévia ao passar o mouse", opção Suave): luz atrás na cor da capa, contorno claro nessa cor e, após 0,35 s parado, prévia sem som do próprio arquivo — vídeo: 6 s a partir de ~20% em loop (figurinha inteira), com linha de andamento e tempo; áudio: barras dançando; transcrição: falas rolando; imagem: aproximação lenta; arquivo ausente: só a luz. Um card por vez; para ao sair, ao esconder ou refazer a lista; com "reduzir movimento", só luz e contorno (`app/history_hover.py`) | Implementado | Não modificado | `test_v1061_c047` |
| c047b (ajuste do usuário, 05/12): luz e contorno sempre no verde do app (a cor da capa saía laranja/azul), luz mais suave; cada card esmaece por conta própria (um contorno podia ficar aceso ao passar direto para o card vizinho); a prévia entra e sai com esmaecimento suave sobre a capa (a transcrição aparecia de uma vez) | Implementado | Não modificado | `test_v1061_c047` |
| c047c (05/12): a prévia (o texto da transcrição) entra em 220 ms e sai em 160 ms (420/240 pareciam lentos) | Implementado | Não modificado | `test_v1061_c047` |

## macOS v1.0.6.1 c048 — Abas: trabalho acontecendo em outra tela (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Opção D do canvas "Abas — trabalho acontecendo em outra tela" (ideia do usuário, aprovada 05/12): enquanto um download ou uma transcrição roda e você está em outra aba, o verde → azul-claro da barra de download passa pelas letras do nome da aba (2,5 s, passa e recomeça); ao terminar, bolinha verde (vermelha se falhou) até você abrir a aba; dica ao passar o mouse com o que roda (título, %, fila); com "reduzir movimento", só um tom verde parado. Na própria aba, nada muda | Implementado | Não modificado | `test_v1061_c048` |
| c048b (05/12): a cor também passa na aba aberta (sumia ali e parecia recomeçar torta ao sair), com a fase tirada do relógio; a barra de download do card acompanha o download enquanto outra tela está aberta (congelava e pulava ao voltar) | Implementado | Não modificado | `test_v1061_c048` |
| c048c (05/12): só trabalho de verdade acende a aba (enviar o link, a análise e o chat pedindo as opções não acendem); a aba Imagens também mostra o salvamento, mesmo um rápido; a bolinha fica só nas ferramentas (Baixar, Imagens, Transcrever) - o Histórico deixa de receber bolinha (função mantida, sem uso) | Implementado | Não modificado | `test_v1061_c048`, `test_v106` (atualizado) |

## macOS v1.0.6.1 c049 — Transcrição: o card não pula mais ao voltar à conversa (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Quando a caixa da transcrição abria com outra aba na tela, a foto da conversa atrás dela era tirada antes da página se arrumar; ao voltar à conversa, a foto antiga dava lugar à conversa real e o card do vídeo "pulava". A foto agora é tirada de novo, já arrumada, quando a página volta à tela e no começo do fechamento | Implementado | Não modificado | `test_v1061_c049` |

## macOS v1.0.6.1 c050 — Adicionar à fila joga o chip para a Fila (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| No chat de download, "Adicionar à fila" (vídeo, figurinha e playlist) joga um chip verde do botão até "Fila · N" no alto, com o pulso ao chegar (o mesmo voo dos trechos da transcrição); a linha "Adicionado à fila · N na fila agora…" some. Com "reduzir movimento" a linha continua (o adicionar nunca fica mudo) | Implementado | Não modificado | `test_v1061_c050` |

## macOS v1.0.6.1 c051 — Pílulas que crescem suave e "?" do WhatsApp ao lado da fala (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Fita da figurinha: a pílula da alça cresce e volta com animação (140 ms) ao passar o mouse ou segurar (pulava de 28 para 38 px) | Implementado | Não modificado | `test_v1061_c051` |
| Figurinha pronta: sai o botão "? Como usar no WhatsApp" (escondido, mantido); um "?" pequeno e clicável aparece ao lado do balão do Horizonte, só na primeira figurinha feita (guardado em `sticker_help_seen`); clicar mostra o passo a passo | Implementado | Não modificado | `test_v1061_c051`, `test_v1061_c043` (atualizado) |

## macOS v1.0.6.1 c052 — Tutoriais: primeira vez e "?" (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Novo `app/tutorials.py`: cinco tutoriais tela a tela (Baixar 4, Figurinha 4, WhatsApp 3, Transcrever 4, Imagens 4) num card sobre a janela; cenas desenhadas pelo app (sem vídeo), contador n/N, bolinhas, "Caguei" / "‹ Voltar" / "Próximo ›" (que balança depois que a cena roda), "Pronto" no último, Esc fecha; com "reduzir movimento" a cena fica parada no fim | Implementado | Não modificado | `test_v1061_c052` |
| Nada abre quando o app abre. Baixar, Transcrever e Imagens vazios mostram "Ver como funciona · N passos · 30 s" com a cena em miniatura, até o primeiro uso daquela ferramenta (`tips_used_*`) | Implementado | Não modificado | `test_v1061_c052` |
| Convites, uma vez cada: primeira vez que escolhe Figurinha (some em 8 s; o mouse em cima segura); primeira caixa de transcrição ("Fazer tour"); o "?" da primeira figurinha agora abre o tutorial do WhatsApp (a dica antiga fica de reserva) | Implementado | Não modificado | `test_v1061_c052` |
| Tour da caixa de transcrição: acende os cards reais onde estiverem (Texto+Player, Busca, Locutores+Fala, Trecho, Monte do seu jeito); card que não está na caixa é pulado; card novo trazido por atualização ganha uma parada "Novo" na próxima vez (`tips_known_modules`) | Implementado | Não modificado | `test_v1061_c052` |
| Depois da primeira vez, tudo pelo "?" no alto (ao lado de Configurações): o tutorial desta tela primeiro, depois todos | Implementado | Não modificado | `test_v1061_c052` |
| c052b: o card do tutorial cresce a partir do que foi clicado (o card "Ver como funciona", o "?" do alto, o "?" da figurinha, o convite) e volta para ele ao fechar (340/220 ms; sem animação com "reduzir movimento"); "‹ Voltar" e "Próximo ›" viram duas setas (cinza e verde; ✓ no último passo), "Caguei" fica; clicar fora do card fecha. O convite da primeira caixa fica dentro da janela (canto de baixo à esquerda; antes saía para fora). A primeira caixa recebe uma vez a montagem padrão (as ferramentas que o tour mostra, `tips_box_setup`); depois a montagem da pessoa é mantida e o tour não volta | Implementado | Não modificado | `test_v1061_c052` |

## macOS v1.0.6.1 c053 — Nomes e termos recolhível e entrada suave do tour (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Card de opções da transcrição: a linha vira só "NOMES E TERMOS opcional" com uma seta; a seção recolhe e abre (fechada se não houver termos, aberta se houver; a contagem aparece ao lado); o exemplo do campo fica centralizado na altura | Implementado | Não modificado | `test_v1061_c053` |
| O convite do tour entra com fade e uma pequena subida (360 ms) em vez de pipocar; o escurecido do tour também entra em fade. A montagem padrão da primeira caixa é feita antes da caixa se arrumar (feita depois, os cards tremiam) | Implementado | Não modificado | `test_v1061_c053` |
| c053b: o convite "Primeira figurinha?" aparece embaixo, centralizado acima da caixa de mensagem (ficava no alto, à direita). A prévia do editor da figurinha não toca sozinha: fica parada no primeiro quadro até a pessoa dar play (o loop continua ligado para quando tocar). O "?" do WhatsApp volta ao lugar do antigo "Como usar no WhatsApp", ao lado de "Mostrar na pasta", só como um "?" redondo (primeira figurinha) | Implementado | Não modificado | `test_v1061_c053`, `test_v1061_c051` e `test_v1061_c042` (atualizados) |
| c053c: ao aceitar "Primeira figurinha?", o tutorial cresce a partir do próprio convite (vinha do botão "Baixar como", lá em cima) | Implementado | Não modificado | `test_v1061_c053` |

## macOS v1.0.6.1 c054 — Fundo com profundidade (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| Fundo pontilhado com profundidade (canvas "Fundo com profundidade", opção A "Sutil"): ao enviar um link, enquanto a caixa desce, os pontos recuam para 91% e sobem ¼ do caminho da caixa (Baixar, Imagens e Transcrever), no mesmo tempo e curva da caixa; com a caixa da transcrição aberta, mais um passo (85%) e um terço mais fracos; voltar à conversa / Nova conversa desfaz. Só no Pontilhado; com "reduzir movimento" o fundo fica parado | Implementado | Não modificado | `test_v1061_c054` |
| c054b: ajuste depois do teste — o fundo subia demais (¼ do caminho da caixa numa janela grande dava 100 px ou mais e parecia rolagem). Agora é um zoom: 94% ao enviar e no máximo 8 px de subida; com a caixa da transcrição aberta, 90% e um terço mais fraco | Implementado | Não modificado | `test_v1061_c054` |
| c054c: pela gravação do usuário o zoom acontecia (medido: 94%), mas terminava em ~0,2 s junto com o começo rápido da descida da caixa — ninguém via. Agora os pontos seguem no próprio ritmo, como uma câmera assentando (~0,9 s, desacelerando), um pouco mais longe: 92% ao enviar, 88% com a caixa da transcrição aberta | Implementado | Não modificado | `test_v1061_c054` |
| c054d (canvas "Fundo e mensagens com profundidade", opção A): a primeira mensagem de cada conversa entra 6% maior e assenta no tamanho certo no ritmo do fundo (~0,9 s, presa pelo lado direito), junto com a mola de sempre; as seguintes como antes. Em Imagens e Transcrever a primeira mensagem passa a esperar a conversa aparecer (como no Baixar) — antes ela pipocava sem animação. Durações soltas trocadas pelas de app/motion.py (pílulas da fita 140 → 150 ms; tutoriais) | Implementado | Não modificado | `test_v1061_c054`, `test_v1061_c037`, `test_v1061_c051` (atualizado) |
| c054e: a frase e o fundo terminam no mesmo quadro — o fundo faz um único deslize de 900 ms (ease-out) a cada mudança de direção, e a primeira mensagem vai de 106% a 100% seguindo o progresso desse mesmo deslize | Implementado | Não modificado | `test_v1061_c054` |
| c054f: menos movimento na entrada — a primeira mensagem só aparece e assenta (sem a mola de lado por cima); a marca e a resposta do Horizonte esperam a sua mensagem abrir o espaço dela (antes vinham primeiro e eram empurradas para baixo), no Baixar, Imagens e Transcrever | Implementado | Não modificado | `test_v1061_c054` |

## macOS v1.0.6.1 c055 — Menos movimento na mensagem, "+" sem quadrado e troca de ferramenta sem pulo (05/12)

| Alteração | macOS | Windows | Validação / pendência |
|---|---|---|---|
| A sua mensagem não vai mais para a direita e volta (sem a mola lateral); a primeira só assenta com o fundo, as seguintes só aparecem | Implementado | Não modificado | `test_v1061_c055` |
| Transcrever: o "+" de arquivos do computador sem o quadrado em volta (só o sinal; um círculo bem leve ao passar o mouse) | Implementado | Não modificado | `test_v1061_c055` |
| Trocar de ferramenta: na primeira volta a uma ferramenta com cards, a foto da página era tirada antes de ela ser arrumada e os cards "se mexiam" no fim da transição; agora a página antiga cobre por um instante e a nova é fotografada já arrumada | Implementado | Não modificado | `test_v1061_c055`, `test_v1061_c038` (atualizado) |
