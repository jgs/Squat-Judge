"""Inferencia experimental con MediaPipe y preparación compartida con entrenamiento.

No decide validez arbitral. Se exige seleccionar un único atleta/repetición y
confirmar visibilidad lateral. Sin ello devuelve abstención antes de inferir.
"""
import argparse
import hashlib
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

from depth_training import FEATURE_CONTRACT, prepare_sequence
from depth_network import load_network
from visible_side import SIDE_CONTRACT, prepare_visible_side
from normalized_side import NORMALIZED_SIDE_CONTRACT, prepare_normalized_side
from isotropic_side import ISOTROPIC_SIDE_CONTRACT, prepare_isotropic_side
from rehab26_dataset import REHAB_CONTRACT, prepare_rehab_side
from depth_motion_quality import repetition_motion_quality
from depth_comparison import compare_candidate
from depth_tracking_quality import tracking_geometry_quality
from depth_bottom import locate_bottom, predict_bottom


def frontal_view(raw, size):
    """Indica si el clip está grabado de frente, de espaldas o muy en oblicuo.

    De lado, los dos hombros y las dos caderas casi se superponen en la imagen; de frente quedan separados. Se
    compara su separación horizontal con la longitud del tronco, en píxeles. En los clips locales revisados, los
    cuatro laterales dan medianas de hasta 0,17 (hombros) y 0,13 (caderas), y los seis frontales u oblicuos dan al
    menos 0,29 y 0,28. Se exige superar ambos cortes para no rechazar un lateral por un solo punto mal seguido.
    """
    import numpy as np
    if not isinstance(size, (list, tuple)) or len(size) != 2 or raw.ndim != 2 or raw.shape[1] != 132:
        return False
    points = raw.reshape(len(raw), 33, 4)
    x, y = points[:, :, 0]*size[0], points[:, :, 1]*size[1]
    torso = np.hypot((x[:, 11]+x[:, 12]-x[:, 23]-x[:, 24])/2, (y[:, 11]+y[:, 12]-y[:, 23]-y[:, 24])/2)
    seen = torso > 1
    if seen.sum() < 5:
        return False
    shoulders, hips = (float(np.median(np.abs(x[seen, left]-x[seen, right])/torso[seen])) for left, right in ((11, 12), (23, 24)))
    return shoulders > .25 and hips > .2


def not_upright(raw, size):
    """Indica si la persona no llega a estar de pie en el clip: tumbada en un banco, por ejemplo.

    Se mide cuánto del tronco (de caderas a hombros) es vertical en la imagen. En doce clips reales revisados el
    percentil 90 es de al menos 0,97 en nueve sentadillas y pesos muertos y de 0,19 como máximo en tres press banca.
    """
    import numpy as np
    if not isinstance(size, (list, tuple)) or len(size) != 2 or raw.ndim != 2 or raw.shape[1] != 132:
        return False
    points = raw.reshape(len(raw), 33, 4)
    x, y = points[:, :, 0]*size[0], points[:, :, 1]*size[1]
    rise = (y[:, 23]+y[:, 24]-y[:, 11]-y[:, 12])/2
    torso = np.hypot((x[:, 11]+x[:, 12]-x[:, 23]-x[:, 24])/2, rise)
    seen = torso > 1
    return bool(seen.sum() >= 5 and np.percentile(rise[seen]/torso[seen], 90) < .6)


def depth_class(score, threshold):
    return 'valid' if score >= threshold else 'invalid' if score <= .4 else 'uncertain'


def cross_check(primary, secondary, secondary_basis, bottom):
    """Segunda lectura informativa: nunca cambia la etiqueta principal ni actúa como veto.

    El veto por desacuerdo entre modelos se evaluó y se descartó (docs/MODELO.md); aquí solo se hace visible la
    coincidencia o la discrepancia para orientar la revisión humana del punto más bajo.
    """
    relation = bottom.get('observed_joint_relation') if isinstance(bottom, dict) else None
    if secondary is None:
        agreement = 'unavailable'
    elif 'uncertain' in (primary, secondary):
        agreement = 'inconclusive'
    else:
        agreement = 'agree' if primary == secondary else 'disagree'
    return dict(primary=primary, secondary=secondary, secondary_basis=secondary_basis, agreement=agreement,
                joint_relation=relation, competition_valid=None,
                scope='Lectura informativa de un segundo modelo local y de los centros articulares estimados; no es un veto ni mide las superficies anatómicas IPF.')


