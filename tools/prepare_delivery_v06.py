"""Verify immutable artifacts and consolidate measured 0.6 release evidence."""
import hashlib,json,os,re,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parent.parent
def read(name):return json.loads((ROOT/name).read_text(encoding='utf-8'))
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):h.update(block)
    return h.hexdigest()
def main():
    backup=sorted((ROOT.parent/'backups').glob('HorizonteDownloader-0.5-before-0.6-*'))[-1]
    original=json.loads((backup/'BACKUP.json').read_text(encoding='utf-8'));old=Path(original['source'])
    for name,digest in original['verified_sha256'].items():assert sha(old/name)==digest,name
    assert (backup/'project-complete.zip').stat().st_size==original['bytes'] and original['archive_crc_verified']
    core=['app/worker.py','app/catalog.py','app/verification.py','app/runtime.py','app/vimeo.py','app/playlists.py','app/playlist_queue.py','app/progress.py','app/storage.py','app/history_view.py','app/desktop.py','app/worker_stdio.py','app/theme.py','app/visuals.py']
    for name in core:assert sha(ROOT/name)==sha(old/name),name
    exe=ROOT/'dist/HorizonteDownloader-0.6/HorizonteDownloader-0.6.exe';payload=ROOT/'installer/payload'
    assert sha(exe)==sha(payload/exe.name)
    manifest=read('installer/payload-manifest.json')
    needles=[value.encode(encoding) for value in ('C:/Users/phcbr','C:/Users/phcbr'.replace('/',chr(92)),'E:/Automações','E:/Automações'.replace('/',chr(92))) for encoding in ('utf-8','utf-16-le')]
    for entry in manifest:
        path=payload/entry['file'];assert path.resolve().is_relative_to(payload.resolve())
        assert path.stat().st_size==entry['bytes'] and sha(path)==entry['sha256'],entry['file']
        # Model weights and runtime DLLs are covered by exact provenance hashes;
        # scan executable/config/source notices for private developer paths.
        if path.suffix.lower() not in ('.exe','.dll','.pyd','.py','.json','.txt','.md','.zip'):continue
        with path.open('rb') as stream:
            tail=b''
            for chunk in iter(lambda:stream.read(1024*1024),b''):
                data=tail+chunk;assert not any(needle in data for needle in needles),entry['file'];tail=data[-128:]
    for name,entry in read('models/model-manifest.json')['files'].items():
        assert next(row for row in manifest if row['file']=='_internal/models/whisper-turbo/'+name)['sha256']==entry['sha256']
    for name,entry in read('gpu-runtime/provenance.json')['files'].items():
        assert next(row for row in manifest if row['file']=='_internal/gpu-runtime/'+name)['sha256']==entry['sha256']
    target=ROOT/'distribuicao';target.mkdir(exist_ok=True);artifacts=[]
    for path in sorted((ROOT/'installer-output-test').glob('HorizonteDownloader_Setup_0.6*')):
        if path.suffix not in ('.exe','.bin'):continue
        dest=target/path.name
        if not dest.exists():
            # Generated installers are immutable; same-volume links avoid another
            # multi-gigabyte copy. Moving the delivery folder remains safe.
            try:os.link(path,dest)
            except OSError:shutil.copy2(path,dest)
        assert os.path.samefile(path,dest) or sha(path)==sha(dest)
        artifacts.append(dict(path=str(dest),bytes=dest.stat().st_size,sha256=sha(dest)))
    assert any(item['path'].endswith('.exe') for item in artifacts)
    shutil.copytree(ROOT/'installer/licenses',target/'licenses',dirs_exist_ok=True);shutil.copy2(ROOT/'THIRD-PARTY.md',target/'THIRD-PARTY.md')
    (target/'LEIA-ME.txt').write_text('''Horizon Downloader 0.6 — candidato para validação

Mantenha HorizonteDownloader_Setup_0.6.exe e TODOS os arquivos .bin desta
pasta juntos. Execute o .exe para instalar. Não é necessário instalar Python,
FFmpeg, CUDA nem baixar o modelo separadamente. O driver NVIDIA não é incluído;
computadores sem GPU compatível usam CPU. A transcrição roda localmente.

A instalação e os dados da 0.6 são separados da 0.5 durante esta fase.
Para migrar ou compartilhar, copie a pasta de distribuição inteira.
O instalador não possui assinatura digital; o Windows poderá exibir aviso.
Não desative proteções do Windows. Consulte RELEASE-0.6.md para testes,
limitações da instalação e auditoria de redistribuição pendente.
''',encoding='utf-8')
    tests=(ROOT/'tests-v06.log').read_text(encoding='utf-8-sig',errors='replace');assert 'OK (skipped=1)' in tests
    count=int(re.search(r'Ran (\d+) tests',tests)[1])
    reports={
        'short_source':'transcription-validation-source.json','long_source':'transcription-validation-source-long.json',
        'frozen_transcription':'transcription-validation-frozen.json','source_ui':'transcription-ui-source.json',
        'frozen_ui':'transcription-ui-frozen.json','error_paths':'transcription-failures.json',
        'quantization':'compute-evaluation-v06.json','package':'data/installer-package-check/result.json',
        'windowed_worker':'data/windowed-worker-check/report.json','download_history_ui':'data/visual-validation/report.json',
        'local_single':'data/validation-0.6/report.json','local_playlists':'data/playlist-validation-0.6/report.json',
        'local_compatibility':'data/compatibility-0.6/report.json','local_vimeo':'data/vimeo-validation/report.json',
        'licenses':'installer/license-audit.json',
        'automatic_cpu_fallback':'transcription-auto-cpu.json','public_transcription':'transcription-public.json',
        'public_platform_analysis':'data/platform-check-0.6/report.json'}
    results={key:read(name) for key,name in reports.items()}
    results['long_source']=[item for item in results['long_source'] if item.get('duration',0)>=600]
    results['original_location']=read('original-0.5-location.json')
    for key in ('short_source','frozen_transcription','error_paths'):assert all(item['passed'] for item in results[key])
    assert results['frozen_ui']['passed'] and results['source_ui']['passed']
    life=sorted((ROOT/'data/installer-lifecycle').glob('*/result.json'))
    if life:results['installer_lifecycle']=json.loads(life[-1].read_text(encoding='utf-8'))
    changed=[]
    for folder in ('app','tools','tests','installer'):
        for path in (ROOT/folder).glob('*'):
            if path.is_file() and path.suffix in ('.py','.txt','.iss','.md'):
                before=old/path.relative_to(ROOT)
                if not before.exists() or sha(path)!=sha(before):changed.append(path.relative_to(ROOT).as_posix())
    for name in ('main.py','requirements.txt','requirements.lock.txt','README.md','THIRD-PARTY.md','Abrir.cmd'):changed.append(name)
    report=dict(version='0.6',candidate_only=True,project=str(ROOT),executable=str(exe),installer=str(target/'HorizonteDownloader_Setup_0.6.exe'),installer_artifacts=artifacts,distribution_bytes=sum(item['bytes'] for item in artifacts),backup=str(backup/'project-complete.zip'),backup_bytes=original['bytes'],backup_crc_verified=True,original_05_hashes_preserved=True,unchanged_core=core,changed_files=sorted(set(changed)),unit_tests=dict(total=count,passed=count-1,skipped=1,failed=0),payload_files_verified=len(manifest),no_private_development_paths_in_scanned_payload=True,model_manifest=read('models/model-manifest.json'),gpu_runtime_manifest=read('gpu-runtime/provenance.json'),clean_windows_tested=False,rtx2060_tested=False,formal_accuracy_test=False,public_platform_downloads_retested=False,preview_character_limit=250000,results=results)
    (ROOT/'release-report-0.6.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({key:report[key] for key in ('project','executable','installer','distribution_bytes','unit_tests','backup')},ensure_ascii=True,indent=2))
if __name__=='__main__':main()
