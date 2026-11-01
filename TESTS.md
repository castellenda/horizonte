# Migração C: → E: — 2026-10-22

Diretório principal de desenvolvimento: `E:\Automações\Horizonte Downloader\Projeto-Atual`.
Trabalhe e compile aqui. O espelho C: é preservação temporária, não o local de novos builds.
A branch migration/c-to-e-20261022 preserva as tags v0.9.10.4-candidate e v0.9.12-candidate.
Não iniciar V1.0, atualização funcional ou exclusão dos originais sem novo pedido.
Python privado em ../Recursos-e-Modelos/Python-3.12.14; ambientes locais reconfigurados, sem alterar Python global.
Diretórios pesados usam junctions listadas em .horizonte-layout.json, exclusivamente dentro da pasta Horizonte Downloader no E:.
Relatório e testes: ../Relatorios. Execute os comandos pelo Ambiente-Horizonte.cmd da pasta principal para manter caches e temporários no E:.
Compilação 0.9.12.1 em dist/Verificacao-Migracao-E é somente uma prova técnica do build no E:, não uma nova entrega funcional.
Hosts novos qa221004 (base), qa221012 (candidata), qa221099 (teste isolado). Hosts anteriores e instalação registrada permanecem intactos.
Referências C: em documentos/checkpoints antigos e metadados históricos não devem ser reescritas em massa.
Leia MIGRACAO-E.md antes de compilar ou remover qualquer origem. Se este chat ainda estiver vinculado ao espelho C:, abrir esta pasta como projeto local no Codex requer uma ação do usuário na interface.

# Validação 0.9.10.2

414 execuções Python: 412 aprovadas, 1 skip, 1 falha do anel idêntica ao baseline. Reruns com estilo Fusion/backend Windows resolveram diferenças de testes isolados; expectativas antigas de versão corrigidas. 23 JS, 7 eventos e 24 layouts passaram. Formatos reais, Mixes locais 10/20, limites 50/100, integração compilada e concorrência passaram. Native popups Brave/Edge, sem excesso horizontal/faixa branca; Mix+resultado tem scroll vertical quando necessário. Chrome/gestos físicos/extração pública nova pendentes. Evidências em checkpoints/v0.9.10.2.

# Validação 0.9.10.1

45 regressões Python, 20 JS, 24 layouts em quatro idiomas, navegação sem tarefa/fallback; Brave real host/EXE/motores com transcrição simples e avançada, simultaneidade em ambas as ordens, falhas isoladas, popup fechado/reaberto, cópia integral e abertura correta aprovados. Popup nativo aberto por API medido 380×530 sem scrollbar. Evidências em checkpoints/v0.9.10.1. Fixtures visuais separadas de operações reais; clique físico e navegadores adicionais pendentes.

# Testes 0.9.10

398 execuções Python: 395 aprovações, 1 skip e 2 expectativas antigas de versão atualizadas/revalidadas (11 casos dos dois módulos passaram); 20 casos JS, 7 eventos de navegação simulados, 36 fixtures de layout. validate_parallel_0910.py executa motores e IPC reais em estado próprio: duas ordens de concorrência, ambas as conclusões, falhas isoladas, simples e três opções avançadas. validate_transcript_results_0910.py reabre seis projetos e confere texto completo sem inferência. validate_companion_0910.mjs usa o documento popup real, host instalado e EXE, em perfis Brave/Edge isolados; retomada --resume-results evita repetir IA ao concluir verificações restantes. Não confundir com clique físico no toolbar. Cópia de 280.664 caracteres em 47 partes passou com hash real do clipboard no Edge e no Brave sem instrumentação; clipboard_digest_0910.py só emite digest/contagem do texto recém-copiado. Regressão congelada de revisão/player passou; fixture legado 0.9.8.4 ausente fica explicitamente excluído. Chrome automático e extração pública nova pendentes. Todos os relatórios, tentativas anteriores e limites estão em checkpoints/v0.9.10 e RELEASE-0.9.10.md.

# Testes 0.9.9.2

46 execuções Python, 17 JS (tools/test_companion_0992.mjs), sete eventos de navegação simulados (tools/test_popup_source_0992.mjs), 20 layouts (tools/preview_companion_0992.mjs) e oito verificações do EXE aprovados. tools/validate_companion_0992.mjs usa input/botões reais, extensão/host/EXE/fila verdadeiros, perfis Brave/Edge separados, URLs YouTube conferidas pausadas sem extração e downloads/playlist RSS locais. Play/reveal enviaram solicitações reais ao Windows; replay de double click não duplicou tarefa. Capturas reais e JSON em checkpoints/v0.9.9.2. tools/validate_public_companion_0992.mjs fez uma única operação YouTube: análise falhou, causa não estabelecida. Chrome e clique físico pendentes; não marcar aprovação nem repetir pedidos públicos sem necessidade. Logs e fixtures em data/companion-0992.

# Testes 0.9.9.1 — integração QA

45 casos unitários únicos aprovados, incluídos test_companion_packaging_0991 (o assistente recusa alvo incoerente antes de registrar). EXE: validate_background_099.py, oito verificações aprovadas. validate_browser_099.mjs usa extensão já preparada, perfil separado, comandos reais do documento popup ao host e downloads locais; não altera o target para esconder erro de empacotamento. Brave/Edge aprovados nesse percurso. Clique físico da barra/activeTab não automatizado; Chrome não carregou extensão automaticamente. Não confundir status de IPC no assistente com validação completa no navegador. Evidências consolidadas em checkpoints/v0.9.9.1/validation.json; detalhes em RELEASE-0.9.9.1.md.

# Testes 0.9.9

Fonte: tests/test_background_099.py (X preserva workers/fila, menu/pausa/preferências, hidden receipt, identidade real/capacidade e confirmação No); tests/test_host_startup_099.py (ping/status não iniciam, enqueue oculto e Open visível). tools/validate_background_099.py usa processo principal real, IPC, tray nativo, QProcess/worker/FFmpeg/HTTP local e dados isolados; restauração por segunda invocação, restart sem iniciar antigos, pausa/preferências/FIFO e histórico. tools/validate_browser_099.mjs testa Companion/host instalados em Brave/Chrome/Edge com perfil separado e mídia HTTP local, cold start oculto e Open explícito. Sem modelos ou YouTube. Critério decisivo só pode ser declarado após passar no EXE/host reais; fonte não finge sys.frozen ou identidade de aplicação empacotada. Resultados finais e limites em RELEASE-0.9.9.md.

