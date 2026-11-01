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

# Build 0.9.11

.venv/Scripts/python.exe tools/build_code_update.py --version 0.9.11 --qa --qa-host com.horizonte.downloader.qa0911 --output-dir dist/HorizonteDownloader-0.9.11. Uma compilação de código; recursos imutáveis por links NTFS e host stdlib verificado da 0.9.10.3 reutilizado. Companion permanece 0.9.10.4; somente native-target.js do pacote aponta ao namespace QA novo. Não recompilar host, modelos ou instalador. Preservar todas as entregas anteriores.

# Build 0.9.10.2

Uma candidata incremental após validar os novos parâmetros e formatos reais. --version 0.9.10.2 --qa --qa-host com.horizonte.downloader.qa091002 --output-dir dist/HorizonteDownloader-0.9.10.2. Host deve compreender os campos aditivos; não reutilizar o host antigo. Dependências/modelos existentes preservados; nenhuma entrega anterior sobrescrita.

# Build 0.9.10.1

Uma compilação incremental do app/host após layout; --version 0.9.10.1 --qa --qa-host com.horizonte.downloader.qa091001 --output-dir dist/HorizonteDownloader-0.9.10.1. Não reutilizar ou sobrescrever a entrega 0.9.10. Modelos/ambientes preservados.

# Build 0.9.10 — candidata existente, não recompilar com o mesmo número

Uma execução de tools/build_companion.py --version 0.9.10 e uma de tools/build_code_update.py --version 0.9.10 --qa --qa-host com.horizonte.downloader.qa0910 --output-dir dist/HorizonteDownloader-0.9.10. FileVersion 0.9.10.0. Dependências imutáveis por links NTFS; modelos e ambientes existentes via advanced-runtime.json; sem instalador. Assets JS externos receberam correção MV3 e fallback de tipo sem recompilar EXE/host; build.json separa fontes compiladas e extensão externa, com manifestos inicial/final. Não sobrescrever esta entrega. Registro restrito em tools/register_companion_qa.py, com plano antes de --apply; .qa0910 apenas, preservando produção/.qa/.qa0992. Dados QA arquivados e fila entregue limpa; não apagar mídia/versões sem autorização. Ver RELEASE-0.9.10.md.

# Build 0.9.9.2 — candidata QA existente

Uma compilação do host e do app: tools/build_companion.py --version 0.9.9.2; tools/build_code_update.py --version 0.9.9.2 --qa --qa-host com.horizonte.downloader.qa0992 --output-dir dist/HorizonteDownloader-0.9.9.2. Guard de espaço considera links NTFS; diretório vazio de uma preparação abortada pode ser retomado, mas build existente não pode ser sobrescrito. Não repetir versão entregue. Um refresh posterior somente de extensão externa preservou todos os hashes de código compilado e EXE; build-source-manifest.json distingue compiled_source_files e external_extension_assets. Sem instalador novo. Preparação restrita do host em tools/register_companion_qa.py, plano antes de --apply. Nunca alterar produção ou QA anteriores para testar esta candidata.

# Build 0.9.9.1 — candidata QA já compilada

Uma compilação de host e uma de código, sem novo instalador. tools/build_companion.py --version 0.9.9.1; tools/build_code_update.py --version 0.9.9.1 --qa --output-dir dist/HorizonteDownloader-0.9.9.1. Recursos por links NTFS, runtime avançado existente reutilizado. Não repetir build com mesmo número nem alterar fontes de produção sem nova versão. Preparação QA com tools/register_companion_qa.py <pasta> --report <arquivo>, plano somente leitura; --apply escreve somente .qa. Produção requer payload próprio e autorização antes de mexer em registro estável.

# Build 0.9.9 — uma candidata e instalador de teste

Após validar fonte/worker/IPC: tools/build_companion.py --version 0.9.9 (somente host stdlib), tools/build_code_update.py --version 0.9.9 --output-dir dist/HorizonteDownloader-0.9.9 (recursos imutáveis reutilizados por links NTFS). Host/extension/EXE 0.9.9, IDs/protocolo preservados. Copiar apenas configuração pequena de runtime avançado já disponível para reutilizar modelos, sem reinstalar/copiar GB. Testar o próprio EXE e o instalador: tools/build_installer.py --version 0.9.9 --candidate --output-dir distribuicao-0.9.9. /HORIZONTEQA=1 usa AppId/grupo QA099, host com.horizonte.downloader.qa e qa-state independentes da produção. QA de navegador usa cópia transitória da extensão com mesmo ID e somente nome do host .qa ajustado; não entregar essa cópia como extensão normal. Nunca registrar host QA no nome de produção.

