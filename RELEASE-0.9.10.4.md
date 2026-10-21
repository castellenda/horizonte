# Companion 0.9.10.4 — seletor de formatos

Atualização somente da extensão sobre `v0.9.10.3-candidate`. O aplicativo e o host continuam 0.9.10.3; nenhum EXE foi compilado e nenhum registro foi alterado. A versão anterior permanece em `dist/HorizonteDownloader-0.9.10.3-final`.

## Causa e correção

O contêiner era um `label` com um botão descendente. Ao clicar no texto “Formato do arquivo”, o listener `pointerdown` fechava o menu; a ativação implícita do rótulo gerava outro `click` no botão e reabria o menu. O teste reproduziu exatamente essa sequência no pacote anterior. O contêiner agora é uma `div`, com o nome acessível do botão preservado por `aria-label`. Nenhum atraso foi introduzido.

Fechamento por clique externo, teclado e saída de foco é explícito. A seta textual foi substituída por SVG centralizado com flexbox. A direção usa a altura medida do menu e o espaço abaixo: acima → seta para cima; abaixo ou fechado → seta para baixo. Dimensões, altura, largura, padding e paleta do seletor permanecem iguais.

Arquivos de produto alterados: `companion/extension/format-picker.js`, `popup.html`, `popup.css` e `manifest.json` (versão). Nenhum motor, protocolo, fila, navegação, card ou implementação de processamento foi alterado. Os demais arquivos do pacote foram comparados byte a byte com a extensão anterior.

## Validação direcionada

- Regressão reproduzida na 0.9.10.3 e ausente na 0.9.10.4, com a sequência de eventos registrada.
- Brave: eventos de ponteiro reais enviados pelo navegador; dez ciclos abrir/fechar, clique no rótulo e cabeçalho sem reabertura, seleção dos quatro formatos e foco restaurado.
- Teclado: setas, Home, End, Enter, Espaço, Escape e Tab. Saída de foco fecha. Navegação Baixar/Transcrever preserva o formato e mantém o menu fechado.
- Abertura acima e abaixo verificada no documento real da extensão em viewports controlados de 380×340 e 380×600, com APIs Chrome explicitamente simuladas para esses testes visuais. Sem overflow horizontal ou vertical adicional; centros dos três elementos coincidem.
- Popup nativo da extensão empacotada no Brave, em perfil isolado, aberto por `chrome.action.openPopup()`: testes de interação aprovados, menu acima, seta para cima, largura 380 CSS px. Altura fracionária arredondada em 1 px pelo Chromium, sem barra adicional visível. Captura real em `data/companion-09104/native/format-above.png`.
- Consulta real e somente leitura ao host `com.horizonte.downloader.qa091003`: `CONNECTED`, aplicativo 0.9.10.3, protocolo 1, fila pendente 0. Sem simulação no teste nativo.
- 23 contratos de regressão do Companion passaram: fontes, formatos, Mix/playlist, transporte, tarefas e separação download/transcrição. São contratos com transporte simulado; não foram repetidos downloads/ASR reais nesta correção visual.
- Hashes do EXE e de todos os arquivos da extensão 0.9.10.3 conferidos antes/depois. Nenhuma alteração na instalação anterior. Mesmo ID, permissões, host e chave pública.

Automação utiliza CDP e emulação de foco para manter o popup ativo; não representa clique físico no ícone da barra. Não houve nova validação de Edge/Chrome nesta etapa. Validação humana da candidata permanece pendente.

## Instalação da extensão

No Brave, abra `brave://extensions`, ative o modo do desenvolvedor e use **Carregar sem compactação** com a pasta:

`dist/HorizonteCompanion-0.9.10.4/extension`

O diretório completo está no LEIA-ME do pacote e na resposta de entrega. Use essa pasta nova; o assistente do EXE 0.9.10.3 continua oferecendo o pacote anterior, que foi preservado. Esta extensão utiliza o host QA já preparado para o aplicativo 0.9.10.3. Não registrar outro host nem substituir registros estáveis.

Checkpoint anterior: `v0.9.10.4-prechange`. Entrega: `v0.9.10.4-candidate`. Evidências compactas em `checkpoints/v0.9.10.4`. Esta etapa encerra o escopo autorizado do Companion; qualquer novo trabalho depende de outro pedido.
