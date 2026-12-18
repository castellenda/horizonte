# Horizonte Downloader 0.9.7 — UX de Transcrever

Base: 2d8262c / v0.9.6-candidate preservada. Branch update/0.9.7. Pasta e EXE próprios 0.9.7; sem instalador. Política sequencial mantida em AGENTS.md e RELEASE_VERSIONS.md.

## Interface

A referência enviada foi aplicada na tela existente: fontes/configurações à esquerda, texto contínuo prioritário e revisão à direita quando há espaço. Não foram substituídos logo, ícones, cores da marca ou a navegação. Margens/gaps menores, ações imediatamente após as opções e bloco de locutores/timecodes recolhível com contagem. Os nomes extensos têm apresentação completa em múltiplas linhas e popup com quebra de linha/tooltip, sem aumentar a largura mínima da janela.

Status superior compacto mantém anel centralizado, percentuais, barras e estados reais. O anel usa fonte proporcional ao tamanho menor. Texto mantém busca, cópia, cores estáveis por ID e timecodes azuis itálicos; ações de abrir/salvar/corrigir/exportar continuam no resultado.

Breakpoints usam a largura disponível, descontando a navegação: três áreas a partir de 1120px; configuração/texto com revisão abaixo a partir de 760px; abaixo disso, abas Texto/Revisão/Configurações. As abas movem os mesmos widgets: não criam uma tela paralela nem duplicam projeto, áudio ou edição. Em modo compacto, resultado pronto prioriza Texto; o status reaparece durante uma operação. Painéis laterais podem rolar internamente, preservando espaço para leitura. Não foi criado um mini-player persistente no rodapé como no mockup; a reprodução permanece acessível na aba Revisão.

## Revisão e sincronização

Removida a imagem redundante da forma de onda que parecia um preview estático. A forma de onda real é o visual principal, preparada localmente após a seleção com debounce, sem iniciar playback; posição e região reproduzida seguem o relógio nativo. Quadro de vídeo é opcional e identificado como quadro, disponível apenas com arquivo associado. Não é player de vídeo contínuo. Abrir na origem, contexto explícito, reprodução contínua, edição e falas internas foram preservados.

O seletor visual de modo era redundante: o clique ou o destaque no documento agora determina o modo, exibido em um rótulo. Falas internas permanece recolhido como recurso técnico secundário. Na seleção livre existe uma ação curta para voltar ao timecode completo.

Causa funcional reproduzida: depois de uma seleção livre, um clique no corpo de outro bloco podia carregar o modo anterior e selecionar somente um segmento interno. Agora um clique simples representa sempre o intervalo agregado exibido, e o painel acompanha esse intervalo. Áudio preparado para uma seleção anterior também não pode ser reproduzido pelo caminho direto de play/seek após mudar de contexto.

Os offsets e os limites nativos corretos da 0.9.6 foram mantidos e testados novamente, sem deslocamentos arbitrários. Quando não há alinhamento confiável por palavra, a seleção continua editável, mas seu playback fica bloqueado; o usuário deve escolher Timecode completo para ouvir a fala maior. Não se promete precisão inexistente nem se toca outra fala como se fosse a seleção. Contexto de dois segundos e contínuo continuam ações explícitas, com intervalo efetivo informado.

## Validação

Testes e hashes em checkpoints/v0.9.7/validation.json; evidências locais em data/review-097. Foram separados testes unitários, integração real com modelos/arquivos e revisão por eventos Qt (QTest no ambiente de desenvolvimento). Capturas do EXE foram inspecionadas visualmente em janela grande, média e compacta, incluindo os quatro idiomas. Isso não equivale a aprovação humana de inteligibilidade, latência física ou múltiplos monitores/DPI.