# Testes 0.9.8.5

Resultados finais: suíte 364 casos/363 aprovados/1 skip, 87 regressões e 10 casos específicos finais aprovados. Fonte e EXE nativos aprovados, incluindo cancelamento durante conversão, velocidade real, pitch, três contextos, três janelas e quatro idiomas. Medições em checkpoints/v0.9.8.5/validation.json; sem inferência nova.

Testes direcionados antes da suíte geral e da compilação: velocidades reais por MCI/FFmpeg, relógio de origem, mudanças ao tocar/pausar, retenção em novo trecho, descarregamento durante conversão, pitch em tom de 220 Hz, contexto +2s nas três velocidades, clique/arraste, waveform e fim do intervalo. Tempo de parede medido com tolerância 350 ms; nenhum timer simula avanço. Regressões locais de texto/locutores/busca/exportação/salvamento, quatro idiomas, três janelas e escalas Qt 100/125/150%. Nenhuma inferência de IA. Resultados e pendências em RELEASE-0.9.8.5.md.

# Testes 0.9.8.4

Resultado final: 355 testes, 354 aprovados e 1 ignorado por versão antiga de CPython; fonte e EXE nativos aprovados. Quatro idiomas, três janelas e escalas Qt 100/125/150% aprovados. Nenhuma inferência nova. Manifesto: checkpoints/v0.9.8.4/validation.json.

Validar quebras de linha e offsets UTF-16 incluindo emoji, acentos e corpos multilinha; combinações de locutor/timecode; desconhecido visual neutro mesmo com candidato modelado; cabeçalhos e mapas de blocos corretos. Testar clique central após seleção livre, correção de palavras, copiar tudo, pesquisa e navegação, nomes inline, atribuições explícitas para ambos os participantes, dados originais/sobreposição intocados, salvar/reabrir/exportar/desfazer e controles redundantes ausentes. Testes de revisão anteriores adaptados ao clique no timecode em vez do botão removido. Quatro idiomas × três janelas, escalas Qt 100/125/150%, áudio nativo local e comparação PCM com resultados previamente salvos. Nenhuma nova inferência de IA ou requisição pública. Evidências finais em RELEASE-0.9.8.4.md.

# Testes 0.9.8.3 — controles e áudio nativo

Resultado final compilado: --review-check-098 com todos os flags passou, inclusive ux0982 corrigido na fonte antes de compilar. --integration-check-095 com cinco casos simples/avançado URL HTTP local/arquivo, cancelar/retomar, download e falha de dependência passou. Fonte: 346 casos, um skip; 69 regressões de revisão após ajuste final de disposição e 11 específicos antes do build. Relatórios brutos em data/review-0983 e resumo em checkpoints/v0.9.8.3.

11 testes em test_review_0983 (incluindo cinco de seleção herdados), 69 regressões de revisão no ajuste final. Suíte 346 executados/345 aprovados/um skip. Fonte: --review-check-098 com ux0983 exercita mouse QtGui, clique/arraste em pausa e reprodução, MCI/offset real, relógio e waveform, início/fim, contexto, ícones; atribuição real por botão a participantes renomeados, Manter indefinido, salvar/reset/reabrir/exportar/desfazer e outras falas intocadas. tools/visual_check_0983.py verifica quatro idiomas × três janelas, escalas Qt 100/125/150%, sem editar o resultado original. Escalas são emulação, não monitores físicos. Fonte antiga 0.9.6 da amostra foi removida fora desta tarefa; usa-se o resultado atual da 0.9.8.2 com áudio disponível e mesmos limites reais de seleção 103.711–108.909.

# Validação 0.9.8.2 — busca, participantes e indicadores

Resultados finais: 335 casos, 334 aprovados/um skip; regressões do EXE real aprovadas; 11 testes sobre o PYZ e a amostra que expôs a expectativa incorreta aprovados no helper externo. O flag opcional ux0982 embutido mantém a expectativa fixa antiga e não foi declarado aprovado: usar tools/validate_packaged_0982.py para estes contratos. Relatórios brutos em data/review-0982, resumo em checkpoints/v0.9.8.2.

Novos contratos test_review_0982 / app.review_check_0982: busca somente no corpo falado, contador/realces, navegação circular, acentos/emoji/UTF-16, seleção de revisão preservada, índice após correção; Enter/Shift+Enter em teclado Qt; 1.500 falas; nomes inline por Enter/foco, nomes semelhantes, vazios/obsoletos, salvar/reabrir/exportar/desfazer, uniões antigas, 1/2/3/4/7 e 13 participantes sem truncar detecção. Quatro idiomas × três janelas e escalas Qt 100/125/150%, anel preservado, tempo estimado indisponível após conclusão. tools/visual_check_0982.py usa fixture identificada e resultado real aberto somente para leitura. Não alegar emulação como DPI físico ou aprovação humana. Resultados definitivos em checkpoints/v0.9.8.2/validation.json.

# 0.9.8.1 — edição integral e controles

test_review_0981: edição de timecode agregado por IDs, original imutável, frases repetidas, rascunhos, seleção livre, salvar/reabrir/exportar, manual 0..4 sem truncar sete participantes já existentes, pasta compartilhada/reabertura visível, alinhamento e pixels do 100% centralizados dentro do anel 72px. Seleção sem alteração ou vazia não habilita Corrigir fala. QA congelado correction_checks via --review-check-098/ux0981 exercita os controles reais sem QtTest no payload. Testes visuais em três janelas e escalas Qt 100/125/150%, quatro idiomas na revisão nativa. Não atribuir simulação de escala a monitores físicos nem usar capturas fictícias.

# 0.9.8 — cards, responsividade e limites da seleção

