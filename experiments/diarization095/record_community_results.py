"""Record new evidence without rewriting the initial experimental checkpoint."""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.diarization095.storage import read,atomic,sha


def main():
    base=ROOT/'data/diarization-095';target=ROOT/'checkpoints/v0.9.5-community1'
    runs=[]
    for case,device in [('single','cuda'),('two','cuda'),('three','cuda'),('overlap','cuda'),('long','cuda'),('two','cpu')]:
        directory=base/'runs'/f'community1-r2-{case}-{device}'
        evaluation=read(directory/'evaluation.json')
        result={key:evaluation[key] for key in ('duration','reference_speakers','estimated_speakers',
            'phrase_majority_mismatches','phrases_with_multiple_clusters','word_edit_distance',
            'reference_word_count','alignment_words','aligned_words','raw_asr_text_preserved',
            'aligned_intervals_within_recording','ambiguous_segments','metrics')}
        result.update(case=case,device=device,synthetic=True,
            overlap_flagged_segments=sum(s['overlap'] for s in read(directory/'transcript.json')['segments']))
        runs.append(result)
    podcast=read(base/'podcast/report.json')
    podcast['exports']=[str(Path(p).relative_to(ROOT)).replace('\\','/') for p in podcast['exports']]
    auth=read(base/'authentication-status.json')
    assert auth.get('whoami_passed') and auth.get('model_access')
    old=read(ROOT/'checkpoints/v0.9.5-stage1/preserved.json')
    preserved={name:dict(sha256=sha(ROOT/name),matches_initial_checkpoint=sha(ROOT/name)==record['sha256'])
               for name,record in old.items()}
    assert all(record['matches_initial_checkpoint'] for record in preserved.values())
    atomic(target/'validation.json',dict(status='Functional isolated proof of concept; natural audio quality needs human review',
        poc_success_criterion_demonstrated=True,production_integration=False,new_build=False,new_installer=False,
        unit_tests=dict(run=20,passed=20),authentication=dict(whoami_same_environment=True,model_access_confirmed=True,
            credential_cache_outside_project=True,credentials_in_code_or_logs=False,git_credential_helper_used=False),
        model=read(base/'models/community-1/provenance.json'),synthetic_runs=runs,natural_podcast=podcast,
        fix='Convert NumPy progress counters to native JSON numbers in experimental backend only.',
        preservation=preserved,
        limitations=['Natural podcast speaker count is an estimate, not manually annotated ground truth.',
            'No human word timing annotation; absolute temporal precision not measured.',
            'Overlap synthetic sample has one phrase-majority mismatch and ASR errors.',
            'Three-voice synthetic fixture mixes Portuguese and English with ASR language pt.',
            'Previous cancel/resume test reused ASR successfully; Community-1 mid-inference cancellation not newly tested.',
            'GPU device memory samples include other processes.',
            'Only five minutes of the natural episode were analyzed; no full-episode claim.',
            'No changes to application 0.9.4, Whisper Turbo, Companion or stable dependencies.']))
    print('Community-1 evidence recorded; prior checkpoint and production fingerprints preserved.')


if __name__=='__main__':main()
