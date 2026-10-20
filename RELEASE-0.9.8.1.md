# Horizonte Downloader 0.9.8.1

Base 7b77b90 / v0.9.8-candidate, preservada antes de alterar em v0.9.8.1-prechange. Uma candidata, sem instalador e sem alterar modelos, algoritmos de transcrição, dependências, Companion, Baixar ou Histórico.

## Correções

- Progresso alinhado ao card Fonte por uma linha estrutural de cabeçalho, sem margem vertical fixa. Cards/responsividade existentes preservados.
- Anel ampliado de 60 para 72px; percentual centrado pelos limites dos glifos, incluindo 100%, sem tocar a borda. Estilo e estados reais mantidos.
- Escolha manual de locutores limitada a Automático e 1..4; detecção e resultados existentes com mais participantes continuam íntegros.
- Causa da edição desabilitada: o bloco visual agrupava vários segmentos, mas o editor e o comando aceitavam somente len(review_ids)==1. Agora o timecode completo e a seleção livre usam intervalos estruturais por IDs/posições. O texto substituído fica na camada de revisão; reconhecimento, IDs, timestamps e locutores originais não mudam. Nenhum modelo é executado ao editar. Frases repetidas não são localizadas por busca da primeira ocorrência.
- Corrigir fala à direita habilita somente após uma mudança válida, não vazia e em seleção atual; reverter a edição desabilita novamente. Rascunhos podem ser aplicados ou salvos transacionalmente. Feedback discreto no status existente.
- Timecode completo e Selecionar fala juntos, com adaptação estreita. Seleção das falas internas preservada.
- Parar em vermelho quando disponível e discreto quando desabilitado; contexto com gap de 6px, medidas equivalentes aos controles de reprodução e mesma semântica.
- Rodapé: Abrir pasta, Salvar alterações e Exportar. Reabrir resultado preservado em ícone com tooltip/nome acessível Abrir resultado junto a Copiar texto. Ambos os botões de pasta chamam a mesma função. A pasta de saída fica ligada ao resultado em memória e persiste na metadata ao salvar o projeto; resultados antigos sem esse campo usam a pasta do arquivo associado, sem inferir um destino arbitrário.
- Traduções PT/EN/ES/DE atualizadas; política permanente aceita versões de correção com quatro campos.

## Arquivos

app/transcription_layout.py, app/advanced_controls.py, app/transcription_review.py, app/review_selection.py, app/transcription_view.py e app/review_player.py; identificação em app/ui.py e app/interface.py. tools/build_code_update.py aceita quatro campos sem criar quinto campo no Windows. QA/testes/traduções/documentação atualizados. Resultados em checkpoints/v0.9.8.1/validation.json e evidências brutas em data/review-0981.

## Limites

Candidata para avaliação humana, sem aprovação automática. Escalas Qt não equivalem a teste físico em múltiplos monitores. Reutiliza ambientes/modelos desta máquina; não é instalador independente. Sem requisições públicas a YouTube/Vimeo. Artefato histórico 0.9.3 ausente já estava registrado no checkpoint anterior; nenhuma versão anterior foi excluída nesta tarefa.

## Resultado validado

323 testes aprovados e um ignorado (324 executados); os 11 casos pontuais foram revalidados após a adaptação final de largura, e sete testes de UI/tradução após atualizar os catálogos. EXE final: transcrição simples/avançada por arquivo e URL HTTP local, cancelar/retomar, download de 1.638.486 bytes e falha de dependência controlada aprovados. Edição integral, seleção livre, frases repetidas, rascunhos, salvar/reabrir/exportar e preservação dos originais aprovados. Reprodução nativa de 12 s encerrou em 12.000 ms; PCM e contexto/seek preservados. 16 casos idioma/tamanho no EXE e escalas Qt 100/125/150% validados.

O anel foi incluído desde a primeira compilação. A inspeção do EXE revelou rótulos apertados na linha de seleção; foi necessário reempacotar somente o código, antes de qualquer entrega. Há uma única candidata/distribuição 0.9.8.1 entregue; não foi gerada uma versão ou build separada exclusivamente para o anel. Catálogos externos foram refinados sem reconstruir componentes pesados. 2.009 recursos imutáveis reutilizados por links NTFS.

Pasta: dist/HorizonteDownloader-0.9.8.1. Abra Abrir Horizonte 0.9.8.1.cmd. Metadados e nome do EXE: 0.9.8.1. Aprovação visual/perceptiva humana pendente.

SHA-256 final: c196b6589308de632036bd5d418a5db62b69a338a46f779240bf3e3db8328f4e. Checkpoint: v0.9.8.1-candidate.

## Conferência dos artefatos históricos

Na conferência final, as pastas dist/HorizonteDownloader-0.9.4 e dist/HorizonteDownloader-0.9.5-stage2 não foram encontradas (nove referências do manifesto). Nenhuma ação desta tarefa as excluiu; não é possível determinar quando ficaram ausentes. Os hashes esperados foram preservados em unavailable_historical_artifacts, junto à ausência 0.9.3 anteriormente conhecida, sem reconstruir pacotes fora do escopo. A 0.9.8 permanece com seu hash original e a 0.9.8.1 foi verificada. Tag da candidata preservada; checkpoint de conferência de artefatos: v0.9.8.1-checkpoint, mesmo EXE e mesmo SHA-256.
