"""Assemble the local QA report/checkpoint without changing production code."""
import hashlib,json,subprocess,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'checkpoints/v0.9.10.3';DATA=ROOT/'data/companion-09103'
DIST=ROOT/'dist/HorizonteDownloader-0.9.10.3-final'
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def write(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT).decode('utf-8').strip()
def relative(p):return p.relative_to(ROOT).as_posix()

checkpoint=read(ROOT/'CHECKPOINT.json');compiled=read(ROOT/'build-source-manifest.json')
missing=[f for f in checkpoint['additional_artifacts'] if not (ROOT/f).is_file()]
assert all(sha(ROOT/f)==h for f,h in compiled['source_files'].items())
exe=DIST/'HorizonteDownloader-0.9.10.3.exe';digest=sha(exe)
assert digest==compiled['exe_sha256']
assert sha(ROOT/'dist/HorizonteDownloader-0.9.10.2/HorizonteDownloader-0.9.10.2.exe')=='ab1063fe1bce89ef0ea4b7c64513b2c959ad82611ec20a09bd440fd7cc7e480e'
assert sha(ROOT/'dist/HorizonteDownloader-0.9.10.3/HorizonteDownloader-0.9.10.3.exe')=='307428409b80911899c520b300fb06b549e66d06cc436e0b957fb040f11ec8ef'
registration=read(DATA/'registry-final-applied.json');assert registration['stable_unchanged']
for name,target in [('registry-final-plan.json','registration-final-plan.json'),('registry-final-applied.json','registration-final-applied.json')]:write(OUT/target,read(DATA/name))
unit=read(DATA/'unit-files-final/validation.json');assert unit['cases']==428
retries=read(DATA/'unit-files-final/isolated-retries.json');assert all(x['passed'] for x in retries)
unit.update(isolated_retries=retries,final_counts=dict(total=428,passed=426,skipped=1,known_baseline_failures=1),known_baseline_failure='test_review_0981 ring ink: 1.5px vs tolerance1; reproduced on prior baseline in checkpoints/v0.9.10.2/baseline-ring.log')
write(OUT/'unit-validation.json',unit)
paths=dict(speaker='speaker/validation.json',speech_language='language/validation.json',language_guard='language/guard-validation.json',audio_tracks='audio-tracks/validation.json',formats_and_mix_source='formats-source/validation.json',layout='visual-source/validation.json',concurrent_asr_validation_build='brave-real/validation.json',final_result_workflow='brave-final-binary/validation.json',final_formats='formats-final-binary/validation.json',final_review='final-frozen-review/validation.json',native_brave='brave-native-release/validation.json',native_edge='edge-native-release/validation.json')
checks={name:read(DATA/path) for name,path in paths.items()};assert all(x['passed'] for x in checks.values())
checks['final_result_workflow'].update(application_directory=str(DIST),application_sha256=digest,test_arguments=['--resume-results','--no-shell-actions'])
assert len(checks['layout']['layouts'])==72
limitations=['Exact The Last of Us video and public YouTube/Mix extraction not reproduced; controlled metadata/media evidence is distinct from public extraction.',
 'Concurrent real ASR/alignment/diarization executed in validation build; unchanged workers and saved outputs reused for final binary tests, without repeated inference.',
 'Native popup opened by API with active-page emulation; physical toolbar gestures and Chrome not tested.',
 'External shell media-player/folder launches skipped in Companion integration; project restoration and full clipboard hash were tested.',
 'Identical generic-media ID/basename across formats can reuse an output name; final format tests use distinct media IDs and confirm all outputs remain available.',
 'Known preexisting ring-pixel assertion; 47 historical portable references are currently absent; the older report recorded six and the cause/time of the difference is unestablished.']
write(OUT/'validation.json',dict(version='0.9.10.3',technical_candidate=True,human_approval=False,unit_summary=unit['final_counts'],checks=checks,clean_hidden_smoke=read(OUT/'clean-hidden-smoke.json'),limitations=limitations))