As URLs dos fluxos de teste são HTTP em 127.0.0.1. Abrir na origem foi interceptado em teste e seu endereço conferido sem abrir uma plataforma pública. O vídeo de teste opcional usa um padrão sintético local, identificado como tal; não é evidência de reprodução do vídeo original do podcast, indisponível no caminho salvo. Para o podcast foi reutilizado o áudio em cache efetivamente associado ao resultado, sem nova transcrição do episódio.

## Arquivos

- app/transcription_layout.py: compactação, rolagem lateral, breakpoints e abas.
- app/advanced_controls.py: locutores recolhíveis, nomes completos/popup e organização das ações.
- app/transcription_review.py: seleção automática e retorno ao bloco inteiro.
- app/review_player.py: waveform principal, quadro opcional, debounce e guardas de seleção.
- app/segmented.py: dimensionamento compacto opcional do seletor de fonte.
- app/interface.py e app/ui.py: identificação 0.9.7.
- main.py, app/review_check_096.py, app/review_check_097.py e testes: QA local/compilado.
- Traduções, documentação e checkpoint.

## Preservação e limites

Whisper Turbo, alinhamento/Community-1, modelos, parâmetros e ambientes não foram alterados ou reinstalados. Motor de downloads, histórico, Companion/Native Messaging, permissões e registros preservados. A candidata possui dados próprios e não registra uma nova integração com o Companion instalado; não houve teste manual de envio pelo Brave nesta etapa.

A prioridade visual segue a referência, sem reproduzir frames/mini-player fictícios. Alinhamento avançado continua validado para português, com quatro idiomas de interface. A candidata depende dos ambientes/modelos já presentes nesta máquina e não constitui distribuição independente para outro computador. Sem instalador, execução em segundo plano ou atualizador automático. Aprovação humana do acabamento e percepção audiovisual continua pendente.

Abra Abrir Horizonte 0.9.7.cmd em dist/HorizonteDownloader-0.9.7. Feche a candidata anterior para distinguir as janelas. Nenhuma versão anterior foi sobrescrita ou apagada.

## Resultado final dos testes

295 testes aprovados e um ignorado, de 296 executados. EXE final: quatro fluxos simples/avançado por arquivo/URL local, cancelar/retomar, download normal de 1.638.486 bytes e falha de dependência controlada. Revisão: arrastes/cliques por eventos Qt, waveform, quadro local sintético, salvamento/exportação e 16 combinações de idioma/tamanho, incluindo abas compactas sem perda do projeto.

Trecho de 12s terminou em 12.000 ms no relógio nativo; erro de limite observado 0 ms. As amostras PCM coincidiram exatamente com os intervalos das fontes testadas, inclusive o recorte com offset de 300s. Não se converte essa evidência em promessa de alinhamento perceptivo perfeito. Card de status observado: 112px. Sem rolagem horizontal da página nos casos testados; painéis têm rolagem vertical própria quando necessário.

| Cenário no EXE | Tempo (s) |
|---|---:|
| simple-url | 3.59 |
| advanced-url | 19.23 |
| simple-local | 2.58 |
| advanced-local | 17.89 |
| cancel-resume | 19.16 |

SHA-256 do EXE: 3789d2396bec3dfdcf6f3d26ced355164508fc52d3a8a470579ea18d4b8cff39.

[Tela grande](data/review-097/release-review/pt_BR-1672.png) · [Tela média](data/review-097/release-review/pt_BR-1100-review.png) · [Tela compacta](data/review-097/release-review/pt_BR-850.png).

## Pendência histórica de artefato

Na conferência final não foi localizado dist/HorizonteDownloader-0.9.3/HorizonteDownloader-0.9.3.exe. O hash esperado permanece no checkpoint histórico e no mapa unavailable_historical_artifacts. Não é possível afirmar quando ele ficou ausente; nenhuma ação desta tarefa o apagou. O instalador 0.9.3 e todos os demais artefatos conferidos, incluindo 0.9.6, mantêm os hashes registrados. Não foram recriados pacotes volumosos para suprir essa ausência fora do escopo. O manifesto atual distingue artefatos disponíveis dos históricos não localizados.
