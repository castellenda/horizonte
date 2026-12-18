# Normalização conservadora de links Vimeo

18/10/2026. Branch fix/0.8.2-vimeo-url-normalization, base 5089a72 (correção anterior da prévia). Árvore inicialmente limpa e os seis hashes do resumo anterior conferidos. CHECKPOINT.json continua descrevendo a entrega binária e diverge intencionalmente das correções em fonte; não foi resetado nem promovido a aprovado.

## Causa e correção

O código anterior recusava o fallback para player quando existia qualquer query string. Assim, `https://vimeo.com/826026805?fi=pl&fe=sh` podia encerrar no erro do cliente web, enquanto o link numérico simples habilitava a rota pública já existente. A evidência manual agora fornecida explica uma condição concreta que faltava no log anterior.

`app/vimeo.py:normalize_url` remove exclusivamente os pares literais observados `fi=pl` e `fe=sh` em HTTP(S), host Vimeo exato (com ou sem www), sem credenciais/porta e caminho numérico simples. Valores diferentes, nomes codificados ou com outra capitalização permanecem intactos. Não se presume que todo valor futuro de fi/fe seja dispensável.

Os demais componentes da query são mantidos byte a byte, sem decodificação/re-encoding, inclusive h, tokens, assinaturas, parâmetros repetidos, valores vazios, + e escapes percentuais. Fragmentos com conteúdo são preservados. Player, caminhos de vídeos não listados, coleções, subdomínios desconhecidos e outras plataformas não são normalizados. Havendo parâmetros restantes ou fragmento, continua valendo a restrição anterior de não converter automaticamente para player.

A normalização ocorre uma única vez na entrada de extract_metadata, compartilhada pelo worker de análise, download, fila/playlists e extração de áudio para transcrição. Não se tenta primeiro a URL com os parâmetros removíveis. A URL original continua no job e na referência horizonte_original_url em memória; a URL realmente extraída segue em horizonte_extraction_url. O catálogo mantém source_url original para corresponder à entrada da interface. Nenhum novo armazenamento de headers, tokens ou credenciais; logs novos dizem apenas quais pares conhecidos foram removidos, sem imprimir URLs arbitrárias.

`app/worker.py` reutiliza os metadados já extraídos no caminho queued_download do Vimeo, evitando uma segunda análise antes da mesma transferência. Não adiciona cache persistente nem altera a resolução de URLs expiradas entre operações separadas. Nenhum JWT/API novo, extrator alternativo, cookie ou alteração de yt-dlp. Prévia, layout e demais motores preservados.

## Validação

- Onze testes novos em tests/test_vimeo_urls.py: pares opcionais/ordem/repetição, valores desconhecidos, hashes/tokens/escapes, player e não listados, outras plataformas, identidade do catálogo, igualdade de metadados/formatos, chamada única na fila e reutilização na transcrição. Os treze testes existentes de política Vimeo também passaram.
- Suíte completa local final: **172 casos, 171 aprovados, um ignorado**, em 22,972 s. Log: data/vimeo-url-normalization/unit.log. A primeira execução com TEMP padrão do sandbox encontrou WinError 5 ao limpar diretórios temporários; os testes foram repetidos com TEMP/TMP isolados no projeto, conforme TESTS.md. Não houve mudança de permissões ou segurança do sistema.
- **Uma rodada pública controlada**, tools/validate_vimeo_url_normalization.py --run-public-once: análise da URL simples e análise+download da URL com fi/fe. Os dois catálogos foram iguais em ID, título, duração, autor e 22 formatos (ID, extensão, largura, altura, FPS, codecs e idioma), com alturas 240/360/540/720/1080p. URLs assinadas transitórias não entram na comparação nem no relatório.
- As duas entradas usaram a mesma rota original simples → player público. Duas operações de metadados, sem reextração para a transferência; isso representa quatro chamadas nativas de extração combinando original e player, não uma contagem de requisições HTTP/manifests/segmentos.
- Download real pela fila/worker: **13.197.689 bytes**, MP4 360p, AV1 + AAC, duração 159,125333 s; FFprobe e decodificação integral FFmpeg aprovados, timestamps iniciais alinhados. Não se declara avaliação perceptiva de sincronismo.

Relatório sanitizado: data/vimeo-url-normalization/public.json; resumo versionado: checkpoints/v0.8.2-vimeo-url-normalization/validation.json. O helper recusa repetir uma rodada se já existir esse relatório. Nenhuma nova consulta pública de YouTube, X ou outros vídeos, leitura de cookies/Brave ou inferência Whisper. Transcrição por link validada localmente com mocks da rede e reutilização do resultado, sem alegar nova inferência real.

Alterações de produção limitadas a app/vimeo.py e app/worker.py. Também adicionados testes, helper manual, resumo e documentação. **Sem reconstrução do aplicativo ou instalador**: o executável existente não contém esta normalização nem a correção anterior de prévia. Empacotamento e teste do novo EXE permanecem para uma etapa posterior.