payload=[p for p in DIST.iterdir() if p.is_file()]+[p for p in (DIST/'companion').rglob('*') if p.is_file()]+[p for p in (DIST/'_internal/translations').glob('*') if p.is_file()]
build=dict(version='0.9.10.3',status='technical QA candidate',source_commit='87d525f',application=str(exe),exe_sha256=digest,application_builds=2,host_builds=1,reason_for_second_application_build='Final audit found filtering of explicit manual audio alternatives; corrected before delivery. Validation executable retained separately.',validation_executable='dist/HorizonteDownloader-0.9.10.3/HorizonteDownloader-0.9.10.3.exe',validation_exe_sha256='307428409b80911899c520b300fb06b549e66d06cc436e0b957fb040f11ec8ef',payload_files={relative(p):sha(p) for p in payload},models_or_environments_installed=False,source_matches_compilation=True)
write(OUT/'build.json',build)

report=f'''# Horizonte Downloader 0.9.10.3 — candidata de teste

As cinco correções foram implementadas. Esta é uma candidata técnica para avaliação, sem aprovação humana nem substituição da instalação estável.

## Pasta correta para usar

Executável final:

```text
{exe}
```

Abra também pelo arquivo **Abrir Horizonte 0.9.10.3.cmd** na mesma pasta. No Brave, selecione **Carregar sem compactação** e informe:

```text
{DIST/'companion/extension'}
```

Confirme **0.9.10.3** no gerenciador de extensões. Recarregar uma extensão vinculada a uma pasta anterior continua carregando aquela pasta. O ID permanece mngcnjnknimoicjclmkmmkphgekjpepb; versões com o mesmo ID precisam de perfis separados para coexistir. O assistente do executável final aponta para sua própria pasta.

Use a pasta com sufixo **-final**. A pasta dist/HorizonteDownloader-0.9.10.3 contém a compilação de validação preservada, que revelou a regressão da seleção manual; não é a entrega final.

## Causas e correções

| Componente | Causa investigada | Resultado |
|---|---|---|
| Rolagem | Mix acrescentava controles, aviso extenso e ações empilhadas ao conteúdo que já se aproximava do limite de 600 CSS px. Títulos longos aumentavam a altura. | Quantidade e formato compartilham uma linha no Mix; ações secundárias compartilham uma linha em coleções; aviso secundário abre detalhes e mensagens de aceite duplicadas cedem lugar ao card real. Largura de 380 px, fontes e botões preservados. Sem esconder o conteúdo por overflow global. |
| Áudio | A escolha automática seguia a preferência do extrator sem aplicar uma política explícita de faixa original. Isso foi reproduzido com metadados controlados; a causa do vídeo público específico não foi confirmada. | Preferência explícita de áudio, quando fornecida, precede a original identificável. Português de Portugal e brasileiro permanecem distintos. Qualidades da faixa correta são mantidas. A lista manual conserva faixas alternativas e uma escolha manual explícita continua valendo. |
| Idioma | O fluxo anterior aceitava o idioma da primeira transcrição de bloco, que podia começar sem diálogo. | Até cinco regiões limitadas são examinadas com o Whisper/VAD existentes. Exige fala e consistência; silêncio e evidência inconclusiva produzem mensagem clara. Idioma manual e checkpoint salvo são respeitados. O avançado continua restrito a português e não cai silenciosamente no simples. |
| Locutor | A atualização reconstruía o documento, reposicionava o cursor e podia agrupar a fala com a vizinha após a mudança de identificação. | Clique aplica imediatamente; botão de confirmação removido. IDs, documento original, timestamps e limites são preservados. Segmentos atribuídos não são reagrupados. Seleção, destaque e âncora de leitura são restaurados considerando que a rolagem do editor é medida em linhas. Pode trocar novamente, salvar, reabrir e desfazer. |
| Formatos | O select nativo não seguia os estados visuais do Companion. | Dropdown escuro sobreposto, ícones de vídeo/áudio, sigla, confirmação e verde-menta. Quatro formatos, clique, teclado, Escape, clique fora e retorno do foco. A lógica de conversão existente é reutilizada. |

Quando os metadados não identificam uma original confiável, o fallback conserva a escolha do extrator. Isso **não garante** a mesma faixa que o navegador está reproduzindo. O idioma de reconhecimento manual também não deve ser confundido com escolha de faixa de áudio. Não foi criada uma nova tela de preferências.

Diagnósticos separam idioma solicitado para reconhecimento, idioma detectado, campo de idioma da mídia e IDs/idiomas das faixas efetivamente selecionadas. Os registros novos não incluem cookies ou tokens. Metadados devolvidos pelo extrator podem refletir sua normalização ou seleção preliminar; o arquivo final é a evidência efetiva. Uma retomada conserva o idioma já salvo; uma nova tarefa permite reavaliar a detecção inicial.

## Evidências dos testes

- **Locutores:** mesma âncora vertical de 513 px antes e após três trocas; seleção e limites de grupos preservados; salvamento, reabertura, desfazer e sobreposição aprovados. Fixture em widgets Qt reais, sem IA nova.
- **Idioma:** Whisper/VAD reais reconheceram português desde o início e após 55 s de introdução instrumental sintetizada ou silêncio; distinguiram inglês e recusaram silêncio sem fala. Evidência conflitante foi recusada pelo teste de consenso. Amostras de fala sintetizadas, não o vídeo de The Last of Us.
- **Restrição avançada:** worker real recusou inglês e áudio inconclusivo sem gerar transcrição simples de substituição; escolha manual em português concluiu.
- **Faixas:** HTTP, yt-dlp, FFmpeg e verificação de PCM reais com metadados controlados. Original de 440 Hz permaneceu nos quatro formatos; preferência pt-PT produziu 660 Hz; pt-BR explícito na extração para transcrição produziu 880 Hz. Cada execução final usou nomes novos. A seleção manual alternativa tem regressão específica.
- **Coleções:** enumeração de Mix controlada com limites 10/20, um item indisponível e 9/19 transferências M4A reais concluídas pela fila sequencial existente. Transporte de limites 10/20/50/100 e playlist RSS local aprovados no Companion.
- **Interface:** 72 combinações de estado, contexto, título e idioma; maior altura de conteúdo 593 CSS px. Popup nativo ativo no Brave/Edge com título longo: vídeo 539, playlist 563, Mix 575 e transcrição 553 px. Pode haver arredondamento de 1 px no documento sob escala de 150% do Windows; não houve barra visível ou corte de ações nas capturas.
- **Menu nativo:** abertura, limites do overlay, teclado e foco aprovados no Brave e Edge; Escape e clique fora também aprovados no teste de DOM em navegador. Capturas nativas reais abaixo.
- **Concorrência:** a compilação de validação executou ASR, alinhamento e diarização reais com downloads nos dois sentidos de início; workers com PIDs diferentes, progressos separados, fechamento/reabertura do popup, execução oculta e falhas independentes. Cópia Unicode de 280.664 caracteres conferiu por SHA-256 e o projeto original do teste foi restaurado.
- **Executável final:** novos downloads MP4/MKV/MP3/M4A pelo menu, todos disponíveis em suas tarefas; restauração dos projetos salvos, cópia completa, início discreto com app encerrado, janela oculta e restrição de idioma aprovados. Resultados de IA foram reutilizados porque os workers de IA não mudaram com a correção final da seleção manual. Player nativo, velocidades, waveform, seleção, exportação e desfazer passaram novamente na compilação final.
- **Fila limpa:** depois do arquivamento, host compilado respondeu CONNECTED por IPC real com janela oculta, fila e histórico vazios. O aplicativo foi encerrado ao terminar.
- **Regressão:** 428 execuções de casos Python: 426 passaram, 1 pulado e 1 falha visual histórica do centro do anel (1,5 px versus tolerância de 1 px), já reproduzida no baseline. Dois testes sensíveis a estilo/foco passaram na repetição isolada. Contratos JavaScript: 23; eventos de fonte: 7.

## Capturas

- [Mix no popup nativo final](../../data/companion-09103/brave-native-release/native-mix.png).
- [Dropdown aberto no popup nativo final](../../data/companion-09103/brave-native-release/native-format-menu.png).
- [Editor antes da atribuição, fixture Qt](../../data/companion-09103/speaker/before.png) e [após Locutor 2, mesma posição](../../data/companion-09103/speaker/speaker_02.png).
- [Revisão na compilação final](../../data/companion-09103/final-frozen-review/ux0983-pt_BR-1672-review.png).

Os caminhos acima são relativos à raiz do projeto; as evidências completas estão em data/companion-09103. Fixtures de composição não foram apresentadas como downloads públicos. Os popups nativos foram abertos por API com emulação de página ativa, sem simular o clique físico na barra.

## Preservação, arquivos e checkpoint

Host exclusivo **com.horizonte.downloader.qa091003**, registrado para o executável na pasta final. Os 36 registros/vistas de produção e QA anteriores foram comparados antes/depois e permaneceram iguais. A 0.9.10.2 mantém o SHA-256 ab1063fe1bce89ef0ea4b7c64513b2c959ad82611ec20a09bd440fd7cc7e480e. Sem instalador novo, modelos novos ou ambientes duplicados.

Foram necessárias duas compilações do aplicativo: a de validação e a final que corrigiu a remoção das alternativas manuais encontrada na auditoria. Ambas foram preservadas. O host foi compilado uma vez. Nenhuma alteração de código de produção ocorreu após a compilação final; seus fingerprints foram conferidos.

SHA-256 final: **{digest}**.

Arquivos principais: app/speaker_assignment.py e transcription_project.py; audio_tracks.py, catalog.py, worker.py, queue_view.py e encaminhamentos de preferências; speech_language.py, transcription.py, advanced_engine.py e o backend existente; popup.html/css/js, format-picker.js e messages.js; traduções, versões e ferramentas de build/registro/teste. Lista completa em checkpoints/v0.9.10.3/changed-files.json.

Branch **fix/0.9.10.3-stability**. Segurança **v0.9.10.3-prechange**, código validado em a5723be, revisão final **v0.9.10.3-final-prebuild** / 87d525f e entrega **v0.9.10.3-candidate**. Não reutilizar este número em outra entrega.

Fila entregue limpa; registros/projetos de testes preservados em **qa-state-validation-20261021-final** dentro da pasta final. Exportações novas continuam em qa-state/exports; exportações da primeira validação continuam na pasta original. Projetos arquivados e originais imutáveis foram conferidos. Destinos iniciais: Downloads/Horizonte Downloader QA 0.9.10.3 e subpasta Transcrições. Preserve o workspace indicado em advanced-runtime.json, que contém os ambientes/modelos existentes.

## Pendências e limites

O vídeo específico de The Last of Us e a seleção pública de múltiplas faixas no YouTube não foram reproduzidos. Não se atribui a causa desse caso apenas ao título PT-BR nem se declara teste público concluído. Chrome, clique físico na barra e ações externas de player/Explorer nesta rodada ficam pendentes; abertura do projeto e cópia foram testadas.

Um teste com a mesma mídia genérica/mesmo identificador em vários formatos expôs reutilização de basename: remux para MKV pode consumir o MP4 intermediário com aquele nome. A entrega dos quatro formatos foi validada com IDs distintos, confirmando todos os resultados acessíveis. Essa limitação de colisão do motor existente foi documentada, sem ampliar esta atualização para refatorar o mecanismo de nomes.

Títulos excepcionalmente extensos, erros longos, telas menores e zoom alto ainda podem exigir rolagem natural; conteúdo essencial permanece acessível. A auditoria histórica global continua parcial: o relatório anterior registrava seis referências ausentes; o inventário atual encontrou 47 (5 da 0.9.8.5, 20 da 0.9.9.1, 1 da 0.9.9 e 21 da 0.9.9.2). Não foi estabelecido o momento nem a causa da diferença. Esta atualização não emitiu comandos de exclusão ou movimentação dessas pastas. Todos os hashes esperados foram preservados, sem ocultar as ausências. Isso não demonstra ausência das instalações separadas em Programs. A falha histórica do anel também permanece documentada, sem modificar uma área fora do escopo.

Consulte checkpoints/v0.9.10.3/validation.json, build.json, registration-final-applied.json, delivery-state.json e artifact-audit.json. As novas propostas de layout da aba Baixar permanecem fora desta versão.
'''
# Report resides at repository root, so use repository-relative evidence links.
report=report.replace('(../../data/','(data/')
(ROOT/'RELEASE-0.9.10.3.md').write_text(report,encoding='utf-8')
readme=f'Horizonte Downloader 0.9.10.3 — candidata de teste\n\nAbrir Horizonte 0.9.10.3.cmd\nCompanion: {DIST / "companion/extension"}\n\nUse esta pasta com sufixo -final. Host QA próprio; registros anteriores preservados.\nRelatório: {ROOT / "RELEASE-0.9.10.3.md"}\nSHA-256: {digest}\n\nFila limpa; testes arquivados, resultados preservados. Não apagar modelos, ambientes ou pastas de versões anteriores.\n'
(DIST/'LEIA-ME-0.9.10.3.txt').write_text(readme,encoding='utf-8')
(DIST/'HorizonteDownloader-0.9.10.3.exe.sha256').write_text(digest+'  HorizonteDownloader-0.9.10.3.exe\n',encoding='ascii')
(ROOT/'dist/HorizonteDownloader-0.9.10.3/LEIA-ME-VALIDACAO.txt').write_text('Compilação de validação preservada. Use a entrega final em '+str(DIST)+'\n',encoding='utf-8')
prefix='''# 0.9.10.3 — candidata final corretiva

Entrega: dist/HorizonteDownloader-0.9.10.3-final; host exclusivo .qa091003, anteriores preservados. Não entregar a compilação de validação na pasta sem -final. Um clique por locutor com âncora de leitura; seleção automática de áudio original sem remover alternativas manuais; idioma com VAD/Whisper em múltiplas regiões; Companion compacto e dropdown vetorial. Fonte final 87d525f; tag de entrega v0.9.10.3-candidate. Duas compilações do app justificadas por regressão manual encontrada na auditoria; uma do host. Não reutilizar a versão, duplicar modelos/envs ou alterar hosts anteriores. 428 casos: 426 pass, 1 skip, 1 falha histórica do anel. Native Brave/Edge, formatos e revisão finais passaram; ASR/concorrência reais da validação reutilizados com workers inalterados. Fila final limpa; testes arquivados, exportações preservadas. Chrome/gestos físicos/extração pública do vídeo específico pendentes. O inventário atual encontra 47 referências portáteis antigas ausentes, ante seis no relatório anterior; causa/momento não estabelecidos. Os hashes esperados continuam no checkpoint. Ler RELEASE-0.9.10.3.md; sem aprovação humana.

'''
for name in ('AGENTS.md','PROJECT_STATE.md'):
    p=ROOT/name;previous=subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT)
    current=p.read_bytes();assert current==previous or current.startswith(b'# 0.9.10.3') and current.endswith(previous)
    p.write_bytes(prefix.replace('\n','\r\n').encode('utf-8')+previous)