# Build 0.9.8.5 — candidata incremental única

Compilação única concluída (~35 s), fontes conferidas contra manifesto e metadados 0.9.8.5. EXE real aprovado em ux0985 e regressões anteriores; 2.009 recursos por links NTFS e 111 catálogos independentes. Nenhum instalador ou alteração de produção após compilar.

Após validar a fonte e apresentar capturas reais em três janelas: tools/build_code_update.py --version 0.9.8.5 --output-dir dist/HorizonteDownloader-0.9.8.5. Reutilizar dependências por links NTFS e FFmpeg existente. Metadados, launcher e versão 0.9.8.5. Sem instalador, modelos, ambientes ou build do Companion. Antes/depois executar --review-check-098 com ux0985 e flags anteriores: mede WAV nativo 1×/1,5×/2×, duração/pitch, mudanças ao tocar/pausar, offset/contexto e seek. Não alterar código de produção após a compilação única.

# Build 0.9.8.4 — candidata incremental única

Compilação única concluída (~78 s), metadados 0.9.8.4 e manifesto de fontes conferidos. EXE real aprovado nos diagnósticos nativos sobre áudio salvo. 2.009 recursos reutilizados por links NTFS e 111 catálogos independentes. SHA e detalhes em RELEASE-0.9.8.4.md.

Após validar fonte, áudio nativo e apresentar capturas reais em três tamanhos: tools/build_code_update.py --version 0.9.8.4 --output-dir dist/HorizonteDownloader-0.9.8.4. Nome, janela e FileVersion/ProductVersion 0.9.8.4. Reutilizar recursos imutáveis por links NTFS, catálogos independentes e runtime avançado já disponível. Uma compilação de código, nenhum instalador ou reconstrução de componentes pesados. Não alterar fontes de produção após compilar. QA --review-check-098 com ux097/ux0981/ux0982/ux0983; o helper verifica também contratos 0.9.8.4 de apresentação/controles e áudio salvo. Não executar --integration-check-095 nesta rodada: motores intactos e pedido explícito de reutilizar resultados.

# Build 0.9.8.3 — candidata incremental única

Executada uma compilação de código (~33s). EXE e metadados 0.9.8.3 conferidos; 2.009 arquivos imutáveis reutilizados e traduções independentes. Fonte do manifesto/EXE anterior preservados. QA de revisão completa e inferência real passaram no próprio EXE; não foi necessário helper externo nem segunda compilação.

Após fonte/áudio nativo/layout aprovados tecnicamente e capturas apresentadas: tools/build_code_update.py --version 0.9.8.3 --output-dir dist/HorizonteDownloader-0.9.8.3. Metadados e nome 0.9.8.3, launcher Abrir Horizonte 0.9.8.3.cmd, runtime avançado existente, recursos imutáveis por links NTFS. Sem instalador. QA --review-check-098 com ux097/ux0981/ux0982/ux0983 e caminhos atuais de resultados locais; a expectativa antiga de café no QA 0.9.8.2 foi corrigida nesta fonte antes da compilação. Não modificar a candidata após gerar.

# Build 0.9.8.2 — candidata incremental única

Executada uma compilação de código (33 s), metadados 0.9.8.2 conferidos; 2.009 arquivos imutáveis reutilizados, catálogos independentes, fonte do manifesto e EXE anterior conferidos. Código de produção não mudou após compilar. A correção da expectativa QA ficou somente no helper externo, sem recompilar.

Usar tools/build_code_update.py --version 0.9.8.2 --output-dir dist/HorizonteDownloader-0.9.8.2 após validação da fonte e apresentação das capturas reais. Metadados 0.9.8.2; launcher Abrir Horizonte 0.9.8.2.cmd. Dependências imutáveis por links NTFS, traduções independentes e advanced-runtime.json existente. Não compilar instalador/Companion/modelos. QA compilado --review-check-098 com ux0982=true, estado isolado e saída inédita.

