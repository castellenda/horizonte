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

## Resultado da candidata compilada

312 testes aprovados e um ignorado, de 313 executados; 17 casos pontuais revalidados após o último ajuste. EXE real 0.9.8: simples/avançado por arquivo e URL HTTP local, cancelar/retomar, download de 1.638.486 bytes e falha de dependência controlada aprovados. Revisão nativa: trecho de 12 s terminou em 12.000 ms, contexto/seek/seleção/cópia/edição/exportação/reabertura e 16 combinações idioma/tamanho aprovados. Seleção real 103.711–108.909 teve PCM idêntico à origem. Escalas Qt 100/125/150% aprovadas; não houve teste físico em múltiplos monitores.

Pasta: dist/HorizonteDownloader-0.9.8. Abra Abrir Horizonte 0.9.8.cmd. Metadados FileVersion 0.9.8.0 / ProductVersion 0.9.8. SHA-256: 2baedc6515c522ba27fdc35b42c8558f402714960a4586cea2b01180ea663490. 2.009 arquivos imutáveis reutilizados por links NTFS; nenhuma nova cópia dos modelos. A 0.9.7 conserva o hash original.

Arquivos principais: app/transcription_layout.py, app/advanced_controls.py, app/review_player.py, app/review_selection.py, app/transcription_review.py; identificação em app/interface.py e app/ui.py. QA em app/review_check_096.py, app/review_check_097.py, app/integration_check_095.py, tools/visual_check_098.py e testes relacionados. Traduções/documentação/checkpoints atualizados.