Testes de geometria devem aplicar o STYLE real do aplicativo; a ausência do tema nos testes antigos produzia métricas diferentes do produto. Contratos de QBoxLayout foram atualizados para QSplitter/abas, sem remover verificações de recorte. test_review_098 cobre contagem 0..99 usada no job, três cards, dobra/recolhimento, ações equivalentes, contexto segmentado, ausência de vídeo e alinhamento parcial; limites incertos e tempos contraditórios continuam recusados. tools/visual_check_098.py cobre três tamanhos, redimensionamento contínuo, painel recolhível, abas, seções e escalas Qt 100/125/150%. QA --review-check-098 reutiliza a validação PCM/MCI existente, verifica seleção real 103.711–108.909 no resultado salvo e que o original não foi alterado. --integration-check-095 preserva inferência real simples/avançada, URL HTTP local, arquivo, cancelamento/retomada, download e falha de dependência. Não equiparar escala Qt simulada a teste físico em múltiplos monitores. Resultados e limites em checkpoints/v0.9.8/validation.json.

# 0.9.7 — UX responsiva e seleção

Novos contratos em tests/test_review_097.py: clique após seleção livre, intervalo anterior bloqueado, seleção sem alinhamento não reproduz aproximação silenciosa, breakpoints, nomes completos e ações sem espaçador expansível. QA --review-check-097 config reutiliza os testes nativos/PCM da 0.9.6 e acrescenta arraste/cliques QTest, waveform preparado sem playback, abertura de origem interceptada localmente, quadro de vídeo sintético real e screenshots em quatro idiomas. Layout: três áreas quando cabem; revisão sob texto em largura intermediária; abas Texto/Revisão/Configurações na compacta, mesmos widgets e projeto. Evidências em data/review-097 (ignoradas), resumo checkpoints/v0.9.7/validation.json. Executar matriz simples/avançado arquivo/HTTP 127.0.0.1, cancelar/retomar e download local no EXE; nenhuma consulta pública ao YouTube.

# 0.9.6 — sincronização, seleção e reprodução

Testes em tests/test_review_096.py: segunda palavra repetida/acentos/emoji, seleção entre segmentos/parágrafos, edição exclusiva e reversível, exportações, seleção obsoleta, palavras sem alinhamento/baixa confiança/texto revisado, timecode integral e URL de entrada desvinculada da mídia do resultado. QA opt-in --review-check-096 config: PCM amostra por amostra com offset 300s e podcast real existente, início/meio/fim/12s, relógio e parada MCI reais, pausa/retomada, contexto opcional/contínuo, waveform/seek, reabertura sem ML, 16 combinações idioma/tamanho. --integration-check-095 preservado para matriz simples/avançada HTTP local/arquivo, cancelar/retomar, download e falha controlada. Sem consultas públicas ao YouTube. Evidências em data/review-096, resumo versionado checkpoints/v0.9.6/validation.json. Não confundir testes automáticos com aprovação humana de sincronização perceptiva.

# 0.9.5 — revisão contextual e player

Consultar checkpoints/v0.9.5-transcription-review/validation.json e RELEASE-0.9.5-TRANSCRIPTION-REVIEW.md. Novos testes em test_transcription_review.py: originais imutáveis, exportação/persistência de texto corrigido, offsets Qt UTF-16/emoji, seleção dentro de parágrafo, correção com texto revisado, busca/cópia, nome longo, desfazer simples e mídia ausente. QA opt-in --review-check-095 sobre cópia de resultado existente: frame FFmpeg real, áudio PCM contextual, reprodução/pausa/posição Windows, revisão completa sem ML e 16 combinações idioma/tamanho. --integration-check-095 mantém fluxos reais local/HTTP loopback, cancelar/retomar com ASR preservado e download normal; modo simples não chama pipeline avançado. Nunca validar por consultas públicas repetidas. Evidências brutas em data/review-095 não entram no Git.

# 0.9.5 — regressão URL e estados de progresso

267 testes executados: 266 aprovados e um ignorado (shim exclusivo de CPython 3.10.0/3.10.1). Fonte e EXE: simples/avançado por HTTP local e por arquivo; download normal real via worker da aba Baixar; erro de dependência induzido apenas no QA confirma Falhou/0% + Aguardando/0%, sem sucesso antecipado. Harness integration_check_095 aceita local_http, dependency_failure e download, sempre estado isolado. Diagnósticos offline do EXE e .venv confirmam yt-dlp 2026.08.19/EJS/Node; imports e inferência no ambiente ML preservados. Nenhuma consulta pública ao YouTube; restrições da plataforma não foram revalidadas. Ver RELEASE-0.9.5-URL-FIX.md e checkpoints/v0.9.5-url-fix/validation.json.

# 0.9.5 — etapa 2, matriz de integração

Consultar checkpoints/v0.9.5-stage2/validation.json e RELEASE-0.9.5-STAGE2.md para resultados, comparações e limites atuais. Testes novos: test_transcription_project.py (dados imutáveis, revisão, persistência, agrupamento e quatro formatos), test_advanced_ui.py (barras indeterminadas/conclusão, recursos indisponíveis, timecodes sem locutores e 10.000 falas sem widgets por fala). Harness app/integration_check_095.py exercita controles e processos reais, também dentro do EXE: análise separada, simples, 1/2/3 vozes, sobreposição, somente timecodes, 406 s sintéticos, CPU, cancelar/retomar com ASR preservado e podcast original com trecho absoluto 05:00–10:00; revisão, cópia, ouvir amostra, salvar/reabrir e TXT/JSON/SRT/VTT; oito combinações idioma/tamanho. Modelo não é simulado nesses casos. Diálogos nativos e abertura do reprodutor são interceptados no QA; amostra WAV é realmente produzida.

Comparação reproduzível: `.venv\Scripts\python.exe tools/compare_integration_095.py data/integration-095/frozen/validation.json`; IDs de clusters comparados após permutação temporal. Não equiparar contagem certa a precisão absoluta. Podcast sem anotação humana; sintético sobreposto já tinha limitações na PoC. HTTP da suíte unitária é local (127.0.0.1); isolamento de rede pode fazer teste de thumbnail falhar, não mudar o produto para mascarar esse resultado. Não repetir testes públicos. A suíte local e as execuções de inferência são evidências distintas.

