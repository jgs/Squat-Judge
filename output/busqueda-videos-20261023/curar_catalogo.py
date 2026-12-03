"""Agrupar copias entre participantes y mantener exclusiones antes de usar datos."""
import collections
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def main():
    path = OUT/'catalogo-videos.json'
    rows = [r for r in json.loads(path.read_text(encoding='utf-8')) if r['source_family'] != 'github_stress']
    rows += json.loads((OUT/'catalogo-adicional-github.json').read_text(encoding='utf-8'))
    groups = collections.defaultdict(list)
    parent = {}
    for row in rows:
        row['file'] = row['file'].replace('\\', '/')
        if row['source_family'] == 'mendeley':
            parent[row['subject_id']] = row['subject_id']
            groups[row['sha256']].append(row)

    def find(subject):
        while parent[subject] != subject:
            parent[subject] = parent[parent[subject]]
            subject = parent[subject]
        return subject

    audit = []
    conflicts = set()
    for digest, group in groups.items():
        subjects = sorted({r['subject_id'] for r in group})
        labels = sorted({r['source_form_label'] for r in group})
        for subject in subjects[1:]:
            parent[find(subject)] = find(subjects[0])
        if len(subjects) > 1 and len(labels) > 1:
            conflicts.update(subjects)
        if len(group) > 1:
            audit.append(dict(sha256=digest, files=[r['file'] for r in group], subjects=subjects,
                              form_labels=labels, cross_subject_ids=len(subjects) > 1,
                              conflicting_source_form_labels=len(labels) > 1))
        for row in group:
            row['conflicting_source_form_labels'] = len(labels) > 1
    clusters = collections.defaultdict(list)
    for subject in parent:
        clusters[find(subject)].append(subject)
    quarantine = {s for cluster in clusters.values() if set(cluster) & conflicts for s in cluster}
    reserved = [f'{i:03d}' for i in range(18, 25)]
    for row in rows:
        if row['source_family'] == 'mendeley':
            subject = row['subject_id']
            row['source_identity_group'] = 'mendeley:'+','.join(sorted(clusters[find(subject)]))
            row['evaluation_group'] = ('quarantined_seen' if subject in quarantine else
                                       'reserved_unscored' if subject in reserved else 'development')
            prior = ROOT/'data/datasets/mendeley-multiview-20261023'/Path(row['file']).name
            row['same_source_recording_name_as_prior'] = prior.relative_to(ROOT).as_posix() if prior.exists() else None
            if subject in quarantine:
                row['curation_note'] = 'Cross-ID exact duplicate with conflicting form label: 015/026. Subject 015 was already observed; not an independent held-out identity.'
        elif row['source_family'] == 'rehab24':
            row['license'] = 'CC-BY-NC-4.0'
            row['evaluation_group'] = 'reserved_unscored' if row['subject_id'] in ('7', '8', '9') else 'development'
        elif row['source_family'] in ('hf_real', 'hf_synthetic'):
            row['provenance_review'] = 'Aggregate repository declaration; upstream media rights and identities not independently verified. Not enabled for training.'
        row['training_depth_eligible'] = False
    path.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding='utf-8')
    (OUT/'auditoria-duplicados.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')
    (OUT/'grupos-identidad-conservadores.json').write_text(json.dumps(dict(
        groups=[sorted(v) for v in clusters.values()], quarantined=sorted(quarantine),
        scope='Conservative grouping from exact duplicates, not a claim of verified identity or global cross-source disjointness.'), indent=2), encoding='utf-8')
    print('Catalogued', len(rows), 'source IDs', len(parent), 'conservative groups', len(clusters))


if __name__ == '__main__':
    main()
