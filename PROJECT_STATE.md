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

# 0.9.12 — base aprovada restaurada e cores de status

Base efetiva v0.9.10.4-candidate (app 0.9.10.3 + Companion 0.9.10.4); redesign 0.9.11 revertido, código posterior preservado em v0.9.12-prechange e arquivos sem referência. Oito arquivos de produto diferem da base: três cores/paleta e cinco identificações de versão. 427 pass + 1 skip; 72 layouts, dez cores, popup Brave nativo e IPC aberto/oculto reais aprovados. Uma compilação, host compatível reutilizado, QA exclusivo .qa0912; registros anteriores iguais. Capturas de estados são fixtures explícitas, sem novos downloads públicos/IA. Pacotes 0.9.11 já ausentes no inventário: causa desconhecida, hashes históricos mantidos; recursos aprovados 0.9.10.3 verificados usados. Entrega dist/HorizonteDownloader-0.9.12, tag v0.9.12-candidate. Ver RELEASE-0.9.12.md. Validação humana pendente; não iniciar V1.0.

# 0.9.11 — candidata final de Baixar

Entrega correta: dist/HorizonteDownloader-0.9.11-final; a pasta sem -final é validação preservada. Padrões globais no Store, entrada única Enter/Ctrl+Enter, três áreas adaptativas, detalhes e edição segura antes de iniciar; seleção parcial de playlist e divisores preservados. 435 testes aprovados e 1 skip existente; 27 cenários Qt na fonte/EXE, downloads e concorrência ASR reais na validação, host/resultado/playlist reais no EXE final com workers idênticos. Duas compilações de código justificadas pela auditoria da playlist; zero host/instalador/modelos novos. Companion 0.9.10.4 intacto, namespace QA .qa0911 exclusivo, registros e versões anteriores preservados. Fila final limpa e registros de teste arquivados sem excluir resultados. Fonte final dbf89a6; entrega v0.9.11-candidate. Ver RELEASE-0.9.11.md. Sem aprovação humana; extração pública/Chrome/Edge/gestos físicos não revalidados. Não iniciar outro escopo sem novo pedido.

# 0.9.11 — redesign de Baixar em validação

Base v0.9.10.4-candidate preservada em v0.9.11-prechange. Três áreas redimensionáveis, padrões globais no Store e entrada única; ajustes individuais independentes, análise opcional, limite de resolução pelo seletor existente, fila FIFO e motores preservados. Fonte passou 27 checks novos, 428 regressões com retestes nativos e downloads locais reais. Uma compilação de código prevista; reutilizar host compatível existente, namespace QA exclusivo .qa0911, extensão 0.9.10.4 sem alteração de produto. Não registrar produção/hosts anteriores. Ver checkpoints/v0.9.11 ao concluir.

# 0.9.10.4 — Companion: seletor de formatos

Extensão apenas em dist/HorizonteCompanion-0.9.10.4/extension; app/host continuam 0.9.10.3, sem recompilação ou registro. Rótulo implícito reabria o menu depois de pointerdown externo; substituído por contêiner neutro, seta SVG direcional e alinhamento flex. Quatro arquivos de produto alterados. Brave nativo e testes acima/abaixo, foco, teclado, navegação e 23 contratos passaram. Versão anterior preservada por hashes; host QA .qa091003 e ID intactos. Tag v0.9.10.4-candidate; ver RELEASE-0.9.10.4.md. Clique físico/Edge/Chrome não revalidados. Aguardar validação humana; não iniciar novo trabalho no Companion nem a próxima etapa sem pedido.

# 0.9.10.3 — candidata final corretiva

Entrega: dist/HorizonteDownloader-0.9.10.3-final; host exclusivo .qa091003, anteriores preservados. Não entregar a compilação de validação na pasta sem -final. Um clique por locutor com âncora de leitura; seleção automática de áudio original sem remover alternativas manuais; idioma com VAD/Whisper em múltiplas regiões; Companion compacto e dropdown vetorial. Fonte final 87d525f; tag de entrega v0.9.10.3-candidate. Duas compilações do app justificadas por regressão manual encontrada na auditoria; uma do host. Não reutilizar a versão, duplicar modelos/envs ou alterar hosts anteriores. 428 casos: 426 pass, 1 skip, 1 falha histórica do anel. Native Brave/Edge, formatos e revisão finais passaram; ASR/concorrência reais da validação reutilizados com workers inalterados. Fila final limpa; testes arquivados, exportações preservadas. Chrome/gestos físicos/extração pública do vídeo específico pendentes. O inventário atual encontra 47 referências portáteis antigas ausentes, ante seis no relatório anterior; causa/momento não estabelecidos. Os hashes esperados continuam no checkpoint. Ler RELEASE-0.9.10.3.md; sem aprovação humana.

Auditoria 0.9.10.2: candidata e 0.9.10.1 verificadas; seis referências portáteis antigas 0.9.8.5/0.9.9 ausentes, sem causa estabelecida. Não remover seus hashes esperados. Tag final v0.9.10.2-audited-candidate; ver RELEASE-0.9.10.2.md.

# 0.9.10.2 — candidata de teste concluída

Companion contextual: navegação fixa no topo, fonte manual persistida, MP4/MKV/MP3/M4A por tarefa e Mix limitado 10/20/50/100. Percurso compilado Brave, formatos reais, Mixes controlados e concorrência passaram. Popups nativos Brave/Edge validados; Chrome/gestos físicos/extração pública nova pendentes. Suíte 414: 412 pass, 1 skip, 1 teste antigo do anel falha também no baseline. Uma compilação app/host, .qa091002 próprio, anteriores preservados. Fila limpa, testes arquivados. Ler RELEASE-0.9.10.2.md; sem aprovação humana.