# Validação Community-1 0.9.5

20 testes unitários aprovados, incluindo regressão real de contador NumPy int64 no JSON de progresso. Community-1 executado em seis casos sintéticos: 1/2/3 vozes, sobreposição, retorno de locutor/repetição de 406 s em GPU e duas vozes em CPU. Contagem correta em todos; um erro de locutor majoritário por frase no exemplo sobreposto, sem alegar DER. Podcast natural: recorte 300–600 s, dois grupos estimados, 130 segmentos/789 palavras, 17 segmentos sinalizados para revisão; SHA do original e texto ASR preservados, intervalos dentro do recorte, TXT/JSON adicionais com offset do episódio. Sem ground truth humano natural para WER/DER/precisão temporal. A autenticação foi confirmada pelo CLI whoami e pelo acesso ao modelo, não apenas por existência de token. Fonte de produção e artefatos anteriores preservados; nenhum build. Ver checkpoints/v0.9.5-community1/validation.json e RELEASE-0.9.5-COMMUNITY1.md. Cancelamento/retomada anterior preservado; cancelamento no meio da inferência Community-1 não reexecutado.

# Validação 0.9.5 etapa 1 — parcial

19 testes unitários offline em tests/test_diarization095.py aprovados. Seis execuções preliminares reais sintéticas (1/2/3 vozes, sobreposição, retorno da mesma voz, áudio repetido de 406 s), duas execuções finais CPU/GPU, cancelamento durante inicialização do alinhador e retomada com SHA/mtime ASR preservados. Pip check aprovado. TXT/JSON gerados, palavras reconhecidas preservadas, intervalos verificados dentro da gravação. Não há anotação humana por palavra; não alegar precisão absoluta dos timestamps. Community-1 não foi executado: acesso autorizado pendente. Alternativa WeSpeaker reprovada (1/2/3 vozes → 3/7/8 grupos). Resultado técnico de execução não equivale a aprovação de diarização. Sem novos testes YouTube ou build. Evidências em checkpoints/v0.9.5-stage1/validation.json e RELEASE-0.9.5-STAGE1.md. Fingerprints de produção/Companion e EXE 0.9.4 preservados.

# Validação 0.9.4

229 testes locais: 228 aprovados/um skip; cinco casos visuais reexecutados após os ajustes finais. EXE real: 36 combinações de 4 idiomas × 3 janelas (1448x1000, 1100x800, 850x600) × 3 escalas Qt (100/150/200%), estados conhecidos/indeterminados/completo/falha/cancelamento, centro do anel e ausência de rolagem horizontal. A troca de idioma de um rótulo foi corrigida e a matriz final repetida.

Worker compilado: transcrição local real com TXT/SRT, cópia, navegação/idioma durante operação e original preservado; URL HTTP própria com cancelamento, um bloco preservado e retomada sem repeti-lo, exportação e limpeza de temporários. Seleção de arquivo e abertura de pasta exercidas por mocks das funções originais, sem alegar diálogo nativo/manual. Sem YouTube ou outros provedores públicos. QA: app/visual_check_094.py e tools/validate_v094_*.py. Evidências compactas em checkpoints/v0.9.4; aprovação visual e DPI físico/Windows 10 pendentes.

# Validação 0.9.3

Resultados atuais e pendências: RELEASE-0.9.3.md e checkpoints/v0.9.3/validation.json. Suíte local: 224 casos, 223 aprovados e um skip; seis casos específicos do instalador foram reexecutados depois da conferência de versão.

Reprodução do ciclo real: tools/validate_installer_093.py. Usa instalação QA isolada, atalhos/AppId próprios, snapshots seletivos dos registros do host e restauração em finally. Confere todos os arquivos instalados contra payload-manifest, execução sem Python externo no PATH, reparo, bloqueio de atualização com host ativo e remoção com preservação de dados/registros de outra instalação. Browsers usam perfis novos e mídia HTTP de loopback; não extrapolar para testes públicos.

O teste opcional integrado de início com app fechado protege apenas multi-downloads.json e downloads.sqlite3, exige ausência de outros processos Horizonte, recusa sobrescrever mudanças concorrentes e confere os hashes da restauração. Não repetir em uso normal do aplicativo. O Chrome exige ativação manual em perfil separado; não contornar esse requisito nem forçar políticas. Windows limpo e aprovação manual externa permanecem pendentes quando não executados.

# 0.9.2 — cores independentes de extração/transcrição

21 testes locais aprovados: sete novos em test_transcription_stage_colors.py, dez existentes em test_v081.py e quatro em test_copy_feedback_cursor.py. Eventos simulados de análise opcional, arquivo local, progresso conhecido/desconhecido, GPU/CPU, conclusão/exportação, falha, cancelamento, nova operação e encerramento inesperado. Comparação dos pixels reais das barras confirmou extração amarela, áudio concluído verde e transcrição azul. Cópia/foco/animação preservados. Sem rede pública, inferência, novo EXE ou instalador. Logs em data/transcription-colors-092.

# 0.9.2 — cópia junto ao cursor

Executados quatro testes de test_copy_feedback_cursor.py nas escalas Qt 1, 1.5 e 2 (12 execuções), e três testes existentes de test_visual_092.py (3 execuções), todos aprovados. Cópia por clique Qt com clipboard real isolado, falha de confirmação, quatro idiomas, timer de 1000 ms/fade de 700 ms, reinício durante fade, nova posição, foco preservado, transparência ao mouse, pixels do fundo verde e limites de áreas úteis/monitores com coordenadas negativas. Geometria multimonitor sintética e DPI emulado, sem alegar ensaio físico em vários monitores. Evidências: data/copy-feedback-092. Sem testes online, build ou inferência.

# Companion 0.9.1

202 casos: 201 aprovados/um skip. Depois 27 testes Companion aprovados. Fonte/EXE: HTTP próprio, análise/download/processamento/conclusão, FIFO/pausa/preferência, popup renderizado, encerramento/reabertura, arquivos verificados, shell de pasta/player, erro/cancelamento/retry e reinício. Cold start normal validado via host; dois estados originais restaurados por SHA-256. Brave completo e Edge Native/download local; Chrome e interação de toolbar estão delimitados em RELEASE-0.9.1.md. Nenhum teste YouTube/Vimeo/X ou inferência nova. Logs/evidências em data/companion-0.9.1.