# Build 0.9.8.1 — correção de quatro campos

Uma única candidata após testes locais: tools/build_code_update.py --version 0.9.8.1 --output-dir dist/HorizonteDownloader-0.9.8.1. Pipeline aceita versão principal de três campos ou correção de quatro; FileVersion/ProductVersion corretos (0.9.8.1). Reutilizar recursos imutáveis por links NTFS e advanced-runtime.json existente, sem instalador ou reconstrução pesada. Executar --review-check-098 com ux0981=true e --integration-check-095, dados isolados. Capturas antes da compilação e depois no EXE real; nenhuma alteração posterior no código sem nova validação.

# 0.9.8 — candidata incremental

Antes da compilação final: executar tools/visual_check_098.py com estado isolado e apresentar capturas Qt reais em 1672×1000, 1100×800 e 850×650. Usar tools/build_code_update.py --version 0.9.8 --output-dir dist/HorizonteDownloader-0.9.8 somente após essa apresentação e validação integrada. Pipeline reutiliza dependências imutáveis por links NTFS; não reinstalar modelos, alterar runtime ML ou gerar instalador. Nome/metadados do EXE 0.9.8; não sobrescrever entregas anteriores. Validação compilada usa --review-check-098 e --integration-check-095 com configuração local, dados isolados e diretórios de QA novos para não sobrescrever projetos anteriores do próprio teste.

# Build 0.9.7 — candidata incremental

.venv\Scripts\python.exe tools/build_code_update.py --version 0.9.7 --output-dir dist/HorizonteDownloader-0.9.7. EXE HorizonteDownloader-0.9.7.exe, arquivo 0.9.7.0 e produto 0.9.7. Reutilizar _internal imutável por links NTFS e copiar advanced-runtime.json existente; traduções independentes. Launcher Abrir Horizonte 0.9.7.cmd. Não reconstruir instalador ou Companion; instalação/registros anteriores preservados. Não reutilizar 0.9.7 para uma nova entrega diferente, nem apagar pastas anteriores.

# Build 0.9.6 — nome e metadados coerentes

.venv\Scripts\python.exe tools/build_code_update.py --version 0.9.6 --output-dir dist/HorizonteDownloader-0.9.6. EXE HorizonteDownloader-0.9.6.exe, produto 0.9.6, arquivo 0.9.6.0; não usar o basename antigo. Diretório novo obrigatório; nenhuma entrega anterior sobrescrita. Recursos imutáveis reutilizados por links NTFS, traduções próprias e advanced-runtime.json aponta aos ambientes existentes. Não recompilar host, extensão, modelos ou instalador. O host histórico exige basename 0.9.3: ele não é redistribuído com configuração incompatível na candidata 0.9.6; instalação/registro atuais permanecem inalterados. Não renomear à mão o EXE para satisfazer o host. Uma futura promoção do Companion deve receber sua versão e testes próprios preservando IDs/protocolo.

# Build 0.9.5 — revisão contextual

Comando incremental: .venv\Scripts\python.exe tools/build_code_update.py --version 0.9.5 --output-dir dist/HorizonteDownloader-0.9.5-transcription-review. Recursos e host existentes do checkpoint verificado são reutilizados quando a antiga pasta temporária 0.8.1 não existir, sem recompor dependências. Recursos imutáveis por links NTFS; traduções independentes. Nenhum pacote instalado; áudio usa Windows winmm e FFmpeg já disponível. Copiar advanced-runtime.json com workspace absoluto existente; estado próprio em candidate-state. Basename legado HorizonteDownloader-0.9.3.exe, produto 0.9.5; usar o launcher Abrir Horizonte 0.9.5.cmd. Sem instalador, registro ou novo host.

# Candidata 0.9.5 — correção de URL

