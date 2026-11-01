"""Deterministic source-grounding metrics, NOT editorial or human proof."""
import json,itertools,sys
from pathlib import Path
from ai_cuts.__main__ import transcript, validate
from ai_cuts_experiment.__main__ import fingerprint
root=Path(__file__).resolve().parent
results_dir=root/(sys.argv[1] if len(sys.argv)>1 else 'results')
annotations=json.loads((root/'corpus/annotations.json').read_text())['cases']
summary=json.loads((results_dir/'summary.json').read_text());assessments=[]
for row in summary:
 case=row['case'];cfg=annotations[case];rows=transcript((root/'corpus'/(case+'.json')).read_text());obj=json.loads((results_dir/f'{case}-{row["model"]}-{row["variant"]}.json').read_text());cuts=obj.get('suggestions',[])
 grounding=0;arc_covered=0;no_intrusion=0;explicit_endings=0;full=[];fingerprints=[]
 if case=='short':closing_ids={4,5,6}
 elif case=='interview_synthetic':closing_ids={4,12,17}
 else:closing_ids={i*6+4 for i in range(10)}|{i*6+3 for i in range(10) if i%3==2}
 for c in cuts:
  a=c['structure']['beginning']['segment_id'];b=c['structure']['end']['segment_id'];middle=c['structure']['middle']['segment_id']
  checked=validate(dict(first_id=a,last_id=b,middle_id=middle,title=c['title'],reason=c['reason']),rows,cfg['min_duration'],cfg['max_duration'])
  exact=checked==c
  grounding+=exact
  explicit_endings+=b in closing_ids
  covered=any(a<=first and last<=b for first,last in cfg['complete_arcs'])
  intrusion=any(a<=idx<=b for idx in cfg['incomplete_ids'])
  arc_covered+=covered;no_intrusion+=not intrusion
  full.append(dict(first_id=a,last_id=b,exact_source_structure=exact,contains_full_authored_arc=covered,incomplete_transition_included=intrusion))
  fingerprints.append(fingerprint(dict(first_id=a,last_id=b),rows))
 overlaps=sum(a['start']<b['end'] and a['end']>b['start'] for a,b in itertools.combinations(cuts,2))
 duplicates=sum(bool(a and b) and len(a&b)/len(a|b)>=.65 for a,b in itertools.combinations(fingerprints,2))
 row.update(source_grounded=grounding,explicit_result_or_lesson_endings=explicit_endings,full_reference_arcs=arc_covered,no_incomplete_transition=no_intrusion,overlap_pairs=overlaps,lexical_duplicate_pairs=duplicates)
 assessments.append(dict(case=case,model=row['model'],variant=row['variant'],cuts=full))
(results_dir/'metrics.json').write_text(json.dumps(summary,indent=2));(results_dir/'grounding_details.json').write_text(json.dumps(assessments,indent=2))
print('Grounding and reference-arc metrics saved; not human editorial assessment')
