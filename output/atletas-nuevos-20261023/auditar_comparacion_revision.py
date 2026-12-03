"""Check genuine export provenance, deduplication and comparison denominators."""
import collections
import hashlib
import json
from pathlib import Path

OUT=Path(__file__).resolve().parent
ROOT=OUT.parents[1]


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def main():
    source=ROOT/'data/reviews/revision-independiente-20261026/observaciones-c136fa923b1f2567.json'
    export=read(source)
    audit=read(OUT/'auditoria-pedro-20261026.json')
    result=read(OUT/'comparacion-pedro-20261026.json')
    catalog={r['file']:r for r in read(OUT/'catalogo-revision-independiente.json')['rows']}
    checks=[]

    def check(condition,message):
        if not condition:raise AssertionError(message)
        checks.append(message)

    check(hashlib.sha256(source.read_bytes()).hexdigest()==result['export_sha256'],'Original export hash retained')
    check(not audit['rejected_observations'],'All observations passed catalog/hash/time validation')
    observations=export['observations']
    intervals={(r['file'],r['start'],r['end']) for r in observations}
    check(len(observations)==12 and len(intervals)==11,'Twelve observations, eleven distinct intervals')
    check(len(result['rows'])==len(intervals),'No duplicate interval counted as a second sample')
    check(sum(r['reviewer_adjusted_boundaries'] for r in result['rows'])==2,'Two adjusted intervals re-extracted exactly')
    labels=collections.Counter()
    for row in result['rows']:
        key=(row['file'],row['start'],row['end'])
        matching=[o for o in observations if (o['file'],o['start'],o['end'])==key]
        check({o['label'] for o in matching}=={row['reviewer_label']},'Reviewer label preserved: '+row['case_id'])
        check(hashlib.sha256((ROOT/row['file']).read_bytes()).hexdigest()==catalog[row['file']]['sha256'],
              'Source video hash: '+row['case_id'])
        check(hashlib.sha256((ROOT/row['pose']).read_bytes()).hexdigest()==row['pose_sha256'],
              'Fresh pose hash: '+row['case_id'])
        check(set(row['predictions'])==set(result['models']),'Every model has an outcome: '+row['case_id'])
        labels[row['reviewer_label']]+=1
    check(dict(labels)=={'sufficient':6,'insufficient':5},'Six sufficient and five insufficient unique references')
    for name,model in result['models'].items():
        check(hashlib.sha256((ROOT/model['path']).read_bytes()).hexdigest()==model['sha256'],
              'Fixed weights unchanged: '+name)
        summary=result['summary'][name]
        check(sum(summary['counts'].values())==11,'Full denominator retained: '+name)
        check(sum(sum(v.values()) for v in summary['by_reviewer_label'].values())==11,'Class denominator retained: '+name)
    check(result['pending_review_cases']==14,'Fourteen cases still pending, not inferred as reviewed')
    check(result['independent_review_validated'] is False and result['training_approved'] is False,
          'Single-reviewer observations not automatically certified or approved for training')
    report=dict(scope='Export and software integrity, not certification of labels or population accuracy.',
                passed=len(checks),checks=checks)
    (OUT/'auditoria-comparacion-pedro-20261026.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print('Comparison checks passed:',len(checks))


if __name__=='__main__':main()
