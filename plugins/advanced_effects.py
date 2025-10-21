"""
Advanced temporal and feedback effects
TouchDesigner-inspired complex processing
"""
from video.effects import GlitchEffect
import numpy as np
import cv2
from collections import deque


class FeedbackEffect(GlitchEffect):
    """Feedback delay/echo effect"""
    
    name = "Feedback Delay"
    description = "Temporal feedback with echo trails"
    
    parameters = {
        "feedback": {
            "type": float,
            "min": 0.0,
            "max": 0.99,
            "default": 0.7,
            "description": "Feedback amount"
        },
        "delay": {
            "type": int,
            "min": 1,
            "max": 30,
            "default": 5,
            "description": "Delay in frames"
        },
        "mix": {
            "type": float,
            "min": 0.0,
            "max": 1.0,
            "default": 0.5,
            "description": "Dry/wet mix"
        }
    }
    
    def __init__(self):
        super().__init__()
        self.buffer = deque(maxlen=30)
        
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
            
        feedback = self.params.get("feedback", 0.7)
        delay = int(self.params.get("delay", 5))
        mix = self.params.get("mix", 0.5)
        
        # Add current frame to buffer
        self.buffer.append(frame.copy())
        
        # Get delayed frame
        if len(self.buffer) >= delay:
            delayed = self.buffer[-delay]
            
            # Mix with feedback
            result = cv2.addWeighted(
                frame, 1.0 - mix,
                delayed, mix * feedback,
                0
            )
            return result
            
        return frame


class FrameDifferenceEffect(GlitchEffect):
    """Frame differencing for motion detection"""
    
    name = "Frame Difference"
    description = "Highlight motion between frames"
    
    parameters = {
        "threshold": {
            "type": int,
            "min": 0,
            "max": 255,
            "default": 30,
            "description": "Difference threshold"
        },
        "amplify": {
            "type": float,
            "min": 1.0,
            "max": 10.0,
            "default": 3.0,
            "description": "Amplification factor"
        }
    }
    
    def __init__(self):
        super().__init__()
        self.prev_frame = None
        
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
            
        threshold = int(self.params.get("threshold", 30))
        amplify = self.params.get("amplify", 3.0)
        
        if self.prev_frame is None:
            self.prev_frame = frame.copy()
            return frame
            
        # Calculate difference
        diff = cv2.absdiff(frame, self.prev_frame)
        
        # Threshold
        _, mask = cv2.threshold(cv2.cvtColor(diff, cv2.COLOR_BGR2GRAY), threshold, 255, cv2.THRESH_BINARY)
        mask = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
        
        # Amplify differences
        result = cv2.multiply(diff, np.array([amplify]))
        result = np.clip(result, 0, 255).astype(np.uint8)
        
        # Apply mask
        result = cv2.bitwise_and(result, mask)
        
        self.prev_frame = frame.copy()
        return result


class OpticalFlowEffect(GlitchEffect):
    """Optical flow visualization"""
    
    name = "Optical Flow"
    description = "Motion vector visualization"
    
    parameters = {
        "scale": {
            "type": float,
            "min": 0.1,
            "max": 5.0,
            "default": 1.0,
            "description": "Flow vector scale"
        },
        "mode": {
            "type": int,
            "min": 0,
            "max": 2,
            "default": 0,
            "description": "Visualization mode (0=HSV, 1=Arrows, 2=Warp)"
        }
    }
    
    def __init__(self):
        super().__init__()
        self.prev_gray = None
        
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
            
        scale = self.params.get("scale", 1.0)
        mode = int(self.params.get("mode", 0))
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        if self.prev_gray is None:
            self.prev_gray = gray
            return frame
            
        # Calculate optical flow
        flow = cv2.calcOpticalFlowFarneback(
            self.prev_gray, gray, None,
            pyr_scale=0.5, levels=3, winsize=15,
            iterations=3, poly_n=5, poly_sigma=1.2, flags=0
        )
        
        if mode == 0:
            # HSV visualization
            mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            hsv = np.zeros_like(frame)
            hsv[..., 0] = ang * 180 / np.pi / 2
            hsv[..., 1] = 255
            hsv[..., 2] = cv2.normalize(mag * scale, None, 0, 255, cv2.NORM_MINMAX)
            result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
            
        elif mode == 1:
            # Arrow visualization
            result = frame.copy()
            step = 16
            for y in range(0, frame.shape[0], step):
                for x in range(0, frame.shape[1], step):
                    fx, fy = flow[y, x] * scale
                    cv2.arrowedLine(result, (x, y), (int(x + fx), int(y + fy)), (0, 255, 0), 1, tipLength=0.3)
                    
        else:
            # Warp effect
            h, w = frame.shape[:2]
            flow_map = flow * scale
            flow_map[:, :, 0] += np.arange(w)
            flow_map[:, :, 1] += np.arange(h)[:, np.newaxis]
            result = cv2.remap(frame, flow_map.astype(np.float32), None, cv2.INTER_LINEAR)
            
        self.prev_gray = gray
        return result


