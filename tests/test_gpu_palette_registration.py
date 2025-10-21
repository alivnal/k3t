"""
GPU Palette Registration Test
Ensures GPU effects are exposed to node factories for GUI palette.
"""
import os, sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from nodes.effect_nodes import EffectNodeFactory
from video.gpu_plugin_manager import get_gpu_plugin_manager


def main():
    pm = get_gpu_plugin_manager()
    nodes = EffectNodeFactory.create_all_effect_nodes(pm)
    names = set(nodes.keys())

    expected = {"gpu_voronoi", "gpu_blur", "gpu_edge_detect", "gpu_pixelate"}
    missing = [n for n in expected if n not in names]

    assert not missing, f"Missing GPU nodes in factory: {missing}"
    print("[SUCCESS] GPU nodes registered in factory:", sorted(names))

if __name__ == "__main__":
    main()
