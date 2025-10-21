"""
Plugin-based effect system inspired by VibeVideo
"""
from abc import ABC, abstractmethod
from typing import Dict, Any
import numpy as np


class GlitchEffect(ABC):
    """Base class for all video effects - Plugin System"""
    
    name: str = "Effect"
    description: str = "Base effect"
    parameters: Dict[str, Dict[str, Any]] = {}  # Dict of parameter definitions
    
    def __init__(self):
        self.params = {}
        # Initialize parameters with defaults
        for param_name, param_def in self.parameters.items():
            self.params[param_name] = param_def.get("default")
            
    @abstractmethod
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        """Process a single frame"""
        ...
        
    def set_parameter(self, name: str, value: Any):
        """Set a parameter value"""
        if name in self.params:
            self.params[name] = value
            print(f"[{self.name}] {name} = {value}")
            
    def get_parameter(self, name: str) -> Any:
        """Get a parameter value"""
        return self.params.get(name)


class EffectChain:
    """Chain multiple effects together"""
    
    def __init__(self):
        self.effects = []
        self._frame_cache = {}  # Frame caching for performance
        
    def add_effect(self, effect: GlitchEffect):
        """Add an effect to the chain"""
        self.effects.append(effect)
        self.clear_cache()
        
    def remove_effect(self, index: int):
        """Remove an effect from the chain"""
        if 0 <= index < len(self.effects):
            self.effects.pop(index)
            self.clear_cache()
            
    def move_effect(self, from_index: int, to_index: int):
        """Move an effect in the chain"""
        if 0 <= from_index < len(self.effects) and 0 <= to_index < len(self.effects):
            effect = self.effects.pop(from_index)
            self.effects.insert(to_index, effect)
            self.clear_cache()
            
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        """Process frame through all effects"""
        # Check cache first
        if frame_index >= 0 and frame_index in self._frame_cache:
            return self._frame_cache[frame_index]
            
        result = frame.copy()
        for effect in self.effects:
            result = effect.process_frame(result, frame_index)
            
        # Cache the result
        if frame_index >= 0:
            self._frame_cache[frame_index] = result
            
        return result
        
    def clear_cache(self):
        """Clear the frame cache"""
        self._frame_cache.clear()
        
    def clear(self):
        """Clear all effects"""
        self.effects.clear()
        self.clear_cache()
