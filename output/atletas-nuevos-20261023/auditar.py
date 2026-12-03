"""Integrity checks for this experiment, distinct from model accuracy."""
import csv
import hashlib
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def read(name):
    return json.loads((OUT/name).read_text(encoding='utf-8'))


def main():
    checks = []

    def check(condition, message):
        if not condition:
            raise AssertionError(message)
        checks.append(message)

    manifest = read('manifest.json')
    for row in manifest:
        content = (ROOT/row['file']).read_bytes()
        check(len(content) == row['bytes'] and hashlib.sha256(content).hexdigest() == row['sha256']
              and hashlib.sha1(f'blob {len(content)}\0'.encode()+content).hexdigest() == row['git_blob_sha1'],
              'Pinned media/annotation integrity: '+row['file'])
        check(row['training_approved'] is False, 'No training approval: '+row['file'])
    catalog = read('catalogo.json')
    cohort = [r for r in catalog if r['cohort']]
    check(len(cohort) == 20 and len({r['participant_group'] for r in cohort}) == 20,
          'Twenty publisher participant IDs, no identity claim beyond source')
    check(sum(len(r['annotations']) for r in cohort) == 100, 'All 100 published cycles included')
    for row in cohort:
        intervals = row['annotations']
        check(len(intervals) == 5 and all(0 <= i['start'] < i['bottom'] < i['end'] <= row['duration'] for i in intervals),
              'Valid temporal bounds: '+row['participant_group'])
        check(all(a['end'] == b['start'] for a,b in zip(intervals, intervals[1:])),
              'Nonoverlapping complete cycle windows: '+row['participant_group'])
    duplicates = read('duplicados-exactos.json')
    check(not any(r['previous_exact_duplicates'] for r in duplicates), 'No exact prior video duplicate')
    plan = read('plan-previo.json')
    for name, model in plan['models'].items():
        check(hashlib.sha256((ROOT/model['path']).read_bytes()).hexdigest() == model['sha256'],
              'Model hash unchanged: '+name)
    result = read('resultados.json')
    check(result['processed_participants'] == 20 and result['processed_intervals'] == 100, 'Complete full-video evaluation')
    check(result['plan_sha256'] == hashlib.sha256((OUT/'plan-previo.json').read_bytes()).hexdigest(), 'Plan frozen')
    check(result['provisional_review_sha256'] == hashlib.sha256((OUT/'revision-visual-previa.json').read_bytes()).hexdigest(),
          'Pre-inference provisional review unchanged')
    review = read('revision-visual-previa.json')
    check(len(review['labels']) == 20 and all(r['rep'] == 3 for r in review['labels']), 'One preselected third repetition per person')
    check(sum(r['label'] is not None for r in review['labels']) == 13, 'Thirteen provisional references; seven unscored')
    fresh = read('comprobacion-aplicacion.json')
    check(len(fresh['rows']) == 20 and all(set(r['predictions']) == set(plan['models']) for r in fresh['rows']),
          'Fresh detector sample complete for three fixed models')
    for name, summary in result['summary'].items():
        check(sum(summary['all_intervals'].values()) == 100, 'Full denominator retained: '+name)
        check(sum(summary['provisional_visual_audit'].values()) == 20, 'Full visual sample denominator: '+name)
        check(sum(fresh['summary'][name]['all_twenty'].values()) == 20, 'Fresh sample denominator: '+name)
    bar = read('comprobacion-barra.json')
    check(len(bar['rows']) == 2 and all(set(r['results']) == {'v4','v6'} for r in bar['rows']),
          'Four real application adapter executions on two related barbell cycles')
    report = dict(scope='File/protocol integrity only, not sporting accuracy or expert validation.',
                  passed=len(checks), checks=checks)
    (OUT/'auditoria-final.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print('Integrity checks passed:', len(checks))


if __name__ == '__main__':
    main()
