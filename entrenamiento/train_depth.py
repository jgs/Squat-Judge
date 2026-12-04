"""Reentrenar artefactos locales nuevos; selección SOLO con validación."""
import _raiz  # noqa: F401  (añade la raíz del proyecto a la ruta de importación)
import argparse
import hashlib
import json
import os
from pathlib import Path

os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL', '2')
os.environ.setdefault('TF_ENABLE_ONEDNN_OPTS', '0')

import numpy as np

from depth_training import FEATURE_CONTRACT, classification_metrics, load_dataset, split_records
from depth_network import build_network, load_network, save_weights
from visible_side import SIDE_CONTRACT, prepare_visible_side
from normalized_side import NORMALIZED_SIDE_CONTRACT, prepare_normalized_side


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--dataset', default='data/datasets/Squat_Data',
                        help='Carpeta del conjunto de vídeos etiquetados (no se distribuye; véase docs/DATOS.md).')
    parser.add_argument('--output')
    parser.add_argument('--epochs', type=int, default=60)
    parser.add_argument('--cache')
    parser.add_argument('--representation', choices=['full', 'visible', 'normalized'], default='full')
    parser.add_argument('--prepare-only', action='store_true')
    args = parser.parse_args()
    if not 1 <= args.epochs <= 1000:
        parser.error('El número de épocas debe estar entre 1 y 1000.')
    features_contract = {'full': FEATURE_CONTRACT, 'visible': SIDE_CONTRACT,
                         'normalized': NORMALIZED_SIDE_CONTRACT}[args.representation]
    dimensions = 51 if args.representation == 'full' else 6
    version = {'full': 'v2', 'visible': 'v3-visible', 'normalized': 'v4-normalized'}[args.representation]
    output = Path(args.output or f'data/models/depth-mediapipe-{version}-final')
    cache = Path(args.cache or f'data/models/depth-dataset-{version}.npz')
    if cache.is_file() and not args.prepare_only:
        with np.load(cache, allow_pickle=False) as prepared:
            metadata = json.loads(str(prepared['metadata']))
            if (metadata['features'] != features_contract
                    or metadata.get('dataset_root') != str(Path(args.dataset).resolve())):
                raise ValueError('Caché incompatible: vuelva a preparar los datos.')
            records = [dict(row, sequence=sequence) for row, sequence in zip(metadata['records'], prepared['sequences'])]
            rejected = metadata['rejected']
    else:
        if not Path(args.dataset).is_dir():
            parser.error(f'No se encuentra el conjunto de datos en «{args.dataset}». No se distribuye con el proyecto: '
                         'descárguelo (docs/DATOS.md) e indique su carpeta con --dataset.')
        preparer = {'visible': prepare_visible_side, 'normalized': prepare_normalized_side}.get(args.representation)
        records, rejected = load_dataset(args.dataset, preparer) if preparer else load_dataset(args.dataset)
        if not records:
            raise ValueError('No hay clips válidos suficientes para preparar el entrenamiento.')
        cache.parent.mkdir(parents=True, exist_ok=True)
        metadata = {'features': features_contract, 'rejected': rejected, 'dataset_root': str(Path(args.dataset).resolve()),
                    'records': [{k: v for k, v in row.items() if k != 'sequence'} for row in records]}
        temporary_cache = cache.with_name(f'{cache.stem}-{os.getpid()}.tmp.npz')
        np.savez_compressed(temporary_cache, sequences=np.stack([r['sequence'] for r in records]), metadata=json.dumps(metadata))
        os.replace(temporary_cache, cache)
    if args.prepare_only:
        print(f'Caché preparada: {len(records)} clips; {len(rejected)} rechazados.', flush=True)
        return
    output.mkdir(parents=True, exist_ok=False)
    parts = split_records(records)
    arrays = {name: (np.stack([r['sequence'] for r in rows]), np.array([r['label'] for r in rows]))
              for name, rows in parts.items()}
    if any(set(labels.tolist()) != {0, 1} for _, labels in arrays.values()):
        raise ValueError('Cada partición necesita ejemplos de ambas clases; revisar los datos.')
    manifest = {name: [{k: v for k, v in row.items() if k != 'sequence'} for row in rows] for name, rows in parts.items()}
    (output / 'split-manifest.json').write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps({'usable': len(records), 'rejected': len(rejected), 'partitions': {k: len(v) for k, v in parts.items()}}), flush=True)
    import tensorflow as tf
    tf.config.threading.set_intra_op_parallelism_threads(2)
    tf.config.threading.set_inter_op_parallelism_threads(2)
    tf.config.experimental.enable_op_determinism()
    x, y = arrays['train']
    mirror = x.copy().reshape(-1, 30, len(features_contract['landmarks']) if dimensions == 6 else 17,
                              len(features_contract['channels']))
    mirror[:, :, :, 0] *= -1
    # Aumento solo después de dividir clips, sin duplicar la prueba.
    x = np.concatenate([x, mirror.reshape(-1, 30, dimensions)])
    y = np.concatenate([y, y])
    experiments = []
    best = None
    for units in (16, 32):
        tf.keras.backend.clear_session()
        tf.keras.utils.set_random_seed(20261002 + units)
        model = build_network(units, dimensions)
        model.compile(optimizer=tf.keras.optimizers.Adam(.001), loss='sparse_categorical_crossentropy')
        rng = np.random.default_rng(20261002)
        best_loss, patience, weights, selected_epoch = float('inf'), 0, None, 0
        for epoch in range(args.epochs):
            for batch in np.array_split(rng.permutation(len(x)), max(1, int(np.ceil(len(x) / 32)))):
                model.train_on_batch(x[batch], y[batch])
            val_x, val_y = arrays['validation']
            scores = model(val_x, training=False).numpy()
            loss = float(-np.log(np.maximum(scores[np.arange(len(val_y)), val_y], 1e-8)).mean())
            if loss < best_loss - .001:
                best_loss, patience, weights, selected_epoch = loss, 0, model.get_weights(), epoch + 1
            else:
                patience += 1
            if epoch % 10 == 0:
                print(f'LSTM {units}: época {epoch + 1}, pérdida validación {loss:.4f}', flush=True)
            if patience >= 12:
                break
        model.set_weights(weights)
        val_scores = model(arrays['validation'][0], training=False).numpy()[:, 1]
        entry = {'units': units, 'epochs_run': epoch + 1, 'selected_epoch': selected_epoch,
                 'validation_loss': best_loss, 'validation': classification_metrics(arrays['validation'][1], val_scores)}
        candidate_threshold = float(max(.6, min(1., np.nextafter(float(val_scores[arrays['validation'][1] == 0].max()), float('inf')))))
        entry['validation_conservative'] = classification_metrics(arrays['validation'][1], val_scores, candidate_threshold)
        experiments.append(entry)
        candidate = output / f'candidate-{units}.npz'
        print(f'Guardando candidato {units}', flush=True)
        save_weights(model, candidate)
        # V4 compara cobertura válida bajo la misma regla conservadora, SOLO en validación.
        better = (best is None or best_loss < best['validation_loss'])
        if args.representation == 'normalized' and best is not None:
            better = (entry['validation_conservative']['true_valid'], -best_loss) > (
                best['validation_conservative']['true_valid'], -best['validation_loss'])
        if better:
            best = dict(entry, path=candidate, scores=val_scores)
    # Umbral conservador: escoger con validación, nunca con prueba.
    val_labels = arrays['validation'][1]
    invalid_scores = best['scores'][val_labels == 0]
    threshold = float(max(.6, min(1., np.nextafter(float(invalid_scores.max()), float('inf')))))
    selected = load_network(best['path'], best['units'], dimensions)
    artifact = output / 'classifier.npz'
    save_weights(selected, artifact)
    test_scores = selected(arrays['test'][0], training=False).numpy()[:, 1]
    report = {
        'status': 'experimental_no_athlete_validation', 'seed': 20261002,
        'data': {'available': len(records) + len(rejected), 'usable': len(records), 'rejected': rejected,
                 'athlete_ids_available': False, 'labels_independently_reviewed': False,
                 'license_origin': 'archivos locales del proyecto; licencia original no documentada; no redistribuir'},
        'features': features_contract, 'experiments': experiments,
        'selected_units': best['units'], 'threshold_policy': 'max(0.6, next_float(max_invalid_validation_score))',
        'model_selection': ('maximum_validation_true_valid_under_conservative_threshold_then_validation_loss'
                            if args.representation == 'normalized' else 'minimum_validation_loss'),
        'validation_selected': classification_metrics(val_labels, best['scores'], threshold),
        'test_default': classification_metrics(arrays['test'][1], test_scores),
        'test_conservative': classification_metrics(arrays['test'][1], test_scores, threshold),
        'test_observations': [{'clip': row['clip'], 'label': row['label'], 'score_valid': float(score)}
                              for row, score in zip(parts['test'], test_scores)],
        'limitations': ['No independencia por atleta verificable', 'Etiquetas locales sin revisión arbitral independiente',
                        'Sin vídeos originales ni FPS; muestreo de fase relativa', 'No certifica validez IPF completa',
                        'La puntuación no es una probabilidad de validez calibrada'],
        'versions': {'tensorflow': tf.__version__, 'numpy': np.__version__},
        'prepared_data_sha256': hashlib.sha256(cache.read_bytes()).hexdigest(),
        'evaluation_role': ('development_regression_previously_observed_v2_partition'
                            if args.representation != 'full' else 'internal_clip_holdout'),
    }
    (output / 'training-report.json').write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding='utf-8')
    contract = {'model_sha256': hashlib.sha256(artifact.read_bytes()).hexdigest(), 'features': features_contract,
                'architecture': {'type': 'lstm_depth_v2', 'units': best['units'], 'features': dimensions},
                'classes': {'0': 'Invalid', '1': 'Valid'}, 'threshold': threshold,
                'validation': {'reviewed': False, 'athlete_disjoint': False, 'report': 'training-report.json'}}
    artifact.with_suffix('.contract.json').write_text(json.dumps(contract, indent=2), encoding='utf-8')
    print(json.dumps({'test': report['test_conservative'], 'output': str(output)}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
