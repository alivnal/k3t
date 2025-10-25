"""
Procedural Image Processing & Effects System
Advanced algorithmic and generative image processing
"""

import cv2
import numpy as np
from video.effects import GlitchEffect
from typing import Tuple, Optional


class ProceduralEffect(GlitchEffect):
    """Base class for procedural effects"""
    
    name = "Procedural Effect"
    description = "Algorithmic image generation"
    
    parameters = {}
    
    def __init__(self):
        super().__init__()
        self.params = {}
        for param_name, param_info in self.parameters.items():
            if 'default' in param_info:
                self.params[param_name] = param_info['default']
        
        # Noise cache for performance
        self.noise_cache = {}
        self.frame_buffer = []


# ============================================================================
# NOISE GENERATORS - Fundamental Building Blocks
# ============================================================================

class PerlinNoiseEffect(ProceduralEffect):
    """Perlin noise generation with multiple octaves"""
    
    name = "Perlin Noise"
    description = "Smooth coherent noise for natural textures"
    
    parameters = {
        'scale': {
            'type': 'float',
            'default': 50.0,
            'min': 1.0,
            'max': 500.0,
            'label': 'Scale'
        },
        'octaves': {
            'type': 'int',
            'default': 4,
            'min': 1,
            'max': 8,
            'label': 'Octaves'
        },
        'persistence': {
            'type': 'float',
            'default': 0.5,
            'min': 0.1,
            'max': 1.0,
            'label': 'Persistence'
        },
        'lacunarity': {
            'type': 'float',
            'default': 2.0,
            'min': 1.0,
            'max': 4.0,
            'label': 'Lacunarity'
        },
        'animate': {
            'type': 'bool',
            'default': True,
            'label': 'Animate'
        },
        'speed': {
            'type': 'float',
            'default': 0.05,
            'min': 0.0,
            'max': 1.0,
            'label': 'Animation Speed'
        },
        'blend_mode': {
            'type': 'choice',
            'default': 'replace',
            'choices': ['replace', 'add', 'multiply', 'overlay'],
            'label': 'Blend Mode'
        }
    }
    
    def _generate_perlin(self, width, height, scale, octaves, persistence, lacunarity, time_offset=0.0):
        """Generate Perlin noise using gradient interpolation"""
        noise = np.zeros((height, width), dtype=np.float32)
        
        amplitude = 1.0
        frequency = 1.0
        max_value = 0.0
        
        for _ in range(octaves):
            # Generate gradient grid
            grid_w = int(width / (scale * frequency)) + 2
            grid_h = int(height / (scale * frequency)) + 2
            
            # Random gradients - use modulo to keep seed in valid range
            seed_value = (42 + int(time_offset * 1000)) % (2**32 - 1)
            np.random.seed(seed_value)
            gradients_x = np.random.randn(grid_h, grid_w).astype(np.float32)
            gradients_y = np.random.randn(grid_h, grid_w).astype(np.float32)
            
            # Normalize gradients
            length = np.sqrt(gradients_x**2 + gradients_y**2) + 1e-8
            gradients_x /= length
            gradients_y /= length
            
            # Interpolate
            octave_noise = np.zeros((height, width), dtype=np.float32)
            for y in range(height):
                for x in range(width):
                    # Grid coordinates
                    gx = (x / (scale * frequency))
                    gy = (y / (scale * frequency))
                    
                    # Grid cell
                    x0, y0 = int(gx), int(gy)
                    x1, y1 = x0 + 1, y0 + 1
                    
                    # Local coordinates
                    sx = gx - x0
                    sy = gy - y0
                    
                    # Smooth interpolation (smoothstep)
                    sx = sx * sx * (3 - 2 * sx)
                    sy = sy * sy * (3 - 2 * sy)
                    
                    # Dot products with gradients
                    if x0 < grid_w - 1 and y0 < grid_h - 1:
                        n00 = gradients_x[y0, x0] * (gx - x0) + gradients_y[y0, x0] * (gy - y0)
                        n10 = gradients_x[y0, x1] * (gx - x1) + gradients_y[y0, x1] * (gy - y0)
                        n01 = gradients_x[y1, x0] * (gx - x0) + gradients_y[y1, x0] * (gy - y1)
                        n11 = gradients_x[y1, x1] * (gx - x1) + gradients_y[y1, x1] * (gy - y1)
                        
                        # Bilinear interpolation
                        nx0 = n00 * (1 - sx) + n10 * sx
                        nx1 = n01 * (1 - sx) + n11 * sx
                        octave_noise[y, x] = nx0 * (1 - sy) + nx1 * sy
            
            noise += octave_noise * amplitude
            max_value += amplitude
            
            amplitude *= persistence
            frequency *= lacunarity
        
        # Normalize to 0-1
        noise = (noise / max_value + 1.0) / 2.0
        return np.clip(noise, 0.0, 1.0)
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        time_offset = frame_index * self.params['speed'] if self.params['animate'] else 0.0
        
        # Generate noise
        noise = self._generate_perlin(
            w, h,
            self.params['scale'],
            self.params['octaves'],
            self.params['persistence'],
            self.params['lacunarity'],
            time_offset
        )
        
        # Convert to 3-channel
        noise_rgb = (noise * 255).astype(np.uint8)
        noise_rgb = cv2.cvtColor(noise_rgb, cv2.COLOR_GRAY2BGR)
        
        # Apply blend mode
        if self.params['blend_mode'] == 'replace':
            return noise_rgb
        elif self.params['blend_mode'] == 'add':
            return cv2.add(frame, noise_rgb)
        elif self.params['blend_mode'] == 'multiply':
            return cv2.multiply(frame, noise_rgb / 255.0)
        else:  # overlay
            return cv2.addWeighted(frame, 0.5, noise_rgb, 0.5, 0)