# 0.9.10.1 — candidata de teste concluída

Telas Baixar/Transcrever isoladas e largura intrínseca de 380 CSS px restaurada. Popup nativo Brave medido 380×530 sem rolagem; aberto por API. 45 Python, 20 JS, 24 layouts e integração real compilada com concorrência, falhas isoladas, clipboard e resultados passaram. Uma compilação app/host; .qa091001 próprio, versões/hosts anteriores preservados. Testes arquivados, fila limpa. Ler RELEASE-0.9.10.1.md; clique físico/Chrome/Edge/extração pública nova pendentes. Sem aprovação humana.

# 0.9.10 — candidata QA com transcrição no Companion

Baixar/Transcrever, opções compactas e duas atividades com IDs/recibos/progresso independentes. Fila FIFO original e um worker de transcrição existente por vez, incluindo tarefas manuais. Concorrência real nas duas ordens, falhas isoladas, janela oculta, fechamento/reabertura, três modos avançados, projetos e clipboard de 280.664 caracteres validados. Brave/Edge reais por documento popup em aba; Chrome/gesto físico/extração pública nova pendentes. Uma compilação do app e host; JS externo atualizado sem recompilar os binários. Produção, .qa, .qa0992 e 49 artefatos preservados; novo host .qa0910. Fila entregue limpa e testes arquivados sem exclusões. Limitada retomada de recibo após interrupção manual; consultar RELEASE-0.9.10.md e checkpoints/v0.9.10. Tag final v0.9.10-candidate; não é aprovação humana.

# 0.9.9.2 — candidata corretiva do Companion

Base 3a5a7a2 preservada em v0.9.9.2-prechange. Campo editável, seleção vídeo/playlist/Mix e layout compacto corrigidos. Python 46, JS 17, eventos simulados 7, layouts 20 e oito verificações de processo passaram. Brave/Edge usaram input/botões reais, com download, erro/recuperação, retry e playlist RSS concluída. Uma tentativa pública falhou na análise genérica; causa não estabelecida, sem repetição. Chrome/clique físico pendentes. Não aprovada. .qa0992 preserva produção e .qa anterior; nenhum motor/modelo alterado. Consulte relatório e checkpoints/v0.9.9.2.

# 0.9.9.1 — integração QA corrigida

Candidata incremental, não aprovada. Empacotamento QA escolhe o host .qa e o assistente valida coerência antes de registrar. Registro de produção preservado byte a byte. 45 testes unitários, 8 verificações de ciclo de vida e comandos reais da extensão em Brave/Edge passaram; 12 downloads locais conferidos por hash. Clique físico/activeTab no Brave pessoal e Chrome pendentes. Sem instalador novo. Evidências e instruções completas em RELEASE-0.9.9.1.md e checkpoints/v0.9.9.1.

# 0.9.9 — bandeja e integração Companion

Base v0.9.8.5-candidate preservada. Etapas A–D validadas na fonte: tray/ocultar/encerrar, fila e workers reais ocultos, persistência/reinício, instância única e Open distinto de Enqueue. Fonte com quatro downloads HTTP locais concluídos e histórico real; suíte 377 casos/376 aprovados/1 skip e três testes específicos de cold start. Etapa E/F: candidatos compilados e instalação QA com namespace .qa e perfis de navegador separados para validar o percurso nativo completo sem alterar dados/registro de produção. Detalhes finais em RELEASE-0.9.9.md.

# 0.9.8.5 — candidata de teste

Entrega técnica concluída: suíte 364 casos (363 aprovados, 1 skip), 87 regressões de revisão e 10 casos específicos finais aprovados; fonte e EXE com as três velocidades reais passaram. Checkpoint v0.9.8.5-candidate; uma compilação, 0.9.8.4 preservada. Aguarda avaliação humana.

Atualização pontual do player sobre 37e4bb7 / v0.9.8.4-final. Menu de velocidades 1×/1,5×/2× no lugar de Parar; controles de contexto com fonte/altura iguais ao principal. Reprodução MCI sobre variantes FFmpeg atempo com pitch preservado; posição nativa convertida para tempos originais. Sem inferência nova, dependências novas, modelos duplicados, Companion ou mudanças de motores. Capturas reais antes de build, relatório RELEASE-0.9.8.5.md e evidências data/review-0985. Execução em segundo plano/Companion 0.9.9 ainda fora do escopo.

# 0.9.8.4 — candidata de teste

Entrega técnica 0.9.8.4 concluída em uma compilação incremental, fonte e EXE aprovados. 355 casos (354 aprovados, 1 ignorado); capturas reais apresentadas antes da compilação. Checkpoint v0.9.8.4-final. Aguarda avaliação visual/perceptiva do usuário. Nenhuma nova funcionalidade iniciada.

Base funcional 8170e07 / v0.9.8.3-final preservada. Ajuste pontual de apresentação: timecode próprio acima do locutor, indefinido neutro sem candidatos na UI, sobreposição original preservada. Painel direito compacto e neutro, sem Timecode completo/Selecionar fala/Manter indefinido. Clique no timecode central ainda seleciona e reproduz o intervalo completo. Atribuição explícita só na revisão de indefinidos, mantendo IDs, texto, timestamps e metadados, salvar/reabrir/exportar/desfazer. Player e switches aprovados não modificados. Testes locais sobre resultados existentes; sem novos modelos, dependências, inferência, instalador ou Companion. Evidências em data/review-0984 e RELEASE-0.9.8.4.md.

