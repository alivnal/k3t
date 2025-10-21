"""
Basic OpenCV effects as plugins
"""
from video.effects import GlitchEffect
import numpy as np
import cv2


class BlurEffect(GlitchEffect):
    """Gaussian blur effect"""
    
    name = "Blur"
    description = "Apply Gaussian blur to the frame"
    
    parameters = {
        "intensity": {
            "type": int,
            "min": 0,
            "max": 100,
            "default": 50,
            "description": "Blur intensity"
        },
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        intensity = int(self.params.get("intensity", 50))
        if intensity < 1:
            return frame
        # Ensure odd kernel size
        kernel = intensity * 2 + 1
        return cv2.GaussianBlur(frame, (kernel, kernel), 0)


class SharpenEffect(GlitchEffect):
    """Sharpen effect"""
    
    name = "Sharpen"
    description = "Sharpen the frame"
    
    parameters = {
        "intensity": {
            "type": int,
            "min": 0,
            "max": 100,
            "default": 50,
            "description": "Sharpen intensity"
        },
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        intensity = int(self.params.get("intensity", 50)) / 20.0
        kernel = np.array([[0, -intensity, 0],
                          [-intensity, 1 + 4 * intensity, -intensity],
                          [0, -intensity, 0]])
        return cv2.filter2D(frame, -1, kernel)


class GrayscaleEffect(GlitchEffect):
    """Convert to grayscale"""
    
    name = "Grayscale"
    description = "Convert frame to grayscale"
    
    parameters = {}
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)


class InvertEffect(GlitchEffect):
    """Invert colors"""
    
    name = "Invert"
    description = "Invert frame colors"
    
    parameters = {}
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        return cv2.bitwise_not(frame)


class EdgeDetectEffect(GlitchEffect):
    """Edge detection"""
    
    name = "Edge Detect"
    description = "Detect edges using Canny algorithm"
    
    parameters = {
        "threshold1": {
            "type": int,
            "min": 0,
            "max": 300,
            "default": 100,
            "description": "First threshold for hysteresis"
        },
        "threshold2": {
            "type": int,
            "min": 0,
            "max": 300,
            "default": 200,
            "description": "Second threshold for hysteresis"
        },
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        t1 = int(self.params.get("threshold1", 100))
        t2 = int(self.params.get("threshold2", 200))
        edges = cv2.Canny(frame, t1, t2)
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)


class PassthroughEffect(GlitchEffect):
    """No effect - passthrough"""
    
    name = "Passthrough"
    description = "No processing, frame passes through unchanged"
    
    parameters = {}
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        return frame