class VoronoiEffect(ProceduralEffect):
    """Voronoi diagram generation with customizable cells"""
    
    name = "Voronoi Cells"
    description = "Voronoi/Worley noise for cellular patterns"
    
    parameters = {
        'cell_count': {
            'type': 'int',
            'default': 10,  # Reduced from 20 to 10 for performance
            'min': 5,
            'max': 30,  # Reduced from 200 to 30 for performance
            'label': 'Cell Count'
        },
        'distance_metric': {
            'type': 'choice',
            'default': 'euclidean',
            'choices': ['euclidean', 'manhattan', 'chebyshev', 'minkowski'],
            'label': 'Distance Metric'
        },
        'mode': {
            'type': 'choice',
            'default': 'f1',
            'choices': ['f1', 'f2', 'f2-f1', 'cells', 'edges'],
            'label': 'Output Mode'
        },
        'edge_thickness': {
            'type': 'float',
            'default': 2.0,
            'min': 0.1,
            'max': 10.0,
            'label': 'Edge Thickness'
        },
        'colorize': {
            'type': 'bool',
            'default': True,
            'label': 'Colorize Cells'
        },
        'animate': {
            'type': 'bool',
            'default': False,
            'label': 'Animate'
        },
        'blend_with_input': {
            'type': 'float',
            'default': 0.0,
            'min': 0.0,
            'max': 1.0,
            'label': 'Blend With Input'
        }
    }
    
    def _calculate_distance(self, p1, p2, metric):
        """Calculate distance between points using specified metric"""
        dx = p1[0] - p2[0]
        dy = p1[1] - p2[1]
        
        if metric == 'euclidean':
            return np.sqrt(dx*dx + dy*dy)
        elif metric == 'manhattan':
            return abs(dx) + abs(dy)
        elif metric == 'chebyshev':
            return max(abs(dx), abs(dy))
        else:  # minkowski (p=3)
            return (abs(dx)**3 + abs(dy)**3)**(1/3)
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        # AGGRESSIVE optimization: Limit cell count and massive downscale
        cell_count = min(self.params['cell_count'], 15)  # Hard cap at 15 cells
        
        # Extreme downscale for performance (process at 1/4 resolution)
        scale = 0.25  # Always 1/4 size for speed
        process_h, process_w = max(1, int(h * scale)), max(1, int(w * scale))
        
        # Generate cell points
        np.random.seed(42 + (frame_index if self.params['animate'] else 0))
        points = np.random.rand(cell_count, 2) * [process_w, process_h]
        
        # Generate colors for cells
        colors = np.random.rand(cell_count, 3) * 255 if self.params['colorize'] else None
        
        # Create coordinate grids (vectorized)
        yy, xx = np.meshgrid(np.arange(process_h), np.arange(process_w), indexing='ij')
        
        # Vectorized distance calculation
        metric = self.params['distance_metric']
        all_distances = np.zeros((process_h, process_w, cell_count), dtype=np.float32)
        
        for i, point in enumerate(points):
            dx = xx - point[0]
            dy = yy - point[1]
            
            if metric == 'euclidean':
                all_distances[:, :, i] = np.sqrt(dx*dx + dy*dy)
            elif metric == 'manhattan':
                all_distances[:, :, i] = np.abs(dx) + np.abs(dy)
            elif metric == 'chebyshev':
                all_distances[:, :, i] = np.maximum(np.abs(dx), np.abs(dy))
            else:  # minkowski
                all_distances[:, :, i] = (np.abs(dx)**3 + np.abs(dy)**3)**(1/3)
        
        # Find closest and second closest (fully vectorized!)
        sorted_indices = np.argsort(all_distances, axis=2)
        cell_ids = sorted_indices[:, :, 0]
        
        # Vectorized distance field extraction (no loops!)
        h_idx = np.arange(process_h)[:, None]
        w_idx = np.arange(process_w)[None, :]
        
        distance_field = np.zeros((process_h, process_w, 2), dtype=np.float32)
        distance_field[:, :, 0] = all_distances[h_idx, w_idx, sorted_indices[:, :, 0]]
        distance_field[:, :, 1] = all_distances[h_idx, w_idx, sorted_indices[:, :, 1]]
        
        # Generate output based on mode
        mode = self.params['mode']
        result = np.zeros((process_h, process_w, 3), dtype=np.uint8)
        
        if mode == 'f1':
            # Closest point distance
            normalized = (distance_field[:, :, 0] / distance_field[:, :, 0].max() * 255).astype(np.uint8)
            result = cv2.cvtColor(normalized, cv2.COLOR_GRAY2BGR)
        
        elif mode == 'f2':
            # Second closest point distance
            normalized = (distance_field[:, :, 1] / distance_field[:, :, 1].max() * 255).astype(np.uint8)
            result = cv2.cvtColor(normalized, cv2.COLOR_GRAY2BGR)
        
        elif mode == 'f2-f1':
            # Difference (creates cell edges)
            diff = distance_field[:, :, 1] - distance_field[:, :, 0]
            normalized = (diff / diff.max() * 255).astype(np.uint8)
            result = cv2.cvtColor(normalized, cv2.COLOR_GRAY2BGR)
        
        elif mode == 'cells':
            # Colored cells
            if self.params['colorize']:
                for i in range(cell_count):
                    mask = (cell_ids == i)
                    result[mask] = colors[i]
            else:
                for i in range(cell_count):
                    mask = (cell_ids == i)
                    gray = (i * 255 // cell_count)
                    result[mask] = [gray, gray, gray]
        
        else:  # edges
            # Cell edges only
            diff = distance_field[:, :, 1] - distance_field[:, :, 0]
            threshold = self.params['edge_thickness']
            edges = (diff < threshold).astype(np.uint8) * 255
            result = cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)
        
        # Upscale back to original resolution if downsampled
        if scale < 1.0:
            result = cv2.resize(result, (w, h), interpolation=cv2.INTER_LINEAR)
        
        # Blend with input if requested
        if self.params['blend_with_input'] > 0:
            alpha = self.params['blend_with_input']
            result = cv2.addWeighted(frame, alpha, result, 1 - alpha, 0)
        
        return result