Checkpoint final `v0.9.8.3-final`, com mesma candidata compilada. Treze referências históricas da 0.9.5 (duas candidatas) e 0.9.6 já ausentes foram registradas como indisponíveis, preservando hashes e tags; nenhuma exclusão/reconstrução ou alteração do binário.

# 0.9.8.3 — polimento de revisão

Validação final: 346 casos (345 aprovados/um skip), 69 regressões finais; EXE real com os quatro flags QA de revisão e cinco fluxos de inferência local, retomada, download e falha controlada aprovados. Uma compilação incremental, sem instalador. Candidata dist/HorizonteDownloader-0.9.8.3; pendente aprovação humana.

Base v0.9.8.2-candidate preservada, branch fix/0.9.8.3. Switches, barra clicável/arrastável com áudio real, Pause vetorial, timing compacto, timecode à direita e atribuição manual confirmada sobre revisões existentes. Sem migração de dados ou mudanças de IA/Companion. Capturas reais antes da compilação em data/review-0983/prebuild-final; validação detalhada e candidata em RELEASE-0.9.8.3.md.

# 0.9.8.2 — busca e nomes inline

Validação final: 335 testes (334 aprovados/um skip), EXE real e 11 contratos dos módulos compilados aprovados. Uma compilação, nenhum instalador; pendências e limitação do diagnóstico embutido documentadas no relatório.

Atualização incremental sobre v0.9.8.1-checkpoint, branch fix/0.9.8.2. Busca com contador, destaques, anterior/próxima/Enter/Shift+Enter sem mudar a seleção de revisão. Renomeação inline, grade adaptativa 1–4 e lista rolável sem limite de detecção. Tempo estimado e ícones vetoriais de retorno. Candidata exclusiva dist/HorizonteDownloader-0.9.8.2; detalhes e limites em RELEASE-0.9.8.2.md. Versões anteriores e ambientes/modelos preservados.

# 0.9.8.1 — acabamento e edição integral

Candidata incremental sobre 7b77b90. Ver RELEASE-0.9.8.1.md e checkpoints/v0.9.8.1. Edição integral de timecode por IDs internos, opções manuais 0..4 sem cortar resultados automáticos, controles reorganizados e anel maior, numa única compilação de código. Base/artefatos 0.9.8 preservados; não alterar motores ou modelos, Companion ou histórico.

# 0.9.8 — estabilização visual e alinhamento parcial

Base 77236ff preservada por v0.9.7-candidate e v0.9.8-prechange. Trabalho incremental em update/0.9.8; capturas antes/depois em data/review-098, apresentadas ao usuário antes da compilação final. Consultar RELEASE-0.9.8.md e checkpoints/v0.9.8/validation.json para estado técnico, testes e limites reais. Não confundir revisão técnica das capturas com aprovação humana. Modelos/ambientes e versões anteriores preservados; Companion, downloads e histórico sem mudança de implementação.

# 0.9.7 — candidata de UX/UI de Transcrever

Diretório exclusivo dist/HorizonteDownloader-0.9.7; base 2d8262c preservada. Tela existente adaptada, texto prioritário, revisão sem waveform estático duplicado, abas compactas que reutilizam os mesmos widgets/estado, nomes completos e ações próximas. Áudio nativo/offsets e dados originais mantidos; seleção sem precisão requer escolha explícita do timecode completo. Ler RELEASE-0.9.7.md. Nenhum motor, modelo, extrator, Companion, registro ou instalador atualizado. Candidata usa ambientes existentes nesta máquina e dados isolados.

# 0.9.6 — estabilização da revisão e política sequencial

Base dcc88e6 / v0.9.5-transcription-review-candidate preservada; branch fix/0.9.6-review-sync. Entrega nova exclusiva dist/HorizonteDownloader-0.9.6/HorizonteDownloader-0.9.6.exe. Ler RELEASE-0.9.6.md. Contexto desligado por padrão; seleção por posições UTF-16 e tempos por palavra somente quando confiáveis; correções em camada separada e waveform por amplitude real. Modelos/ambientes e protocolos/IDs preservados. Sem instalador, execução em segundo plano ou atualização automática. Candidata isolada, não substitui a instalação/registro do Companion. Política permanente em AGENTS.md e RELEASE_VERSIONS.md.

# 0.9.5 — nova interface e revisão funcional

Base da correção yt-dlp bea8c49 preservada. Nova candidata em dist/HorizonteDownloader-0.9.5-transcription-review, três áreas com reorganização responsiva; texto único, seleção por ID/posição UTF-16, edição/desfazer/exportação sem repetir ML e player local com relógio real Windows. Arquivos originais/tempos/palavras preservados. Modo simples continua sem recursos ML extras, mas pode revisar seus segmentos existentes. URL simples retém áudio temporário próprio; o modo avançado continua na configuração já validada. Prévia de vídeo por quadros e áudio interno, sem QtMultimedia novo. Relatório e evidências em RELEASE-0.9.5-TRANSCRIPTION-REVIEW.md / checkpoints/v0.9.5-transcription-review. Sem instalador/registro/alteração Companion.

