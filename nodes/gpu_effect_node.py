"""
GPU Effect Node
Node that wraps GPUPluginManager effects for node graph usage
"""

from typing import Dict, Any
import numpy as np

from nodes.ported_node import PortedNode
from nodes.port_types import PortType
from video.gpu_plugin_manager import get_gpu_plugin_manager


class GPUEffectNode(PortedNode):
    """Node that processes frames using GPUPluginManager effect"""

    def __init__(self, effect_name: str, title: str | None = None, params: Dict[str, Any] | None = None):
        self.effect_name = effect_name
        self.params: Dict[str, Any] = params.copy() if params else {}
        node_title = title or f"GPU: {effect_name}"
        super().__init__(node_title)
        
        # Cached plugin manager
        self._gpu = get_gpu_plugin_manager()

    def setup_ports(self):
        self.add_input("in", PortType.VIDEO, "Input")
        self.add_output("out", PortType.VIDEO, "Output")

    def set_param(self, key: str, value: Any):
        self.params[key] = value

    def process(self, input_frame: np.ndarray) -> np.ndarray:
        if input_frame is None:
            return None
        # Pass frame through selected GPU effect
        try:
            out = self._gpu.process(self.effect_name, input_frame, **self.params)
            return out
        except Exception as e:
            print(f"[GPUEffectNode:{self.effect_name}] Error: {e}")
            return input_frame
