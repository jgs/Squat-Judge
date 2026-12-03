import numpy as np
import pytest

import depth_network


class StubNetwork:
    def get_weights(self):
        return [np.zeros((2, 3)), np.zeros(3)]

    def set_weights(self, weights):
        self.weights = weights


def test_weight_roundtrip_and_corruption_checks_without_tensorflow(tmp_path, monkeypatch):
    monkeypatch.setattr(depth_network, 'build_network', lambda units, features=51: StubNetwork())
    path = tmp_path / 'weights.npz'
    depth_network.save_weights(StubNetwork(), path)
    loaded = depth_network.load_network(path, 16)
    assert loaded.weights[0].shape == (2, 3)
    np.savez(path, arr_0=np.zeros((2, 3)))
    with pytest.raises(ValueError, match='incompletos'):
        depth_network.load_network(path, 16)
    np.savez(path, arr_0=np.full((2, 3), np.nan), arr_1=np.zeros(3))
    with pytest.raises(ValueError, match='incompatibles'):
        depth_network.load_network(path, 16)