payload=[p for p in DIST.iterdir() if p.is_file()]+[p for p in (DIST/'companion').rglob('*') if p.is_file()]+[p for p in (DIST/'_internal/translations').glob('*') if p.is_file()]
build['payload_files']={relative(p):sha(p) for p in payload};write(OUT/'build.json',build)
previous={k:v for k,v in checkpoint['additional_artifacts'].items() if k.startswith('dist/HorizonteDownloader-0.9.10.2/')};previous[checkpoint['executable']]=checkpoint['executable_sha256']
assert all((ROOT/f).is_file() and sha(ROOT/f)==h for f,h in previous.items())
missing=[f for f in checkpoint['additional_artifacts'] if not (ROOT/f).is_file()]
assert len(missing)==47,missing
write(OUT/'artifact-audit.json',dict(current_payload_verified=True,current_files=build['payload_files'],previous_09102_verified=previous,historical_missing_current=missing,older_report_missing_count=6,cause_and_time_unestablished=True,expected_hashes_preserved=True,historical_global_audit_complete=False,preflight_binary_preserved=True,source_matches_final_compilation=True))

git('add','AGENTS.md','PROJECT_STATE.md','RELEASE-0.9.10.3.md','build-source-manifest.json','tools','checkpoints/v0.9.10.3')
names=git('diff','--name-only','v0.9.10.3-prechange').splitlines();write(OUT/'changed-files.json',dict(baseline='v0.9.10.3-prechange',files=sorted(set(names)|{'CHECKPOINT.json','checkpoints/v0.9.10.3/changed-files.json'})))
git('add','checkpoints/v0.9.10.3/changed-files.json')
tracked=subprocess.check_output(['git','ls-files','-z'],cwd=ROOT).decode('utf-8').strip('\0').split('\0')
bundle=DIST/'HorizonteDownloader-0.9.10.3-fontes.zip'
with zipfile.ZipFile(bundle,'w',zipfile.ZIP_DEFLATED) as z:
    for f in tracked:
        if f!='CHECKPOINT.json' and (ROOT/f).is_file():z.write(ROOT/f,f)
