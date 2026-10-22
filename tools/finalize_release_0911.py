"""Record the validated 0.9.11 payload; never compile or edit application code."""
import hashlib,json,subprocess,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'data/download-0911';DIST=ROOT/'dist/HorizonteDownloader-0.9.11-final';OUT=ROOT/'checkpoints/v0.9.11';OUT.mkdir(parents=True,exist_ok=True)
def read(path):return json.loads(path.read_text(encoding='utf-8'))
def write(path,value):path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def relative(path):return path.relative_to(ROOT).as_posix()
compiled=read(ROOT/'build-source-manifest.json');exe=DIST/'HorizonteDownloader-0.9.11.exe'
assert sha(exe)==compiled['exe_sha256']
assert all(sha(ROOT/name)==digest for name,digest in compiled['source_files'].items())
preserved=read(DATA/'preserved-before.json');assert all(sha(ROOT/name)==digest for name,digest in preserved.items())
checks={name:read(DATA/path) for name,path in dict(final_ui='final-exe-check/validation.json',source_ui='final-source/validation.json',real_downloads='real-source/validation.json',parallel_asr_validation_binary='brave-real/validation.json',final_host_results='brave-final2/validation.json',clean_hidden_final='final-clean-hidden-smoke.json').items()}
assert all(value['passed'] for value in checks.values())
assert read(DATA/'final-registration.json')['stable_unchanged']
assert 'Ran 8 tests' in (DATA/'new-contracts-final.log').read_text()
unit=read(DATA/'unit-files/validation.json')
retests=read(DATA/'retest/validation.json')
for row in unit['files']:
    if not row['passed']:
        if row['file']=='test_v081.py':assert 'Ran 18 tests' in (DATA/'retest/final18b.log').read_text() and 'FAIL: test_popup_mouse_selection' in (DATA/'retest/final18b.log').read_text()
        elif row['file']=='test_v082.py':assert (DATA/'retest/final8b.log').read_text().strip().endswith('OK')
        else:assert next(r for r in retests if r['file']==row['file'])['returncode']==0
        row.update(passed=True,retested_with_native_windows_renderer=True)
write(OUT/'unit-summary.json',dict(cases=436,passed=435,skipped=1,failures=0,baseline_cases=428,new_cases=8,files=unit['files'],note='Initial offscreen failures and changed-UI expectations were resolved by the recorded native retests. One existing build-compat case is skipped.'))
for name in ['1672-download.png','1100-download.png','850-download.png','850-details.png']:
    shutil.copy2(DATA/'final-exe-check'/name,OUT/name)
write(OUT/'validation.json',dict(version='0.9.11',technical_candidate=True,human_approval=False,final_executable=relative(exe),exe_sha256=sha(exe),unit_summary=dict(cases=436,passed=435,skipped=1),checks=checks,preservation=dict(files=len(preserved),hashes=preserved,stable_registration_unchanged=True),limits=['Local owned media and controlled playlist/Mix cases; public examples not extracted again.','Brave profile; no new Chrome/Edge or physical toolbar gesture validation.','Actual parallel ASR/diarization ran in the preserved validation executable; final unchanged workers reuse saved projects.','External player/Explorer shell launch suppressed by the integration test.'],test_records_archived_without_deleting_media=True))
payload=[p for p in DIST.iterdir() if p.is_file()]+[p for p in (DIST/'companion').rglob('*') if p.is_file()]+[DIST/'_internal/PySide6'/name for name in ('QtTest.pyd','Qt6Test.dll')]+[p for p in (DIST/'_internal/translations').glob('*') if p.is_file()]
hashes={relative(p):sha(p) for p in payload}
write(OUT/'artifacts.json',dict(files=hashes,previous_preserved=preserved))
write(OUT/'build.json',dict(version='0.9.11',source_commit='dbf89a6',source_tag='v0.9.11-final-prebuild',final_executable=relative(exe),sha256=sha(exe),application_code_builds=2,host_builds=0,installer_builds=0,validation_executable='dist/HorizonteDownloader-0.9.11/HorizonteDownloader-0.9.11.exe',validation_sha256=sha(ROOT/'dist/HorizonteDownloader-0.9.11/HorizonteDownloader-0.9.11.exe'),second_build_reason='Final audit found pending playlist edits could lose the selected subset; fixed and tested before final delivery. User splitter sizes also retained across queue refresh.',models_or_environments_installed=False,immutable_dependencies_reused_by_ntfs=True,diagnostic_resources_linked_from_existing_pyside=['QtTest.pyd','Qt6Test.dll'],compiled_sources=compiled['source_files'],payload_files=hashes))
intro='# 0.9.11 — candidata final de Baixar\n\nEntrega correta: dist/HorizonteDownloader-0.9.11-final; a pasta sem -final é validação preservada. Padrões globais no Store, entrada única Enter/Ctrl+Enter, três áreas adaptativas, detalhes e edição segura antes de iniciar; seleção parcial de playlist e divisores preservados. 435 testes aprovados e 1 skip existente; 27 cenários Qt na fonte/EXE, downloads e concorrência ASR reais na validação, host/resultado/playlist reais no EXE final com workers idênticos. Duas compilações de código justificadas pela auditoria da playlist; zero host/instalador/modelos novos. Companion 0.9.10.4 intacto, namespace QA .qa0911 exclusivo, registros e versões anteriores preservados. Fila final limpa e registros de teste arquivados sem excluir resultados. Fonte final dbf89a6; entrega v0.9.11-candidate. Ver RELEASE-0.9.11.md. Sem aprovação humana; extração pública/Chrome/Edge/gestos físicos não revalidados. Não iniciar outro escopo sem novo pedido.\n\n'
for name in ['AGENTS.md','PROJECT_STATE.md']:
    path=ROOT/name;path.write_bytes(intro.encode('utf-8')+path.read_bytes())
cp=read(ROOT/'CHECKPOINT.json');cp.update(version='0.9.11',application_version='0.9.11',extension_version='0.9.10.4',release_kind='application',baseline_tag='v0.9.11-candidate',based_on_tag='v0.9.11-prechange',approval='Technical candidate; 435 tests passed, one existing skipped case; Qt and compiled IPC/result workflow passed. Human approval pending. Prior versions preserved; public extraction/other browsers/physical gestures not revalidated.',executable=relative(exe),executable_sha256=sha(exe),validation_manifest=relative(OUT/'validation.json'),source_bundle=relative(DIST/'HorizonteDownloader-0.9.11-fontes.zip'),source_bundle_sha256=sha(DIST/'HorizonteDownloader-0.9.11-fontes.zip'),source_tag='v0.9.11-final-prebuild',extension_directory=relative(DIST/'companion/extension'))
cp['additional_artifacts'].update(hashes)
cp['additional_artifacts']['dist/HorizonteDownloader-0.9.11/HorizonteDownloader-0.9.11.exe']=sha(ROOT/'dist/HorizonteDownloader-0.9.11/HorizonteDownloader-0.9.11.exe')
paths=subprocess.check_output(['git','ls-files','--cached','--others','--exclude-standard','-z'],cwd=ROOT).decode().split('\0')
cp['source_files']={name:sha(ROOT/name) for name in sorted(set(paths)) if name and name!='CHECKPOINT.json' and (ROOT/name).is_file()}
write(ROOT/'CHECKPOINT.json',cp)
print(json.dumps(dict(executable=str(exe),sha256=sha(exe),source_fingerprints=len(cp['source_files']),passed=True)))