Usar o mesmo build incremental com --version 0.9.5 --output-dir dist/HorizonteDownloader-0.9.5-url-fix. Recursos imutáveis reutilizados por links NTFS, sem instalador. advanced-runtime.json mantém workspace absoluto existente. Somente extração de URL delegada a .venv/Scripts/python.exe -m app.transcription_source; a inferência avançada continua no ambiente isolado. Não instalar yt-dlp no Python global/experimental para contornar a causa. EXE real e runtime original passaram nos diagnósticos offline de yt-dlp/EJS/Node. Evidências em checkpoints/v0.9.5-url-fix.

# Build 0.9.5 — candidata de integração, sem instalador

Autorizado pela etapa 2: `.venv\Scripts\python.exe tools/build_code_update.py --version 0.9.5 --output-dir dist/HorizonteDownloader-0.9.5-stage2`. Compila somente código e reutiliza recursos imutáveis por links NTFS; catálogos de tradução independentes. Product/FileVersion 0.9.5.0, basename histórico HorizonteDownloader-0.9.3.exe preservado. `advanced-runtime.json` na pasta do EXE contém `workspace` absoluto da fonte existente. O runtime experimental, modelos e Python original não são copiados; não mudar/remover essas pastas durante o teste. Nenhum novo download ou alteração de dependências. Estado da candidata em candidate-state, separado da instalação estável. O usuário não precisa autenticar/configurar Python novamente nesta máquina; distribuição para terceiros requer futura montagem de runtime privado e avisos/licenças, sem embutir credenciais.

QA compilado: `HorizonteDownloader-0.9.3.exe --integration-check-095 <config.json>`. Config deve indicar saída isolada, arquivos locais e casos; não utilizar dados reais da fila. O checker opt-in usa a própria página e seus QProcess, com modelos reais e diálogos de revisão controlados. Evidências locais em data/integration-095, resumo sem transcrições em checkpoints/v0.9.5-stage2. Não gerar instalador nem registrar host. As seções experimentais abaixo descrevem etapas anteriores.

# Community-1 0.9.5 — somente fonte e modelos experimentais

O protótipo Community-1 foi exercido sem nova compilação. Nenhuma dependência foi instalada/atualizada nesta validação: hf.exe e huggingface_hub 0.36.2 já existiam em data/diarization-095/env. Login padrão no cache dedicado LocalAppData/HorizonteDownloader-Diarization/huggingface, fora do projeto; inferência offline usa data/diarization-095/models/community-1. Não colocar cache de credenciais em Git/instalador. Relatório detalhado em RELEASE-0.9.5-COMMUNITY1.md; executáveis continuam preservados 0.9.4/anteriores.

# Experimento 0.9.5 — sem build

Não compilar EXE/instalador nesta etapa. Ambiente isolado data/diarization-095/env; requisitos exclusivamente em experiments/diarization095/requirements*.txt. Consulte o README desse pacote para comandos locais, modelos e acesso autorizado Community-1. App/.venv/modelo Turbo/artefatos anteriores preservados. Componentes novos não integram a distribuição. O adaptador Community-1 ainda depende de validação real.

# Build 0.9.4 — candidata visual sem instalador

Comando: `.venv\Scripts\python.exe tools/build_code_update.py --version 0.9.4 --output-dir dist/HorizonteDownloader-0.9.4`. Reutiliza o host e a extensão 0.9.3 existentes, por cópia exata; não executar build_companion nem registrar host. Nome nativo do EXE preservado como HorizonteDownloader-0.9.3.exe; ProductVersion 0.9.4 e FileVersion 0.9.4.0. Isso permite futura promoção no caminho esperado pelo host sem mudar Native Messaging. Nesta entrega o registro continua ligado à instalação anterior; a pasta nova é apenas candidata visual. Nenhum instalador 0.9.4 gerado; setup 0.9.3 preservado. Recursos imutáveis compartilhados por NTFS e traduções independentes.

# Build 0.9.3

Usar a branch update/0.9.3 e o checkpoint indicado na raiz. Fluxo incremental existente, sem atualizar dependências:

```
.venv\Scripts\python.exe tools/build_companion.py --version 0.9.3
.venv\Scripts\python.exe tools/build_code_update.py --version 0.9.3 --output-dir dist/HorizonteDownloader-0.9.3
.venv\Scripts\python.exe tools/build_installer.py --version 0.9.3 --candidate --output-dir distribuicao-0.9.3
```

