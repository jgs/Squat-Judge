"""Entrenar un detector académico de sentadilla superficial con personas separadas."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import argparse
import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')

import numpy as np

from depth_network import build_network, load_network, save_weights
from depth_training import classification_metrics
from rehab26_dataset import REHAB_CONTRACT, write_prepared


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cache', default='data/models/rehab26-v5-prepared.npz')
    parser.add_argument('--output', default='data/models/depth-rehab26-v5-20261023')
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    cache = Path(args.cache)
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        metadata = write_prepared('data/datasets/rehab26', cache)
    with np.load(cache, allow_pickle=False) as data:
        metadata = json.loads(str(data['metadata']))
        sequences = data['sequences'].copy()
    if metadata['features'] != REHAB_CONTRACT:
        raise ValueError('Contrato de preparación diferente')
    arrays = {}
    partitions = {}
    for split in ('train', 'validation', 'test'):
        indices = [i for i, row in enumerate(metadata['records']) if row['split'] == split]
        rows = [metadata['records'][i] for i in indices]
        arrays[split] = sequences[indices], np.array([row['label'] for row in rows])
        partitions[split] = rows
        if set(arrays[split][1]) != {0, 1}:
            raise ValueError('Cada partición necesita ambas clases')
    groups = [{row['person'] for row in rows} for rows in partitions.values()]
    if any(groups[i] & groups[j] for i in range(3) for j in range(i+1, 3)):
        raise ValueError('Una persona aparece en varias particiones')
    print(json.dumps(dict(usable=len(sequences), rejected=len(metadata['rejected']),
                         partitions={k: dict(n=len(y), shallow=int((y == 0).sum())) for k, (x, y) in arrays.items()})), flush=True)
    if args.prepare_only:
        return
    output = Path(args.output)
    output.mkdir(parents=True, exist_ok=False)
    (output / 'split-manifest.json').write_text(json.dumps(partitions, ensure_ascii=False, indent=2), encoding='utf-8')
    import tensorflow as tf
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    tf.config.experimental.enable_op_determinism()
    train_x, train_y = arrays['train']
    mirrored = train_x.copy().reshape(-1, 30, 3, 2)
    mirrored[:, :, :, 0] *= -1
    train_x = np.concatenate([train_x, mirrored.reshape(-1, 30, 6)])
    train_y = np.tile(train_y, 2)
    classes = [np.flatnonzero(train_y == label) for label in (0, 1)]
    val_x, val_y = arrays['validation']
    best, experiments = None, []
    for units in (16, 32):
        tf.keras.backend.clear_session()
        tf.keras.utils.set_random_seed(20261023 + units)
        network = build_network(units, 6)
        network.compile(optimizer=tf.keras.optimizers.Adam(.001), loss='sparse_categorical_crossentropy')
        rng = np.random.default_rng(20261023)
        loss_best, patience, weights, selected_epoch = float('inf'), 0, None, 0
        for epoch in range(100):
            for _ in range(max(1, int(np.ceil(len(train_y)/32)))):
                batch = np.concatenate([rng.choice(group, 16, replace=True) for group in classes])
                rng.shuffle(batch)
                network.train_on_batch(train_x[batch], train_y[batch])
            scores = network(val_x, training=False).numpy()
            losses = -np.log(np.maximum(scores[np.arange(len(val_y)), val_y], 1e-8))
            loss = float(np.mean([losses[val_y == label].mean() for label in (0, 1)]))
            if loss < loss_best - .001:
                loss_best, patience, weights, selected_epoch = loss, 0, network.get_weights(), epoch+1
            else:
                patience += 1
            if epoch % 10 == 0:
                print(f'LSTM {units}: época {epoch+1}, pérdida equilibrada validación {loss:.4f}', flush=True)
            if patience >= 12:
                break
        network.set_weights(weights)
        scores = network(val_x, training=False).numpy()[:, 1]
        threshold = max(.6, float(np.nextafter(float(scores[val_y == 0].max()), float('inf'))))
        metrics = classification_metrics(val_y, scores, threshold)
        rank = (metrics['true_valid']/metrics['valid_count'], -loss_best)
        path = output / f'candidate-{units}.npz'
        save_weights(network, path)
        experiment = dict(units=units, epochs_run=epoch+1, selected_epoch=selected_epoch,
                          validation_loss=loss_best, threshold=threshold, validation=metrics)
        experiments.append(experiment)
        if best is None or rank > best['rank']:
            best = dict(experiment, path=path, rank=rank)
    selected = load_network(best['path'], best['units'], 6)
    artifact = output / 'classifier.npz'
    save_weights(selected, artifact)
    # La persona de prueba se evalúa solo tras elegir red y umbral en validación.
    test_x, test_y = arrays['test']
    test_scores = selected(test_x, training=False).numpy()[:, 1]
    report = dict(status='experimental_academic_shallow_squat_not_ipf', source_doi=REHAB_CONTRACT['source_doi'],
                  features=REHAB_CONTRACT, source_labels=metadata['source_labels'], source_files=metadata['source_files'],
                  prepared_data_sha256=hashlib.sha256(cache.read_bytes()).hexdigest(),
                  data=dict(usable=len(sequences), rejected=metadata['rejected'], athlete_disjoint=True,
                            identities='five dataset participants; train 3 / validation 1 / test 1'),
                  experiments=experiments, selected_units=best['units'], threshold=best['threshold'],
                  test_metrics=classification_metrics(test_y, test_scores, best['threshold']),
                  test_observations=[dict(clip=row['clip'], label=row['label'], score_valid=float(score))
                                     for row, score in zip(partitions['test'], test_scores)],
                  limitations=['Criterio de rehabilitación, no etiqueta IPF', 'Solo cinco personas, una de prueba',
                               'Múltiples repeticiones de una persona no son muestras independientes',
                               'Entrenamiento con poses de los autores; comprobar transferencia al extractor local',
                               'Sin carga de barra en este conjunto', 'Puntuaciones sin calibración probabilística'])
    (output / 'training-report.json').write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding='utf-8')
    contract = dict(model_sha256=hashlib.sha256(artifact.read_bytes()).hexdigest(), features=REHAB_CONTRACT,
                    architecture=dict(type='lstm_depth_v2', units=best['units'], features=6),
                    classes={'0': 'Shallow_REHAB26', '1': 'Correct_REHAB26'}, threshold=best['threshold'],
                    task=REHAB_CONTRACT['task'],
                    validation=dict(reviewed=False, athlete_disjoint=True, report='training-report.json',
                                    domain='bodyweight rehabilitation exercises; not IPF barbell squats'))
    artifact.with_suffix('.contract.json').write_text(json.dumps(contract, indent=2), encoding='utf-8')
    print(json.dumps(dict(test=report['test_metrics'], output=str(output))), flush=True)


if __name__ == '__main__':
    main()
