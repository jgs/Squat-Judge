"""Training-only resampling and participant balancing for normalized pose sequences."""

import numpy as np


def temporal_warp(sequences, rng):
    """Monotonic time interpolation shared by all joints; preserve both endpoints."""
    values = np.asarray(sequences)
    if values.ndim != 3 or values.shape[1:] != (30, 6) or not np.isfinite(values).all():
        raise ValueError('Expected finite (batch, 30, 6) sequences.')
    output = np.empty_like(values)
    grid = np.arange(30)
    for i, sequence in enumerate(values):
        increments = rng.uniform(.8, 1.2, 29)
        positions = np.r_[0., np.cumsum(increments)]
        positions *= 29 / positions[-1]
        for feature in range(6):
            output[i, :, feature] = np.interp(positions, grid, sequence[:, feature])
    return output


def participant_batch(cells, people, rng, size=32):
    """Balance source/class cells, then sample people uniformly within each cell."""
    if not cells or size % len(cells) or any(not len(cell) for cell in cells):
        raise ValueError('Nonempty cells must divide the batch size.')
    batch = []
    people = np.asarray(people)
    for cell in cells:
        identities = np.unique(people[cell])
        for _ in range(size // len(cells)):
            person = rng.choice(identities)
            batch.append(rng.choice(cell[people[cell] == person]))
    batch = np.asarray(batch, dtype=int)
    rng.shuffle(batch)
    return batch