class TimeDisplacementEffect(GlitchEffect):
    """Temporal displacement/slit-scan effect"""
    
    name = "Time Displacement"
    description = "Slit-scan temporal warping"
    
    parameters = {
        "buffer_size": {
            "type": int,
            "min": 10,
            "max": 120,
            "default": 60,
            "description": "Time buffer size"
        },
        "direction": {
            "type": int,
            "min": 0,
            "max": 1,
            "default": 0,
            "description": "Direction (0=horizontal, 1=vertical)"
        }
    }
    
    def __init__(self):
        super().__init__()
        self.buffer = deque(maxlen=120)
        
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
            
        buffer_size = int(self.params.get("buffer_size", 60))
        direction = int(self.params.get("direction", 0))
        
        # Add to buffer
        self.buffer.append(frame.copy())
        
        if len(self.buffer) < buffer_size:
            return frame
            
        # Create slit-scan image
        h, w = frame.shape[:2]
        result = np.zeros_like(frame)
        
        if direction == 0:
            # Horizontal slits
            for i in range(min(w, len(self.buffer))):
                buffer_idx = int((i / w) * len(self.buffer))
                result[:, i] = self.buffer[buffer_idx][:, i]
        else:
            # Vertical slits
            for i in range(min(h, len(self.buffer))):
                buffer_idx = int((i / h) * len(self.buffer))
                result[i, :] = self.buffer[buffer_idx][i, :]
                
        return result


class ColorCycleEffect(GlitchEffect):
    """Animated color cycling"""
    
    name = "Color Cycle"
    description = "Psychedelic color shifting"
    
    parameters = {
        "speed": {
            "type": float,
            "min": 0.0,
            "max": 10.0,
            "default": 1.0,
            "description": "Cycle speed"
        },
        "range": {
            "type": int,
            "min": 0,
            "max": 180,
            "default": 90,
            "description": "Hue shift range"
        }
    }
    
    def __init__(self):
        super().__init__()
        self.phase = 0
        
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
            
        speed = self.params.get("speed", 1.0)
        hue_range = int(self.params.get("range", 90))
        
        # Update phase
        self.phase += speed
        
        # Convert to HSV
        hsv = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV).astype(np.float32)
        
        # Shift hue
        hue_shift = int(np.sin(self.phase * 0.1) * hue_range)
        hsv[:, :, 0] = (hsv[:, :, 0] + hue_shift) % 180
        
        # Convert back
        result = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)
        
        return result


class PosterizeEffect(GlitchEffect):
    """Color quantization/posterization"""
    
    name = "Posterize"
    description = "Reduce color levels"
    
    parameters = {
        "levels": {
            "type": int,
            "min": 2,
            "max": 32,
            "default": 8,
            "description": "Color levels per channel"
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
            
        levels = int(self.params.get("levels", 8))
        
        # Quantize colors
        factor = 256 / levels
        result = (frame / factor).astype(np.uint8) * factor
        
        return result.astype(np.uint8)