# 0.9.5 — regressão yt-dlp corrigida

A candidata inicial da integração chamava extract_audio no Python experimental, sem yt_dlp. Corrigido encaminhando somente essa etapa ao Python original .venv; o modo simples compilado já continha a dependência. Corrigidos os estados de progresso, preservando valores reais e erro técnico nos detalhes. Fonte e EXE passaram nos quatro fluxos URL/local simples/avançado, download normal e falha controlada. Nenhum teste público no YouTube, pacote instalado, mudança de modelo, Companion ou instalador. Consulte RELEASE-0.9.5-URL-FIX.md e checkpoints/v0.9.5-url-fix.

# 0.9.5 — etapa 2: integração na aba Transcrever

Base aprovada da prova de conceito: 6194bc8 / v0.9.5-community1-poc-candidate. Integração incremental na branch feature/0.9.5-advanced-transcription. RELEASE-0.9.5-STAGE2.md e checkpoints/v0.9.5-stage2/validation.json descrevem testes reais, limites e arquivos. Opções de locutores/timecodes, trecho com offset absoluto, participantes e revisão sem ML, cópia e exportação estruturada. Simples permanece sem alinhamento/diarização. 0.9.4 e setup existente 0.9.3 preservados; nunca houve setup 0.9.4. Nenhuma alteração no Companion ou nas dependências estáveis. Candidata usa runtime/modelos locais existentes por configuração explícita e estado próprio; não mover apenas o EXE para outro computador. Inferência avançada offline; cache de autenticação não é consultado. Seções abaixo são histórico e não revogam a autorização da etapa 2.

# 0.9.5 — prova de conceito Community-1 funcional

Acesso autorizado confirmado; modelo oficial baixado, hashes registrados, sem alterações de dependências. Seis testes sintéticos Community-1 em GPU/CPU e cinco minutos de podcast natural autorizados executados. Contagens 1/2/3 corretas nas amostras sintéticas; sobreposição exige revisão e teve um erro por frase. Podcast 05:00–10:00: dois locutores estimados, 130 segmentos, 789 palavras e 17 segmentos ambíguos/sobrepostos. TXT/JSON com tempos do episódio em data/diarization-095/runs/podcast-pedro-paulo-gpu. Ver RELEASE-0.9.5-COMMUNITY1.md. Critério técnico demonstrado; precisão natural não validada por anotação humana. App/EXE continuam 0.9.4; nenhum build ou UI nova. Corrigido contador NumPy apenas no experimento. Histórico/checkpoints iniciais preservados.

# 0.9.5 — etapa técnica isolada, validação parcial

Branch experiment/0.9.5-diarization sobre 66c0d5d. Nenhum arquivo de produção alterado; app e EXE continuam 0.9.4. Protótipo real reutiliza app.transcription.execute, alinha palavras em português com WhisperX e exporta TXT/JSON. Ambiente Python/PyTorch separado, modelo Turbo original reutilizado. Community-1 não executado por falta de cópia autorizada/aceite Hugging Face; alternativa WeSpeaker executada e reprovada por excesso de grupos. Critério de sucesso de diarização ainda pendente. Consulte RELEASE-0.9.5-STAGE1.md e checkpoints/v0.9.5-stage1/validation.json. Não gerar instalador ou integrar UI antes da validação restante. Dados reais de teste local em data/diarization-095, fora do Git.

# 0.9.4 — interface para aprovação

Base 0.9.3 preservada. Nova organização em duas colunas na aba Transcrever (vertical abaixo de 1030 px de viewport), anel amarelo com percentual do worker, estados independentes, texto prioritário, Cancelar vermelho, um Abrir pasta e detalhes discretos. Histórico: limpar na linha informativa e ícone circular próprio de redownload. Baixar: somente botão redundante de histórico removido. Modelos/motores/protocolo/Companion e dados persistidos inalterados. Testes e limites em RELEASE-0.9.4.md; aprovação do usuário pendente.

# 0.9.3 — candidata de instalação

Base final 0.9.2: cc39491 / v0.9.2-source-checkpoint. A atualização inclui ambas as últimas correções visuais e preserva seus arquivos por hash. Leia RELEASE-0.9.3.md para o estado real da entrega. Não confundir candidata tecnicamente testada nesta máquina com aprovação em outro computador ou liberação da auditoria de fontes correspondentes.

Instalação normal: LocalAppData/Programs/Horizonte Downloader. Dados existentes continuam em LocalAppData/Horizonte Downloader 0.9, sem migração. A remoção não apaga dados nem mídia e só remove registros do host ainda pertencentes à instalação. Não há encerramento automático de processos, instalação forçada de extensão ou mudança de política do navegador.

# 0.9.2 — barras de Transcrever por etapa (somente código)

Análise azul-claro, extração/preparação amarela, transcrição azul, etapa confirmada concluída verde, erro vermelho e cancelamento cinza-escuro. As duas barras são independentes; progresso de bytes a 100% não é confundido com conclusão verificada da etapa e transcrição a 100% só fica verde após complete. Percentuais conhecidos e desconhecidos preservados; Analisar continua opcional e não inicia transcrição. Copiado!, backend, layout, versão e Companion inalterados. 21 testes focados aprovados. Checkpoint: checkpoints/v0.9.2/transcription-stage-colors.json. Sem recompilação; o EXE anterior não incorpora estas mudanças.

# 0.9.2 — feedback de cópia junto ao cursor (somente código)

