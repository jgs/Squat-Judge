"""Experimento de investigación con personas separadas; no promueve modelos a la aplicación."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import hashlib
import argparse
import json
import os
from pathlib import Path

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')

import numpy as np

from depth_network import build_network, load_network, save_weights
from depth_augmentation import participant_batch, temporal_warp
from normalized_side import NORMALIZED_SIDE_CONTRACT

OUT = Path('output/ampliacion-datos-20261023')
MODEL = Path('data/models/depth-squat35-research-20261023')


def outcomes(labels, scores, threshold):
    high, low = scores >= threshold, scores <= .4
    correct = (high & (labels == 1)) | (low & (labels == 0))
    wrong = (high & (labels == 0)) | (low & (labels == 1))
    return dict(n=len(labels), correct=int(correct.sum()), errors=int(wrong.sum()),
                uncertain=int((~(high | low)).sum()), shallow=int((labels == 0).sum()),
                standard=int((labels == 1).sum()), false_accepts=int((high & (labels == 0)).sum()),
                false_rejects=int((low & (labels == 1)).sum()),
                binary_correct=int(((scores >= threshold) == labels).sum()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', default='data/datasets/squat35/prepared-v4.npz')
    parser.add_argument('--output', default=str(MODEL))
    parser.add_argument('--plan', default=str(OUT/'plan-previo.json'))
    parser.add_argument('--report', default=str(OUT/'research-report.json'))
    args = parser.parse_args()
    output = Path(args.output)
    # El plan debe existir antes de obtener las primeras predicciones sobre la prueba nueva.
    plan = json.loads(Path(args.plan).read_text(encoding='utf-8'))
    if output.exists():
        raise ValueError('No sobrescribir una ejecución anterior.')
    with np.load(args.cache, allow_pickle=False) as cache:
        x, metadata = cache['sequences'].copy(), json.loads(str(cache['metadata']))
    arrays, partitions = {}, {}
    for split in ('train', 'validation', 'test'):
        indices = [i for i, r in enumerate(metadata['records']) if r['split'] == split]
        partitions[split] = [metadata['records'][i] for i in indices]
        arrays[split] = x[indices], np.array([r['label'] for r in partitions[split]])
        if set(arrays[split][1]) != {0, 1}:
            raise ValueError('Ambas clases son necesarias en cada partición.')
    subjects = [{r['person'] for r in partitions[s]} for s in arrays]
    if any(subjects[i] & subjects[j] for i in range(3) for j in range(i+1, 3)):
        raise ValueError('Participante compartido entre particiones.')
    fingerprints = [{r['sha256'] for r in partitions[s] if r.get('sha256')} for s in arrays]
    if any(fingerprints[i] & fingerprints[j] for i in range(3) for j in range(i+1, 3)):
        raise ValueError('Archivo idéntico compartido entre particiones.')
    output.mkdir(parents=True)
    (output/'split-manifest.json').write_text(json.dumps(partitions, indent=2), encoding='utf-8')
    import tensorflow as tf
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    tf.config.experimental.enable_op_determinism()
    tx, ty = arrays['train']
    mirror = tx.copy().reshape(-1, 30, 3, 2)
    mirror[:, :, :, 0] *= -1
    tx, ty = np.concatenate([tx, mirror.reshape(-1, 30, 6)]), np.tile(ty, 2)
    vx, vy = arrays['validation']
    classes = [np.flatnonzero(ty == i) for i in (0, 1)]
    train_sources = np.tile([r.get('source_dataset', 'squat35') for r in partitions['train']], 2)
    train_people = np.tile([r['person'] for r in partitions['train']], 2)
    val_sources = np.array([r.get('source_dataset', 'squat35') for r in partitions['validation']])
    cells = [np.flatnonzero((ty == label) & (train_sources == source))
             for source in np.unique(train_sources) for label in (0, 1)] if plan.get('balance_sources') else classes
    if any(not len(cell) for cell in cells):
        raise ValueError('Cada fuente necesita ambas clases en entrenamiento.')
    experiments, best = [], None
    for units in plan['candidates']:
        tf.keras.backend.clear_session()
        tf.keras.utils.set_random_seed(plan['seed'] + units)
        rng = np.random.default_rng(plan['seed'])
        network = build_network(units, 6)
        network.compile(optimizer=tf.keras.optimizers.Adam(.001), loss='sparse_categorical_crossentropy')
        best_loss, wait, weights, epoch_best = float('inf'), 0, None, 0
        for epoch in range(plan['max_epochs']):
            for _ in range(int(np.ceil(len(ty)/32))):
                if plan.get('balance_participants'):
                    batch = participant_batch(cells, train_people, rng)
                else:
                    batch = np.concatenate([rng.choice(c, 32//len(cells), replace=True) for c in cells])
                    rng.shuffle(batch)
                inputs = temporal_warp(tx[batch], rng) if plan.get('temporal_warp') else tx[batch]
                network.train_on_batch(inputs, ty[batch])
            probs = network(vx, training=False).numpy()
            losses = -np.log(np.maximum(probs[np.arange(len(vy)), vy], 1e-8))
            val_cells = [(vy == i) & (val_sources == s) for s in np.unique(val_sources) for i in (0, 1)]
            loss = float(np.mean([losses[cell].mean() for cell in val_cells]))
            if loss < best_loss - .001:
                best_loss, wait, weights, epoch_best = loss, 0, network.get_weights(), epoch + 1
            else:
                wait += 1
            if epoch % 10 == 0:
                print(f'LSTM {units}: epoch {epoch+1}, validation balanced loss {loss:.4f}', flush=True)
            if wait >= plan['early_stopping']:
                break
        network.set_weights(weights)
        scores = network(vx, training=False).numpy()[:, 1]
        threshold = max(.6, float(np.nextafter(float(scores[vy == 0].max()), float('inf'))))
        metrics = outcomes(vy, scores, threshold)
        path = output/f'candidate-{units}.npz'
        save_weights(network, path)
        experiment = dict(units=units, selected_epoch=epoch_best, epochs_run=epoch+1,
                          validation_balanced_loss=best_loss, threshold=threshold,
                          deployable_threshold=threshold <= 1, validation=metrics)
        experiments.append(experiment)
        rank = ((min(float((scores[(vy == 1) & (val_sources == s)] >= threshold).mean()) for s in np.unique(val_sources)), -best_loss)
                if plan.get('balance_sources') else (metrics['binary_correct'], -best_loss))
        if best is None or rank > best['rank']:
            best = dict(experiment, path=path, rank=rank)
    selected = load_network(best['path'], best['units'], 6)
    artifact = output/'research-classifier.npz'
    save_weights(selected, artifact)
    test_x, test_y = arrays['test']
    scores = selected(test_x, training=False).numpy()[:, 1]
    reloaded = load_network(artifact, best['units'], 6)(test_x, training=False).numpy()[:, 1]
    baseline_path = Path('data/models/depth-mediapipe-v4-normalized-20261023/classifier.npz')
    contract = json.loads(baseline_path.with_suffix('.contract.json').read_text())
    baseline = load_network(baseline_path, contract['architecture']['units'], 6)(test_x, training=False).numpy()[:, 1]
    observations = [dict(clip=r['clip'], person=r['person'], source_dataset=r.get('source_dataset', 'squat35'),
                         label=int(y), candidate_score=float(s), v4_score=float(b))
                    for r, y, s, b in zip(partitions['test'], test_y, scores, baseline)]
    report = dict(plan=plan, experiments=experiments, source=metadata['source'],
                  source_archive_sha256=metadata['source_archive_sha256'], feature_representation=NORMALIZED_SIDE_CONTRACT,
                  training_detector='Publisher MediaPipe: exact detector/version and video aspect unspecified',
                  selected_units=best['units'], threshold=best['threshold'],
                  candidate_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(),
                  reload_max_diff=float(np.max(np.abs(scores-reloaded))),
                  v4=outcomes(test_y, baseline, contract['threshold']),
                  candidate=outcomes(test_y, scores, best['threshold']), observations=observations,
                  participant_counts={s: len({r['person'] for r in rows}) for s, rows in partitions.items()},
                  rejected=metadata['rejected'], source_ignored=metadata['ignored'],
                  production_decision='Keep v4; new model is research only. No IPF-specific labels; new source original videos withheld.',
                  limitations=['SQUAT35 portion of test has seven participants but shallow examples from only p06',
                               'Source standard/shallow labels are not IPF judgments',
                               'New SQUAT35 source original videos excluded by publisher; REHAB26 videos are available locally',
                               'Unknown source detector version and image aspect; no end-to-end video accuracy claim',
                               'No canonical application contract is emitted; this artifact is not deployable'])
    report['evaluation_scope'] = plan.get('evaluation_scope', 'new source holdout, seven subjects, shallow from one')
    if plan.get('balance_sources'):
        report['limitations'] += ['Mixed comparison is development after prior observation of both sets',
                                  'Participant groups are namespaced per source; real identity overlap across anonymous datasets cannot be verified',
                                  'Mixed development test contains eight source participant groups and shallow examples from two groups']
    (output/'research-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    Path(args.report).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps({k: report[k] for k in ('v4', 'candidate', 'reload_max_diff', 'participant_counts')}), flush=True)


if __name__ == '__main__':
    main()
