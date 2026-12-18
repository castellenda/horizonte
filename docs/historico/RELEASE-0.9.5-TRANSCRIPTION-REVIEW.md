# Horizonte Downloader 0.9.5 — nova Transcrever e revisão contextual

Candidata incremental sobre bea8c49 / v0.9.5-url-runtime-fix-candidate. Branch feature/0.9.5-transcription-review. Sem instalador, novos modelos ou instalação de dependências.

## Interface entregue

A composição segue a direção da referência: fonte/configurações à esquerda; um único documento de texto contínuo no centro; reprodução e revisão à direita; progresso na faixa superior dos resultados. A identidade, logomarca, ilustração lateral, ícones existentes e paleta do aplicativo foram preservados. Cancelar continua vermelho. Detalhes da operação ficam discretos no rodapé direito, expansíveis.

Cabeçalhos/timecodes recebem cores discretas por locutor; o corpo mantém a cor confortável de leitura. Copiar texto continua usando o mesmo aviso Copiado!, sem alteração do componente. É possível ocultar locutores/timecodes e buscar no texto. Não há widgets separados para cada fala. O nome completo de um participante que não couber no seletor aparece numa legenda com quebra de linha.

Em largura ampla há três colunas; numa largura intermediária, o painel de revisão fica abaixo do texto, mantendo configurações à esquerda; em janela estreita a organização fica vertical. Os controles usam rolagem quando necessário, sem cortar áreas para forçar tudo numa tela pequena.

## Revisão funcional

Clique numa fala do documento para destacar o trecho e carregar seus horários e texto no painel direito. A seleção usa posições UTF-16 do documento Qt, inclusive com emoji, e aponta aos IDs dos segmentos originais. Dentro de um parágrafo agrupado, o seletor oferece apenas suas falas reais. Todas as falas do parágrafo usa o intervalo e os segmentos desse parágrafo, sem unir pessoas diferentes automaticamente.

**Corrigir fala** localiza/destaca a região, rola até ela e sincroniza a prévia; no modo avançado permite corrigir seu locutor. A edição textual fica no painel direito: escolha uma fala individual, edite e use **Aplicar correção de texto**. Parágrafos com várias falas não são repartidos arbitrariamente: escolha a fala individual para editar. **Salvar alterações** também grava rascunhos pendentes. **Desfazer revisão** funciona para texto, nomes, atribuições e uniões, inclusive no modo simples sem participantes.

Renomear propaga pelo ID, unir conserva os grupos originais como referência, e ambiguidades/sobreposições continuam visíveis. Correções são uma camada de revisão: texto bruto, palavras, tempos, candidatos e locutores preditos não são sobrescritos. Editar palavras não refaz o reconhecimento nem inventa alinhamentos para palavras novas; SRT/VTT usam os intervalos originais dos segmentos.

**Abrir resultado** reabre JSON sem executar os modelos. TXT, SRT, VTT e JSON incluem as revisões aplicadas; JSON mantém os originais e o histórico. Cópia usa o texto visível, com ou sem cabeçalhos conforme as opções. Não sobrescreve arquivos alheios.

## Player e prévia

Reprodução de áudio **dentro do aplicativo**, com tocar, pausar, parar e navegar pelo intervalo. A posição é consultada no dispositivo do Windows e usada para destacar as falas correspondentes. O trecho inclui até dois segundos de contexto antes/depois, limitado à mídia disponível; os horários permanecem relativos ao arquivo original, inclusive em recortes começando em 05:00.

Vídeo local: FFmpeg gera o quadro do ponto selecionado e atualiza a prévia durante navegação/reprodução, em intervalos de aproximadamente dois segundos. Áudio ou link já extraído: usa o áudio local e uma forma de onda. Não abre reprodutor externo, não consulta o link novamente e não baixa um vídeo adicional só para revisão. Preparação e quadros rodam em QProcess; resultados atrasados de uma seleção anterior são descartados. Fechar ou trocar a operação para a reprodução e limpa os pequenos trechos temporários próprios.

**Limite explícito:** esta é uma prévia por quadros com áudio sincronizado, não um player de vídeo contínuo de 30 fps. A estrutura ReviewPlayer/WaveDevice separa a interface e a reprodução para evolução futura. QtMultimedia não estava instalado; foi usado o FFmpeg existente e a API nativa Windows, sem dependência nova. Caminhos profundos são resolvidos pelo nome curto do mesmo arquivo quando disponível; não se altera configuração do sistema. Se a mídia original/cache não estiver disponível, Ouvir fica desabilitado e informa a indisponibilidade.

