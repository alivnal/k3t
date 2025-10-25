"""
GPU Plugin Manager
Manages GPU-accelerated effects and provides automatic CPU fallback
"""

import sys
import os
from typing import Dict, List, Type, Optional
import numpy as np

# Add parent to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from video.gpu_effect_base import GPUEffectBase
from video.gpu_effects import (
    GPUVoronoiEffect,
    GPUBlurEffect,
    GPUEdgeDetectEffect,
    GPUPixelateEffect
)


class GPUPluginManager:
    """
    Manages GPU-accelerated effects with automatic registration and fallback
    
    Features:
    - Automatic effect registration
    - Lazy GPU initialization
    - CPU fallback on GPU failure
    - Effect pooling and reuse
    - Performance monitoring
    """
    
    def __init__(self):
        """Initialize GPU plugin manager"""
        self.effects: Dict[str, Type[GPUEffectBase]] = {}
        self.instances: Dict[str, GPUEffectBase] = {}
        self.total_gpu_frames = 0
        self.total_cpu_frames = 0
        
        # Register built-in effects
        self._register_builtin_effects()
    
    def _register_builtin_effects(self):
        """Register all built-in GPU effects"""
        self.register_effect('gpu_voronoi', GPUVoronoiEffect)
        self.register_effect('gpu_blur', GPUBlurEffect)
        self.register_effect('gpu_edge_detect', GPUEdgeDetectEffect)
        self.register_effect('gpu_pixelate', GPUPixelateEffect)
        
        print(f"[GPUPluginManager] Registered {len(self.effects)} GPU effects")
    
    def register_effect(self, name: str, effect_class: Type[GPUEffectBase]):
        """
        Register a GPU effect
        
        Args:
            name: Effect identifier
            effect_class: GPUEffectBase subclass
        """
        if not issubclass(effect_class, GPUEffectBase):
            raise ValueError(f"{effect_class} must inherit from GPUEffectBase")
        
        self.effects[name] = effect_class
    
    def get_effect(self, name: str, force_new: bool = False) -> Optional[GPUEffectBase]:
        """
        Get or create effect instance
        
        Args:
            name: Effect identifier
            force_new: Force creation of new instance (for chain processing)
            
        Returns:
            Effect instance or None if not found
        """
        if name not in self.effects:
            return None
        
        # Create new instance if forced or doesn't exist
        if force_new or name not in self.instances:
            return self.effects[name]()
        
        return self.instances[name]
    
    def process(self, effect_name: str, frame: np.ndarray, **params) -> np.ndarray:
        """
        Process frame with specified effect
        
        Args:
            effect_name: Effect to use
            frame: Input frame
            **params: Effect parameters
            
        Returns:
            Processed frame
        """
        effect = self.get_effect(effect_name)
        
        if effect is None:
            print(f"[GPUPluginManager] ⚠️ Effect '{effect_name}' not found")
            return frame
        
        # Process
        result = effect.process(frame, **params)
        
        # Update stats
        stats = effect.get_stats()
        self.total_gpu_frames = sum(inst.get_stats()['gpu_frames'] 
                                    for inst in self.instances.values())
        self.total_cpu_frames = sum(inst.get_stats()['cpu_frames'] 
                                    for inst in self.instances.values())
        
        return result
    
    def process_chain(self, frame: np.ndarray, effect_names: List[str], 
                     scale_factor: float = 1.0, **params) -> np.ndarray:
        """
        Process frame through a chain of GPU effects with texture sharing optimization
        
        Args:
            frame: Input frame
            effect_names: List of effect names to apply in order
            scale_factor: Resolution scaling factor for performance (0.5 = half res)
            **params: Parameters for all effects
            
        Returns:
            Processed frame
        """
        if not effect_names:
            return frame
        
        current_frame = frame
        shared_texture = None
        
        for i, effect_name in enumerate(effect_names):
            # Get fresh effect instance for each step (avoid texture conflicts)
            effect = self.get_effect(effect_name, force_new=True)
            if effect is None:
                print(f"[GPUPluginManager] ⚠️ Skipping unknown effect '{effect_name}' in chain")
                continue
            
            # Set scale factor for all effects in chain (consistent resolution)
            effect.scale_factor = scale_factor
            
            # Chain optimization: Use previous effect's output texture as input (if sizes match)
            if i > 0 and shared_texture and hasattr(effect, 'shared_texture'):
                shared_size = shared_texture.size
                target_size = (int(frame.shape[1] * scale_factor), int(frame.shape[0] * scale_factor))
                if shared_size == target_size:
                    effect.shared_texture = shared_texture
                else:
                    effect.shared_texture = None  # Size mismatch, don't use shared
            
            # Process with current effect
            current_frame = effect.process(current_frame, **params)
            
            # Store output texture for next effect (if GPU effect and successful)
            if hasattr(effect, 'output_texture') and effect.output_texture and effect.gpu_available:
                shared_texture = effect.output_texture
        
        # Upscale back to original resolution if scaled down
        if scale_factor < 1.0:
            import cv2
            original_height, original_width = frame.shape[:2]
            current_frame = cv2.resize(current_frame, (original_width, original_height), interpolation=cv2.INTER_LINEAR)
        
        return current_frame
    
    def list_effects(self) -> List[str]:
        """Get list of available effects"""
        return list(self.effects.keys())
    
    def get_global_stats(self) -> Dict:
        """Get global performance statistics"""
        total = self.total_gpu_frames + self.total_cpu_frames
        
        stats = {
            'gpu_frames': self.total_gpu_frames,
            'cpu_frames': self.total_cpu_frames,
            'total_frames': total,
            'gpu_percentage': (self.total_gpu_frames / total * 100) if total > 0 else 0,
            'effects_registered': len(self.effects),
            'effects_active': len(self.instances)
        }
        
        # Per-effect stats
        stats['per_effect'] = {}
        for name, instance in self.instances.items():
            stats['per_effect'][name] = instance.get_stats()
        
        return stats

    def get_statistics(self) -> Dict:
        """Compatibility wrapper used by tests; extends global stats with cache fields.

        Returns a dict containing at least the following keys expected by tests:
        - total_processed
        - cache_hits
        - cache_misses
        Along with the full global stats payload from get_global_stats().
        """
        stats = self.get_global_stats()
        # Compute total processed frames
        stats['total_processed'] = stats.get('total_frames', 0)
        # Cache-related metrics are managed in lower-level GPU processors; expose zeros here.
        stats.setdefault('cache_hits', 0)
        stats.setdefault('cache_misses', 0)
        return stats

    def get_effect_classes(self) -> Dict[str, Type[GPUEffectBase]]:
        """Expose registered GPU effect classes for factories/UI"""
        return self.effects.copy()
    
    def print_stats(self):
        """Print performance statistics"""
        stats = self.get_global_stats()
        
        print("\n" + "="*60)
        print("📊 GPU PLUGIN MANAGER STATISTICS")
        print("="*60)
        print(f"\n🎯 Global Stats:")
        print(f"   GPU Frames: {stats['gpu_frames']}")
        print(f"   CPU Frames: {stats['cpu_frames']}")
        print(f"   Total Frames: {stats['total_frames']}")
        print(f"   GPU Usage: {stats['gpu_percentage']:.1f}%")
        print(f"   Effects Registered: {stats['effects_registered']}")
        print(f"   Effects Active: {stats['effects_active']}")
        
        if stats['per_effect']:
            print(f"\n📈 Per-Effect Stats:")
            for name, effect_stats in stats['per_effect'].items():
                gpu_pct = effect_stats['gpu_percentage']
                print(f"   {name:20} GPU: {gpu_pct:5.1f}% "
                      f"({effect_stats['gpu_frames']}/{effect_stats['total_frames']})")
        
        print("="*60)
    
    def release_all(self):
        """Release all GPU resources"""
        for instance in self.instances.values():
            instance.release()
        self.instances.clear()
        print("[GPUPluginManager] 🗑️ Released all GPU resources")


# Global singleton
_gpu_plugin_manager: Optional[GPUPluginManager] = None


def get_gpu_plugin_manager() -> GPUPluginManager:
    """Get global GPU plugin manager instance"""
    # pylint: disable=global-statement
    global _gpu_plugin_manager
    if _gpu_plugin_manager is None:
        _gpu_plugin_manager = GPUPluginManager()
    return _gpu_plugin_manager

def get_effect_classes() -> Dict[str, Type[GPUEffectBase]]:
    """Expose registered effect classes (for factories/UI)"""
    return get_gpu_plugin_manager().effects.copy()