## Vimeo r2 — 18/10/2026

Primeiro, suíte local 176 testes: 175 aprovados/um skip (21,732 s). Após teste adicional de playlist cancelada já verificada e ampliação do teste de download direto, os 26 casos focados test_vimeo*.py passaram; existem 177 casos, sem alegar nova execução integral de 177. Cobrem URL exata, preservação de acesso, análise, fila, download e transcrição, limpeza de erros e retomada. Logs em data/vimeo-r2/{unit.log,focused.log}.

Depois: uma análise pública fonte pelo botão real; após compilar, uma por cada botão do EXE real (Analisar link e Adicionar à fila sem catálogo prévio), todas com https://vimeo.com/826026805?fi=pl&fe=sh. Três análises totais, 22 formatos cada, até 1080p; primeira chamada nativa sempre https://vimeo.com/826026805, seguida do player público. Fila chegou à preparação do download e foi pausada antes de transferir. Não confundir com transferência completa nova. Sem cookies, outros vídeos/provedores ou inferência; nenhum novo download público. EXE passou runtime e sete grupos de regressão offline/menus, incluindo limpeza de erros e retomada indisponível sem itens. Reporta FileVersion 0.8.2.2; fingerprint e SHA-256 conferem. app/vimeo_flow_check.py/main.py incluem modo manual de QA limitado ao vídeo fornecido, com saída sanitizada, estado isolado e recusa de repetição do mesmo relatório. Resumo curto em checkpoints/v0.8.2-vimeo-r2/validation.json; não repetir os testes públicos por rotina.

## Executável corrigido — 18/10/2026

Novo EXE dist/HorizonteDownloader-0.8.2-vimeo-fix/HorizonteDownloader-0.8.2.exe. Fingerprint de código confere; EXE anterior preservado por SHA-256. Runtime real com PATH limitado ao Windows: yt-dlp 2026.08.19, EJS 0.8.0/scripts compatíveis, Node 24.19.0/probe offline. --layout-check com vimeo_regressions=true passou na fonte e no EXE: seis grupos de regressão sem rede (normalização, preservação de acesso/player/não listados/outros provedores, fallback/identidade, callbacks atrasados, prévia vazia após falha e falha de análise sem download), mais sete menus. Inspeção visual da captura do EXE confirmou ausência de dados antigos.

Integração com --playlist-only e workers do novo EXE: quatro workers sem sobreposição; download individual, playlist RSS com dois itens verificados e filtros durante transferência; três registros de histórico. Mídia HTTP própria, sem plataformas públicas. Helper tools/validate_v082_queue.py ganhou --report e --capture-dir para preservar os relatórios antigos. Dados novos em data/vimeo-fix-build e qa/0.8.2-vimeo-fix. Suíte de 172 casos anterior preservada (171 aprovados/um skip); não foi repetida, pois as funções de produção continuam iguais, com extensão apenas do modo de inspeção offline. Sem novos testes de plataforma pública, inferência ou instalação. Resumo checkpoints/v0.8.2-vimeo-fix/validation.json e BUILD-0.8.2-vimeo-fix.md.

## URLs Vimeo — 18/10/2026

Suíte completa local: 172 testes, 171 aprovados/um skip (22,972 s), data/vimeo-url-normalization/unit.log. Onze novos testes em test_vimeo_urls.py cobrem fi/fe, parâmetros desconhecidos, hashes, tokens, bytes da query, player/não listados/outras plataformas, identidade do catálogo, fila e transcrição. Treze regressões Vimeo existentes também aprovadas. TEMP/TMP isolados em data/test-temp após falha de limpeza do TEMP padrão do sandbox; sem alteração de segurança.

Uma rodada pública já concluída: URL simples e com fi=pl/fe=sh retornaram metadados e 22 formatos iguais; download do link com parâmetros via queued_download completou 13.197.689 bytes, MP4 360p AV1/AAC, FFprobe/decode integral aprovados. Não repetir por rotina. Helper manual tools/validate_vimeo_url_normalization.py exige --run-public-once e recusa relatório existente. Resumo checkpoints/v0.8.2-vimeo-url-normalization/validation.json; detalhes VIMEO-URL-NORMALIZATION-0.8.2.md. Sem novos testes públicos de outros provedores, inferência, EXE ou instalador.

## Correção Vimeo/prévia — 18/10/2026

Suíte local 159 testes: 158 aprovados, um skip (data/vimeo-082-diagnostic/unit.log). Após ajuste final dos indicadores vazios e dois casos adicionais de término de worker, dez casos de test_vimeo_preview.py aprovados (preview-final.log). Existem 161 casos; não houve execução integral de 161. Os 13 testes da política Vimeo passaram, incluindo preservação de parâmetros/headers, limite de tentativas, privacidade/DRM, falha de transferência e cancelamento.

Uma análise fonte e uma no EXE 0.8.2 existente: original falha no cliente web, player funciona até 1080p. Uma transferência fonte em 360p, 13.197.689 bytes, AV1/AAC, FFprobe/decode completos aprovados. Sem novos ensaios públicos de YouTube/X, cookies, inferência ou compilação. Não repetir consultas por rotina. Relatório VIMEO-PREVIEW-0.8.2.md; resumo checkpoints/v0.8.2-vimeo-preview/validation.json. Para repetir apenas regressões locais, usar `.venv/Scripts/python.exe -m unittest discover -s tests -p test_vimeo_preview.py -v` com ambiente Qt offscreen e dados temporários isolados.

## Validação atual — 0.8.2

151 casos na suíte completa: 150 aprovados, um ignorado. Oito novos casos cobrem gerenciamento seguro, persistência, FIFO versus exibição, prévia sem nova extração e seleção por mouse. Fonte e EXE passaram em 27 combinações de idioma/tamanho/escala cada: 1920×1080 e 1366×768 nos quatro idiomas, Qt 100/125/150%, mais 850×600 em três escalas. São 189 inspeções de menus por artefato. Limites: tela virtual/offscreen e emulação Qt; escalas nativas do Windows ainda pendentes.

