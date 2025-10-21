"""
Example glitch effects plugin
"""
from video.effects import GlitchEffect
import numpy as np
import cv2


class RGBShiftEffect(GlitchEffect):
    """Shift RGB channels separately for glitch effect"""
    
    name = "RGB Shift"
    description = "Shift color channels horizontally for chromatic aberration"
    
    parameters = {
        "r_shift": {
            "type": int,
            "min": -50,
            "max": 50,
            "default": 10,
            "description": "Red channel horizontal shift"
        },
        "g_shift": {
            "type": int,
            "min": -50,
            "max": 50,
            "default": 0,
            "description": "Green channel horizontal shift"
        },
        "b_shift": {
            "type": int,
            "min": -50,
            "max": 50,
            "default": -10,
            "description": "Blue channel horizontal shift"
        },
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        """Apply RGB channel shifting"""
        if frame is None:
            return None
            
        h, w = frame.shape[:2]
        result = np.zeros_like(frame)
        
        # Shift each channel
        r_shift = int(self.params.get("r_shift", 10))
        g_shift = int(self.params.get("g_shift", 0))
        b_shift = int(self.params.get("b_shift", -10))
        
        # Red channel
        if r_shift >= 0:
            result[:, r_shift:, 2] = frame[:, :w-r_shift, 2]
        else:
            result[:, :w+r_shift, 2] = frame[:, -r_shift:, 2]
            
        # Green channel
        if g_shift >= 0:
            result[:, g_shift:, 1] = frame[:, :w-g_shift, 1]
        else:
            result[:, :w+g_shift, 1] = frame[:, -g_shift:, 1]
            
        # Blue channel
        if b_shift >= 0:
            result[:, b_shift:, 0] = frame[:, :w-b_shift, 0]
        else:
            result[:, :w+b_shift, 0] = frame[:, -b_shift:, 0]
            
        return result


class GlitchBlocksEffect(GlitchEffect):
    """Create random glitch blocks"""
    
    name = "Glitch Blocks"
    description = "Random rectangular glitch artifacts"
    
    parameters = {
        "intensity": {
            "type": float,
            "min": 0.0,
            "max": 1.0,
            "default": 0.3,
            "description": "Glitch intensity (0-1)"
        },
        "block_size": {
            "type": int,
            "min": 10,
            "max": 200,
            "default": 50,
            "description": "Size of glitch blocks"
        },
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        """Apply glitch blocks"""
        if frame is None:
            return None
            
        result = frame.copy()
        h, w = frame.shape[:2]
        
        intensity = self.params.get("intensity", 0.3)
        block_size = int(self.params.get("block_size", 50))
        
        # Number of blocks based on intensity
        num_blocks = int(intensity * 20)
        
        for _ in range(num_blocks):
            # Random block position
            x = np.random.randint(0, w - block_size)
            y = np.random.randint(0, h - block_size)
            
            # Random effect type
            effect_type = np.random.randint(0, 3)
            
            if effect_type == 0:
                # Shift block horizontally
                shift = np.random.randint(-50, 50)
                if 0 <= x + shift < w - block_size:
                    result[y:y+block_size, x:x+block_size] = frame[y:y+block_size, x+shift:x+shift+block_size]
            elif effect_type == 1:
                # Color corruption
                result[y:y+block_size, x:x+block_size] = np.random.randint(0, 255, (block_size, block_size, 3))
            else:
                # Duplicate from random location
                src_x = np.random.randint(0, w - block_size)
                src_y = np.random.randint(0, h - block_size)
                result[y:y+block_size, x:x+block_size] = frame[src_y:src_y+block_size, src_x:src_x+block_size]
                
        return result


class VHSEffect(GlitchEffect):
    """VHS tape degradation effect"""
    
    name = "VHS"
    description = "Vintage VHS tape distortion"
    
    parameters = {
        "noise": {
            "type": float,
            "min": 0.0,
            "max": 1.0,
            "default": 0.1,
            "description": "Noise amount"
        },
        "scanlines": {
            "type": bool,
            "min": False,
            "max": True,
            "default": True,
            "description": "Show scanlines"
        },
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        """Apply VHS effect"""
        if frame is None:
            return None
            
        result = frame.copy().astype(np.float32)
        h, w = frame.shape[:2]
        
        # Add noise
        noise_level = self.params.get("noise", 0.1)
        if noise_level > 0:
            noise = np.random.normal(0, noise_level * 30, frame.shape)
            result = result + noise
            
        # Add scanlines
        if self.params.get("scanlines", True):
            for y in range(0, h, 2):
                result[y, :] = result[y, :] * 0.8
                
        # Clip values
        result = np.clip(result, 0, 255).astype(np.uint8)
        
        return result
