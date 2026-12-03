"""Aspect-corrected Holistic representation, separate from existing model contracts."""

from copy import deepcopy

from normalized_side import NORMALIZED_SIDE_CONTRACT
from rehab26_dataset import prepare_rehab_side

ISOTROPIC_SIDE_CONTRACT = deepcopy(NORMALIZED_SIDE_CONTRACT)
ISOTROPIC_SIDE_CONTRACT.update(
    version=6, detector='mediapipe_holistic', detector_version='0.10.21',
    coordinates='image_normalized_then_isotropic_pixels',
    dimensions='upright_extractor_image_width_height_required',
    task='standard_vs_explicit_shallow_not_ipf',
)


def prepare_isotropic_side(raw, width, height, timestamps=None):
    """Reuse verified pixel geometry, with a distinct Holistic training contract."""
    sequence, quality = prepare_rehab_side(raw, width, height, timestamps)
    return sequence, dict(quality, image_width=width, image_height=height, representation_version=6)
