"""
Headless GPU Node Adapter
A non-Qt adapter that mimics a node 'process' API using GPUPluginManager.
Use this in headless tests or CLI pipelines.
"""
from typing import Dict, Any
import numpy as np
from video.gpu_plugin_manager import get_gpu_plugin_manager


class GPUEffectAdapter:
    def __init__(self, effect_name: str, params: Dict[str, Any] | None = None):
        self.effect_name = effect_name
        self.params = params.copy() if params else {}
        self._gpu = get_gpu_plugin_manager()

    def set_param(self, key: str, value: Any):
        self.params[key] = value

    def process(self, frame: np.ndarray) -> np.ndarray:
        if frame is None:
            return None
        return self._gpu.process(self.effect_name, frame, **self.params)
