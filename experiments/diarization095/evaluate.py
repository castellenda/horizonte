"""Evaluate against synthetic references, AFTER inference, never as model input."""
import argparse
import re
import sys
from collections import Counter
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from experiments.diarization095.storage import read,atomic
from experiments.diarization095.document import overlap,interval


def edit_distance(left,right):
    previous=list(range(len(right)+1))
    for i,a in enumerate(left,1):
        current=[i]
        for j,b in enumerate(right,1):current.append(min(current[-1]+1,previous[j]+1,previous[j-1]+(a!=b)))
        previous=current
    return previous[-1]


def evaluate(run,reference):
    document=read(run/'transcript.json');truth=read(reference)
    asr=read(run/'asr.json')['result']
    turns=document['diarization']['turns']
    phrase_labels=[]
    for phrase in truth['turns']:
        evidence=Counter()
        for predicted in turns:
            evidence[predicted['speaker_id']]+=overlap(interval(phrase),interval(predicted))
        positive=[(amount,label) for label,amount in evidence.items() if amount>0]
        phrase_labels.append(dict(reference_speaker=phrase['speaker'],
                                  predicted_speaker=max(positive)[1] if positive else None,
                                  intersecting_predicted_clusters=sorted(label for amount,label in positive),
                                  reference_phrase=phrase['id']))
    # Majority mapping is for a readable error count; it does not establish
    # identities. Merges and over-splits are reported separately below.
    groups={label:Counter(p['reference_speaker'] for p in phrase_labels if p['predicted_speaker']==label)
            for label in set(p['predicted_speaker'] for p in phrase_labels) if label is not None}
    mapping={label:counts.most_common(1)[0][0] for label,counts in groups.items()}
    errors=sum(mapping.get(p['predicted_speaker'])!=p['reference_speaker'] for p in phrase_labels)
    words=[w for s in document['segments'] for w in s.get('words',[])]
    aligned=[w for w in words if w.get('alignment_status')=='aligned' and interval(w)]
    tokenize=lambda text:re.findall(r'\w+',text.casefold(),flags=re.UNICODE)
    ref_text=' '.join(p['text'] for p in sorted(truth['turns'],key=lambda p:p['start']))
    recognized=' '.join(s['text'] for s in asr['segments'])
    ref_words=tokenize(ref_text)
    observed_by_reference={label:sorted(set(cluster for p in phrase_labels if p['reference_speaker']==label
                                          for cluster in p['intersecting_predicted_clusters']))
                           for label in set(p['reference_speaker'] for p in phrase_labels)}
    return dict(synthetic=truth['synthetic'],duration=truth['duration'],backend=document['diarization']['backend'],
                reference_speakers=truth['speakers'],estimated_speakers=len(document['speakers']),
                phrases=len(phrase_labels),phrase_majority_mismatches=errors,phrase_labels=phrase_labels,
                phrases_with_multiple_clusters=sum(len(p['intersecting_predicted_clusters'])>1 for p in phrase_labels),
                predicted_clusters_per_reference=observed_by_reference,
                merged_clusters={k:list(v) for k,v in groups.items() if len(v)>1},
                word_edit_distance=edit_distance(ref_words,tokenize(recognized)),reference_word_count=len(ref_words),
                wer=edit_distance(ref_words,tokenize(recognized))/max(1,len(ref_words)),
                alignment_words=len(words),aligned_words=len(aligned),
                aligned_intervals_within_recording=all(0<=w['start']<w['end']<=truth['duration']+.05 for w in aligned),
                raw_asr_text_preserved=[s['text'] for s in asr['segments']]==[s['text'] for s in document['segments']],
                ambiguous_segments=sum(s['ambiguous'] for s in document['segments']),
                metrics=document['metadata']['metrics'],
                limitations=['Synthetic TTS is not validation on natural conversations.',
                             'Phrase references include synthesis silence; no word-level precision ground truth.',
                             'Overlap transcript WER is not a multi-talker ASR metric.',
                             'Majority phrase matching is not a diarization error rate (DER).'])


def main():
    parser=argparse.ArgumentParser();parser.add_argument('run',type=Path);parser.add_argument('reference',type=Path);args=parser.parse_args()
    result=evaluate(args.run,args.reference);atomic(args.run/'evaluation.json',result)
    print({k:v for k,v in result.items() if k not in ('phrase_labels','metrics','limitations')})


if __name__=='__main__':main()
