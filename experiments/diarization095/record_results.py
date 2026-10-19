"""Compact evidence only. Never commit generated media, transcripts or models."""
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.diarization095.storage import atomic,read,sha


def main():
    base=ROOT/'data/diarization-095';checkpoint=ROOT/'checkpoints/v0.9.5-stage1'
    old=read(ROOT/'checkpoints/v0.9.4/preserved.json')
    preserved={name:dict(sha256=sha(ROOT/name),matches_094=sha(ROOT/name)==digest) for name,digest in old.items()}
    assert all(item['matches_094'] for item in preserved.values())
    for name in ('requirements.lock.txt','models/model-manifest.json'):
        preserved[name]=dict(sha256=sha(ROOT/name))
    exe=ROOT/'dist/HorizonteDownloader-0.9.4/HorizonteDownloader-0.9.3.exe'
    preserved[str(exe.relative_to(ROOT))]=dict(sha256=sha(exe),
        matches_094=sha(exe)=='b3faecce39d6bbfd8fe362d0682d1e7f0b3658842b47840af125f0cc0272acb7')
    assert preserved[str(exe.relative_to(ROOT))]['matches_094']
    summaries=[]
    for phase in ('matrix-v1','final'):
        for row in read(base/(phase+'-report.json')):
            value=row['evaluation']
            summaries.append(dict(phase=phase,case=row['case'],device=row['device'],
                execution_exit=row['exit_code'],wall_seconds=row['wall_seconds'],
                **{k:value[k] for k in ('duration','reference_speakers','estimated_speakers','word_edit_distance',
                    'reference_word_count','wer','alignment_words','aligned_words','raw_asr_text_preserved',
                    'aligned_intervals_within_recording','ambiguous_segments','metrics')}))
    validation=dict(status='Partial: ASR/alignment/exports functional; diarization not accepted',
        success_criterion_met=False,unit_tests=dict(run=19,passed=19),real_runs=summaries,
        recovery=read(base/'recovery-report.json'),
        community_1=dict(executed=False,reason='No authorized local model provided; Hugging Face acceptance required',
             official_repository='pyannote/speaker-diarization-community-1',
             revision='3533c8cf8e369892e6b79ff1bf80f7b0286a54ee',
             core_payload_bytes=32821421),
        runtime=dict(python='3.12.14',gpu='NVIDIA GeForce RTX 4090',gpu_vram_mib=24564,
                     torch='2.8.0+cu128',cuda='12.8',pip_check='passed',
                     torchcodec='Shared FFmpeg decoder unavailable; waveform tensor path tested instead.'),
        disk_bytes={name:sum(p.stat().st_size for p in (base/name).rglob('*') if p.is_file())
                    for name in ('env','models','cache','fixtures')},
        model_provenance=read(base/'models/provenance.json'),
        limitations=['All new speech tests are explicitly synthetic, not natural conversations.',
            'WeSpeaker alternative over-split 1/2/3 actual synthetic voices into 3/7/8 clusters.',
            'Alternative cannot detect overlap; exported overlap=null, not false.',
            'No human word annotations; absolute timestamp accuracy not established.',
            'GPU device samples include other processes; not exclusive model VRAM.',
            'Community-1 CPU/GPU, overlap and cancellation hooks are NOT validated.',
            'No YouTube/media download, desktop UI change, EXE rebuild or installer.'])
    atomic(checkpoint/'validation.json',validation);atomic(checkpoint/'preserved.json',preserved)
    print('Recorded compact evidence; production fingerprints match 0.9.4; success criterion remains pending.')


if __name__=='__main__':main()