Referências técnicas primárias: [MCI_OPEN, Microsoft](https://learn.microsoft.com/en-us/windows/win32/multimedia/mci-open), [GetShortPathNameW, Microsoft](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-getshortpathnamew).

## Fluxos preservados

Analisar continua separado de Transcrever. Com as duas opções avançadas desligadas, não roda alinhamento nem diarização; a revisão usa os segmentos já produzidos pelo Whisper, com as opções de cabeçalho inicialmente desligadas. Uma indicação explica que esses tempos são do reconhecimento, sem alinhamento adicional. A mídia obtida por URL é retida na pasta própria da tarefa para revisão, movendo o temporário sem duplicá-lo; não se move o arquivo original escolhido pelo usuário.

Com opções avançadas, permanecem os mesmos ambientes, modelos, parâmetros Whisper, alinhamento e Community-1. A correção de yt-dlp permanece: extração avançada por URL delegada ao ambiente original, sem instalar yt-dlp no ambiente ML. Progresso usa contadores reais; cargas sem contador ficam indeterminadas. A estimativa mostrada no modo avançado refere-se à etapa observada, não a um tempo total inventado. Cancelar/retomar conserva os checkpoints existentes.

Companion, Native Messaging, histórico, extratores e gerenciador de downloads não foram modificados. A única alteração auxiliar no motor simples é a retenção opcional de mídia própria e a entrega dos segmentos já existentes à revisão; parâmetros de inferência permanecem iguais.

## Arquivos principais

- app/transcription_layout.py: composição, modos responsivos e controles compactos.
- app/transcription_review.py: seleção exata, destaque, edição, navegação e vinculação da revisão.
- app/review_player.py: FFmpeg assíncrono, prévia local e dispositivo de áudio Windows.
- app/transcription_project.py: revisões textuais sobre originais, renderização contínua e exportações.
- app/advanced_controls.py e transcription_view.py: integração dos controles, persistência e feedback.
- app/transcription.py: dados de revisão do modo simples e retenção da mídia temporária por opção.
- main.py e app/ui.py: QA opt-in e encerramento do player ao fechar.
- app/review_check_095.py, integration_check_095.py e testes: validações locais e compiladas.
- translations/review.tsv e catálogos: controles nos quatro idiomas; ferramentas de build/tradução atualizadas.
- tools/build_code_update.py: reaproveita recursos/host do checkpoint verificado quando as antigas pastas temporárias de build não existem; não recompila o host.

## Validação e limites

Resultados finais em checkpoints/v0.9.5-transcription-review/validation.json; evidências locais ignoradas no Git em data/review-095. São separados os testes unitários, os fluxos reais com modelos e a revisão visual de resultados copiados. A prova de conceito é referência de regressão; não foi inventada precisão humana. O podcast foi usado para revisar/reproduzir o resultado local existente de 05:00–10:00, sem reprocessar o episódio inteiro. As amostras novas de transcrição são locais/HTTP em 127.0.0.1, sem requisições públicas ao YouTube.

Reprodução, pausa e consulta de posição foram executadas realmente no Windows. Isso valida o mecanismo; não equivale a uma avaliação humana de inteligibilidade, WER, DER ou precisão audiovisual quadro a quadro. Testes de geometria usam renderização Qt em 1672×1040, 1448×1000, 1100×800 e 850×600 nos quatro idiomas; monitores físicos/DPI diversos e aprovação estética pelo usuário continuam pendentes.

O alinhador avançado continua validado para áudio em português. Os quatro idiomas são da interface. A candidata reutiliza os ambientes/modelos existentes nesta máquina por advanced-runtime.json; não é pacote independente para outro PC. Nenhum download de modelo, autenticação nova ou leitura de credenciais/cookies. Licenças e pendências de distribuição da etapa anterior permanecem; nenhum instalador novo foi gerado.

## Abrir e recuperar

Pasta: dist/HorizonteDownloader-0.9.5-transcription-review. Abra **Abrir Horizonte 0.9.5.cmd**. O executável conserva o basename legado HorizonteDownloader-0.9.3.exe, com identificação 0.9.5. Feche a candidata anterior para distinguir as janelas. Estado próprio em candidate-state; instalação e registro do Companion anteriores preservados.

Checkpoint técnico novo: v0.9.5-transcription-review-candidate. Os checkpoints e artefatos anteriores são preservados; bundle incremental de fonte, sem mídia, credenciais ou modelos. Aprovação humana do novo layout/qualidade ainda é pendente.

## Resultado final dos testes

276 testes unitários aprovados e um ignorado. Fonte: quatro fluxos de transcrição reais e revisão nativa. EXE final: cinco cenários reais (simples/avançado por URL local e arquivo, mais cancelar/retomar com cache ASR preservado), download normal verificado e falha de dependência controlada. Player/revisão completos testados no resultado avançado local e no simples vindo de URL local; 16 combinações de idioma/tamanho em cada um, totalizando 32.

| Cenário no EXE | Tempo total (s) |
|---|---:|
| simple-url | 3.80 |
| advanced-url | 19.38 |
| simple-local | 2.73 |
| advanced-local | 18.03 |
| cancel-resume | 21.09 |

Comparação real da amostra avançada de duas vozes contra a PoC aprovada: texto, 77 palavras, atribuições após permutação dos IDs, ambiguidades/sobreposições e tempos idênticos; diferença máxima por palavra 0 s. Isso não elimina os erros conhecidos da PoC. As demais contagens/vozes da etapa anterior não foram reexecutadas nesta correção; backends/modelos foram preservados por hash.

Maior intervalo de resposta observado no loop GUI durante os fluxos: 0.094 s. Texto com 10.000 falas foi renderizado sem criar widgets por fala (teste de regressão). Podcast original SHA-256 conferido e preservado.