# ============================================================================
# FRACTAL GENERATORS
# ============================================================================

class MandelbrotEffect(ProceduralEffect):
    """Mandelbrot set visualization with zoom animation"""
    
    name = "Mandelbrot"
    description = "Classic fractal with infinite zoom"
    
    parameters = {
        'center_x': {
            'type': 'float',
            'default': -0.5,
            'min': -2.0,
            'max': 2.0,
            'label': 'Center X'
        },
        'center_y': {
            'type': 'float',
            'default': 0.0,
            'min': -2.0,
            'max': 2.0,
            'label': 'Center Y'
        },
        'zoom': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 1000.0,
            'label': 'Zoom Level'
        },
        'max_iter': {
            'type': 'int',
            'default': 100,
            'min': 10,
            'max': 500,
            'label': 'Max Iterations'
        },
        'color_scheme': {
            'type': 'choice',
            'default': 'gradient',
            'choices': ['gradient', 'rainbow', 'fire', 'ice', 'psychedelic'],
            'label': 'Color Scheme'
        },
        'animate_zoom': {
            'type': 'bool',
            'default': False,
            'label': 'Animate Zoom'
        },
        'zoom_speed': {
            'type': 'float',
            'default': 0.02,
            'min': 0.01,
            'max': 0.5,
            'label': 'Zoom Speed'
        }
    }
    
    def _apply_colormap(self, iterations, max_iter, scheme):
        """Apply color scheme to iteration counts"""
        # Normalize to 0-1
        normalized = iterations / max_iter
        
        if scheme == 'gradient':
            # Simple grayscale
            gray = (normalized * 255).astype(np.uint8)
            return cv2.applyColorMap(gray, cv2.COLORMAP_VIRIDIS)
        
        elif scheme == 'rainbow':
            hsv = np.zeros((*iterations.shape, 3), dtype=np.uint8)
            hsv[:, :, 0] = (normalized * 179).astype(np.uint8)  # Hue
            hsv[:, :, 1] = 255  # Saturation
            hsv[:, :, 2] = ((iterations < max_iter) * 255).astype(np.uint8)  # Value
            return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        
        elif scheme == 'fire':
            gray = (normalized * 255).astype(np.uint8)
            return cv2.applyColorMap(gray, cv2.COLORMAP_HOT)
        
        elif scheme == 'ice':
            gray = (normalized * 255).astype(np.uint8)
            return cv2.applyColorMap(gray, cv2.COLORMAP_WINTER)
        
        else:  # psychedelic
            # Multiple color cycles
            rgb = np.zeros((*iterations.shape, 3), dtype=np.uint8)
            rgb[:, :, 0] = (np.sin(normalized * 6.28 * 2) * 127 + 128).astype(np.uint8)
            rgb[:, :, 1] = (np.sin(normalized * 6.28 * 3 + 2) * 127 + 128).astype(np.uint8)
            rgb[:, :, 2] = (np.sin(normalized * 6.28 * 5 + 4) * 127 + 128).astype(np.uint8)
            return rgb
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        # Calculate zoom for animation
        zoom = self.params['zoom']
        if self.params['animate_zoom']:
            zoom *= np.exp(frame_index * self.params['zoom_speed'])
        
        # Create coordinate grid
        aspect = w / h
        x_range = 4.0 / zoom * aspect
        y_range = 4.0 / zoom
        
        x = np.linspace(self.params['center_x'] - x_range/2,
                       self.params['center_x'] + x_range/2, w)
        y = np.linspace(self.params['center_y'] - y_range/2,
                       self.params['center_y'] + y_range/2, h)
        
        X, Y = np.meshgrid(x, y)
        C = X + 1j * Y
        
        # Initialize Z and iteration count
        Z = np.zeros_like(C, dtype=np.complex128)
        iterations = np.zeros(C.shape, dtype=np.float32)
        
        max_iter = self.params['max_iter']
        
        # Mandelbrot iteration
        for i in range(max_iter):
            mask = np.abs(Z) <= 2
            Z[mask] = Z[mask]**2 + C[mask]
            iterations[mask] = i
        
        # Apply color scheme
        result = self._apply_colormap(iterations, max_iter, self.params['color_scheme'])
        
        return result


