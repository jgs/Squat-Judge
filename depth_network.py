"""Arquitectura fija: pesos NPZ sin pickle ni deserialización de objetos Keras."""
import numpy as np


def build_network(units, features=51):
    import tensorflow as tf
    if units not in (16, 32) or features not in (6, 51):
        raise ValueError('Arquitectura no admitida.')
    return tf.keras.Sequential([tf.keras.layers.Input((30, features)), tf.keras.layers.LSTM(units),
                                tf.keras.layers.Dropout(.2), tf.keras.layers.Dense(16, activation='relu'),
                                tf.keras.layers.Dense(2, activation='softmax')])


def save_weights(model, path):
    np.savez_compressed(path, *model.get_weights())


def load_network(path, units, features=51):
    model = build_network(units, features)
    expected = model.get_weights()
    with np.load(path, allow_pickle=False) as stored:
        if set(stored.files) != {f'arr_{i}' for i in range(len(expected))}:
            raise ValueError('Pesos incompletos.')
        weights = [stored[f'arr_{i}'] for i in range(len(expected))]
        if any(value.shape != reference.shape or not np.isfinite(value).all()
               for value, reference in zip(weights, expected)):
            raise ValueError('Forma o valores de pesos incompatibles.')
    model.set_weights(weights)
    return model
