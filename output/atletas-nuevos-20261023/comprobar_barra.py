"""Exercise the actual application adapter on two real side-view barbell clips."""
import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')


def main():
    import tensorflow as tf
    from evaluate_depth_video import evaluate
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    plan = json.loads((OUT/'plan-previo.json').read_text())
    rows = [r for r in json.loads((OUT/'catalogo.json').read_text())
            if r['repo'] == 'shong/squatcheck-v2' and Path(r['file']).name != 'five-squats.mp4']
    results = []
    for row in rows:
        record = dict(file=row['file'], participant_group='shong-same-or-related-recording-group',
                      depth_reference=None, training_approved=False, results={})
        for name in ('v4', 'v6'):
            model = ROOT/plan['models'][name]['path']
            assert hashlib.sha256(model.read_bytes()).hexdigest() == plan['models'][name]['sha256']
            args = argparse.Namespace(video=str(ROOT/row['file']), model=str(model), start=0,
                                      end=(row['frames']-1)/row['fps'], roi=None,
                                      target_confirmed=True, side_view=True, bottom_visible=True,
                                      pose_python=sys.executable, compare_candidate=False)
            record['results'][name] = evaluate(args)
        results.append(record)
        print(Path(row['file']).name, {k:v['status'] for k,v in record['results'].items()}, flush=True)
    report = dict(scope='Two side-view barbell cycles from one conservatively grouped source; '
                        'not two independent athletes. No expert depth labels, no accuracy claim. '
                        'first-rep overlaps five-squats and is counted once here.', rows=results)
    (OUT/'comprobacion-barra.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    main()