class JuliaSetEffect(ProceduralEffect):
    """Julia set fractal with animated parameter"""
    
    name = "Julia Set"
    description = "Julia set fractal variations"
    
    parameters = {
        'c_real': {
            'type': 'float',
            'default': -0.7,
            'min': -2.0,
            'max': 2.0,
            'label': 'C Real'
        },
        'c_imag': {
            'type': 'float',
            'default': 0.27015,
            'min': -2.0,
            'max': 2.0,
            'label': 'C Imaginary'
        },
        'zoom': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 10.0,
            'label': 'Zoom'
        },
        'max_iter': {
            'type': 'int',
            'default': 100,
            'min': 10,
            'max': 500,
            'label': 'Max Iterations'
        },
        'animate_c': {
            'type': 'bool',
            'default': False,
            'label': 'Animate Parameter'
        },
        'color_scheme': {
            'type': 'choice',
            'default': 'rainbow',
            'choices': ['gradient', 'rainbow', 'fire', 'ice'],
            'label': 'Colors'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        # Animate C parameter
        c_real = self.params['c_real']
        c_imag = self.params['c_imag']
        
        if self.params['animate_c']:
            angle = frame_index * 0.02
            radius = 0.7885
            c_real = radius * np.cos(angle)
            c_imag = radius * np.sin(angle)
        
        C = complex(c_real, c_imag)
        
        # Create coordinate grid
        zoom = self.params['zoom']
        aspect = w / h
        x = np.linspace(-2/zoom * aspect, 2/zoom * aspect, w)
        y = np.linspace(-2/zoom, 2/zoom, h)
        
        X, Y = np.meshgrid(x, y)
        Z = X + 1j * Y
        
        iterations = np.zeros(Z.shape, dtype=np.float32)
        max_iter = self.params['max_iter']
        
        # Julia iteration
        for i in range(max_iter):
            mask = np.abs(Z) <= 2
            Z[mask] = Z[mask]**2 + C
            iterations[mask] = i
        
        # Apply colors (reuse Mandelbrot coloring)
        mandelbrot_effect = MandelbrotEffect()
        result = mandelbrot_effect._apply_colormap(iterations, max_iter, self.params['color_scheme'])
        
        return result


# ============================================================================
# PATTERN GENERATORS
# ============================================================================

class CheckerboardEffect(ProceduralEffect):
    """Animated checkerboard pattern generator"""
    
    name = "Checkerboard"
    description = "Geometric checkerboard patterns"
    
    parameters = {
        'size': {
            'type': 'int',
            'default': 32,
            'min': 4,
            'max': 256,
            'label': 'Square Size'
        },
        'color1_r': {'type': 'int', 'default': 255, 'min': 0, 'max': 255, 'label': 'Color 1 R'},
        'color1_g': {'type': 'int', 'default': 255, 'min': 0, 'max': 255, 'label': 'Color 1 G'},
        'color1_b': {'type': 'int', 'default': 255, 'min': 0, 'max': 255, 'label': 'Color 1 B'},
        'color2_r': {'type': 'int', 'default': 0, 'min': 0, 'max': 255, 'label': 'Color 2 R'},
        'color2_g': {'type': 'int', 'default': 0, 'min': 0, 'max': 255, 'label': 'Color 2 G'},
        'color2_b': {'type': 'int', 'default': 0, 'min': 0, 'max': 255, 'label': 'Color 2 B'},
        'animate': {
            'type': 'bool',
            'default': False,
            'label': 'Animate'
        },
        'rotation': {
            'type': 'float',
            'default': 0.0,
            'min': 0.0,
            'max': 360.0,
            'label': 'Rotation'
        },
        'blend_mode': {
            'type': 'choice',
            'default': 'replace',
            'choices': ['replace', 'multiply', 'screen', 'overlay'],
            'label': 'Blend'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        # Create checkerboard
        size = self.params['size']
        color1 = np.array([self.params['color1_b'], self.params['color1_g'], self.params['color1_r']], dtype=np.uint8)
        color2 = np.array([self.params['color2_b'], self.params['color2_g'], self.params['color2_r']], dtype=np.uint8)
        
        # Animate offset
        offset = frame_index if self.params['animate'] else 0
        
        result = np.zeros((h, w, 3), dtype=np.uint8)
        for y in range(h):
            for x in range(w):
                is_color1 = ((x + offset) // size + (y + offset) // size) % 2 == 0
                result[y, x] = color1 if is_color1 else color2
        
        # Apply rotation if needed
        if self.params['rotation'] != 0.0:
            center = (w // 2, h // 2)
            matrix = cv2.getRotationMatrix2D(center, self.params['rotation'], 1.0)
            result = cv2.warpAffine(result, matrix, (w, h))
        
        # Blend with input
        if self.params['blend_mode'] == 'replace':
            return result
        elif self.params['blend_mode'] == 'multiply':
            return cv2.multiply(frame, result / 255.0)
        elif self.params['blend_mode'] == 'screen':
            return 255 - cv2.multiply((255 - frame) / 255.0, (255 - result) / 255.0) * 255
        else:  # overlay
            return cv2.addWeighted(frame, 0.5, result, 0.5, 0)


class WaveformEffect(ProceduralEffect):
    """Sine wave pattern generator"""
    
    name = "Waveforms"
    description = "Animated sine/cosine waves"
    
    parameters = {
        'frequency': {
            'type': 'float',
            'default': 10.0,
            'min': 1.0,
            'max': 100.0,
            'label': 'Frequency'
        },
        'amplitude': {
            'type': 'float',
            'default': 50.0,
            'min': 1.0,
            'max': 200.0,
            'label': 'Amplitude'
        },
        'direction': {
            'type': 'choice',
            'default': 'horizontal',
            'choices': ['horizontal', 'vertical', 'radial', 'interference'],
            'label': 'Direction'
        },
        'phase': {
            'type': 'float',
            'default': 0.0,
            'min': 0.0,
            'max': 6.28,
            'label': 'Phase'
        },
        'animate': {
            'type': 'bool',
            'default': True,
            'label': 'Animate'
        },
        'speed': {
            'type': 'float',
            'default': 0.1,
            'min': 0.01,
            'max': 1.0,
            'label': 'Speed'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        phase = self.params['phase']
        if self.params['animate']:
            phase += frame_index * self.params['speed']
        
        freq = self.params['frequency']
        amp = self.params['amplitude']
        
        result = np.zeros((h, w), dtype=np.float32)
        
        if self.params['direction'] == 'horizontal':
            y_coords = np.arange(h).reshape(-1, 1)
            wave = np.sin(y_coords * 2 * np.pi / freq + phase) * amp
            result = np.tile(wave, (1, w))
        
        elif self.params['direction'] == 'vertical':
            x_coords = np.arange(w).reshape(1, -1)
            wave = np.sin(x_coords * 2 * np.pi / freq + phase) * amp
            result = np.tile(wave, (h, 1))
        
        elif self.params['direction'] == 'radial':
            y, x = np.ogrid[-h/2:h/2, -w/2:w/2]
            r = np.sqrt(x*x + y*y)
            result = np.sin(r * 2 * np.pi / freq + phase) * amp
        
        else:  # interference
            # Two wave sources
            y, x = np.ogrid[0:h, 0:w]
            r1 = np.sqrt((x - w/4)**2 + (y - h/2)**2)
            r2 = np.sqrt((x - 3*w/4)**2 + (y - h/2)**2)
            wave1 = np.sin(r1 * 2 * np.pi / freq + phase)
            wave2 = np.sin(r2 * 2 * np.pi / freq + phase)
            result = (wave1 + wave2) * amp / 2
        
        # Normalize and convert to image
        result = ((result + amp) / (2 * amp) * 255).astype(np.uint8)
        result = cv2.cvtColor(result, cv2.COLOR_GRAY2BGR)
        
        return result


# ============================================================================
# DISTORTION & WARPING
# ============================================================================

class LensDistortionEffect(ProceduralEffect):
    """Lens distortion (barrel/pincushion)"""
    
    name = "Lens Distortion"
    description = "Barrel and pincushion lens effects"
    
    parameters = {
        'strength': {
            'type': 'float',
            'default': 0.5,
            'min': -2.0,
            'max': 2.0,
            'label': 'Distortion Strength'
        },
        'zoom': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 3.0,
            'label': 'Zoom'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        # Create coordinate maps
        map_x = np.zeros((h, w), dtype=np.float32)
        map_y = np.zeros((h, w), dtype=np.float32)
        
        cx, cy = w / 2, h / 2
        k = self.params['strength']
        zoom = self.params['zoom']
        
        for y in range(h):
            for x in range(w):
                # Normalized coordinates
                nx = (x - cx) / cx
                ny = (y - cy) / cy
                
                # Radial distance
                r2 = nx*nx + ny*ny
                
                # Distortion formula
                distortion = 1 + k * r2
                
                # Apply distortion and zoom
                map_x[y, x] = cx + nx * cx * distortion / zoom
                map_y[y, x] = cy + ny * cy * distortion / zoom
        
        # Remap
        result = cv2.remap(frame, map_x, map_y, cv2.INTER_LINEAR)
        return result


class TwirlEffect(ProceduralEffect):
    """Twirl/swirl distortion effect"""
    
    name = "Twirl"
    description = "Spiral twirl distortion"
    
    parameters = {
        'angle': {
            'type': 'float',
            'default': 180.0,
            'min': -720.0,
            'max': 720.0,
            'label': 'Angle'
        },
        'radius': {
            'type': 'float',
            'default': 0.5,
            'min': 0.1,
            'max': 2.0,
            'label': 'Radius'
        },
        'center_x': {
            'type': 'float',
            'default': 0.5,
            'min': 0.0,
            'max': 1.0,
            'label': 'Center X'
        },
        'center_y': {
            'type': 'float',
            'default': 0.5,
            'min': 0.0,
            'max': 1.0,
            'label': 'Center Y'
        },
        'animate': {
            'type': 'bool',
            'default': False,
            'label': 'Animate'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        cx = w * self.params['center_x']
        cy = h * self.params['center_y']
        max_radius = min(w, h) * self.params['radius']
        
        angle = self.params['angle']
        if self.params['animate']:
            angle += frame_index * 2
        
        angle_rad = np.deg2rad(angle)
        
        # Create maps
        map_x = np.zeros((h, w), dtype=np.float32)
        map_y = np.zeros((h, w), dtype=np.float32)
        
        for y in range(h):
            for x in range(w):
                dx = x - cx
                dy = y - cy
                distance = np.sqrt(dx*dx + dy*dy)
                
                if distance < max_radius:
                    # Calculate twirl amount (stronger at center)
                    amount = 1.0 - (distance / max_radius)
                    twist_angle = angle_rad * amount
                    
                    # Rotate point
                    cos_a = np.cos(twist_angle)
                    sin_a = np.sin(twist_angle)
                    
                    new_x = dx * cos_a - dy * sin_a + cx
                    new_y = dx * sin_a + dy * cos_a + cy
                    
                    map_x[y, x] = new_x
                    map_y[y, x] = new_y
                else:
                    map_x[y, x] = x
                    map_y[y, x] = y
        
        result = cv2.remap(frame, map_x, map_y, cv2.INTER_LINEAR)
        return result


class RippleEffect(ProceduralEffect):
    """Water ripple distortion"""
    
    name = "Ripple"
    description = "Animated water ripple effect"
    
    parameters = {
        'amplitude': {
            'type': 'float',
            'default': 10.0,
            'min': 0.0,
            'max': 50.0,
            'label': 'Amplitude'
        },
        'wavelength': {
            'type': 'float',
            'default': 50.0,
            'min': 10.0,
            'max': 200.0,
            'label': 'Wavelength'
        },
        'speed': {
            'type': 'float',
            'default': 0.2,
            'min': 0.0,
            'max': 2.0,
            'label': 'Speed'
        },
        'center_x': {
            'type': 'float',
            'default': 0.5,
            'min': 0.0,
            'max': 1.0,
            'label': 'Center X'
        },
        'center_y': {
            'type': 'float',
            'default': 0.5,
            'min': 0.0,
            'max': 1.0,
            'label': 'Center Y'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        h, w = frame.shape[:2]
        
        cx = w * self.params['center_x']
        cy = h * self.params['center_y']
        
        phase = frame_index * self.params['speed']
        amp = self.params['amplitude']
        wavelength = self.params['wavelength']
        
        # Create displacement maps
        map_x = np.zeros((h, w), dtype=np.float32)
        map_y = np.zeros((h, w), dtype=np.float32)
        
        for y in range(h):
            for x in range(w):
                dx = x - cx
                dy = y - cy
                distance = np.sqrt(dx*dx + dy*dy)
                
                # Ripple displacement
                if distance > 0:
                    displacement = np.sin(distance / wavelength * 2 * np.pi - phase) * amp
                    displacement *= np.exp(-distance / (wavelength * 2))  # Dampening
                    
                    # Calculate displacement direction
                    nx = dx / distance
                    ny = dy / distance
                    
                    map_x[y, x] = x + nx * displacement
                    map_y[y, x] = y + ny * displacement
                else:
                    map_x[y, x] = x
                    map_y[y, x] = y
        
        result = cv2.remap(frame, map_x, map_y, cv2.INTER_LINEAR)
        return result


# Export all effects
__all__ = [
    'ProceduralEffect',
    'PerlinNoiseEffect',
    'VoronoiEffect',
    'MandelbrotEffect',
    'JuliaSetEffect',
    'CheckerboardEffect',
    'WaveformEffect',
    'LensDistortionEffect',
    'TwirlEffect',
    'RippleEffect'
]
