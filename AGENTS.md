> **macOS (desde 01/11/2026):** antes de qualquer trabalho, leia `../../AGENTS.md` (raiz do workspace) e `../../docs/collaboration/PROJECT_STATUS.md`.
> O conteúdo abaixo é o histórico da era Windows: caminhos `E:\`/`C:\`, hosts QA e builds `.exe` não se aplicam ao Mac.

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

Auditoria final: tag v0.9.10.2-audited-candidate. Fontes/candidata/0.9.10.1 verificadas; auditoria histórica global encontra 6 referências antigas ausentes. Não alegar auditoria histórica completa, remover hashes esperados ou reconstruir/restaurar versões sem novo escopo.

# 0.9.10.2 — downloads contextuais do Companion

Pedido atual: navegação fixa no topo, rascunho persistido, formato por tarefa MP4/MKV/MP3/M4A, playlist tradicional e Mix com limite 10/20/50/100. Reutilizar worker/fila/FFmpeg. Escopo/limite validado no protocolo e persistido por tarefa; enumeração lazy limitada e ciclos interrompidos. Transcrever preservado. Base v0.9.10.1-candidate em v0.9.10.2-prechange. Candidata usa .qa091002 próprio; não alterar hosts anteriores. Candidata compilada uma vez; formatos reais, Mix controlado e concorrência passaram. Popups nativos Brave/Edge validados, Chrome/gestos físicos pendentes. 414 casos: 412 pass, 1 skip, falha do anel preexistente no baseline. Não reutilizar versão entregue; fila limpa e testes arquivados. Sem instalação/modelos novos. Ler RELEASE-0.9.10.2.md.

# 0.9.10.1 — correção de telas do Companion

Pedido atual: restaurar 380 CSS px e navegação Baixar/Transcrever sem iniciar tarefas; cada tela só apresenta sua tarefa, sem fallback e sem Última transcrição. Preservar motores/concorrência/versões. Base v0.9.10-candidate em v0.9.10.1-prechange; host exclusivo .qa091001, nunca alterar .qa0910/estáveis. Candidata compilada uma vez, layout e integração real passaram. Tag v0.9.10.1-candidate; não reutilizar versão. Popup nativo aberto por API confirmou 380×530, sem scrollbar. Fila limpa, testes arquivados. Clique físico/Chrome/Edge/extração pública nova pendentes; não declarar aprovação humana. Ler RELEASE-0.9.10.1.md.

# 0.9.10 — candidata QA entregue: não reutilizar a versão

Pedido atual autoriza transcrição no Companion e download simultâneo, sobre v0.9.9.2-final preservada em v0.9.10-prechange. Reutilizar TranscriptionPage/QProcess e fila FIFO original, no máximo uma transcrição incluindo a manual. IDs/recibos/progresso/resultados separados; projetos reais completos e cópia paginada com snapshot/hash. Host QA exclusivo .qa0910, estado/IPC próprios; preservar produção, .qa e .qa0992. Nunca registrar a candidata no host estável. Sem novo instalador, modelos, ambientes, updater ou novo motor. Uma compilação final somente após validação de fonte; capturas reais do app em três tamanhos antes dela. Checkpoints intermediários em checkpoints/v0.9.10. Não confundir fixtures de layout/transporte com integração real. Compilação final única do app e do host concluída; assets JS externos corrigidos sem recompilar binários. Tag v0.9.10-candidate. Brave/Edge, concorrência e cópia extensa reais validados; Chrome/toolbar físico/extração pública nova pendentes. Recibo interrompido não acompanha necessariamente a retomada manual; consultar projeto no aplicativo. Fila limpa, dados de testes arquivados e exportações preservadas no local original. Próxima alteração entregue exige novo número. Ler RELEASE-0.9.10.md.

# 0.9.9.2 — Companion corretivo

Leia RELEASE-0.9.9.2.md e checkpoints/v0.9.9.2. Candidata técnica, não aprovada: uma operação pública YouTube falhou na análise genérica; Chrome/clique físico pendentes. Fonte/escopo usam source.js, vídeo individual por padrão, playlist finita explícita, Mix sem enumeração. Campo editável preserva entrada manual; Usar aba atual retoma automático e página sem URL limpa fonte antiga. Retry/details redundantes removidos; resultado play/reveal/retry nessa ordem. Host de teste exclusivo .qa0992, preservando produção e .qa anterior; ID/protocolo/permissões intactos. --qa --qa-host com.horizonte.downloader.qa0992 no empacotamento. Não recompilar/reutilizar 0.9.9.2: já entregue; próxima alteração recebe versão nova. Motores/modelos/transcrição/player/background intactos. Uma compilação do app e host; assets JS externos foram atualizados sem recompilar Python, com hashes separados no build.json. Não gerar instalador nem excluir versões/dados sem novo pedido. Testes locais e Brave/Edge DOM reais passaram; não confundir fixtures de layout/eventos com integração real.

# 0.9.9.1 — correção de integração QA

Leia RELEASE-0.9.9.1.md e checkpoints/v0.9.9.1 antes de trabalhar. Defeito 0.9.9: extensão QA ainda chamava host de produção. Preparação agora usa companion.packaging e native-target.js; --qa é obrigatório para candidata isolada, com qa-state/IPC próprio e host .qa. Nunca substituir os registros de produção da 0.9.8.5 para testar QA. tools/register_companion_qa.py tem plano somente leitura e --apply restrito a .qa. ID/protocolo mantidos, usar perfis separados. Não compilar de novo 0.9.9.1: já entregue, próxima alteração precisa nova versão. 0.9.9 e 0.9.8.5 preservadas; sem exclusões, modelos/dependências novos ou instalador novo. Brave/Edge protocolo real e downloads passaram; clique físico da barra/activeTab e Chrome ficam pendentes. Não declarar aprovação humana. A receita Inno nova não foi compilada; payload QA portátil não pode virar instalador de produção.

# 0.9.9 — bandeja e Companion

Pedido atual autoriza execução em segundo plano e alterações necessárias no Companion/host/instalador. Base 0db47cb / v0.9.8.5-candidate preservada em v0.9.9-prechange; branch feature/0.9.9-background. Controller de bandeja existe somente no lançamento normal com lock/IPC; X esconde sem parar workers, sair exige confirmação se ativo e aguarda callbacks persistirem antes de fechar DB/IPC. Fila/pausa/FIFO/receptor atômico existentes preservados. --background não restaura a janela; abrir normalmente/Companion Open restaura. Host verifica EXE/versionado real, aceita capacidade background com janela oculta e não inicia em ping/status. Foco via Qt, sem AttachThreadInput. Aplicativo instalado usa dados/IPC da família 0.9; somente instalação explicitamente QA usa qa-state/host .qa, sem sobrescrever host de produção. QA-observe só em instalação QA ou fonte isolada e nunca finge identidade/tarefas. Extensão mantém key/ID e protocolo v1; versão de componentes atualizados 0.9.9. Uma candidata e instalador local após testes; não alterar Transcrever, motores/modelos ou player 0.9.8.5. Sem atualizador, transcrição no Companion ou novas línguas de IA. Ler RELEASE-0.9.9.md.

# 0.9.8.5 — velocidade no player de revisão

Base 37e4bb7 / v0.9.8.4-final preservada em v0.9.8.5-prechange; branch fix/0.9.8.5. Pedido atual substitui o botão Parar por menu compacto 1×/1,5×/2×, mantendo stop/close internos. MCI waveaudio não aceita velocidade direta (probe nativo confirmou): usar FFmpeg existente com atempo e variantes WAV temporárias da seleção. Relógio, waveform e seeks permanecem em tempos originais, mapeados pela duração PCM real; sem relógio artificial. Cache limitado ao trecho atual, cancelado e limpo ao trocar/fechar. Mesma velocidade durante a sessão, 1× inicial. Contexto +2s só muda apresentação/tipografia; lógica preservada. Não alterar motores/modelos/Companion/transcrição/segmentação. Uma candidata incremental após capturas reais em três tamanhos; sem instalador. Próxima etapa 0.9.9 somente após novo pedido. Ler RELEASE-0.9.8.5.md.

# 0.9.8.4 — apresentação final da revisão

Base 8170e07 / v0.9.8.3-final preservada em v0.9.8.4-prechange; branch fix/0.9.8.4. Pedido atual substitui instruções históricas sobre o botão Timecode completo e Manter indefinido: controles removidos; intervalo completo continua pelo clique no timecode central. Renderização UI em duas linhas, candidato técnico oculto apenas visualmente e sobreposição preservada. Definir locutor aparece para falas indefinidas, com participantes reais e confirmação explícita; documento/tempos/candidatos originais e desfazer preservados. Sem alteração de switches/player/motores/Companion. Reutilizar resultados e áudio salvos, sem inferência nova. Capturas reais nos três tamanhos antes de uma única compilação incremental. Consultar RELEASE-0.9.8.4.md.

# 0.9.8.3 — revisão e player

Base 37d9152 / v0.9.8.2-candidate preservada em v0.9.8.3-prechange; branch fix/0.9.8.3. Switches compactos substituem somente as três opções avançadas, mantendo o contrato checkable. Seek usa geometria real, prévia no arraste e uma confirmação no backend, com relógio MCI/offset/contexto preservados. Pause vetorial e botões iguais. Atribuição explícita usa edits.assignments por IDs das falas selecionadas, sem alterar documento/tempos/sobreposição. Seleção parcial de palavras não pode atribuir silenciosamente o restante: pedir Timecode completo. Painel direito neutro, timecode azul itálico, Selecionar fala removido visualmente e dados internos preservados. Participantes inline em 1/2/2+1/2×2; somente estreito empilha. Uma candidata incremental 0.9.8.3, sem instalador, modelos/ambientes/Companion/atualizador ou segundo plano novos. Ler RELEASE-0.9.8.3.md.

# 0.9.8.2 — acabamento da transcrição

Base 326343c / v0.9.8.1-checkpoint preservada em v0.9.8.2-prechange; branch fix/0.9.8.2. Busca somente nos corpos falados, offsets UTF-16 e destaques independentes da seleção/reprodução. Participantes editáveis por ID estável, confirmação Enter/foco somente quando modificados e sem sobrescrever nome desatualizado; lógica interna de uniões preservada, controles redundantes ocultos. Tempo estimado usa cálculo existente e travessão ao concluir. Ícone vetorial undo nas ações de retorno; repetição/download mantêm semântica distinta. Preservar cards, anel 72px, motores, modelos, Companion e versões anteriores. Uma candidata incremental, sem instalador. Consultar RELEASE-0.9.8.2.md.

# 0.9.8.1 — correções pontuais

Base 7b77b90 / v0.9.8-candidate preservada em v0.9.8.1-prechange; branch fix/0.9.8.1. Preservar cards aprovados. Timecodes completos agregam IDs internos: editar pela mesma camada de intervalos estruturais da seleção livre, sem alterar reconhecimento/timestamps/locutores. Corrigir fala à direita só habilita com alteração válida. Fonte e progresso alinhados estruturalmente; anel 72px com texto centrado pela geometria dos glifos. Escolhas manuais de locutores 0..4, sem truncar resultados automáticos. Rodapé com Abrir pasta/Salvar alterações/Exportar; reabrir projeto permanece no ícone junto a Copiar texto. Sem instalador, modelos/dependências novos, Companion ou exclusões. Ler RELEASE-0.9.8.1.md.

# Política permanente de numeração — atualizada

Atualizações principais usam 0.9.8, 0.9.9 etc.; correções usam 0.9.8.1, 0.9.8.2 etc. Nunca reutilizar números entregues. Título, identificação e metadados do EXE, documentação, diretório dist/HorizonteDownloader-<versão> e checkpoint devem concordar. Versões de três campos usam FileVersion com quarto campo zero; correções de quatro campos usam exatamente os quatro valores, sem um quinto campo. Preservar builds anteriores e reutilizar dependências; excluir somente com autorização humana. Esta política substitui a antiga restrição de três campos, preservando as demais regras permanentes abaixo.

# 0.9.8 — estabilização de Transcrever

Base 77236ff / v0.9.7-candidate preservada também em v0.9.8-prechange; branch update/0.9.8. Pedido atual prevalece sobre as seções históricas. Cards Fonte/Configurações/Ações separados, divisórias QSplitter e abas existentes; não substituir por compactação de fontes. Revisão agora exclusivamente por áudio: não reintroduzir thumbnail, frame, player de vídeo ou Quadro do vídeo. Contagem de locutores por ComboBox não editável, preservando valores 0..99. Alinhamento parcial admite limites confiáveis com lacunas internas, nunca limites inventados ou substituição silenciosa pelo parágrafo. Abrir na origem preservado. Capturas reais nos três tamanhos devem ser apresentadas antes da compilação final. Consultar RELEASE-0.9.8.md e checkpoints/v0.9.8. Não modificar motores, modelos, Companion ou dados pessoais; sem instalador, execução em segundo plano ou atualizador.

# 0.9.7 — UX compacta de Transcrever

Base 2d8262c / v0.9.6-candidate preservada; branch update/0.9.7. Consultar RELEASE-0.9.7.md e checkpoints/v0.9.7. Mesma tela com painéis adaptativos e abas Texto/Revisão/Configurações em janela compacta; opções de locutores recolhíveis, waveform real principal e quadro de vídeo opcional. Clique simples depois de seleção livre deve voltar ao bloco inteiro; não carregar modo anterior. Seleção sem alinhamento confiável não toca uma fala maior silenciosamente: edição permanece exata e o usuário escolhe Timecode completo para ouvir. Não modificar motores/modelos, Companion, histórico ou registros. EXE e pasta 0.9.7, sem instalador, execução em segundo plano ou atualizador automático. A política sequencial abaixo é permanente; referências históricas não autorizam reutilizar versões.

# Política permanente de versões — obrigatória

Cada atualização entregue ao usuário para teste ou distribuição recebe um número sequencial novo; nunca reutilizar uma versão para binários diferentes. Entrega desta etapa: 0.9.7, sobre 2d8262c / v0.9.6-candidate. Interface, metadados e nome do EXE devem concordar. Diretório exclusivo dist/HorizonteDownloader-<versão>/ e checkpoint Git identificável por versão. Instalador e Companion só recebem nova versão quando efetivamente atualizados; preservar protocolos/IDs e não distribuir configurações incompatíveis. Nunca sobrescrever/apagar entregas anteriores. Reutilizar caches, ambientes, modelos e dependências imutáveis por links NTFS quando apropriado, sem duplicações volumosas. Registrar obsolescência e pedir autorização humana antes de excluir qualquer build. Não iniciar execução em segundo plano nem atualização automática nesta etapa. O pedido atual da 0.9.7 e a referência mais recente prevalecem sobre os contextos históricos abaixo.

# 0.9.5 — nova Transcrever e revisão contextual

Autorização explícita do prompt e imagem atuais supera a restrição histórica de manter o layout anterior: três áreas (configuração/texto/revisão) e faixa de progresso. Base bea8c49, branch feature/0.9.5-transcription-review. Ler RELEASE-0.9.5-TRANSCRIPTION-REVIEW.md e checkpoints/v0.9.5-transcription-review. ReviewPlayer usa FFmpeg existente + Windows MCI, sem QtMultimedia/dependência nova; prévia por quadros, não vídeo contínuo. Texto revisado em camada separada e modo simples usa segmentos ASR existentes, sem alinhamento/diarização. URL simples retém sua mídia própria para revisão; jamais mover/apagar arquivo original local. Não alterar Companion, Native Messaging, modelos ou extratores. Candidata dist/HorizonteDownloader-0.9.5-transcription-review, sem instalador.

# 0.9.5 — correção pontual de runtime por URL

Base a028639, branch fix/0.9.5-url-runtime. Consulte RELEASE-0.9.5-URL-FIX.md e checkpoints/v0.9.5-url-fix. Extração avançada por URL agora delegada a .venv pelo módulo transcription_source; o ambiente ML continua sem yt-dlp e inalterado. Informação de dispositivo não conclui etapas. Candidata dist/HorizonteDownloader-0.9.5-url-fix; sem instalador, registro ou alteração de Companion. Testes de URL somente HTTP em 127.0.0.1, incluindo EXE real, e falha de importação controlada. Não confundir com a candidata anterior.

# 0.9.5 — integração avançada, etapa 2

O usuário aprovou a prova de conceito Community-1 e autorizou integração real na UI, superando as restrições históricas abaixo. Branch feature/0.9.5-advanced-transcription; base 6194bc8. Consultar RELEASE-0.9.5-STAGE2.md e checkpoints/v0.9.5-stage2/validation.json. Opções desligadas preservam o motor simples; opções avançadas usam os mesmos backends experimentais em processos isolados, offline, sem reinstalação. Candidata de teste em dist/HorizonteDownloader-0.9.5-stage2, estado/IPC separado e advanced-runtime.json apontando para o workspace existente; não é pacote portátil para outra máquina. Não alterar registro/host/Companion/instalação estável nem gerar instalador nesta etapa. Alinhador validado somente para áudio PT; interface tem quatro idiomas. Dados/modelos/env/credenciais não entram no Git. Não confundir checkpoint técnico com aprovação humana da integração.

# 0.9.5 — Community-1 e podcast local validados no protótipo

Branch experiment/0.9.5-community1-validation, sobre ed6218f. Leia RELEASE-0.9.5-COMMUNITY1.md e checkpoints/v0.9.5-community1. Login e acesso confirmados no ambiente isolado; credencial só no cache dedicado do usuário fora do projeto. Modelo oficial local/offline, seis casos sintéticos CPU/GPU e recorte 05:00–10:00 do podcast autorizado executados. Dois locutores estimados no podcast, 130 segmentos/789 palavras; 17 segmentos ambíguos/sobrepostos para revisão. Qualidade natural sem ground truth humano; não inventar identidades nem declarar precisão absoluta. Corrigida apenas serialização NumPy dos contadores de progresso do backend experimental; 20 testes unitários aprovados. Produção permanece 0.9.4 e inalterada, sem build/instalador. Checkpoint inicial e alternativa reprovada preservados como histórico. Não reabrir investigação de acesso já resolvida, não ler/exibir tokens e não integrar à UI sem próxima autorização. Seções abaixo descrevem etapas anteriores.

# 0.9.5 — etapa 1 experimental, sem integração

Pedido explícito do usuário autorizou iniciar a 0.9.5 a partir de 66c0d5d / v0.9.4-visual-candidate, superando a restrição histórica abaixo. Branch experiment/0.9.5-diarization. Leia experiments/diarization095/README.md, RELEASE-0.9.5-STAGE1.md e checkpoints/v0.9.5-stage1. Aplicativo/Companion/layout e .venv permanecem exatamente 0.9.4; nenhum build. Protótipo isolado em experiments/diarization095, ambiente/modelos/resultados ignorados em data/diarization-095. ASR/alinhamento/exportação/retomada executados. Diarização NÃO aprovada: Community-1 depende de cópia local autorizada; alternativa pública WeSpeaker fragmentou excessivamente as vozes. Não apresentar a etapa como concluída ou integrar o backend alternativo à UI. Não ler tokens pessoais; preparador Community-1 é somente para execução interativa do usuário após aceite. Checkpoint experimental não constitui aprovação ou liberação para distribuição.

# 0.9.4 — candidata visual

Branch update/0.9.4 sobre d5be55c / v0.9.3-installer-candidate. Consulte RELEASE-0.9.4.md e checkpoints/v0.9.4. Transcrever responsivo, anel real, ajustes visuais Histórico/Baixar; nenhum motor, dado persistido ou arquivo Companion alterado. EXE tem produto 0.9.4.0, mas mantém nome HorizonteDownloader-0.9.3.exe para compatibilidade com o host estrito existente. Pasta dist/HorizonteDownloader-0.9.4. Nenhum instalador ou registro novo. Não apontar a extensão para esta pasta nem sobrescrever a 0.9.3 sem promoção explícita após aprovação visual. Não iniciar 0.9.5.

# 0.9.3 — instalador integrado, candidata de teste

Branch update/0.9.3, sobre v0.9.2-source-checkpoint (cc39491). As duas correções visuais da 0.9.2 estão incluídas no novo EXE. Consulte RELEASE-0.9.3.md e checkpoints/v0.9.3/validation.json para resultados e limites reais. Instalador Inno por usuário, AppId estável HorizonteDownloader.Private e pasta LocalAppData/Programs/Horizonte Downloader. Host registra três navegadores nas duas vistas HKCU; Brave também usa a chave compartilhada Chrome. ID da extensão preservado por manifest.key. Sem alteração de motores. Não remover a barreira de fontes correspondentes em installer/license-audit.json. Portáteis anteriores preservados; instalação de QA utiliza AppId/pasta/atalhos próprios e restaura registros. Checkpoints históricos abaixo não descrevem o estado atual.

# 0.9.2 — cores independentes das etapas de Transcrever

Correção somente na apresentação de app/transcription_view.py, sobre 2c94d15. Checkpoint mais recente: checkpoints/v0.9.2/transcription-stage-colors.json. Mantém o ajuste Copiado! anterior sem alteração. Sem build ou instalador; as duas correções visuais de fonte aguardam a futura compilação 0.9.3. Não confundir o EXE antigo 0.9.2 com a fonte corrigida.

# 0.9.2 — ajuste pontual do feedback de cópia

Branch fix/0.9.2-copy-feedback-cursor, base 32bbbda (0.9.2 entregue preservada). Leia checkpoints/v0.9.2/copy-feedback-cursor.json. Aviso de cópia junto ao cursor em coordenadas globais lógicas Qt, 1000 ms sólido + 700 ms fade; apenas fonte, sem nova compilação. EXE 0.9.2 anterior não inclui este ajuste. Motor, Companion, layout e traduções preservados. O CHECKPOINT.json da raiz ainda é o manifesto histórico da 0.8.2; não descartá-lo nem tentar zerar suas divergências intencionais.

# 0.9.1 — Companion

Branch feature/0.9.1-companion sobre 61ed832. Candidata portátil dist/HorizonteDownloader-0.9.1, extensão e host correspondentes; nenhum instalador. Leia RELEASE-0.9.1.md e checkpoints/v0.9.1/validation.json. Preferência auto-start padrão ligada, pausa/FIFO e recibos preservados; card consulta worker real por ID. Dados da família 0.9 mantidos. Não reative o fixture antigo nem repita testes públicos. Checkpoint anterior abaixo é histórico.

# Companion portátil 0.9 — continuidade

Branch feature/0.9-companion sobre v0.8.2-vimeo-r2-candidate. Candidata em dist/HorizonteDownloader-0.9; sem instalador. Leia COMPANION-INTEGRATION-FIX.md e checkpoints/v0.9-companion-integration/validation.json. Host agora atende o EXE visível, não o fixture. Não reative o override data_directory antigo; fila auxiliar preservada com 12 pendentes. A 0.8.2 anterior não contém o receptor e permanece preservada. CHECKPOINT.json abaixo ainda descreve essa base histórica.

# Horizonte Downloader — continuidade obrigatória

Entrega atual: 0.8.2 revisão Vimeo r2, FileVersion 0.8.2.2, branch fix/0.8.2-vimeo-r2, checkpoint v0.8.2-vimeo-r2-candidate. EXE em dist/HorizonteDownloader-0.8.2-vimeo-r2; sem instalador novo. Analisar link e Adicionar à fila aprovados no EXE real com a URL completa. Consulte CHECKPOINT.json e checkpoints/v0.8.2-vimeo-r2/validation.json. As entregas anteriores abaixo são históricas; aprovação do usuário pendente.

## Início de toda atualização

1. Leia somente este arquivo, `PROJECT_STATE.md`, `BUILD.md` e `TESTS.md` inicialmente.
2. Confirme o diretório com `git rev-parse --show-toplevel`; consulte `git status --short --branch`, `git log -5 --oneline --decorate` e `git tag --list`.
3. Execute `.venv\Scripts\python.exe tools/check_checkpoint.py`. Se o Python local não estiver disponível, use outro Python 3.12+ para essa verificação (somente biblioteca padrão). Consulte `checkpoints/v0.8.2/validation.json` e RELEASE-0.8.2.md para a candidata atual; checkpoints anteriores preservam as evidências históricas.
4. Delimite a alteração pelo mapa de componentes. Consulte `git diff`, `git log -- <arquivo>` e apenas os módulos relacionados. Não releia indiscriminadamente o projeto, dependências ou logs antigos.

## Segurança e escopo

- A tag `v0.7-approved` preserva a base aprovada pelo usuário. O código atual é a candidata visual 0.8.2, checkpoint `v0.8.2-candidate`, branch update/0.8.2, sobre 7b98b88. O usuário relatou que o acesso YouTube da 0.8.1 voltou; a 0.8.2 não executou novos testes nesse provedor. Consulte CHECKPOINT.json e RELEASE-0.8.2.md; não promova candidato a aprovado por conta própria. Os limites de validação técnica continuam descritos em PROJECT_STATE: aprovação do aplicativo não significa aprovação de instalação/desinstalação ou liberação de licenças.
- Não altere funcionalidades, dependências, modelos, CUDA, Python global, PATH global ou configurações de segurança sem necessidade autorizada. Não modifique as versões 0.5/0.6 nem experiências no E.
- Preserve arquivos e alterações do usuário. Um diretório Git sujo exige identificar a autoria/escopo antes de prosseguir; nunca use reset --hard, clean -fd, force-push ou checkout destrutivo como rotina.
- Nenhum cookie, sessão, credencial, download, transcrição, modelo, venv ou instalador entra no Git. Nunca execute `git add -f` para contornar exclusões sem justificativa revisada.
- Não crie outro repositório dentro deste. Sem envio a serviço remoto ou identidade pessoal presumida. Identidade técnica local foi configurada apenas neste repositório.

## Checkpoint e testes proporcionais

- Não faça backup integral repetitivo quando Git, tag, manifestos e bundle estiverem consistentes. Antes de editar, crie uma branch a partir da base confiável e faça commits pequenos/revisáveis. Dados externos que serão alterados exigem proteção própria e seletiva.
- Se houver divergência de hashes, tag ausente, arquivos não versionados necessários ou estado desatualizado, investigue a divergência com Git/manifestos. Faça verificações adicionais e backup seletivo do que Git não protege. Não descarte alterações para forçar uma aparente consistência.
- Use a matriz em TESTS.md; documentação não exige rodar modelos nem compilar instalador. Amplie os testes apenas por risco, falha, mudança de dependência ou evidência insuficiente.
- Antes de entregar: revise diff e exclusões, execute testes pertinentes, atualize PROJECT_STATE/BUILD/TESTS e registre o que foi ou não executado. Um teste não executado não é aprovado.
- Registre commit e tag anotada imutável após aprovação. Não mova/reutilize uma tag aprovada. Gere um novo bundle Git pequeno e verifique-o; mantenha artefatos pesados externos com hash e origem.
- Procedimento completo e recuperação: seção final de PROJECT_STATE.md. O Git protege o código; não substitui cópia externa dos modelos, binários e dados pessoais.


# Correção 0.9.12.2 — revisão de áudio

MCI 304 comprovado em caminho longo real, WAV íntegro; WaveDevice usa waveOut com PCM via Python Unicode, buffers limitados e relógio nativo. UI/FFmpeg/atempo/motores intactos. Fonte e EXE `dist/HorizonteDownloader-0.9.12.2-final` aprovados; 86/88 regressões, duas falhas visuais iguais à base. Sem ASR novo; 0.9.12 preservada. Ver RELEASE-0.9.12.2.md e checkpoints/v0.9.12.2/validation.json. Nova candidata com estado próprio e snapshot do histórico; host QA próprio não registrado. Companion atual continua na candidata anterior; ativação separada fora deste escopo. Validação humana pendente.


## Consolidação 0.9.12.4 — 23/10/2026

0.9.12.4 integrada: waveOut preservado; runtime avançado standalone offline com advanced-runtime.json relativo e NLTK incluído. Companion visual .3 preservado, manifesto .4 e host exclusivo .qa091224. Uma compilação, GPU/CPU/locutores/alinhamento/áudio/formatos/concorrência/Brave reais aprovados. Perfil habitual não substituído, aprovação humana/instalador limpo pendentes. Ver RELEASE-0.9.12.4.md. Não iniciar V1.0 sem pedido.


## Instalador 1.0.0 RC4 — 23/10/2026

Pedido autoriza a RC sobre 0.9.12.4. Entrega somente V1.0-Distribuicao/RC4, numerica 1.0.0.4; tentativas RC1/2/3 preservadas. Ver RELEASE-1.0.0-RC4.md e checkpoints/v1.0.0-rc4. Setup instalado/testado/desinstalado; quatro formatos, ASR GPU/CPU, locutores/alinhamento, concorrencia oculta e URLs publicas autorizadas passaram. WaveOut instalado passou 18 casos apos reconexao das saidas. Native Messaging habitual preservado; popup/registro limpo/GUI interativa/Windows sem NVIDIA e licencas/fontes correspondentes pendentes. NAO redistribuir nem oficializar sem resolver as pendencias e validar com o proprietario. Nao mover tags anteriores.


## RC5 — reparo Native Messaging, 24/10/2026

Base v1.0.0-rc4 preservada. Nova 1.0.0 RC5 / numerica 1.0.0.5 em V1.0-Distribuicao/RC5, instalada por Setup em LocalAppData/Programs/Horizonte Downloader 1.0 RC5. Reparador valida registros, salva backup antes de escrever, protege outros proprietarios validos e QA, recria manifesto absoluto/ID autorizado. Dez testes unitarios, Setup/reinstalacao com producao ausente, manifesto corrompido, host/IPC real aberto/oculto/cold, download e transcricao reais passaram, incluindo processo iniciado pelo Shell sem pacote Codex. Popup Brave e reinicio Windows continuam PENDENTES de validacao manual. Somente o autostart RC4 foi desativado com autorizacao e backup. Motores/player/assets identicos por hash. Ver RELEASE-1.0.0-RC5.md e checkpoints/v1.0.0-rc5. Nao reutilizar RC5 nem oficializar/publicar/distribuir sem nova validacao e resolver pendencias de licencas.


## RC6 — resolução do Companion, 27/10/2026

Candidata 1.0.0.6 sobre v1.0.0-rc5. Resolução Melhor/2160/1440/1080/720/480/360 na mesma linha do formato; altura máxima segue o seletor existente do motor, nula para áudio. RC5 e host ativo preservados. Ver RELEASE-1.0.0-RC6.md e checkpoints/v1.0.0-rc6/validation.json para cobertura real, caminhos e pendências. Não substituir somente a extensão RC5: aplicativo, host e Companion RC6 devem trabalhar juntos. Não oficializar ou publicar.


# macOS RC6 — política vigente autorizada em 27/10/2026

Esta cópia é a portabilidade macOS da RC6, branch macos/rc6-port; as referências Windows acima são históricas. Antes de cada próxima alteração de código, inspecionar alterações locais e executar tools/backup_macos.py create; não editar antes de PASS da restauração. Depois de regressão e novo checkpoint local, aplicar finalize somente com relatório de validação do commit atual. Manter uma versão ativa e um rotativo anterior conforme docs/BACKUP_POLICY.md. Backup original RC6/Downloads/dados pessoais nunca são alvo de rotação. Não remover artefatos desconhecidos. O usuário autorizou correções seguras, dependências necessárias e essa rotação; não pedir confirmação repetida para esses passos. Não publicar remotos nem alterar IDs/protocolo/visual por preferência.


# macOS — política vigente de aprovação e armazenamento, 31/10/2026

O pedido explícito do proprietário de 31/10 substitui o fluxo automático integral acima. Não executar mais backup_macos create/finalize; suas entradas foram desativadas para evitar duplicação de ambientes e exclusão irreversível automática. Antes de mudanças, preservar código/Git e conferir o estado; checkpoint leve restaurado em management/checkpoints/environment-20261031T193007Z, recursos e original r4 preservados. Usar tools/macos/manage_environment.py: diagnosticar (somente leitura), preparar-atualizacao (uma candidata, recursos de desenvolvimento compartilhados somente com inventário idêntico), aprovar-atualizacao (plano por padrão; promoção apenas após relatório completo e autorização humana explícita com token atual). Nenhuma mudança de downloader/interface foi autorizada nesta etapa. Não confundir aprovação da limpeza das quatro cópias v1.0 com autorização para promover futuras candidatas. Não excluir backups originais, dados pessoais ou código não recuperável. O script não esvazia Lixo nem apaga versões permanentemente de forma automática. Ver docs/MACOS_ENVIRONMENT_POLICY.md.