Base entregue preservada no commit 32bbbda; ajuste isolado em fix/0.9.2-copy-feedback-cursor. Tooltip único, sem foco/input, centralizado acima do clique global e limitado à área útil do monitor. Fonte e espaçamento menores; 1 s sólido + 700 ms fade. Cliques seguintes reposicionam/reiniciam. Sete testes focados, quinze execuções (quatro em três escalas Qt e três regressões existentes), sem rede pública. Consulte checkpoints/v0.9.2/copy-feedback-cursor.json. EXE existente preservado, não recompilado; escopo 0.9.3 não iniciado.

# Candidata 0.9.1 — Companion

Sobre 61ed832, portátil/host/extensão 0.9.1; sem instalador. Auto-start configurável, progresso real e ações de mídia verificadas. Leia RELEASE-0.9.1.md; Chrome e interação nativa indicados como pendentes até validação. Mantido armazenamento 0.9. Teste de abertura normal autorizado restaurou os dois arquivos originais por SHA-256.

## Vimeo r2 — 18/10/2026

EXE novo: dist/HorizonteDownloader-0.8.2-vimeo-r2/HorizonteDownloader-0.8.2.exe, FileVersion 0.8.2.2, SHA-256 0e5308083962c6e1bfad40c7cc33d3680d621716fc183f74bf2a9cb7b1c91c54. Branch fix/0.8.2-vimeo-r2, checkpoint v0.8.2-vimeo-r2-candidate. EXE aberto pelo usuário foi identificado como a candidata anterior ce9a6c0c, contendo a normalização; a falha terminal informada não foi reproduzida com a URL exata. Nova candidata aprovada em análise pública fonte e nos dois botões reais do EXE: Analisar link e Adicionar à fila sem análise prévia, ambos retornando 22 formatos até 1080p. Destinos nativos observados: URL simples e player público, sem fi/fe. Fila preparada; pausa antes da transferência para evitar download repetido. Corrigidos erro antigo na área principal após limpeza/nova operação e Retomar playlist sem itens retomáveis. Dados e resultados curtos em checkpoints/v0.8.2-vimeo-r2/validation.json. Sem dependências/JWT/layout/instalador novos. Candidatas anteriores preservadas; teste do usuário pendente.

## Executável corrigido — 18/10/2026

Usuário autorizou recompilar. Novo EXE 0.8.2 em dist/HorizonteDownloader-0.8.2-vimeo-fix/HorizonteDownloader-0.8.2.exe, mantendo _internal junto. Inclui 5089a72 (prévia/estados) e 94d9d43 (normalização e reutilização de metadados). Branch build/0.8.2-vimeo-fix, checkpoint v0.8.2-vimeo-fix-candidate; aprovação do usuário pendente. EXE anterior c7eba51a preservado, sem novo instalador. Novo SHA-256 ce9a6c0c3ad70360d84f850d73947ac0f8def5ca8416c9d45543661d1d00845b.

EXE real passou runtime/dependências, seis regressões offline Vimeo/prévia, sete menus e transferência individual/playlist HTTP própria com quatro workers sem sobreposição e três registros verificados. 2.009 recursos imutáveis são os mesmos arquivos NTFS da entrega anterior, sem duplicar 4,4 GB; traduções independentes correspondem à fonte. Sem novas consultas públicas, cookies, inferência ou instalação. Veja BUILD-0.8.2-vimeo-fix.md e checkpoints/v0.8.2-vimeo-fix/validation.json. As etapas somente em fonte abaixo são históricas.

## Correção em fonte — URLs Vimeo, 18/10/2026

Branch fix/0.8.2-vimeo-url-normalization, base 5089a72; normaliza apenas fi=pl/fe=sh em links numéricos simples do Vimeo, preservando os demais campos e a referência original. Regra central em app/vimeo.py já compartilhada com análise, fila e transcrição. Worker queued_download reutiliza metadados na mesma operação. Uma rodada pública: URL com fi/fe e simples tiveram ID/título/duração/autor e 22 formatos iguais; download MP4 360p AV1/AAC de 13.197.689 bytes verificado e decodificado integralmente. Suíte local 172: 171 aprovados/um skip. Sem JWT, cookies, atualização de dependências, novo EXE ou instalador. Leia VIMEO-URL-NORMALIZATION-0.8.2.md e checkpoints/v0.8.2-vimeo-url-normalization/validation.json. Checkpoint binário anterior permanece inalterado; correções ainda somente em fonte.

## Correção em fonte — Vimeo/prévia, 18/10/2026

Branch fix/0.8.2-vimeo-preview sobre e4285a9/v0.8.2-candidate, checkpoint inicial íntegro (239 arquivos). Consulte VIMEO-PREVIEW-0.8.2.md e checkpoints/v0.8.2-vimeo-preview/validation.json. Análise Vimeo original → player aprovada em fonte e EXE existente; um download fonte 360p/AV1/AAC completo, 13.197.689 bytes, decodificado sem erros. O erro terminal sem fallback informado pelo usuário não se reproduziu no EXE conferido; não atribuir causa sem evidência. Nenhuma troca de extrator/dependência/cookie.

Fonte corrige invalidação da prévia, callbacks atrasados e estados da fila. Suíte 159: 158 aprovados/um skip; revisão final com dez casos focados aprovada (161 casos existentes, sem alegar execução integral de 161). EXE/setup anteriores preservados e não incluem a correção. Sem recompilação/instalador nesta investigação. CHECKPOINT.json continua identificando a base binária anterior; diferenças de fonte nesta branch são intencionais. Outros motores e layout preservados, sem novos ensaios públicos de YouTube/X ou inferência Whisper.