Ferramentas atuais: tools/validate_v082_layout.py [--executable EXE], tools/validate_v082_queue.py --frozen EXE, tools/validate_v082_local_ui.py --frozen EXE, tools/validate_v082_transcription_url.py --frozen --executable EXE. Usar o EXE de dist/HorizonteDownloader-0.8.2; DOWNLOADER_DATA isolado e TEMP/TMP em data/test-temp. A matriz de layout desativa requisições de rede e usa metadados sintéticos/imagem local. A integração de fila usa somente mídia própria em 127.0.0.1.

Executados no EXE: 41 workers de fila sem sobreposição, 20 registros; individual/lotes/playlist/MP3/MKV, adição e remoção durante transferência, erro, cancelamento e pausa. Whisper real por arquivo local e HTTP local, TXT/SRT, preservação de original, cancelamento/retomada e limpeza temporária. Casos de segurança de remoção usam arquivos isolados e SQLite real; confirmam persistência e nenhuma exclusão de mídia. Não houve novo teste público no YouTube ou outros provedores.

Relatórios brutos em data/v082 e validation-v082-*.json; resumo versionado em checkpoints/v0.8.2/validation.json. RELEASE-0.8.2.md lista limites e artefatos. As evidências das versões abaixo permanecem históricas, sem serem apresentadas como novas execuções.

# Companion — integração portátil 0.9

191 testes locais: 190 aprovados/um skip, data/companion-0.9/integration-fix-unit-confirmed.log. Após ajuste final de foco, 14 testes Companion aprovados em integration-fix-focused-final.log. Brave real em perfil isolado, host e EXE compilados: inserção/ACK/persistência/contagem visível, abertura/preenchimento, aplicativo fechado/reabertura, repetição após reinício e segunda execução sem duplicar instância. Cinco registros de URLs fictícias na fila real, zero downloads; fixture antigo encerrado e seus 12 registros preservados. Sem novos testes públicos YouTube/Vimeo, cookies, modelos ou instalador. Detalhes curtos em COMPANION-INTEGRATION-FIX.md; evidências em data/companion-0.9/fixed-*.json. Popup foi exercitado por sua API de mensagens no Brave; não alegar teste manual de todos os botões/menus por mouse.

# Testes e evidências — 0.8.1 r2 (referências visuais)

Base técnica v0.8.1-candidate (3f4c7ca), íntegra antes da revisão. Suíte atual: **138 testes, 137 aprovados e um ignorado** por compatibilidade de CPython. Os testes e artefatos da primeira entrega permanecem no checkpoint anterior; não os confundir com novas execuções.

## Executado nesta revisão

- `python -m unittest discover -s tests -v`: regressão e três casos novos para filtros por identidade, contagem global/idiomas e percentuais de transcrição conhecidos/indeterminados.
- `tools/validate_v081_ui.py`: quatro idiomas, 1366x768/1100x800/850x480, escalas Qt 100/125/150%, cinco páginas, entrada/preferências/início da fila visíveis em notebook, seletores sem corte.
- `tools/validate_v081_queue_ui.py`: 36 combinações com itens concluído, aguardando e ativo; barra discreta, títulos externos preservados, navegação URL/local e ausência de rolagem horizontal.
- `tools/validate_v081_frozen_ui.py`: telas Baixar/Transcrever do novo executável comparadas por pixels com o código nos quatro idiomas, 100/150%. Baixar integralmente; Transcrever nos primeiros 800 pixels lógicos.
- `tools/validate_v081_queue.py --playlist-only --frozen EXE`: vídeo e playlist RSS próprios via 127.0.0.1, quatro workers sem sobreposição, três arquivos no histórico; troca de filtros durante transferência sem alterar o processo ativo.
- `tools/validate_v081_local_ui.py --frozen EXE`: arquivo local, análise/inferência reais, TXT/SRT, original preservado, idioma e navegação durante operação, cópia da prévia e despacho de abertura de pasta.
- `tools/validate_v081_transcription_url.py --frozen --executable EXE`: URL HTTP própria, inferência, cancelamento após bloco salvo, retomada sem repetir bloco, limpeza de temporários e TXT/SRT.
- `tools/check_distribution_v081.py`: pacote sem Python/FFmpeg externos no PATH, ferramentas incluídas, encode/probe/decode, destino persistido e 38 alvos de impersonação.
- Preservação: 2.111 recursos idênticos ao manifesto anterior, somente código/catálogos alterados, EXE anterior preservado por hash, motores/modelo de fila/armazenamento/ícone/dependências idênticos ao checkpoint-base. Recursos imutáveis usam links NTFS; traduções são cópias independentes.
- Instalador: EXE/catálogos extraídos e comparados por SHA-256, GUI extraída nos quatro idiomas em 100/150% com pixels correspondentes ao build final. Ciclo completo de instalação pendente.

## Reprodução

Usar `.venv/Scripts/python.exe`, dados isolados por DOWNLOADER_DATA, TEMP/TMP em data/test-temp, QT_QPA_PLATFORM=offscreen e QT_QPA_FONTDIR=C:/Windows/Fonts. Passar o EXE de dist/HorizonteDownloader-0.8.1-r2. Resultados desta revisão ficam em qa/0.8.1-r2 e validation-v081-r2-*. O bloqueio de sockets locais do sandbox exige execução autorizada dos testes HTTP, sem alterar configurações de segurança.

## Limites

Filtros são apenas apresentação; os testes conferem que nem a fila salva nem o agendamento são alterados. Os 41 workers da suíte extensa anterior não foram repetidos para essa revisão visual; sua evidência permanece em checkpoints/v0.8.1/validation.json. As dependências e motores permanecem idênticos.

Escalas são emulação Qt. Seleção de arquivo e despacho de pasta foram simulados; workers/inferência/mídia foram reais. Permanecem pendentes Windows limpo, ciclo completo de instalação/reinstalação/desinstalação, provedores públicos, reprodução audiovisual manual, transcrição de várias horas e WER formal. Mantida a limitação documentada do extrator genérico para a página HTML5 com vários vídeos. Pacote sem assinatura e fontes correspondentes FFmpeg/Qt para redistribuição pública ainda pendentes.

