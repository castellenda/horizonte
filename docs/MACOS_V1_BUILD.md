# Horizon Downloader macOS v1.0 — build e validação privada

Data: 28/10/2026. Base exclusiva r4: 280165923f24b468da061784f77d3875971af264, tag macos-rc6-r4-20261028. Original Windows c055597 e tag v1.0.0-rc6 preservados. Nenhum remoto configurado.

## Arquitetura

Bundle ARM64 com lançador C e CPython.framework 3.12.16 embutido via PyConfig. Essa solução preserva importações dinâmicas de Torch/Numba/WhisperX sem depender de ambientes virtuais externos. Código próprio distribuído como bytecode com nomes de fonte relativos; o projeto completo, ferramentas e histórico ficam privados. Bibliotecas Python de terceiros mantêm código/licenças necessários.

Horizon Downloader, Horizon-MLX, Horizon-Advanced e Horizon-NativeHost compartilham o lançador, com pacotes separados em Resources/runtime/site-main, site-mlx e site-advanced. Os caminhos de intérprete compatíveis dentro de Resources/app são links internos para esses executáveis, sem pyvenv.cfg. Recursos/modelos/binários e FFmpeg7 ficam no bundle. Dados, caches e logs ficam em diretórios graváveis do usuário. O bootstrap ignora PYTHONHOME/PYTHONPATH, restringe PATH aos executáveis incluídos e ferramentas básicas do sistema, define certificados e configuração OpenSSL interna, e trata flags de spawn/resource_tracker.

Todas as bibliotecas externas foram relocadas para caminhos relativos e somente ARM64. SDL2-compat usa dlopen de SDL3: incluída explicitamente ao lado de SDL2, corrigindo o alerta fatal reportado pelo proprietário. Assinaturas ad hoc aplicadas das bibliotecas internas ao bundle; sem Developer ID/notarização.

A auditoria final inspecionou 991 objetos nativos: zero referências externas não pertencentes ao macOS, zero links externos/quebrados, ARM64 em todos. Maior deployment target 27.0.1 (libtesseract incluída); Info.plist registra 27.0.1. Mínimo não deve ser reduzido sem reconstruir e revalidar as dependências. M5 Pro/24 GB/macOS27.2 fisicamente testado; M1–M4/8 GB não testados.

## LGPL e código fechado

Escolha explícita do proprietário: manter o código fechado. FFmpeg7.1.5 do runtime avançado recompilado como LGPL2.1+, sem GPL/nonfree/autodetect. Versão e ABI preservadas. Ferramentas GPL ffmpeg/ffprobe9.0.2 continuam em processos separados. Auditoria de alcance das dependências confirmou que as bibliotecas GPL desses programas não são ligadas aos módulos Python/Qt. PyAV e Qt usam suas bibliotecas LGPL. Fontes correspondentes e receitas de terceiros, avisos e atribuições dos modelos acompanham Resources/Licenses. Código privado completo e dados pessoais não acompanham o produto. O resumo não substitui as licenças específicas.

## Receita

Use exclusivamente os ambientes/modelos r4 preservados e as versões registradas em Licenses/PYTHON_DEPENDENCIES.json. Não atualizar wheels indiscriminadamente.

1. Disponibilizar os arquivos oficiais verificados em builds/third-party-sources (SOURCES.json e QT_FFMPEG_SOURCES.json).
2. Python3.12 tools/macos/build_lgpl_ffmpeg.py.
3. HORIZONTE_BUILD_CANDIDATE=<novo-diretorio> Python3.12 tools/macos/build_bundle.py. O destino existente é recusado; --resume só se aplica ao manifesto conhecido criado pelo montador.
4. Ajustar o destino explícito dos utilitários audit_bundle.py/release_resources.py/package_release.py/verify_release.py para a nova candidata; não sobrescrever versões entregues.
5. Executar a matriz real de testes em tools/macos/validation com estado privado e caminhos de evidência atualizados. Os harnesses preservam caminhos desta validação, são ferramentas internas, não testes para o destinatário.
6. Adicionar recursos de licenças antes da assinatura/empacotamento. Gerar DMG por hdiutil e ZIP por ditto. Verificar os bundles extraídos/montados, todos os hashes/permissões/links, assinatura e diagnóstico em isolamento.
7. Somente depois dos resultados aprovados, registrar checkpoint/tag e aplicar backup_macos finalize com relatório do commit atual.

A candidata montada foi builds/Horizon-v1.0-candidate-004/Horizon Downloader.app. Candidatas incompletas anteriores e cópia anterior de /Applications estão preservadas em builds; nunca distribuir essas tentativas. A entrega é releases/Horizon-Downloader-macOS-v1.0, separada do desenvolvimento.

## Evidências

logs/macos-v1-tests: downloads/results.json, audio/results.json, ui/results.json, asr2/results.json (quatro inferências aprovadas; ver nota), asr-cancel/results.json, advanced2/results.json, advanced-lgpl/results.json, playlist-2/results.json, faults-results.json. Relatórios adicionais logs/MACOS_V1_FINAL_NATIVE_AUDIT.json, MACOS_V1_FINAL_LIFECYCLE.json, MACOS_V1_INSTALLED_COMPANION_TASKS.json e MACOS_V1_PACKAGE_VALIDATION.json.

O harness asr2 marcou ok=false apenas porque sua inspeção ps de processos foi bloqueada pelo isolamento, após quatro casos aprovados; cancelamento foi reexecutado e os PIDs conferidos fora do isolamento, com sucesso. O primeiro harness offline solicitava campos avançados errados e recebeu MLX corretamente para tarefa simples; corrigido para o contrato real advanced_options e repetido em CPU. Tentativa de playlist multi_video genérica descobriu dois itens, mas a hidratação não é suportada na RC6; o contrato de playlist com entradas diretas foi validado com dois downloads e retomada real. Nenhum desses limites foi escondido como teste aprovado.

Regressões: protocolo Companion e oito contratos JS de captura aprovados. Suíte histórica background tem um contrato Windows-only ctypes.windll e uma comparação /var versus /private/var inadequada no macOS; resultados brutos preservados. Reexecutados onze casos compatíveis com TMPDIR canônico /private/tmp. Reabertura Finder, instância única, background oculto e reconexão real foram testados separadamente no aplicativo instalado.

Guias e limitações para o destinatário: docs/distribution-v1.0. Downloads/URL exigem internet; inferência local simples/avançada validada offline. Sem alegação de Mac limpo, aprovação humana de todos os recursos, teste M1 ou Gatekeeper após transferência. Chrome/Edge apenas caminhos/registro isolado; Brave validado fisicamente.

## Preservação

Backup r4 restaurável: backups-rotativos/20261028T100844Z-28016592, 58.725 entradas, restauração PASS. ZIP original RC6 permanentemente fora da rotação, SHA256 e8d5adb2415b36a9a958de082ea6e714a630180ea6a1c6a82c7a6ed69c3f1bcc. O rotativo r3 só pode ser removido pela política após validação do commit sucessor; o r4 permanece recuperável. Histórico Git não é enviado a serviço externo.