checkpoint['additional_artifacts'][checkpoint['executable']]=checkpoint['executable_sha256']
checkpoint['additional_artifacts'].update(build['payload_files'])
checkpoint['additional_artifacts'][relative(bundle)]=sha(bundle)
checkpoint['additional_artifacts']['dist/HorizonteDownloader-0.9.10.3/HorizonteDownloader-0.9.10.3.exe']='307428409b80911899c520b300fb06b549e66d06cc436e0b957fb040f11ec8ef'
checkpoint.update(version='0.9.10.3',application_version='0.9.10.3',baseline_tag='v0.9.10.3-candidate',based_on_tag='v0.9.10.3-prechange',executable=relative(exe),executable_sha256=digest,validation_manifest='checkpoints/v0.9.10.3/validation.json',source_bundle=relative(bundle),source_bundle_sha256=sha(bundle),approval='Technical QA candidate only. Final binary, four formats, real IPC hidden/clean, native Brave/Edge geometry, keyboard and review verified. Real concurrent ASR evidence from validation build retained; final binary reused saved inference. Known historical ring-pixel failure, 47 currently missing historical portable references (six in the older report; difference unexplained), public exact-video/Chrome/physical gestures and shell launches remain documented. No human approval.',source_files={f:sha(ROOT/f) for f in tracked if f!='CHECKPOINT.json' and (ROOT/f).is_file()})
write(ROOT/'CHECKPOINT.json',checkpoint)
git('add','CHECKPOINT.json')
print(json.dumps(dict(report=str(ROOT/'RELEASE-0.9.10.3.md'),executable=str(exe),extension=str(DIST/'companion/extension'),source_bundle=str(bundle),source_files=len(checkpoint['source_files']),sha256=digest),ensure_ascii=False))