## Estado atual — 0.8.2

Branch update/0.8.2, base 7b98b8840b13cf3b2d2e85c1c30144f4c9f6305a / v0.8.1-youtube-test-candidate. Fonte 0.8.2 e artefatos candidatos gerados; aprovação visual do usuário pendente. Consulte RELEASE-0.8.2.md e checkpoints/v0.8.2/validation.json antes de retomar. O usuário relatou que o acesso da 0.8.1 voltou; não houve novos testes no YouTube nesta atualização e a causa do bloqueio não foi comprovada.

Escopo: prévia/gerenciamento de Baixar, seletores compartilhados e limpeza segura do histórico. FIFO, worker de download e transcrição, dependências, modelo, identidade e ícones preservados. Novos métodos removem apenas registros; ativo protegido, filtros limpam seleção, concluídos separados do histórico. Nenhuma mídia pessoal foi alterada. Informações de builds anteriores abaixo são históricas; o checkpoint atual será v0.8.2-candidate.

# Companion portátil — 18/10/2026

Branch feature/0.9-companion, sobre v0.8.2-vimeo-r2-candidate. Candidata portátil 0.9 em dist/HorizonteDownloader-0.9, sem instalador. Correção da falsa conexão com fixture offscreen: consulte COMPANION-INTEGRATION-FIX.md. Host agora registrado junto ao EXE e confere identidade/janela real; não usa estado de teste. Fila antiga do fixture preservada com 12 pendentes. A 0.8.2 não contém Companion e permanece inalterada. Estado atual 0.9 em LocalAppData/Horizonte Downloader 0.9; nenhuma migração automática dos registros ou dados da 0.8.2. CHECKPOINT.json ainda identifica a base 0.8.2; diferenças desta branch são intencionais.

# Estado do Horizonte Downloader

Atualizado em 17/10/2026. Entrega atual: **0.8.1 r2 candidata à validação do usuário**, branch `update/0.8.1-references`, checkpoint `v0.8.1-r2-candidate`. Base aprovada preservada: `v0.7-approved` (`5a639df`). A aprovação do aplicativo não aprova automaticamente instalação/desinstalação ou redistribuição pública. Consulte o commit real com `git rev-parse v0.8.1-r2-candidate^{commit}`.

## Raiz e caminhos

Raiz: `C:\Users\phcbr\.codex\.chatgpt-projects\g-p-6ad214a114a0819185dfaec94162adb7\4k-downloader-0.7`. O nome físico 4k-downloader-0.7 foi mantido para continuidade do repositório; o código ativo é 0.8.1.

- EXE novo: `dist/HorizonteDownloader-0.8.1-r2/HorizonteDownloader-0.8.1.exe`, mantendo `_internal` inteiro.
- Setup novo: `distribuicao-0.8.1-r2/HorizonteDownloader_Setup_0.8.1.exe` e os DOIS .bin da mesma pasta; total conforme BUILD.json da nova distribuição. Não misturar partes de builds/versões.
- EXE/instalador da 0.7 permanecem em `dist/HorizonteDownloader-0.7` e `distribuicao`, identificados em checkpoints/v0.7/artifacts.json.
- Desenvolvimento: `.venv/Scripts/python.exe` (3.12.14), bin, models/whisper-turbo e gpu-runtime. Dependências inalteradas; lock/proveniência em BUILD.md.
- Produção: Windows Known Folders Downloads + Horizonte Downloader. Dados continuam em `%LOCALAPPDATA%/Horizonte Downloader 0.6` por compatibilidade; desenvolvimento usa data. `DOWNLOADER_DATA` isola testes.
- Backup 0.6 anterior preservado: `../backups/HorizonteDownloader-0.6-before-0.7-20261017-115537/complete-deduplicated.zip` (13.862.040.155 bytes, 18.323 arquivos, CRC/SHA verificados). Não repetir backup integral rotineiramente; Git/bundles preservam fontes e manifestos.

## Arquitetura: leia apenas componentes relevantes

| Componente | Arquivos | Responsabilidade |
|---|---|---|
| Entrada e IPC | main.py, worker_stdio.py | GUI ou worker isolado, eventos internos |
| Janela/composição | ui.py, interface.py, theme.py, visuals.py | navegação, formulários, identidade e responsividade |
| Fila independente 0.8 | download_queue.py, queue_view.py | estado atômico sem Qt; apresentação/agendamento serial de QProcess |
| Transcrição | transcription_view.py, segmented.py; transcription.py | seletor compacto URL/local; backend Whisper Turbo preservado |
| Downloads | worker.py, catalog.py, runtime.py, progress.py | API yt-dlp, formatos, FFmpeg e eventos; queued_download faz análise por item e reutiliza o pipeline |
| Playlists | playlists.py, playlist_queue.py | fila própria já existente, seleção de itens, retomada e diretórios |
| Histórico/pastas | history_view.py, storage.py, paths.py, desktop.py | SQLite, Known Folders, preferências e arquivos |
| Idiomas | i18n.py, translations/ | Qt Translator PT-BR/EN/ES/DE, títulos/dados externos preservados |
| Verificação/provedores | verification.py, vimeo.py, thumbnails.py, presentation.py | integridade/decode e apresentação/extratores existentes |
| Build | tools/build_code_update.py, build_exe.py, build_installer.py; installer/ | fontes verificadas por hash, PyInstaller e Inno |

