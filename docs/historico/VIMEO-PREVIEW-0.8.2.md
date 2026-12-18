# Vimeo e ciclo da prévia — correção pontual em fonte

18/10/2026. Base verificada antes das alterações: v0.8.2-candidate, e4285a9, 239 arquivos conferidos, árvore limpa. Branch fix/0.8.2-vimeo-preview. Sem compilação do aplicativo, instalador, atualização de dependências ou alteração de cookies, credenciais e controles de acesso.

## Diagnóstico e evidência pública

O traceback fornecido entra em VimeoIE._extract_from_api porque a página original não contém a configuração de player esperada. O cliente API web do yt-dlp exige autenticação. Isso não demonstra que a reprodução pelo player público também exige login. O extrator oficial trata player.vimeo.com por outra rota, lendo sua configuração pública.

Referências oficiais consultadas: [código atual do extrator](https://github.com/yt-dlp/yt-dlp/blob/master/yt_dlp/extractor/vimeo.py), [remoção dos clientes ios/macos, #17290](https://github.com/yt-dlp/yt-dlp/pull/17290) e [histórico do problema de clientes, #17271](https://github.com/yt-dlp/yt-dlp/issues/17271). O código atual ainda marca web REQUIRES_AUTH e android CACHE_ONLY. Não há fundamento para forçar um antigo cliente móvel ou prometer que atualização de dependência resolveria esta URL.

O último sucesso público documentado nos registros retidos está em RELEASE-0.4.md: Vimeo 826026805, downloads 1080p MP4, 720p H.264 MP4 e MP3, verificados. RELEASE-0.5.md preservou essa rota. O módulo Vimeo da base 0.8.2 é byte a byte idêntico ao v0.7-approved, SHA-256 b4b0a432ac9a98311ddeca614d18761f9c5c1d51dd6a8a6987247bbecaeab078. Não foram reabertos backups integrais antigos para buscar evidências adicionais. O relatório data/vimeo-validation/report.json é de conteúdo HTTP local, não de Vimeo público.

Ensaios desta investigação, todos anônimos e na mesma URL https://vimeo.com/826026805:

| Ensaio | Resultado |
| --- | --- |
| Análise pelo worker fonte, yt-dlp 2026.08.19 | Original falhou com mensagem do cliente web; player público funcionou, 20 formatos, até 1080p. |
| Análise pelo EXE 0.8.2 existente | Mesma sequência original → player; 22 formatos, até 1080p, código de saída zero. |
| Download pelo worker fonte | Original → player; MP4 completo em 360p, 13.197.689 bytes, 159,125333 s, AV1 + AAC; FFprobe e decodificação completa FFmpeg aprovados, timestamps iniciais alinhados. |

Foram dois fluxos de análise e uma transferência, cada qual com uma chamada de extração da URL original e uma do player, sem novas repetições desses ensaios públicos. Essas seis chamadas ao extrator não equivalem a seis requisições HTTP: o yt-dlp também solicita páginas, manifests e segmentos. Nenhum teste público de YouTube/X/outros vídeos, cookie ou sessão do Brave foi utilizado. Os ensaios executam processos Windows locais; não mediram IP público nem saída de rede.

EXE existente conferido por SHA-256: c7eba51a82edc01fb01260dea9546012fc534d9c50c0554d57404d77bc8e6aa4. Não contém a nova correção de prévia. Os resultados de formatos variaram entre as duas consultas; não se exige igualdade dos catálogos transitórios.

**Limite:** o erro terminal do log enviado, sem a tentativa pelo player, não se reproduziu nesse EXE e nessa URL exata. O log não identifica por si só o arquivo executado, a URL efetiva com eventuais parâmetros, nem o estado da plataforma naquela ocasião. Não há evidência suficiente para atribuir essa diferença a uma mudança de código, IP ou bloqueio. Não se declara uma regressão de Vimeo corrigida por troca de extrator: a rota compatível já existente foi comprovada novamente.

## Alterações

- app/ui.py: invalidação imediata do catálogo, playlist, formatos e thumbnail ao editar/limpar a URL; estados pendente/carregando/erro sem metadados antigos; revisão da entrada descarta resultados atrasados, inclusive A → B → A; token de imagem invalida callbacks anteriores; fim inesperado/cancelamento também encerra o carregamento. A análise da fila continua independente da entrada editável.
- app/queue_view.py: distingue análise, preparação, transferência e processamento; persiste error_phase para exibir Falha na análise; contador de baixando só inclui fase de transferência. Mesma fila, ordem e pipeline.
- app/vimeo.py: apenas explica nos logs quando o endereço não admite a conversão pública ou quando a rota alternativa também falha. Política preservada: somente link público numérico simples e erro conhecido permitem tentar o player. URLs com hashes, parâmetros, fragmentos ou player direto permanecem integrais; HTTP 401/403/404, senha/privacidade/DRM não ativam conversão. Não há fallback após falha de transferência.
- tests/test_vimeo_preview.py e tests/test_v082.py: regressões locais e expectativa corrigida para a entrada limpa após inclusão na fila.
- translations/catalog.tsv e catálogos en/es/de: tradução de Falha na análise nos quatro idiomas. Somente catálogos de idioma gerados; nenhum executável recompilado.
- tools/diagnose_vimeo_082.py: ensaio manual restrito à URL informada, por padrão apenas metadados; opções explícitas --frozen e --download. Salva somente resumo, rotas e verificação, sem URLs assinadas, tokens ou logs HTTP completos. Não executar de novo por rotina.

## Validação local e limites

Suíte local após as correções principais: 159 testes, 158 aprovados e um ignorado; data/vimeo-082-diagnostic/unit.log. Inclui os 13 testes existentes da política Vimeo e oito novos casos de prévia/fila. Após ocultar os indicadores vazios na prévia sem catálogo e acrescentar dois casos de término do worker: dez testes focados aprovados, data/vimeo-082-diagnostic/preview-final.log. Total de testes existentes passa a 161; não se apresenta uma nova execução integral de 161 casos.

Os testes preservam a análise independente da fila ao editar o campo, a seleção/planejamento, playlists, áudio e classificações YouTube existentes. Não houve nova transferência pública desses outros provedores nem nova inferência Whisper; seus motores e worker não foram modificados. Layout, identidade, seletores e recursos visuais não foram redesenhados. Captura Qt local com falha simulada usada para revisão visual; não substitui aprovação do usuário ou teste nativo de DPI.

Evidências resumidas e sem mídia em checkpoints/v0.8.2-vimeo-preview/validation.json. Dados locais: data/vimeo-082-diagnostic/metadata.json, metadata-frozen.json e download.json. A linha analysis_passed=false no relatório de transferência significa que não se emitiu o evento catalog naquela ação; download_passed=true e complete/verification são a evidência pertinente. Helper ajustado para não confundir essas ações em futuras execuções; o registro observado foi preservado.

Sem novo pacote ou instalação. O checkpoint binário anterior permanece intacto; fonte desta branch diverge intencionalmente dele. A correção da prévia deve ser empacotada e testada posteriormente antes de afirmar que chegou ao executável usado pelo usuário.
