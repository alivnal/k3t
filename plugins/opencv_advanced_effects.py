"""
Advanced OpenCV Effects - Professional Image Processing
Leverages OpenCV's full power for advanced transformations
"""

import cv2
import numpy as np
from video.effects import GlitchEffect


class OpenCVAdvancedEffect(GlitchEffect):
    """Base class for advanced OpenCV effects"""
    
    name = "OpenCV Effect"
    description = "Advanced OpenCV-powered effect"
    
    parameters = {}
    
    def __init__(self):
        super().__init__()
        self.params = {}
        for param_name, param_info in self.parameters.items():
            if 'default' in param_info:
                self.params[param_name] = param_info['default']


# ============================================================================
# Edge Detection & Morphology
# ============================================================================

class CannyEdgeEffect(OpenCVAdvancedEffect):
    """Canny edge detection with adjustable thresholds"""
    
    name = "Canny Edges"
    description = "Canny edge detection algorithm"
    
    parameters = {
        'threshold1': {
            'type': 'float',
            'default': 100.0,
            'min': 0.0,
            'max': 255.0,
            'label': 'Low Threshold'
        },
        'threshold2': {
            'type': 'float',
            'default': 200.0,
            'min': 0.0,
            'max': 255.0,
            'label': 'High Threshold'
        },
        'aperture': {
            'type': 'int',
            'default': 3,
            'min': 3,
            'max': 7,
            'label': 'Aperture Size'
        },
        'color_mode': {
            'type': 'choice',
            'default': 'white',
            'choices': ['white', 'color', 'inverted'],
            'label': 'Color Mode'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        # Convert to grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # Ensure aperture is odd (3, 5, or 7)
        aperture = int(self.params['aperture'])
        if aperture % 2 == 0:  # If even, make it odd
            aperture = min(7, aperture + 1)
        aperture = max(3, min(7, aperture))  # Clamp to 3-7 range
        
        # Apply Canny edge detection
        edges = cv2.Canny(
            gray,
            int(self.params['threshold1']),
            int(self.params['threshold2']),
            apertureSize=aperture
        )
        
        # Apply color mode
        if self.params['color_mode'] == 'white':
            result = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        elif self.params['color_mode'] == 'color':
            # Colorize edges using original image
            result = frame.copy()
            result[edges == 0] = [0, 0, 0]
        else:  # inverted
            edges = 255 - edges
            result = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        
        return result


class MorphologicalEffect(OpenCVAdvancedEffect):
    """Morphological transformations (erosion, dilation, opening, closing)"""
    
    name = "Morphology"
    description = "Morphological image processing"
    
    parameters = {
        'operation': {
            'type': 'choice',
            'default': 'dilate',
            'choices': ['erode', 'dilate', 'open', 'close', 'gradient', 'tophat', 'blackhat'],
            'label': 'Operation'
        },
        'kernel_size': {
            'type': 'int',
            'default': 5,
            'min': 3,
            'max': 21,
            'label': 'Kernel Size'
        },
        'iterations': {
            'type': 'int',
            'default': 1,
            'min': 1,
            'max': 10,
            'label': 'Iterations'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        size = int(self.params['kernel_size'])
        kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size))
        
        op = self.params['operation']
        iterations = int(self.params['iterations'])
        
        if op == 'erode':
            result = cv2.erode(frame, kernel, iterations=iterations)
        elif op == 'dilate':
            result = cv2.dilate(frame, kernel, iterations=iterations)
        elif op == 'open':
            result = cv2.morphologyEx(frame, cv2.MORPH_OPEN, kernel, iterations=iterations)
        elif op == 'close':
            result = cv2.morphologyEx(frame, cv2.MORPH_CLOSE, kernel, iterations=iterations)
        elif op == 'gradient':
            result = cv2.morphologyEx(frame, cv2.MORPH_GRADIENT, kernel)
        elif op == 'tophat':
            result = cv2.morphologyEx(frame, cv2.MORPH_TOPHAT, kernel)
        elif op == 'blackhat':
            result = cv2.morphologyEx(frame, cv2.MORPH_BLACKHAT, kernel)
        else:
            result = frame
        
        return result


# ============================================================================
# Filters & Blurs
# ============================================================================

class BilateralFilterEffect(OpenCVAdvancedEffect):
    """Bilateral filter - edge-preserving smoothing"""
    
    name = "Bilateral Filter"
    description = "Edge-preserving blur"
    
    parameters = {
        'd': {
            'type': 'int',
            'default': 9,
            'min': 5,
            'max': 25,
            'label': 'Diameter'
        },
        'sigma_color': {
            'type': 'float',
            'default': 75.0,
            'min': 10.0,
            'max': 200.0,
            'label': 'Sigma Color'
        },
        'sigma_space': {
            'type': 'float',
            'default': 75.0,
            'min': 10.0,
            'max': 200.0,
            'label': 'Sigma Space'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        result = cv2.bilateralFilter(
            frame,
            int(self.params['d']),
            self.params['sigma_color'],
            self.params['sigma_space']
        )
        
        return result


class MedianBlurEffect(OpenCVAdvancedEffect):
    """Median blur - good for removing salt-and-pepper noise"""
    
    name = "Median Blur"
    description = "Noise-reducing median filter"
    
    parameters = {
        'kernel_size': {
            'type': 'int',
            'default': 5,
            'min': 3,
            'max': 21,
            'label': 'Kernel Size'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        ksize = int(self.params['kernel_size'])
        # Ensure odd number
        if ksize % 2 == 0:
            ksize += 1
        
        result = cv2.medianBlur(frame, ksize)
        return result


# ============================================================================
# Color Space Transformations
# ============================================================================

class ColorSpaceEffect(OpenCVAdvancedEffect):
    """Convert between different color spaces"""
    
    name = "Color Space"
    description = "Color space transformations"
    
    parameters = {
        'space': {
            'type': 'choice',
            'default': 'HSV',
            'choices': ['HSV', 'LAB', 'YCrCb', 'HLS', 'LUV', 'XYZ'],
            'label': 'Color Space'
        },
        'channel': {
            'type': 'choice',
            'default': 'all',
            'choices': ['all', 'ch1', 'ch2', 'ch3'],
            'label': 'Channel'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        space = self.params['space']
        
        # Convert to selected color space
        if space == 'HSV':
            converted = cv2.cvtColor(frame, cv2.COLOR_BGR2HSV)
        elif space == 'LAB':
            converted = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        elif space == 'YCrCb':
            converted = cv2.cvtColor(frame, cv2.COLOR_BGR2YCrCb)
        elif space == 'HLS':
            converted = cv2.cvtColor(frame, cv2.COLOR_BGR2HLS)
        elif space == 'LUV':
            converted = cv2.cvtColor(frame, cv2.COLOR_BGR2LUV)
        elif space == 'XYZ':
            converted = cv2.cvtColor(frame, cv2.COLOR_BGR2XYZ)
        else:
            return frame
        
        # Extract channel if requested
        channel = self.params['channel']
        if channel == 'all':
            # Convert back to BGR for display
            if space == 'HSV':
                result = cv2.cvtColor(converted, cv2.COLOR_HSV2BGR)
            elif space == 'LAB':
                result = cv2.cvtColor(converted, cv2.COLOR_LAB2BGR)
            elif space == 'YCrCb':
                result = cv2.cvtColor(converted, cv2.COLOR_YCrCb2BGR)
            elif space == 'HLS':
                result = cv2.cvtColor(converted, cv2.COLOR_HLS2BGR)
            elif space == 'LUV':
                result = cv2.cvtColor(converted, cv2.COLOR_LUV2BGR)
            elif space == 'XYZ':
                result = cv2.cvtColor(converted, cv2.COLOR_XYZ2BGR)
            else:
                result = frame
        else:
            # Extract single channel
            ch_idx = int(channel[-1]) - 1
            single_channel = converted[:, :, ch_idx]
            result = cv2.cvtColor(single_channel, cv2.COLOR_GRAY2BGR)
        
        return result


# ============================================================================
# Advanced Transformations
# ============================================================================

class PerspectiveWarpEffect(OpenCVAdvancedEffect):
    """Perspective transformation for creative warping"""
    
    name = "Perspective Warp"
    description = "3D perspective transformation"
    
    parameters = {
        'tl_x': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Top-Left X'
        },
        'tl_y': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Top-Left Y'
        },
        'tr_x': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Top-Right X'
        },
        'tr_y': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Top-Right Y'
        },
        'bl_x': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Bottom-Left X'
        },
        'bl_y': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Bottom-Left Y'
        },
        'br_x': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Bottom-Right X'
        },
        'br_y': {
            'type': 'float',
            'default': 0.0,
            'min': -0.5,
            'max': 0.5,
            'label': 'Bottom-Right Y'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        # Source points (corners of image)
        src_points = np.float32([
            [0, 0],           # Top-left
            [w, 0],           # Top-right
            [0, h],           # Bottom-left
            [w, h]            # Bottom-right
        ])
        
        # Destination points (with offsets)
        dst_points = np.float32([
            [self.params['tl_x'] * w, self.params['tl_y'] * h],
            [w + self.params['tr_x'] * w, self.params['tr_y'] * h],
            [self.params['bl_x'] * w, h + self.params['bl_y'] * h],
            [w + self.params['br_x'] * w, h + self.params['br_y'] * h]
        ])
        
        # Calculate perspective transform matrix
        matrix = cv2.getPerspectiveTransform(src_points, dst_points)
        
        # Apply transformation
        result = cv2.warpPerspective(frame, matrix, (w, h))
        
        return result


class OpticalFlowEffect(OpenCVAdvancedEffect):
    """Motion blur based on optical flow"""
    
    name = "Optical Flow"
    description = "Motion-based effects using optical flow"
    
    parameters = {
        'intensity': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 5.0,
            'label': 'Intensity'
        },
        'mode': {
            'type': 'choice',
            'default': 'motion_blur',
            'choices': ['motion_blur', 'flow_field', 'warping'],
            'label': 'Mode'
        }
    }
    
    def __init__(self):
        super().__init__()
        self.prev_gray = None
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        if self.prev_gray is None:
            self.prev_gray = gray
            return frame
        
        # Calculate optical flow
        flow = cv2.calcOpticalFlowFarneback(
            self.prev_gray, gray,
            None, 0.5, 3, 15, 3, 5, 1.2, 0
        )
        
        mode = self.params['mode']
        intensity = self.params['intensity']
        
        if mode == 'motion_blur':
            # Create motion blur based on flow
            result = frame.copy()
            mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            
            # Apply blur in direction of motion
            kernel_size = int(np.clip(np.mean(mag) * intensity * 10, 1, 31))
            if kernel_size % 2 == 0:
                kernel_size += 1
            result = cv2.GaussianBlur(result, (kernel_size, kernel_size), 0)
            
        elif mode == 'flow_field':
            # Visualize flow field
            hsv = np.zeros_like(frame)
            hsv[..., 1] = 255
            mag, ang = cv2.cartToPolar(flow[..., 0], flow[..., 1])
            hsv[..., 0] = ang * 180 / np.pi / 2
            hsv[..., 2] = cv2.normalize(mag, None, 0, 255, cv2.NORM_MINMAX)
            result = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
            
        else:  # warping
            # Warp image based on flow
            h, w = frame.shape[:2]
            flow_map = np.zeros((h, w, 2), dtype=np.float32)
            flow_map[..., 0] = np.arange(w)
            flow_map[..., 1] = np.arange(h)[:, np.newaxis]
            flow_map += flow * intensity
            result = cv2.remap(frame, flow_map, None, cv2.INTER_LINEAR)
        
        self.prev_gray = gray
        return result


# Export all effects
ALL_OPENCV_EFFECTS = [
    CannyEdgeEffect,
    MorphologicalEffect,
    BilateralFilterEffect,
    MedianBlurEffect,
    ColorSpaceEffect,
    PerspectiveWarpEffect,
    OpticalFlowEffect
]