## Revisão r2 — referências recebidas

Base: v0.8.1-candidate, commit 3f4c7ca, árvore limpa e 137 arquivos conferidos antes de criar update/0.8.1-references. As duas imagens recebidas estão preservadas em references/0.8.1. Checkpoint/EXE/instalador da primeira entrega 0.8.1 permanecem preservados; a versão do aplicativo continua 0.8.1.

Entrada e preferências de Baixar agrupadas no mesmo painel, análise opcional discreta, lista sem cabeçalho de tabela com contagem, filtros Todos/Em andamento/Concluídos, badges e resumo de estados. Filtros afetam somente a exibição, não os downloads nem a persistência. Transcrever ganhou percentuais à direita, ações principais proporcionais e divisores na linha secundária. Ícones, paleta, sidebar e motores preservados.

Validação r2: 138 testes (137 aprovados, um skip), 36 combinações de layout por matriz, comparação de pixels do código com o executável em quatro idiomas a 100/150%, download/playlist RSS reais com filtros durante transferência, transcrição local e URL com cancelamento/retomada. Evidências: checkpoints/v0.8.1-r2/validation.json e RELEASE-0.8.1-r2.md. A suíte extensa de 41 workers da primeira entrega não foi repetida; seus motores e modelo de fila permanecem idênticos e os resultados históricos não são apresentados como novos.

## Atualização 0.8.1 — primeira entrega

Base técnica: `v0.8-candidate`, commit `7f3a3ed`, conferido com 114 arquivos e árvore limpa antes de criar `update/0.8.1`. Tags e distribuições anteriores preservadas. Sem backup integral, dependências novas ou alterações em `worker.py`, `transcription.py`, catálogo, formatos, histórico, modelo, runtime ou identidade visual.

Baixar: entrada principal adiciona vídeos e playlists à lista central. Análise e seleção manual são opcionais e recolhíveis. Preferências compactas são copiadas por item; múltiplos links preservam o limite de 100 por inclusão/500 registros. O controlador usa análise e download existentes em workers sequenciais; playlists usam o pipeline existente como grupo na mesma lista, com seleção opcional e retomada por manifesto. Reinício não dispara downloads automaticamente. Linhas compactas, progresso somente ativo, remoção contextual de aguardando, abertura de resultados, pausa, cancelamento e limpeza de registros. Outras opções não aparece.

Transcrever: seletores proporcionais ao conteúdo agrupados à esquerda, URL/análise em linha completa em notebook; painel inferior compacto com ações principais e linha secundária Abrir pasta/Detalhes da operação. Os quatro idiomas, ícones, logomarca e ilustração da sidebar são preservados.

Evidências da 0.8.1 em `checkpoints/v0.8.1/validation.json`, resumo em `RELEASE-0.8.1.md`. As evidências e limites abaixo descrevem a 0.8 anterior, não novas execuções. Não promover a candidata a aprovada automaticamente.

## Comportamento e decisões da 0.8

Topos de Transcrever e Configurações refinados sem redesenho geral. SourceSwitch mantém os identificadores url/local; o backend, CUDA, modelo, exportação e checkpoints de transcrição não mudaram. Idioma de interface limitado a 260 px, aplicado imediatamente.

Baixar mantém download individual e playlists. Novo Adicionar à fila depois da análise preserva inclusive o plano manual de formato. Adicionar links aceita 1–100 URLs por inclusão, uma por linha; máximo 500 registros. Cada entrada copia conteúdo, formato, resolução e destino. URLs ainda não analisadas são resolvidas somente ao iniciar, usando a melhor qualidade até o teto solicitado, sem upscale.

Um worker de download por vez. A fila aceita inclusões durante operações, remove somente aguardando, cancela o atual e avança, registra erros e continua. Pausar fila impede o próximo início (o atual pode concluir); para interromper imediatamente, cancelar também o atual. Limpar finalizados remove registros, preservando downloads/histórico. Estado fica em `multi-downloads.json` dentro de data_dir; pendentes/interrompidos requerem Iniciar fila ao reabrir, evitando retomada inesperada. Playlist/multi-video deve usar a análise de playlist existente.

## Evidências históricas e pendências da 0.8

128 testes: 127 aprovados e um skip de CPython não afetado. Fila com 2/3/4 links, adição/remoção/cancelamento/erro/pausa, MP4/MKV/MP3; 21 workers congelados sem sobreposição e 17 arquivos no histórico. UI em quatro idiomas, três tamanhos e escalas Qt 100/125/150%; transcrição URL/local congelada, TXT/SRT, cancelamento/retomada; regressões de playlist, 4K/1080p/720p e FFmpeg.

Evidências compactas: checkpoints/v0.8/validation.json. Relatórios locais: release-report-0.8.json e RELEASE-0.8.md. Não confundir dados HTTP/HLS locais com validação pública de cada provedor. Windows limpo e ciclo completo de instalação 0.8 pendentes: restrições de atalhos/HKCU já observadas e pouco espaço livre após preservar distribuições. Extração do conteúdo do setup e UI/hash conferidos. Pacote sem assinatura; fontes correspondentes FFmpeg/Qt para redistribuição pública continuam pendentes.

## Recuperação e verificações