A configuração nova é installer/HorizonteDownloader-0.9.3.iss. O template version_info.txt da compilação histórica é convertido para metadados 0.9.3.0 pelo build incremental; não usar o template antigo diretamente como metadado da entrega. Um único setup EXE, SHA-256 e BUILD.json; recursos imutáveis reaproveitados por links NTFS, catálogos independentes. Requer a distribuição-base auditada no mesmo volume; numa máquina de build nova é necessário coletar os recursos primeiro, conforme seção histórica abaixo.

A opção --candidate mantém a barreira de auditoria de fontes correspondentes. Não declarar o pacote aprovado para redistribuição enquanto installer/license-audit.json registrar pendência. O instalador não foi assinado.

# 0.9.2 — cores de Transcrever pendentes de empacotamento

Nenhum EXE, modelo ou instalador foi gerado para a correção das barras. A futura compilação 0.9.3 deverá partir da fonte com as cores independentes e o ajuste de Copiado! do commit 2c94d15. Distribuições anteriores e build-source-manifest.json preservados. Consulte checkpoints/v0.9.2/transcription-stage-colors.json.

# 0.9.2 — ajuste de cópia ainda não empacotado

Nenhuma compilação, instalador ou nova distribuição neste ajuste. O EXE em dist/HorizonteDownloader-0.9.2 corresponde à base 32bbbda e não inclui a correção posterior do aviso. build-source-manifest.json continua descrevendo exatamente esse build anterior. Não promover o hash da fonte nova a prova de um EXE não recompilado. Checkpoint da fonte: checkpoints/v0.9.2/copy-feedback-cursor.json.

# Build 0.9.1

`tools/build_companion.py --version 0.9.1` e `tools/build_code_update.py --version 0.9.1 --output-dir dist/HorizonteDownloader-0.9.1`. Aplicativo/host FileVersion 0.9.1.0; extensão 0.9.1, ID estável. Recursos reutilizados por links NTFS, traduções independentes; predecessoras preservadas. Sem setup. Runtime offline e casos no EXE real conferidos. Consulte RELEASE-0.9.1.md.

## Build Vimeo r2 — 18/10/2026

Nova candidata dist/HorizonteDownloader-0.8.2-vimeo-r2/HorizonteDownloader-0.8.2.exe, FileVersion 0.8.2.2 (produto 0.8.2), SHA-256 0e5308083962c6e1bfad40c7cc33d3680d621716fc183f74bf2a9cb7b1c91c54. Build incremental com --output-dir dist/HorizonteDownloader-0.8.2-vimeo-r2, fingerprint confere e recursos imutáveis reutilizados; predecessora ce9a6c0c preservada. Dois fluxos públicos do EXE real aprovados; detalhes curtos no checkpoint v0.8.2-vimeo-r2-candidate. Nenhum instalador, dependência ou recurso visual alterado. Entradas de inspeção --layout-check (offline) e --vimeo-flow-check (validação pública explícita, não repetir automaticamente) são apenas ferramentas de QA.

## Build corrigido Vimeo/prévia — 18/10/2026

Recompilação autorizada e concluída em dist/HorizonteDownloader-0.8.2-vimeo-fix/HorizonteDownloader-0.8.2.exe (FileVersion 0.8.2.0). Preservado o EXE anterior em dist/HorizonteDownloader-0.8.2. Comando utilizado: `.venv/Scripts/python.exe tools/build_code_update.py --output-dir dist/HorizonteDownloader-0.8.2-vimeo-fix`. Não repetir sobre a entrega existente sem nova pasta. Recursos reutilizados por links NTFS; sem novo instalador/atualização de dependências. Inclui correções de prévia, fila e fi=pl/fe=sh. Relatório BUILD-0.8.2-vimeo-fix.md; SHA-256 ce9a6c0c3ad70360d84f850d73947ac0f8def5ca8416c9d45543661d1d00845b. Etapas somente em fonte abaixo são históricas.

## Normalização Vimeo — 18/10/2026

