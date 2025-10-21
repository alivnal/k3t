"""
Shadertoy-compatible GLSL shader effects
"""
from video.effects import GlitchEffect
from video.gpu_processor import GPUProcessor
import numpy as np
import cv2


class GLSLShaderEffect(GlitchEffect):
    """Base class for GLSL shader effects"""
    
    name = "GLSL Shader"
    description = "GPU-accelerated shader effect"
    
    # Override with Shadertoy-style fragment shader
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        fragColor = texture(u_texture, v_texcoord);
    }
    """
    
    parameters = {}
    
    def __init__(self):
        super().__init__()
        self.gpu_processor = None
        
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        """Process frame using GPU shader"""
        if frame is None:
            return None
            
        # Initialize GPU processor on first frame
        if self.gpu_processor is None:
            h, w = frame.shape[:2]
            self.gpu_processor = GPUProcessor(w, h)
            self.gpu_processor.set_shader(self.fragment_shader)
            
        # Process with shader
        return self.gpu_processor.process_frame(frame, self.params)


class ChromaticAberrationShader(GLSLShaderEffect):
    """Chromatic aberration using GLSL"""
    
    name = "Chromatic Aberration (GPU)"
    description = "GPU-accelerated chromatic aberration"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float u_intensity;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 uv = v_texcoord;
        float offset = u_intensity * 0.01;
        
        // Sample RGB channels at different offsets
        float r = texture(u_texture, uv + vec2(offset, 0.0)).r;
        float g = texture(u_texture, uv).g;
        float b = texture(u_texture, uv - vec2(offset, 0.0)).b;
        
        fragColor = vec4(r, g, b, 1.0);
    }
    """
    
    parameters = {
        "intensity": {
            "type": float,
            "min": 0.0,
            "max": 50.0,
            "default": 10.0,
            "description": "Aberration intensity"
        }
    }


class PixelateShader(GLSLShaderEffect):
    """Pixelation effect"""
    
    name = "Pixelate (GPU)"
    description = "Mosaic/pixelation effect"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_pixel_size;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 uv = v_texcoord;
        
        // Calculate pixel grid
        float pixelSize = max(1.0, u_pixel_size);
        vec2 pixelated = floor(uv * u_resolution / pixelSize) * pixelSize / u_resolution;
        
        fragColor = texture(u_texture, pixelated);
    }
    """
    
    parameters = {
        "pixel_size": {
            "type": float,
            "min": 1.0,
            "max": 50.0,
            "default": 8.0,
            "description": "Pixel block size"
        }
    }


class KaleidoscopeShader(GLSLShaderEffect):
    """Kaleidoscope effect"""
    
    name = "Kaleidoscope (GPU)"
    description = "Psychedelic kaleidoscope mirror effect"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float u_segments;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    #define PI 3.14159265359
    
    void main() {
        vec2 uv = v_texcoord - 0.5;
        
        // Convert to polar coordinates
        float angle = atan(uv.y, uv.x);
        float radius = length(uv);
        
        // Apply kaleidoscope segments
        float segments = max(2.0, u_segments);
        float segmentAngle = 2.0 * PI / segments;
        angle = mod(angle, segmentAngle);
        
        // Mirror every other segment
        if (mod(floor(atan(uv.y, uv.x) / segmentAngle), 2.0) > 0.5) {
            angle = segmentAngle - angle;
        }
        
        // Convert back to cartesian
        vec2 kaleidoUV = vec2(cos(angle), sin(angle)) * radius + 0.5;
        
        fragColor = texture(u_texture, kaleidoUV);
    }
    """
    
    parameters = {
        "segments": {
            "type": float,
            "min": 2.0,
            "max": 24.0,
            "default": 6.0,
            "description": "Number of mirror segments"
        }
    }


class DatamoshShader(GLSLShaderEffect):
    """Datamosh/compression glitch effect"""
    
    name = "Datamosh (GPU)"
    description = "Digital compression artifacts"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float u_intensity;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    // Pseudo-random function
    float random(vec2 st) {
        return fract(sin(dot(st.xy, vec2(12.9898,78.233))) * 43758.5453123);
    }
    
    void main() {
        vec2 uv = v_texcoord;
        
        // Create block pattern
        vec2 blockSize = vec2(16.0, 16.0);
        vec2 blockPos = floor(uv * u_resolution / blockSize);
        
        // Random offset per block
        float blockRandom = random(blockPos + floor(u_time * 2.0));
        
        // Apply displacement based on intensity
        if (blockRandom < u_intensity * 0.3) {
            uv.x += (blockRandom - 0.5) * 0.1 * u_intensity;
        }
        
        // Color corruption
        vec4 color = texture(u_texture, uv);
        
        if (blockRandom < u_intensity * 0.1) {
            // Swap color channels randomly
            color.rgb = color.brg;
        }
        
        fragColor = color;
    }
    """
    
    parameters = {
        "intensity": {
            "type": float,
            "min": 0.0,
            "max": 1.0,
            "default": 0.3,
            "description": "Glitch intensity"
        }
    }


class MirrorShader(GLSLShaderEffect):
    """Mirror/symmetry effect"""
    
    name = "Mirror (GPU)"
    description = "Symmetrical mirroring"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_mode;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 uv = v_texcoord;
        int mode = int(u_mode);
        
        // 0 = horizontal, 1 = vertical, 2 = quad, 3 = diagonal
        if (mode == 0) {
            uv.x = abs(uv.x - 0.5) + 0.5;
        } else if (mode == 1) {
            uv.y = abs(uv.y - 0.5) + 0.5;
        } else if (mode == 2) {
            uv.x = abs(uv.x - 0.5) + 0.5;
            uv.y = abs(uv.y - 0.5) + 0.5;
        } else {
            // Diagonal
            if (uv.x + uv.y > 1.0) {
                uv = 1.0 - uv;
            }
        }
        
        fragColor = texture(u_texture, uv);
    }
    """
    
    parameters = {
        "mode": {
            "type": float,
            "min": 0.0,
            "max": 3.0,
            "default": 0.0,
            "description": "Mirror mode (0=H, 1=V, 2=Quad, 3=Diag)"
        }
    }


class TunnelShader(GLSLShaderEffect):
    """Psychedelic tunnel effect"""
    
    name = "Tunnel (GPU)"
    description = "Warping tunnel distortion"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float u_speed;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    #define PI 3.14159265359
    
    void main() {
        vec2 uv = v_texcoord - 0.5;
        
        // Polar coordinates
        float angle = atan(uv.y, uv.x);
        float radius = length(uv);
        
        // Tunnel mapping
        vec2 tunnelUV;
        tunnelUV.x = angle / (2.0 * PI);
        tunnelUV.y = 1.0 / (radius * 4.0) - u_time * u_speed * 0.1;
        
        fragColor = texture(u_texture, tunnelUV);
    }
    """
    
    parameters = {
        "speed": {
            "type": float,
            "min": 0.0,
            "max": 10.0,
            "default": 1.0,
            "description": "Animation speed"
        }
    }
