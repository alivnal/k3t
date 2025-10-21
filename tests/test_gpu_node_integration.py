"""
GPU Node Integration Test
Validates GPUEffectNode processes frames via GPUPluginManager
"""

import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import numpy as np
from video.gpu_node_adapter import GPUEffectAdapter


def make_test_frame(w=320, h=240):
    xs = np.linspace(0, 1, w, dtype=np.float32)
    ys = np.linspace(0, 1, h, dtype=np.float32)
    x, y = np.meshgrid(xs, ys, indexing='xy')  # shapes (h, w)
    r = (x * 255).astype(np.uint8)
    g = (y * 255).astype(np.uint8)
    b = ((1 - x) * 255).astype(np.uint8)
    return np.dstack([b, g, r])


def quick_check(name: str, node):
    inp = make_test_frame()
    out = node.process(inp)
    assert out is not None, f"{name}: output None"
    assert isinstance(out, np.ndarray), f"{name}: wrong type {type(out)}"
    assert out.shape == inp.shape, f"{name}: shape mismatch {out.shape} != {inp.shape}"
    # Should generally differ
    assert not np.array_equal(out, inp), f"{name}: no change"


def main():
    print("\n=== GPU Node Integration Test ===\n")

    # Test a couple of GPU effects via node
    voronoi = GPUEffectAdapter('gpu_voronoi', params={'scale': 10.0, 'phase': 0.0, 'intensity': 1.0})
    blur = GPUEffectAdapter('gpu_blur', params={'radius': 3})

    quick_check('Voronoi', voronoi)
    quick_check('Blur', blur)

    print("[SUCCESS] GPUEffectNode works with GPUPluginManager")


if __name__ == '__main__':
    main()