Correção somente em fonte, branch fix/0.8.2-vimeo-url-normalization, sobre 5089a72. Nenhuma compilação/instalador ou alteração de dependências. Remoção conservadora de fi=pl/fe=sh validada em uma rodada pública comparativa e transferência completa pelo worker; detalhes em VIMEO-URL-NORMALIZATION-0.8.2.md. O EXE anterior ainda não inclui esta normalização nem a correção de prévia. Não executar build automaticamente ao retomar.

## Investigação Vimeo/prévia — 18/10/2026

Alterações somente em fonte na branch fix/0.8.2-vimeo-preview; não gerar build/instalador automaticamente. Nenhuma dependência alterada. EXE 0.8.2 existente c7eba51a82edc01fb01260dea9546012fc534d9c50c0554d57404d77bc8e6aa4 analisou o Vimeo informado com sucesso pela rota do player. A nova correção de prévia não foi empacotada. Catálogos de idioma foram atualizados apenas para traduzir Falha na análise. Detalhes/evidências: VIMEO-PREVIEW-0.8.2.md. Os manifestos e comandos de build abaixo continuam referentes à entrega anterior preservada.

## Compilação atual — 0.8.2

Executável em dist/HorizonteDownloader-0.8.2/HorizonteDownloader-0.8.2.exe; instalador candidato em distribuicao-0.8.2 (EXE + dois .bin). Versão 0.8.2.0, AppId e pasta próprios, sem instalação automática. As seções abaixo sobre entregas 0.8.1 são históricas. Use os comandos atuais a partir da raiz:

```powershell
.venv\Scripts\python.exe tools/build_code_update.py
.venv\Scripts\python.exe tools/build_installer.py --candidate
```

O build incremental usa HorizonteDownloader-0.8.2.spec e recursos da distribuição 0.8.1-youtube-test preservada. Os 2.009 recursos imutáveis foram conferidos por hash e reutilizados por links NTFS (4.403.349.739 bytes), sem duplicar modelos/ambiente. Falha de hard link interrompe o processo, em vez de copiar vários GB silenciosamente. Catálogos são cópias independentes. Dependências e pipeline sem atualização. Build completo não foi necessário; tools/build_exe.py foi atualizado para a nova identificação.

O empacotador confere o manifesto de código, executa --runtime-check do EXE real com PATH limitado ao Windows, valida versões yt-dlp/EJS contra o lock e gera manifesto SHA-256 de todo o payload. Setup de 2.993.001.104 bytes; hashes em checkpoints/v0.8.2/artifacts.json. Use pasta de saída nova em nova compilação; não sobrescreva instaladores existentes. Preservadas barreira de licenças, distribuições e checkpoints anteriores. Instalação limpa, extração integral deste setup e assinatura não foram executadas.

# Companion portátil 0.9

`tools/build_companion.py` gera somente o host stdlib. `tools/build_code_update.py --version 0.9 --output-dir dist/HorizonteDownloader-0.9` gera candidata distinta, FileVersion 0.9.0.1, reutilizando recursos imutáveis por links NTFS; não atualiza dependências. Copia extensão/host/configuração relativa para companion junto ao EXE. Registrar: `dist/HorizonteDownloader-0.9/companion/HorizonteCompanionHost.exe --register`, HKCU apenas para o próprio host, sem políticas de navegador. Sem instalador. Consulte COMPANION-INTEGRATION-FIX.md; aprovações antigas abaixo não promovem a 0.9 a versão aprovada.

# Compilação e dependências

Entrega 0.8.1 candidata, incremental sobre a 0.8, preservando a base aprovada 0.7: Windows x64, Python **3.12.14** em `.venv`; versões exatas em `requirements.lock.txt`. Não atualizar pacotes automaticamente ao retomar o projeto.

Principais: PySide6/Qt 6.12.0; yt-dlp 2026.8.19 e yt-dlp-ejs 0.8.0; curl_cffi 0.16.3; faster-whisper 1.2.1; CTranslate2 4.8.3; PyAV **17.1.0** (19 incompatível com esta API de decode); NumPy 2.5.4; PyInstaller 6.22.3. FFmpeg/FFprobe N-127564-g3c92f003c7-20261015; Node 24.19.0; Inno Setup 6.7.3.