def evaluate(args):
    result = {'status': 'No evaluable', 'competition_valid': None, 'experimental': True}
    if not (args.target_confirmed and args.side_view and args.bottom_visible):
        return dict(result, reason='Confirme un único atleta, plano lateral y referencias de profundidad visibles.')
    if not math.isfinite(args.start) or not math.isfinite(args.end) or not 0 <= args.start < args.end:
        return dict(result, reason='Seleccione una repetición completa con tiempos finitos de inicio y final en segundos.')
    model_path = Path(args.model)
    contract = json.loads(model_path.with_suffix('.contract.json').read_text(encoding='utf-8'))
    if not isinstance(contract, dict):
        return dict(result, reason='Contrato del modelo no válido.')
    rehab = contract.get('features') == REHAB_CONTRACT
    expected_classes = {'0': 'Shallow_REHAB26', '1': 'Correct_REHAB26'} if rehab else {'0': 'Invalid', '1': 'Valid'}
    if (contract.get('model_sha256') != hashlib.sha256(model_path.read_bytes()).hexdigest()
            or contract.get('features') not in (FEATURE_CONTRACT, SIDE_CONTRACT, NORMALIZED_SIDE_CONTRACT,
                                               REHAB_CONTRACT, ISOTROPIC_SIDE_CONTRACT)
            or contract.get('classes') != expected_classes
            or (rehab and contract.get('task') != REHAB_CONTRACT['task'])):
        return dict(result, reason='Artefacto o contrato incompatible.')
    architecture = contract.get('architecture')
    dimensions = 51 if contract['features'] == FEATURE_CONTRACT else 6
    if (not isinstance(architecture, dict) or architecture.get('type') != 'lstm_depth_v2'
            or architecture.get('units') not in (16, 32) or architecture.get('features', 51) != dimensions):
        return dict(result, reason='Arquitectura o dimensiones de red incompatibles.')
    threshold = contract.get('threshold')
    if (isinstance(threshold, bool) or not isinstance(threshold, (int, float))
            or not math.isfinite(threshold) or not .6 <= threshold <= 1):
        return dict(result, reason='Umbral del contrato no válido para este prototipo.')
    import numpy as np
    with tempfile.TemporaryDirectory(prefix='squat-pose-') as temporary:
        extracted = Path(temporary) / 'pose.npz'
        command = [getattr(args, 'pose_python', None) or sys.executable,
                   str(Path(__file__).with_name('extract_depth_pose.py')), args.video, str(extracted),
                   '--start', str(args.start), '--end', str(args.end)]
        if args.roi:
            command += ['--roi', *map(str, args.roi)]
        if rehab:
            command += ['--detector', 'rehab26_pose']
        completed = subprocess.run(command, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=300)
        if completed.returncode:
            return dict(result, reason='No se pudo extraer postura. Compruebe el entorno aislado MediaPipe/protobuf.')
        with np.load(extracted, allow_pickle=False) as archive:
            raw, times = archive['raw'].copy(), archive['timestamps'].copy()
            extraction = json.loads(str(archive['metadata']))
    if not_upright(raw, extraction.get('upright_size')):
        return dict(result, reason_code='not_upright', reason='La persona no aparece de pie en el clip. Este evaluador solo valora sentadillas.')
    if frontal_view(raw, extraction.get('upright_size')):
        return dict(result, reason_code='frontal_view', reason='El vídeo parece grabado de frente, de espaldas o en oblicuo. La profundidad solo se '
                    'valora de lado, con la cadera y la rodilla del mismo perfil visibles.')
    try:
        if rehab:
            if extraction.get('mediapipe_version') != '0.10.20' or extraction.get('detector') != 'rehab26_pose':
                return dict(result, reason='Detector distinto del contrato REHAB26.')
            size = extraction.get('upright_size')
            if not isinstance(size, list) or len(size) != 2:
                return dict(result, reason='Faltan dimensiones de imagen para el contrato REHAB26.')
            sequence, quality = prepare_rehab_side(raw, *size, times)
        elif contract['features'] == ISOTROPIC_SIDE_CONTRACT:
            if extraction.get('mediapipe_version') != '0.10.21' or extraction.get('detector') != 'holistic':
                return dict(result, reason='El contrato isotrópico necesita Holistic 0.10.21.')
            size = extraction.get('upright_size')
            if not isinstance(size, list) or len(size) != 2:
                return dict(result, reason='Faltan dimensiones reales de imagen para el contrato isotrópico.')
            sequence, quality = prepare_isotropic_side(raw, *size, times)
        else:
            preparer = (prepare_normalized_side if contract['features'] == NORMALIZED_SIDE_CONTRACT else
                        prepare_visible_side if contract['features'] == SIDE_CONTRACT else prepare_sequence)
            sequence, quality = preparer(raw, times)
        if sequence.shape[1] == 6:
            try:
                quality.update(repetition_motion_quality(sequence))
            except ValueError as error:
                return dict(result, reason=str(error), reason_code='incomplete_motion')
    except ValueError as error:
        return dict(result, reason=str(error))
    by_bottom = getattr(args, 'decision_mode', 'sequence') == 'bottom'
    bottom = None
    if contract['features'] in (NORMALIZED_SIDE_CONTRACT, ISOTROPIC_SIDE_CONTRACT):
        try:
            bottom = locate_bottom(raw, times, extraction.get('upright_size'), quality['visible_side'])
        except ValueError as error:
            bottom = dict(status='No disponible', reason=str(error), competition_valid=None)
        try:
            quality.update(tracking_geometry_quality(raw, times, extraction.get('upright_size'), quality['visible_side'],
                                                     bottom_index=bottom.get('extracted_pose_index') if by_bottom else None))
        except ValueError as error:
            return dict(result, reason=str(error), reason_code='unstable_tracking')
    if by_bottom:
        if bottom is None or 'timestamp_seconds' not in bottom:
            return dict(result, reason='No se pudo localizar un fondo fiable para esta valoración.')
        try:
            bottom_model = getattr(args, 'bottom_model', None) or Path(__file__).parent/'data/models/depth-bottom-v1-20261026/classifier.npz'
            score, bottom_contract = predict_bottom(raw, extraction['upright_size'], bottom, bottom_model)
        except (OSError, ValueError, KeyError) as error:
            return dict(result, reason=str(error))
        secondary = None
        try:
            other = load_network(model_path, architecture.get('units'), dimensions)(sequence[None, ...], training=False).numpy()[0]
            if other.shape == (2,) and np.isfinite(other).all():
                secondary = depth_class(float(other[1]), threshold)
        except Exception:  # la segunda lectura es opcional: su fallo no invalida la principal
            secondary = None
        return dict(result, status='Resultado experimental del punto más bajo; revisión humana necesaria',
                    cross_check=cross_check(depth_class(score, .6), secondary, 'complete_sequence', bottom),
                    label='Compatible con la clase «válida» del conjunto local' if score >= .6 else
                          'Compatible con la clase «inválida» del conjunto local' if score <= .4 else 'No concluyente',
                    task='bottom_standard_vs_shallow', decision_basis='bottom_features', bottom=bottom,
                    score_valid=score, threshold=.6, quality=quality, extraction=extraction,
                    model_sha256=bottom_contract['model_sha256'],
                    reason='Modelo estático entrenado con referencias REHAB26 en el fondo observado. '
                           'No mide directamente las superficies anatómicas IPF; puntuación no calibrada.')
    model = load_network(model_path, architecture.get('units'), dimensions)
    scores = model(sequence[None, ...], training=False).numpy()[0]
    if (scores.shape != (2,) or not np.isfinite(scores).all() or (scores < 0).any() or (scores > 1).any()
            or not np.isclose(scores.sum(), 1) or not 0 <= threshold <= 1):
        return dict(result, reason='Salida o umbral del modelo no válidos.')
    # Zona de abstención: una puntuación baja no es una prueba de nulidad.
    label = 'Compatible con la clase «válida» del conjunto local' if float(scores[1]) >= threshold else (
        'Compatible con la clase «inválida» del conjunto local' if float(scores[1]) <= .4 else 'No concluyente')
    if rehab:
        prediction = 'correct_reference' if float(scores[1]) >= threshold else 'shallow_reference' if float(scores[1]) <= .4 else 'uncertain'
        return dict(result, status='Resultado experimental según referencia REHAB26',
                    task=REHAB_CONTRACT['task'], class_prediction=prediction,
                    label={'correct_reference': 'Compatible con ejecución correcta de REHAB26',
                           'shallow_reference': 'Compatible con sentadilla superficial de REHAB26',
                           'uncertain': 'No concluyente'}[prediction], score_valid=float(scores[1]), threshold=threshold,
                    quality=quality, extraction=extraction, model_sha256=contract['model_sha256'], athlete_disjoint=True,
                    reason='Referencia académica de sentadilla sin barra; no aplica el criterio IPF ni certifica profundidad de competición.')
    response = dict(result, status='Resultado experimental; revisión humana necesaria', label=label,
                score_valid=float(scores[1]), threshold=threshold, quality=quality,
                bottom=bottom, decision_basis='complete_sequence',
                extraction=extraction,
                model_sha256=contract['model_sha256'], athlete_disjoint=False,
                reason='Sin validación por atleta ni revisión independiente de etiquetas; no certifica profundidad IPF.')
    if not rehab and isinstance(bottom, dict) and 'timestamp_seconds' in bottom:
        secondary = None
        try:
            bottom_model = getattr(args, 'bottom_model', None) or Path(__file__).parent/'data/models/depth-bottom-v1-20261026/classifier.npz'
            secondary = depth_class(predict_bottom(raw, extraction['upright_size'], bottom, bottom_model)[0], .6)
        except Exception:  # la segunda lectura es opcional
            secondary = None
        response['cross_check'] = cross_check(depth_class(float(scores[1]), threshold), secondary, 'bottom_features', bottom)
    if getattr(args, 'compare_candidate', False):
        if contract['features'] == NORMALIZED_SIDE_CONTRACT:
            primary = 'standard_reference' if float(scores[1]) >= threshold else 'shallow_reference' if float(scores[1]) <= .4 else 'uncertain'
            response['comparison'] = compare_candidate(sequence, extraction, primary)
        else:
            response['comparison'] = dict(status='No disponible', competition_valid=None,
                                          reason='La comparación necesita el modelo principal v4 normalizado.')
    return response


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video')
    parser.add_argument('--model', default='data/models/depth-mediapipe-v4-normalized-20261023/classifier.npz')
    parser.add_argument('--start', type=float, required=True)
    parser.add_argument('--end', type=float, required=True)
    parser.add_argument('--roi', type=int, nargs=4, help='x y ancho alto en píxeles; un único atleta')
    parser.add_argument('--target-confirmed', action='store_true')
    parser.add_argument('--side-view', action='store_true')
    parser.add_argument('--bottom-visible', action='store_true')
    parser.add_argument('--output')
    parser.add_argument('--pose-python', help='Python del entorno separado de extracción MediaPipe')
    parser.add_argument('--compare-candidate', action='store_true', help='Comparación optativa con la candidata mixta local, sobre la misma postura')
    parser.add_argument('--decision-mode', choices=['sequence', 'bottom'], default='sequence')
    parser.add_argument('--bottom-model', help='Artefacto independiente del clasificador estático del fondo')
    args = parser.parse_args()
    try:
        result = evaluate(args)
    except (OSError, ValueError, KeyError, subprocess.TimeoutExpired) as error:
        result = {'status': 'No evaluable', 'reason': str(error), 'competition_valid': None}
    text = json.dumps(result, indent=2, ensure_ascii=False)
    if args.output:
        Path(args.output).write_text(text, encoding='utf-8')
    print(text)


if __name__ == '__main__':
    main()