CHECKPOINT.json identifica a tag candidata atual, fontes/build e hashes. `python tools/check_checkpoint.py` é leve, usa biblioteca padrão + Git e recusa divergências sem descartar mudanças. `--artifacts` confere também EXE/setup, lendo ~3 GB; só use ao copiar/restaurar ou suspeitar de inconsistência. O manifesto de payload e os de modelo/GPU permitem conferir recursos externos quando necessário.

Git e bundle não contêm modelo, venv, DLLs, instalador, downloads ou dados pessoais. Recursos externos preservados são necessários para recompilar; consulte BUILD.md. Bundle testado em CHECKPOINT_RECOVERY.md, no mesmo C (não protege contra perda do disco até ser copiado independentemente). Nenhum remote/upload foi criado.

Recuperar em pasta NOVA, nunca sobrepor a atual:

```powershell
git bundle verify 'CAMINHO\HorizonteDownloader-0.8.1-r2.bundle'
git clone 'CAMINHO\HorizonteDownloader-0.8.1-r2.bundle' 'C:\workspace\Horizonte-recuperado'
Set-Location 'C:\workspace\Horizonte-recuperado'
git switch --detach v0.8.1-r2-candidate
python tools/check_checkpoint.py
```

## Procedimento em todas as próximas atualizações

1. Ler os quatro documentos iniciais, status/log/tag Git e verificação leve do checkpoint. Se divergente, investigar só os componentes afetados antes de editar.
2. Definir escopo e criar branch: `git switch -c update/0.9` (somente com base compreendida; não apagar mudanças). Não iniciar funcionalidades de roadmap sem pedido.
3. Inspecionar diff/histórico dos arquivos pertinentes, implementar incrementalmente e usar a matriz de testes. Proteger seletivamente dados externos se forem alterados; não copiar todo o projeto.
4. Atualizar documentos e evidências compactas. Conferir `git diff --check`, `git diff --stat`, `git diff --cached`, exclusões e ausência de segredos/arquivos grandes antes do commit. Não usar `git add .` sem prévia revisão.
5. Commit da alteração e documentação. Se houver nova entrega aprovada, atualizar versão/tag e manifestos com evidência real. Usar nova tag anotada, por exemplo `v0.9-approved`, sem mover `v0.7-approved`.
6. Criar bundle novo com `git bundle create 'DESTINO_NOVO.bundle' --all`; executar `git bundle verify`, clonar em pasta temporária nova, comparar commit/tag e validar arquivos. Não substituir o bundle anterior antes da validação.
7. Informar commit/tag, testes executados, limites e caminhos. Não recompilar nem rodar inferência quando a alteração é apenas documental. Conferências pesadas somente ao mudar recursos, migrar máquina, restaurar payload ou detectar inconsistência.

## Diagnóstico YouTube — 17/10/2026

Continuidade atual: branch `fix/0.8.1-youtube`, candidata de teste sobre fe1463e / v0.8.1-r2-candidate. Consulte `YOUTUBE-DIAGNOSTIC-0.8.1.md` antes de retomar. O erro foi reproduzido no portátil r2 e no 0.7 preservado: LOGIN_REQUIRED imposto pelo YouTube neste ambiente, sem evidência de falta de Node/EJS ou regressão de opções na revisão visual. Não declarar downloads/transcrição YouTube restabelecidos. Somente a instalação padrão 0.6 foi localizada; a identificação efetiva de dependências corresponde ao portátil r2 entregue aqui.

Alteração limitada: mensagem específica compartilhada nos workers, análise preserva essa explicação; diagnóstico offline de código yt-dlp/EJS, hashes dos scripts e Node; empacotador verifica o EXE real contra o lock. Nenhuma mudança de dependência, cookie, credencial, layout ou modelo. Testes reais do novo EXE: fila/playlist HTTP própria, MP3, transcrição local e HTTP com retomada passaram. YouTube individual/fila/áudio/transcrição e transferência de playlist continuam bloqueados. Interface comparada por pixels em quatro idiomas a 100%. Detalhes e limites no relatório.

Artefatos novos em dist/HorizonteDownloader-0.8.1-youtube-test e distribuicao-0.8.1-youtube-test, sem substituir entregas anteriores. Executável e instalador candidatos para diagnóstico/teste, não solução validada para o acesso YouTube. Não criar backups integrais; Git e manifestos protegem as alterações pequenas.


# Correção 0.9.12.2 — revisão de áudio

MCI 304 comprovado em caminho longo real, WAV íntegro; WaveDevice usa waveOut com PCM via Python Unicode, buffers limitados e relógio nativo. UI/FFmpeg/atempo/motores intactos. Fonte e EXE `dist/HorizonteDownloader-0.9.12.2-final` aprovados; 86/88 regressões, duas falhas visuais iguais à base. Sem ASR novo; 0.9.12 preservada. Ver RELEASE-0.9.12.2.md e checkpoints/v0.9.12.2/validation.json. Nova candidata com estado próprio e snapshot do histórico; host QA próprio não registrado. Companion atual continua na candidata anterior; ativação separada fora deste escopo. Validação humana pendente.


## Consolidação 0.9.12.4 — 23/10/2026

Candidata integrada 0.9.12.4 em dist/HorizonteDownloader-0.9.12.4; abrir pelo caminho físico ou Abrir-Candidata-0.9.12.4.cmd. Runtime próprio sem workspace, config relativa. Testes reais completos, aprovação humana pendente. Companion .4 conserva visual .3; host .qa091224 isolado. Detalhes em RELEASE-0.9.12.4.md.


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