Modelo mobiuslabsgmbh/faster-whisper-large-v3-turbo, revisão `0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf`. Pesos e hashes: models/model-manifest.json. GPU: cuBLAS 12.9.2.10, cuDNN 9.27.0.42, NVRTC 12.9.86; 14 DLLs/hashes em gpu-runtime/provenance.json. Modelo e recursos não estão no Git; preserve a cópia externa. Python global, CUDA global e PATH global não são modificados.

## Preparação e comandos

Execute da raiz do repositório. Use sempre `.venv\Scripts\python.exe`; não é necessário reinstalar o ambiente existente. Em máquina nova, criar ambiente Python 3.12 compatível e instalar o lock é preparação separada, com verificação de versões e recursos. Manifestos preservam a referência, mas não há promessa de builds byte a byte idênticos nem garantia de que URLs `latest` continuem contendo os mesmos binários.

```powershell
.venv\Scripts\python.exe tools/check_checkpoint.py
.venv\Scripts\python.exe main.py
```

Antes de build: checkpoint coerente, testes proporcionais aprovados, espaço livre suficiente e todos os recursos presentes. Traduções só precisam ser recompiladas quando a tabela mudar:

```powershell
.venv\Scripts\python.exe tools/compile_translations.py
.venv\Scripts\python.exe tools/build_code_update.py
```

O build incremental usa PyInstaller a partir do código, gera EXE/catálogos em `dist/HorizonteDownloader-0.8.1-r2` e gera `build-source-manifest.json`. Não é patch binário. Requer a distribuição já auditada; se ela não existir, a ferramenta atual reutiliza os recursos da primeira distribuição 0.8.1 preservada em dist/HorizonteDownloader-0.8.1/_internal. No mesmo volume NTFS, usa hard links para os recursos imutáveis e cópias independentes dos catálogos. Não faz backup integral nem altera a distribuição anterior. O parâmetro --output-dir permite escolher uma nova pasta dentro de dist. Não assumir que isso funciona em outro computador. O `.spec` gerado possui caminhos absolutos do ambiente atual: após migração, **regere** pelo build completo em vez de usar caminhos antigos.

Build completo (mudança de dependência/recursos ou máquina nova):

```powershell
.venv\Scripts\python.exe tools/build_exe.py
.venv\Scripts\python.exe tools/build_code_update.py
```

O primeiro gera o `.spec` para a raiz atual e coleta recursos em build-distribution antes de copiar para dist; o segundo registra o manifesto código/EXE usado pelo empacotador. O build completo precisa de vários GB extras. Não o execute em mudanças só de documentação; não apague distribuições antigas para liberar espaço sem avaliar preservação.

## Instalador

Inno atual: `C:\Users\phcbr\AppData\Local\Programs\Inno Setup 6\ISCC.exe`; descoberta em tools/build_installer.py. Não confundir LOCALAPPDATA virtualizado do agente com o caminho real.

```powershell
.venv\Scripts\python.exe tools/build_installer.py --candidate --output-dir distribuicao-candidato-novo
```

A saída padrão desta revisão é `distribuicao-0.8.1-r2`. Use pasta nova: a ferramenta recusa sobrescrever setup existente. A configuração installer/HorizonteDownloader.iss instala por usuário, PrivilegesRequired=lowest, LocalAppData/Programs/Horizonte Downloader 0.8.1, registro/AppId próprio, menu Iniciar, atalho opcional e desinstalador sem UninstallDelete. Não apaga downloads ou AppData.

`--candidate` indica apenas teste local: revisão de fontes correspondentes pendente. Não remover a barreira de auditoria de licenças. O pacote tem setup EXE e dois .bin; tamanhos e hashes reais ficam em distribuicao-0.8.1-r2/BUILD.json. Todos precisam permanecer juntos. EXE portátil exige `_internal` inteiro ao lado. Nenhuma dependência externa obrigatória para o usuário final, exceto driver NVIDIA para GPU opcional.

Confira manifesto de código/EXE, payload e setup; para validar o conteúdo real, extraia e compare o EXE/catálogos conforme TESTS. Nunca use staging antigo sem verificar hashes. Novas versões exigem atualizar nomes/configuração com revisão, sem substituir as distribuições aprovadas.

## Integridade sem recompilar