As duas referências agora recebidas estão em references/0.8.1; o texto de rodapé dentro do mockup não é uma instrução para o aplicativo. Ícones existentes preservados. Não promover a candidata a aprovada pelo usuário automaticamente.

## Diagnóstico YouTube — candidata de teste

Suíte completa executada com temporários isolados: 142 casos, 141 aprovados e um ignorado. Depois foi adicionado um teste que rejeita queue_complete com itens falhos: os cinco testes focados de test_youtube_access.py passaram; 143 testes existentes, sem alegar nova execução integral. Reprodução: `.venv/Scripts/python.exe -m unittest discover -s tests -p test_youtube_access.py -q`.

Executável testado: dist/HorizonteDownloader-0.8.1-youtube-test/HorizonteDownloader-0.8.1.exe. Nova execução de validate_v081_queue.py --playlist-only com quatro workers / três registros; validate_v081_local_ui.py com inferência real e original preservado; validate_v081_transcription_url.py com inferência real/cancelamento/retomada; extração MP3 de HLS próprio com codecs declarados e verificação FFmpeg. A tentativa de áudio no HLS direto sem declaração de codecs foi rejeitada pelo seletor existente, sem mudança de código para esse caso. Interface fonte/EXE corresponde por pixels nos quatro idiomas a 100% (Baixar integral, Transcrever topo de 800 pixels lógicos).

`tools/validate_youtube.py --executable EXE` executou os fluxos públicos sem credenciais e com logs redigidos. Vídeo individual, dois links públicos via worker da fila, áudio e transcrição URL bloqueados por confirmação de acesso. A amostra privada adicional foi corretamente distinta. Playlist pública de teste listada, mas transferência com zero itens verificados e um erro: código de processo zero não é aprovação. O relatório foi conferido contra o manifesto persistido, e o helper passou a validar verified/failed. Baseline r2 e 0.7 têm o mesmo bloqueio. Não declarar acesso YouTube restaurado; não extrapolar testes de HTTP local para YouTube/outros provedores.

Evidências em data/youtube-diagnostic, resumo em YOUTUBE-DIAGNOSTIC-0.8.1.md e checkpoint desta candidata. O empacotador executa diagnóstico offline do artefato antes de compilar. Sem nova execução do ciclo de instalação/desinstalação nem extração integral do instalador nesta revisão.


# Correção 0.9.12.2 — revisão de áudio

MCI 304 comprovado em caminho longo real, WAV íntegro; WaveDevice usa waveOut com PCM via Python Unicode, buffers limitados e relógio nativo. UI/FFmpeg/atempo/motores intactos. Fonte e EXE `dist/HorizonteDownloader-0.9.12.2-final` aprovados; 86/88 regressões, duas falhas visuais iguais à base. Sem ASR novo; 0.9.12 preservada. Ver RELEASE-0.9.12.2.md e checkpoints/v0.9.12.2/validation.json. Nova candidata com estado próprio e snapshot do histórico; host QA próprio não registrado. Companion atual continua na candidata anterior; ativação separada fora deste escopo. Validação humana pendente.


## Consolidação 0.9.12.4 — 23/10/2026

0.9.12.4: tools/test_advanced_runtime_09124.py (3 testes); tools/validate_consolidated_09124.py; tools/validate_review_save_09124.py; tools/audit_consolidated_09124.py. Evidências finais dist/HorizonteDownloader-0.9.12.4/validation/consolidated.json e checkpoints/v0.9.12.4/validation.json. GPU/CPU avançado e simples, 2 locutores/77 palavras alinhadas, waveOut longo Unicode 9 combinações, revisão/save/reopen/export, 4 formatos reais, Brave nativo/cold start/oculto/concorrência. Falha inicial NLTK corrigida no pacote; dois erros de suposição dos harnesses corrigidos, sem mudança no produto. Downloads públicos e instalação limpa não testados.


## Instalador 1.0.0 RC4 — 23/10/2026

Pedido autoriza a RC sobre 0.9.12.4. Entrega somente V1.0-Distribuicao/RC4, numerica 1.0.0.4; tentativas RC1/2/3 preservadas. Ver RELEASE-1.0.0-RC4.md e checkpoints/v1.0.0-rc4. Setup instalado/testado/desinstalado; quatro formatos, ASR GPU/CPU, locutores/alinhamento, concorrencia oculta e URLs publicas autorizadas passaram. WaveOut instalado passou 18 casos apos reconexao das saidas. Native Messaging habitual preservado; popup/registro limpo/GUI interativa/Windows sem NVIDIA e licencas/fontes correspondentes pendentes. NAO redistribuir nem oficializar sem resolver as pendencias e validar com o proprietario. Nao mover tags anteriores.


## RC5 — reparo Native Messaging, 24/10/2026

Base v1.0.0-rc4 preservada. Nova 1.0.0 RC5 / numerica 1.0.0.5 em V1.0-Distribuicao/RC5, instalada por Setup em LocalAppData/Programs/Horizonte Downloader 1.0 RC5. Reparador valida registros, salva backup antes de escrever, protege outros proprietarios validos e QA, recria manifesto absoluto/ID autorizado. Dez testes unitarios, Setup/reinstalacao com producao ausente, manifesto corrompido, host/IPC real aberto/oculto/cold, download e transcricao reais passaram, incluindo processo iniciado pelo Shell sem pacote Codex. Popup Brave e reinicio Windows continuam PENDENTES de validacao manual. Somente o autostart RC4 foi desativado com autorizacao e backup. Motores/player/assets identicos por hash. Ver RELEASE-1.0.0-RC5.md e checkpoints/v1.0.0-rc5. Nao reutilizar RC5 nem oficializar/publicar/distribuir sem nova validacao e resolver pendencias de licencas.


## RC6 — resolução do Companion, 27/10/2026

