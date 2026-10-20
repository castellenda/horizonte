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
- Rodapé: Abrir pasta, Salvar alterações e Exportar. Reabrir resultado preservado em ícone com tooltip/nome acessível Abrir resultado junto a Copiar texto. Ambos os botões de pasta chamam a mesma função. Projetos novos registram a pasta de saída na metadata de apresentação; resultados antigos sem esse campo usam a pasta do arquivo associado, sem inferir um destino arbitrário.
- Traduções PT/EN/ES/DE atualizadas; política permanente aceita versões de correção com quatro campos.

## Arquivos

app/transcription_layout.py, app/advanced_controls.py, app/transcription_review.py, app/review_selection.py, app/transcription_view.py e app/review_player.py; identificação em app/ui.py e app/interface.py. tools/build_code_update.py aceita quatro campos sem criar quinto campo no Windows. QA/testes/traduções/documentação atualizados. Resultados em checkpoints/v0.9.8.1/validation.json e evidências brutas em data/review-0981.

## Limites

Candidata para avaliação humana, sem aprovação automática. Escalas Qt não equivalem a teste físico em múltiplos monitores. Reutiliza ambientes/modelos desta máquina; não é instalador independente. Sem requisições públicas a YouTube/Vimeo. Artefato histórico 0.9.3 ausente já estava registrado no checkpoint anterior; nenhuma versão anterior foi excluída nesta tarefa.