`python tools/check_checkpoint.py` confere apenas fontes/configuração pequena e estado Git. `python tools/check_checkpoint.py --artifacts` também calcula SHA-256 do EXE e das três partes do instalador (leitura de ~3 GB); use após cópia/restauração ou suspeita, não a cada edição. Para DLLs/modelos externos, compare o payload/proveniência apenas quando necessário.

O repositório mantém o nome físico `4k-downloader-0.7`; a branch atual é update/0.8.1. O EXE 0.7 e seu instalador não foram substituídos. Cuidado: helpers históricos com nomes v06/v07 ou prepare_delivery podem apontar a releases anteriores; não os use como comandos de entrega da 0.8.1.

A 0.8.1 usa AppId e pasta de instalação próprios; preserva a distribuição 0.8. O procedimento executado foi o build incremental, sem instalar dependências. O build completo foi ajustado para o nome 0.8.1, mas não foi necessário executá-lo.

Revisão r2: a distribuição é obtida do caminho registrado no build-source-manifest.json e passada explicitamente ao Inno. EXE e setup da primeira entrega 0.8.1 foram preservados. A versão binária continua 0.8.1.0; não misturar as partes dos dois instaladores.

O build completo também aponta sua saída para dist/HorizonteDownloader-0.8.1-r2; não foi necessário executá-lo nesta revisão. A entrega foi compilada pelo procedimento incremental.

## Candidata de diagnóstico YouTube

`tools/build_code_update.py --output-dir dist/HorizonteDownloader-0.8.1-youtube-test` gerou o EXE incremental preservando dependências e distribuições anteriores. `tools/build_installer.py --candidate --output-dir distribuicao-0.8.1-youtube-test` usa esse EXE pelo manifesto. O empacotador agora executa --runtime-check no artefato real, com PATH sem ferramentas de desenvolvimento, e compara as versões importadas yt-dlp/EJS com o lock. Verifica scripts EJS e execução Node offline. Isso confirma dependências do pacote, não acesso público ao YouTube.

Permanecem yt-dlp 2026.8.19, EJS 0.8.0 e Node 24.19.0; a consulta oficial não encontrou estável posterior. Não houve reinstalação de pacotes nem alteração de runtime/modelo. O novo BUILD.json inclui o diagnóstico do executável e hashes das partes. Não misturar instaladores. Relatório: YOUTUBE-DIAGNOSTIC-0.8.1.md. Não instalar automaticamente; instalação limpa e licenças de redistribuição permanecem pendentes.

Os 2.009 recursos imutáveis da nova distribuição foram comparados por tamanho e hash com a r2 e ligados via NTFS; 4.403.349.739 bytes de cópias duplicadas foram liberados. Catálogos permanecem independentes. O instalador gerado tem 2.992.980.315 bytes em três partes; EXE portátil SHA-256 1d9538cd4077e274599e740c59b697ea7f3d207050123163f28ae58554039741. Detalhes em checkpoints/v0.8.1-youtube-test/artifacts.json.


# Correção 0.9.12.2 — revisão de áudio

MCI 304 comprovado em caminho longo real, WAV íntegro; WaveDevice usa waveOut com PCM via Python Unicode, buffers limitados e relógio nativo. UI/FFmpeg/atempo/motores intactos. Fonte e EXE `dist/HorizonteDownloader-0.9.12.2-final` aprovados; 86/88 regressões, duas falhas visuais iguais à base. Sem ASR novo; 0.9.12 preservada. Ver RELEASE-0.9.12.2.md e checkpoints/v0.9.12.2/validation.json. Nova candidata com estado próprio e snapshot do histórico; host QA próprio não registrado. Companion atual continua na candidata anterior; ativação separada fora deste escopo. Validação humana pendente.


## Consolidação 0.9.12.4 — 23/10/2026

0.9.12.4: tools/build_code_update.py --version 0.9.12.4 --qa --qa-host com.horizonte.downloader.qa091224 --advanced-runtime --output-dir dist/HorizonteDownloader-0.9.12.4. Já compilada e entregue: NÃO repetir o número. package_advanced_runtime empacota Python standalone/bibliotecas/modelos/NLTK por hardlinks imutáveis; destino deve ser novo. Configuração relativa advanced-runtime.json permite caminho de instalação próprio.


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
