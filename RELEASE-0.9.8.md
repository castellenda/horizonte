# Horizonte Downloader 0.9.8

Base 77236ff / v0.9.7-candidate, preservada antes das mudanças em v0.9.8-prechange. Branch update/0.9.8. Sem instalador ou modificação dos modelos, dependências, Companion, Baixar e Histórico.

## Correções

- Fonte, Configurações e Ações em cards independentes, com altura natural. QSplitter permite ajustar colunas/recolher a revisão em janela média; áreas laterais rolam e janelas pequenas reutilizam as abas existentes, sem duplicar o projeto.
- Removido o cálculo de alturas máximas com geometria intermediária de resize. Políticas dos rótulos preservam height-for-width, evitando comprimir campos e nomes ao recolher/expandir.
- Locutores esperados: ComboBox não editável, Automático e 1..99, mantendo os valores efetivos do job/retomada. Quatro ações do resultado em grade 2×2; controles de reprodução com proporções equivalentes.
- Revisão exclusivamente por áudio, sem imagem/quadro/processo FFmpeg de vídeo. Waveform PCM, relógio/parada nativos, contexto de dois segundos, edição e Abrir na origem preservados. Contexto selecionado por dois botões adjacentes.
- Seleções com lacunas internas usam somente extremidades alinhadas e cronologicamente coerentes. Extremidades incertas, textos revisados sem novo mapeamento ou tempos contraditórios não recebem precisão inventada; edição continua disponível e o timecode completo exige escolha explícita.

## Evidência real de alinhamento

Resultado salvo do vídeo sobre filmes de navegação, sem reexecutar ML: no bloco 102.361–119.717 há dez segmentos, 45 palavras e nenhum timestamp ausente. A palavra “e” em 108.423–108.443 tem confiança zero. A regra anterior recusava todo o recorte que a incluía. Seleções 103.711–108.909 e 107.571–108.909 agora preservam esses limites confiáveis; casos com bordas incertas continuam recusados. Dados originais e seus hashes são preservados; a aprovação perceptiva humana não é inferida da igualdade PCM.

## Validação e capturas

Resultados verificáveis em checkpoints/v0.9.8/validation.json; evidências locais em data/review-098. Capturas source-only reais do Qt foram apresentadas em 1672×1000, 1100×800 e 850×650 antes da compilação final. Não são mockups. Escalas Qt 100%, 125% e 150%, seções expandidas/recolhidas e redimensionamento contínuo também foram exercitados; múltiplos monitores físicos não foram testados.

Comparação antes/depois em data/review-098/before e presentation. Screenshots da revisão selecionada/idiomas em native-final; processamento real fica registrado pelos testes de integração. O teste antigo de layout foi ajustado para usar o tema real e o contrato QSplitter, não para esconder um resultado negativo.

Os fluxos de URL usam somente HTTP em 127.0.0.1 e mídia sintética local. Não houve consultas públicas ao YouTube/Vimeo. A candidata depende dos ambientes/modelos já disponíveis nesta máquina e não é distribuição independente para outro computador. Aprovação humana visual e de sincronização perceptiva permanece separada dos testes técnicos.
