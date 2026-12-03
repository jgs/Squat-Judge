"""Matched control and isotropic candidate; validation-only model selection."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')
OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]
sys.path.insert(0, str(ROOT))


def main():
    import numpy as np
    import tensorflow as tf
    from depth_augmentation import participant_batch
    from depth_network import build_network, save_weights, load_network
    from train_squat35 import outcomes
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--representation', choices=['control', 'isotropic'], required=True)
    args = parser.parse_args()
    plan = json.loads((OUT/'plan-previo.json').read_text())
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    tf.config.experimental.enable_op_determinism()
    with np.load(ROOT/'data/datasets/rehab26/isotropic-local/prepared.npz', allow_pickle=False) as data:
        x = data[args.representation].copy()
        metadata = json.loads(str(data['metadata']))
    records = metadata['records']
    index = {s: np.array([i for i, r in enumerate(records) if r['split'] == s]) for s in ('train', 'validation', 'test')}
    arrays = {s: (x[ids], np.array([records[i]['label'] for i in ids])) for s, ids in index.items()}
    folder = 'depth-holistic-isotropic-v6-20261023' if args.representation == 'isotropic' else 'depth-holistic-aspect-control-20261023'
    output = ROOT/'data/models'/folder
    output.mkdir(parents=True, exist_ok=False)
    (output/'split-manifest.json').write_text(json.dumps(records, indent=2), encoding='utf-8')
    tx, ty = arrays['train']
    mirror = tx.copy()
    mirror[:, :, ::2] *= -1
    tx, ty = np.concatenate([tx, mirror]), np.tile(ty, 2)
    people = np.tile([records[i]['person'] for i in index['train']], 2)
    cells = [np.flatnonzero(ty == label) for label in (0, 1)]
    vx, vy = arrays['validation']
    experiments, best = [], None
    for units in plan['candidates']:
        tf.keras.backend.clear_session()
        tf.keras.utils.set_random_seed(plan['seed']+units)
        rng = np.random.default_rng(plan['seed'])
        network = build_network(units, 6)
        network.compile(optimizer=tf.keras.optimizers.Adam(.001), loss='sparse_categorical_crossentropy')
        loss_best, patience, weights = float('inf'), 0, None
        for epoch in range(plan['max_epochs']):
            for _ in range(max(1, int(np.ceil(len(ty)/32)))):
                batch = participant_batch(cells, people, rng)
                network.train_on_batch(tx[batch], ty[batch])
            probabilities = network(vx, training=False).numpy()
            losses = -np.log(np.maximum(probabilities[np.arange(len(vy)), vy], 1e-8))
            loss = float(np.mean([losses[vy == label].mean() for label in (0, 1)]))
            if loss < loss_best-.001:
                loss_best, patience, weights, best_epoch = loss, 0, network.get_weights(), epoch+1
            else:
                patience += 1
            if epoch % 10 == 0:
                print(args.representation, units, epoch+1, loss, flush=True)
            if patience >= plan['early_stopping']:
                break
        network.set_weights(weights)
        scores = network(vx, training=False).numpy()[:, 1]
        threshold = max(.6, float(np.nextafter(scores[vy == 0].max(), np.float32(np.inf))))
        validation = outcomes(vy, scores, threshold)
        path = output/f'candidate-{units}.npz'
        save_weights(network, path)
        experiment = dict(units=units, threshold=threshold, validation=validation,
                          validation_balanced_loss=loss_best, selected_epoch=best_epoch, epochs_run=epoch+1)
        experiments.append(experiment)
        rank = (threshold <= 1, float((scores[vy == 1] >= threshold).mean()), -loss_best)
        if best is None or rank > best['rank']:
            best = dict(experiment, rank=rank, path=path)
    network = load_network(best['path'], best['units'], 6)
    artifact = output/'classifier.npz'
    save_weights(network, artifact)
    scores = network(x, training=False).numpy()[:, 1]
    reloaded = load_network(artifact, best['units'], 6)(x, training=False).numpy()[:, 1]
    features = metadata['isotropic_contract' if args.representation == 'isotropic' else 'control_contract']
    digest = hashlib.sha256(artifact.read_bytes()).hexdigest()
    report = dict(plan=plan, representation=args.representation, features=features,
                  selected_units=best['units'], threshold=best['threshold'], model_sha256=digest,
                  experiments=experiments, reload_max_diff=float(np.max(np.abs(scores-reloaded))),
                  partitions={s: outcomes(arrays[s][1], scores[ids], best['threshold']) for s, ids in index.items()},
                  observations=[dict(clip=r['clip'], person=r['person'], split=r['split'], label=r['label'], score=float(s))
                                for r, s in zip(records, scores)],
                  evaluation_scope='Development/regression only; Vasil already observed, CFRep excluded from all training and model selection',
                  production_changed=False)
    (output/'research-report.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    if best['threshold'] <= 1:
        contract = dict(features=features, task=plan['task'], classes={'0': 'Invalid', '1': 'Valid'},
                        architecture=dict(type='lstm_depth_v2', units=best['units'], features=6),
                        threshold=best['threshold'], model_sha256=digest, source_participant_split_verified=True,
                        training_detector='holistic', mediapipe_version='0.10.21', experimental=True,
                        limitations=['Academic rehabilitation labels, not IPF', 'Only five source participants',
                                     'Regression sources already observed; no new blind accuracy estimate'])
        artifact.with_suffix('.contract.json').write_text(json.dumps(contract, indent=2), encoding='utf-8')
    (OUT/f'training-{args.representation}.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report['partitions']), flush=True)


if __name__ == '__main__':
    main()
