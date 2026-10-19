"""Compare actual UI integration documents to the approved local PoC evidence."""
import itertools,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from experiments.diarization095.document import overlap,interval
from experiments.diarization095.storage import sha


def compare(report):
    cases=[]
    for row in report['cases']:
        if not row['advanced'] or row['name'] in ('timecodes-only','cancel-resume'):continue
        name=row['name'];fixture='two' if name=='two-cpu' else name
        poc=ROOT/'data/diarization-095/runs'/('podcast-pedro-paulo-gpu' if name=='podcast' else 'community1-r2-'+fixture+('-cpu' if name=='two-cpu' else '-cuda'))
        before=json.loads((poc/'transcript.json').read_text(encoding='utf-8'))
        after=json.loads(Path(row['project']).read_text(encoding='utf-8'))['document']
        offset=300 if name=='podcast' else 0
        a=before['diarization']['turns'];b=after['diarization']['turns']
        # Cluster IDs are arbitrary. Match by temporal overlap, without using
        # human names or asserting that model labels are real identities.
        old=list(before['speakers']);new=list(after['speakers'])
        if len(old)!=len(new):raise AssertionError((name,len(old),len(new)))
        def score(permutation):
            mapping=dict(zip(new,permutation))
            return sum(overlap(interval(x),(y['start']-offset,y['end']-offset)) for x in a for y in b if x['speaker_id']==mapping[y['speaker_id']])
        mapping=dict(zip(new,max(itertools.permutations(old),key=score))) if old else {}
        original=[s['text'] for s in before['segments']];current=[s['text'] for s in after['segments']]
        words_before=[w for s in before['segments'] for w in s.get('words',[])]
        words_after=[w for s in after['segments'] for w in s.get('words',[])]
        same_text=original==current
        same_flags=same_text and [(s['overlap'],s['ambiguous']) for s in before['segments']]==[(s['overlap'],s['ambiguous']) for s in after['segments']]
        same_speakers=same_text and all(x.get('speaker_id')==mapping.get(y.get('speaker_id')) for x,y in zip(before['segments'],after['segments']))
        timing_error=max([abs(x[k]-(y[k]-offset)) for x,y in zip(words_before,words_after) for k in ('start','end') if isinstance(x.get(k),(int,float)) and isinstance(y.get(k),(int,float))] or [0])
        turn_error=max([abs(x[k]-(y[k]-offset)) for x,y in zip(a,b) for k in ('start','end')] or [0]) if len(a)==len(b) else None
        result=dict(name=name,original_segments=len(original),integrated_segments=len(current),original_words=len(words_before),integrated_words=len(words_after),
            text_identical=same_text,overlap_ambiguity_identical=same_flags,segment_speakers_identical_after_label_mapping=same_speakers,
            max_word_time_difference_seconds=round(timing_error,6),max_turn_time_difference_seconds=round(turn_error,6) if turn_error is not None else None)
        cases.append(result)
    source=json.loads((ROOT/'data/diarization-095/podcast/source.json').read_text(encoding='utf-8'))
    return dict(cases=cases,podcast_source_record=source)


if __name__=='__main__':
    source=Path(sys.argv[1]);report=json.loads(source.read_text(encoding='utf-8'))
    result=compare(report);target=source.with_name('comparison.json');target.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps(result['cases'],indent=2))