Candidata 1.0.0.6 sobre v1.0.0-rc5. Resolução Melhor/2160/1440/1080/720/480/360 na mesma linha do formato; altura máxima segue o seletor existente do motor, nula para áudio. RC5 e host ativo preservados. Ver RELEASE-1.0.0-RC6.md e checkpoints/v1.0.0-rc6/validation.json para cobertura real, caminhos e pendências. Não substituir somente a extensão RC5: aplicativo, host e Companion RC6 devem trabalhar juntos. Não oficializar ou publicar.


## macOS RC6 — 27/10/2026

Fonte exclusiva RC6 c055597; branch macos/rc6-port; checkpoint original macos-rc6-original-20261027. Primeira execucao fonte ARM64 e quatro formatos locais passaram. Sem build/.app/.dmg, IA ou Companion externo validados. Ver docs/MACOS_PORTING_PROGRESS.md para ambiente, alteracoes, resultados e falhas historicas reproduzidas na base. Nenhuma mudanca de numeracao oficial.


## macOS RC6 r2 — 27/10/2026

Companion real Brave/host Qt, ASR simples e avançado CPU com modelos por hash e áudio CoreAudio testados. Regressão local de quatro formatos passou. Sem .app/.dmg ou mudança de identificação RC6. Política de snapshot/restauração/rotação em docs/BACKUP_POLICY.md; evidências e limitações em docs/MACOS_PORTING_PROGRESS.md.


## macOS RC6 r3 — 27/10/2026

MLX Turbo FP16 integrado ao ASR simples em runtime separado; CPU/Windows CUDA e avançado CPU preservados. Modos e campos macOS/traduções corrigidos. Benchmarks reais e limitações em docs/APPLE_SILICON_BENCHMARK.md; regressão e backup em docs/MACOS_PORTING_PROGRESS.md. Sem .app/.dmg e sem mudança da versão oficial RC6.


## macOS RC6 r4 — 28/10/2026

Captura real Brave corrigida; página, rascunho manual e histórico separados. Companion macOS solicita Automático. Popup/host/download/transcrição MLX reais, reinício Brave, avançado CPU e 31 testes passaram. Falha preexistente de comparação de caminhos temporários reproduzida na r3 e reteste canônico aprovado. Ver docs/COMPANION_TABS_MACOS_R4.md e logs/RC6_R4_FINAL_VALIDATION.json. Sem mudanças em motores, pesos, permissões, identidade ou protocolo.


## Horizon Downloader macOS v1.0 — 28/10/2026

Bundle independente ARM64, runtime CPython e motores separados incluídos, FFmpeg avançado LGPL conforme escolha explícita do proprietário. Correções de SDL3, OpenSSL, spawn e reabertura Finder/Dock. Instalação /Applications e Companion real Brave validados; mínimo macOS27.0.1, M5 Pro/24GB testado. Guias, receita, evidências e limites em docs/MACOS_V1_BUILD.md e docs/distribution-v1.0. Entrega em releases/Horizon-Downloader-macOS-v1.0; tag somente após verificação dos pacotes. Original RC6 e rotativo r4 preservados.


## Organização do ambiente macOS — 31/10/2026

Produto instalado continua v1.0.0/macOS-v1.0.0, sem mudanças no downloader, interface, motores, pesos ou identidade. Quatro cópias idênticas removidas após aprovação explícita: 29,57 GB somados nas pastas, 7,44 GB de aumento de espaço disponível medido imediatamente (APFS compartilhado). DMG/ZIP, instalação, recursos e backups preservados. Checkpoint leve de fonte/Git restaurado antes das mudanças, sem duplicar dependências.

Gerenciador em tools/macos/manage_environment.py com diagnosticar, preparar-atualizacao e aprovar-atualizacao; promoção por padrão é apenas plano, execução depende de autorização explícita/token e testes vinculados ao bundle/commit. Uma candidata, recursos compatíveis compartilhados, clone APFS independente e rollback preservado; sem exclusão permanente automática. Receitas eliminam cópias expandidas persistentes de distribuição/staging/validação. Legacy backup create/finalize desativados conforme nova política.

Validação real da instalação: inicialização, download próprio MP4, CPU, MLX, host Companion e dados preservados; logs/ENVIRONMENT_RUNTIME_VALIDATION_20261031.json. Recuperação: DMG montado, ZIP lido em fluxo, arquivos/modos/links e diagnóstico da recuperação aprovados; logs/ENVIRONMENT_RECOVERY_VALIDATION_20261031.json. Fluxo de promoção/rollback ensaiado em aplicações fictícias, não promovido na instalação real. Código próprio compilado em diretório temporário e comparado ao bundle; não foi gerado um novo aplicativo completo nem repetida uma compilação nativa integral. Detalhes em docs/MACOS_ENVIRONMENT_POLICY.md, paridade em docs/MACOS_WINDOWS_PARITY.md.


## macOS v1.0.1-r2 — 31/10/2026, experimental

Candidata source-only sobre macos-v1.0.1-r1-experimental. Fonte em candidates/macos-v1-0-1-r2/source, sem nova build ou pacotes. Ver docs/MACOS_V1_0_1_R2.md para os 140 testes, fluxos reais, limites e inicialização por ambiente compartilhado. Instalação v1.0, app/checkpoint r1 e backups preservados; Windows/Whisper/Companion não alterados. Aprovação humana e qualquer promoção continuam pendentes.

## Motor editorial isolado — 01/11/2026
Branch feature/ai-cuts-engine; módulo independente ai_cuts, sem integração ao produto ou build. Reutiliza exclusivamente runtime/modelos shared/ai-cuts. Contrato Claude e validação em docs/ai-cuts/CLAUDE_INTEGRATION.md e VALIDATION.md. R4 e app instalado preservados; não promover esta branch como versão do aplicativo.


## Editorial engine research - 2026-11-01
Isolated branch experiment/ai-cuts-editorial-review. Original ai_cuts unchanged; ai_cuts_experiment v2 remains experimental. No Horizon UI/download/Whisper/build changes. Research, 16 regression tests, local Qwen comparisons, memory/cancellation evidence and decision: docs/editorial-research/RELATORIO_FINAL.md. No promotion; human editorial validation and full natural interview remain pending.
