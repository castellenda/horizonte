"""Record compact local evidence, excluding media/transcripts/credentials."""
import hashlib,json,re,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]


def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))
def sha(path):
    digest=hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda:stream.read(1024*1024),b''):digest.update(block)
    return digest.hexdigest()
def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')


def main():
    evidence=ROOT/'data/integration-095';frozen=read(evidence/'frozen/validation.json');final=read(evidence/'final-exe/validation.json')
    assert frozen['passed'] and final['passed'] and frozen['frozen'] and final['frozen']
    comparison=read(evidence/'frozen/comparison.json')['cases']
    assert len(comparison)==7
    assert all(all(row[k] for k in ('text_identical','overlap_ambiguity_identical','segment_speakers_identical_after_label_mapping')) and row['max_word_time_difference_seconds']==0 and row['max_turn_time_difference_seconds']==0 for row in comparison)
    unit=(evidence/'unit-tests-delivery.log').read_text(encoding='utf-8',errors='replace')
    assert 'OK (skipped=1)' in unit
    tests=int(re.search(r'Ran (\d+) tests',unit)[1])
    source=read(ROOT/'data/diarization-095/podcast/source.json')
    original=Path.home()/'Downloads/Horizonte Downloader'/source['source_name']
    assert sha(original)==source['source_sha256']
    previous=read(ROOT/'CHECKPOINT.json')
    preserved={}
    for name,digest in previous['source_files'].items():
        if name.startswith('companion/') or name in ('app/copy_feedback.py','requirements.lock.txt','models/model-manifest.json','app/catalog.py','app/worker.py','app/vimeo.py','app/youtube.py'):
            actual=sha(ROOT/name);assert actual==digest,name;preserved[name]=actual
    for name,digest in {previous['executable']:previous['executable_sha256'],**previous['additional_artifacts']}.items():
        actual=sha(ROOT/name);assert actual==digest,name;preserved[name]=actual
    output=ROOT/'checkpoints/v0.9.5-stage2';output.mkdir(parents=True,exist_ok=True)
    cases=[{k:v for k,v in row.items() if k not in ('project','paths')} for row in frozen['cases']]
    adapter_memory=read(evidence/'final-memory.json');assert adapter_memory['exit_code']==0
    validation=dict(base_commit='6194bc832c0a4ea17347841dd0b82a9712e307c7',
        unit_tests=dict(run=tests,passed=tests-1,skipped=1,skip_reason='Compatibility shim is applicable only to CPython 3.10.0/3.10.1; runtime is 3.12.14.'),
        source_ui=dict(passed=read(evidence/'source-ui/validation.json')['passed'],review=True),
        compiled_matrix=dict(passed=True,cases=cases,visual_language_size_cases=frozen['visual_languages_sizes'],max_ui_heartbeat_gap_seconds=frozen['ui_tick_max_gap_seconds']),
        final_exe_recheck=dict(passed=True,cases=[{k:v for k,v in row.items() if k not in ('project','paths')} for row in final['cases']],
            visual_language_size_cases=final['visual_languages_sizes'],max_ui_heartbeat_gap_seconds=final['ui_tick_max_gap_seconds']),
        comparison_to_approved_poc=comparison,memory=adapter_memory,
        podcast_original_sha256=source['source_sha256'],podcast_original_preserved=True,
        preserved_hashes=preserved,
        evidence_hashes={path.relative_to(ROOT).as_posix():sha(path) for path in [evidence/'frozen/validation.json',evidence/'frozen/comparison.json',evidence/'final-exe/validation.json',evidence/'unit-tests-delivery.log',evidence/'final-memory.json']},
        public_media_requests=0,models_downloaded=0,new_installer=False,
        limitations=['Advanced alignment validated for Portuguese audio only; simple transcription unchanged.',
            'Human WER/DER and physical multi-monitor/DPI testing not performed.',
            'Synthetic overlap retains known PoC errors; identical is not perfect.',
            'Only podcast minutes 05:00–10:00 analyzed, not the full episode.',
            'Player dispatch mocked after real WAV sample creation; human listening remains pending.',
            'Test candidate uses pre-existing local external runtime; standalone redistribution is not packaged.',
            'Stage GPU memory is whole-device sampling, includes unrelated processes.',
            'Process-tree RSS sums shared pages; sampled values are not exclusive allocation or guaranteed maxima.'])
    write(output/'validation.json',validation)
    build=read(ROOT/'build-source-manifest.json');write(output/'build.json',build)
    write(output/'comparison.json',dict(cases=comparison))
    distribution=ROOT/'dist/HorizonteDownloader-0.9.5-stage2';exe=distribution/'HorizonteDownloader-0.9.3.exe'
    assert sha(exe)==build['exe_sha256']
    release=ROOT/'RELEASE-0.9.5-STAGE2.md';text=release.read_text(encoding='utf-8')
    table='\n\n## Números desta execução\n\n'+f"{tests-1} testes unitários aprovados; um ignorado por ser exclusivo de Python 3.10.0/3.10.1. Dez cenários completos no EXE, dois reexecutados no EXE final após ajuste de tradução; oito combinações de idioma/tamanho em cada bateria visual.\n\n"
    table+='| Cenário no EXE | Tempo total (s) | Locutores estimados |\n|---|---:|---:|\n'
    table+=''.join(f"| {row['name']} | {row['seconds']:.2f} | {row.get('speakers','—')} |\n" for row in cases)
    peak=max(v['peak_process_tree_rss_bytes'] for row in cases for v in (row.get('metrics') or {}).values() if isinstance(v,dict) and 'peak_process_tree_rss_bytes' in v)
    gpu=max(v.get('sampled_gpu_device_peak_used_mib') or 0 for row in cases for v in (row.get('metrics') or {}).values() if isinstance(v,dict))
    table+=f"\nTempos totais incluem análise, cargas, processos e exportação; não são somente inferência. Amostra de 51,20 s: simples {cases[0]['seconds']:.2f} s e avançado GPU {cases[1]['seconds']:.2f} s. Pico RSS amostrado por etapa: {peak/1024**3:.2f} GiB; GPU inteira: {gpu} MiB (inclui outros processos). Na reconferência do EXE final, árvore completa UI+adapter+workers: {adapter_memory['sampled_peak_tree_rss_bytes']/1024**3:.2f} GiB RSS somado, com páginas compartilhadas possivelmente contadas mais de uma vez.\n"
    table+='\nSete comparações reais contra a PoC: texto, quantidade de palavras, atribuições após permutação de IDs, sobreposição/ambiguidade e todos os tempos comparados idênticos (diferença máxima 0 s), inclusive CPU e podcast com offset de +300 s. Isso preserva também os erros já conhecidos. Podcast: 130 segmentos, 789 palavras, dois locutores estimados. Interface respondeu a cada ~50 ms; maior intervalo observado na bateria completa: '+str(frozen['ui_tick_max_gap_seconds'])+' s. Teste adicional renderizou 10.000 falas sem criar widgets por fala.\n'
    if '\n## Números desta execução' in text:text=text.split('\n## Números desta execução')[0]
    release.write_text(text.rstrip()+table,encoding='utf-8')
    (distribution/'LEIA-ME-0.9.5.txt').write_text('Horizonte Downloader 0.9.5 — candidata de integração\n\nAbra Abrir Horizonte 0.9.5.cmd (ou HorizonteDownloader-0.9.3.exe: nome legado, versão 0.9.5).\nNa aba Transcrever, escolha um arquivo, ative Identificar locutores e Incluir timecodes e clique Transcrever.\nÁudio avançado validado em português; quatro idiomas de interface.\nReutiliza ambiente/modelos locais existentes por advanced-runtime.json; não mover para outro PC nem apagar o workspace.\nEstado próprio em candidate-state, sem mudar a instalação ou o Companion.\nSalvar alterações grava projeto JSON; Abrir resultado reabre sem inferência. Originais e revisões são separados.\nSem instalador novo; leia RELEASE-0.9.5-STAGE2.md na pasta do projeto para testes e limites.\n',encoding='utf-8')
    (distribution/'Abrir Horizonte 0.9.5.cmd').write_text('@echo off\r\nstart "" "%~dp0HorizonteDownloader-0.9.3.exe"\r\n',encoding='ascii')
    print(json.dumps(dict(tests=tests,comparisons=len(comparison),cases=len(cases),peak_stage_gib=peak/1024**3,gpu_whole_mib=gpu,tree_rss_gib=adapter_memory['sampled_peak_tree_rss_bytes']/1024**3),indent=2))


if __name__=='__main__':main()
