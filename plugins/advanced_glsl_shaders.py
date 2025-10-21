"""
Advanced GLSL Shader Effects - Shadertoy Style
"""
from video.effects import GlitchEffect
from video.gpu_processor import GPUProcessor
import numpy as np
import cv2


class GLSLShaderEffect(GlitchEffect):
    """Base class for GLSL shader effects"""
    
    name = "GLSL Shader"
    description = "GPU-accelerated shader effect"
    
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
        self.frame_count = 0
        
        # Initialize params with default values from parameters dict
        self.params = {}
        for param_name, param_info in self.parameters.items():
            if 'default' in param_info:
                self.params[param_name] = param_info['default']
        
        print(f"[{self.name}] Initialized with params: {self.params}")
        
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        """Process frame using GPU shader with caching"""
        if frame is None:
            return None
            
        # Initialize GPU processor on first frame
        if self.gpu_processor is None:
            h, w = frame.shape[:2]
            self.gpu_processor = GPUProcessor(w, h, enable_optimization=True)
            
            # Generate cache key from shader code
            import hashlib
            cache_key = hashlib.sha256(self.fragment_shader.encode()).hexdigest()[:16]
            
            self.gpu_processor.set_shader(self.fragment_shader, cache_key=cache_key)
        
        # Update time
        self.frame_count += 1
        self.params['time'] = self.frame_count / 30.0  # Assume 30 FPS
            
        # Process with shader
        return self.gpu_processor.process_frame(frame, self.params)


# ============================================================================
# Psychedelic / Trippy Effects
# ============================================================================

class WaveDistortionShader(GLSLShaderEffect):
    """Sine wave distortion effect"""
    
    name = "Wave Distortion"
    description = "Sine wave-based image distortion"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float amplitude;
    uniform float frequency;
    uniform float speed;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 uv = v_texcoord;
        
        // Sine wave distortion
        uv.x += sin(uv.y * frequency + u_time * speed) * amplitude;
        uv.y += cos(uv.x * frequency + u_time * speed) * amplitude;
        
        fragColor = texture(u_texture, uv);
    }
    """
    
    parameters = {
        "amplitude": {
            "type": "float",
            "min": 0.0,
            "max": 0.5,
            "default": 0.25,
            "description": "Distortion amplitude"
        },
        "frequency": {
            "type": "float",
            "min": 1.0,
            "max": 50.0,
            "default": 10.0,
            "description": "Wave frequency"
        },
        "speed": {
            "type": "float",
            "min": 0.0,
            "max": 10.0,
            "default": 2.0,
            "description": "Animation speed"
        }
    }


class SwirlShader(GLSLShaderEffect):
    """Swirl/vortex distortion effect"""
    
    name = "Swirl"
    description = "Vortex swirl distortion"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float strength;
    uniform float radius;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 uv = v_texcoord;
        vec2 center = vec2(0.5, 0.5);
        
        // Distance from center
        vec2 delta = uv - center;
        float dist = length(delta);
        
        // Swirl effect
        if (dist < radius) {
            float percent = (radius - dist) / radius;
            float theta = percent * percent * strength * (1.0 + 0.5 * sin(u_time));
            float s = sin(theta);
            float c = cos(theta);
            uv = vec2(
                delta.x * c - delta.y * s,
                delta.x * s + delta.y * c
            ) + center;
        }
        
        fragColor = texture(u_texture, uv);
    }
    """
    
    parameters = {
        "strength": {
            "type": "float",
            "min": 0.0,
            "max": 20.0,
            "default": 5.0,
            "description": "Swirl strength"
        },
        "radius": {
            "type": "float",
            "min": 0.1,
            "max": 1.0,
            "default": 0.5,
            "description": "Effect radius"
        }
    }


class RGBSplitShader(GLSLShaderEffect):
    """RGB channel separation/glitch effect"""
    
    name = "RGB Split"
    description = "Separate RGB channels for glitch effect"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float offset;
    uniform float angle;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 uv = v_texcoord;
        float theta = radians(angle);
        vec2 dir = vec2(cos(theta), sin(theta));
        
        // Sample each channel at different offsets
        float r = texture(u_texture, uv + dir * offset * (1.0 + 0.5 * sin(u_time))).r;
        float g = texture(u_texture, uv).g;
        float b = texture(u_texture, uv - dir * offset * (1.0 + 0.5 * cos(u_time))).b;
        
        fragColor = vec4(r, g, b, 1.0);
    }
    """
    
    parameters = {
        "offset": {
            "type": "float",
            "min": 0.0,
            "max": 0.1,
            "default": 0.02,
            "description": "Channel offset"
        },
        "angle": {
            "type": "float",
            "min": 0.0,
            "max": 360.0,
            "default": 0.0,
            "description": "Split angle (degrees)"
        }
    }


class GlitchBlocksShader(GLSLShaderEffect):
    """Digital glitch blocks effect"""
    
    name = "Glitch Blocks"
    description = "Digital block glitch effect"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float u_time;
    uniform float blockSize;
    uniform float intensity;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    // Random function
    float random(vec2 st) {
        return fract(sin(dot(st.xy, vec2(12.9898,78.233))) * 43758.5453123);
    }
    
    void main() {
        vec2 uv = v_texcoord;
        
        // Create blocks
        vec2 blockUV = floor(uv * blockSize);
        float noise = random(blockUV + floor(u_time * 10.0));
        
        // Apply glitch
        if (noise > (1.0 - intensity)) {
            float offsetX = (random(blockUV + 0.1) - 0.5) * 0.1;
            uv.x += offsetX;
        }
        
        fragColor = texture(u_texture, uv);
        
        // Add RGB shift to blocks
        if (noise > (1.0 - intensity * 0.5)) {
            float r = texture(u_texture, uv + vec2(0.01, 0.0)).r;
            float b = texture(u_texture, uv - vec2(0.01, 0.0)).b;
            fragColor = vec4(r, fragColor.g, b, 1.0);
        }
    }
    """
    
    parameters = {
        "blockSize": {
            "type": "float",
            "min": 10.0,
            "max": 200.0,
            "default": 50.0,
            "description": "Block size"
        },
        "intensity": {
            "type": "float",
            "min": 0.0,
            "max": 1.0,
            "default": 0.3,
            "description": "Glitch intensity"
        }
    }


# ============================================================================
# Color Effects
# ============================================================================

class HueSaturationShader(GLSLShaderEffect):
    """HSV color adjustment"""
    
    name = "Hue/Saturation"
    description = "Adjust hue and saturation"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform float hue_shift;
    uniform float saturation;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    // RGB to HSV
    vec3 rgb2hsv(vec3 c) {
        vec4 K = vec4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
        vec4 p = mix(vec4(c.bg, K.wz), vec4(c.gb, K.xy), step(c.b, c.g));
        vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
        float d = q.x - min(q.w, q.y);
        float e = 1.0e-10;
        return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x);
    }
    
    // HSV to RGB
    vec3 hsv2rgb(vec3 c) {
        vec4 K = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0);
        vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
        return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
    }
    
    void main() {
        vec4 color = texture(u_texture, v_texcoord);
        vec3 hsv = rgb2hsv(color.rgb);
        
        // Adjust hue
        hsv.x = fract(hsv.x + hue_shift);
        
        // Adjust saturation
        hsv.y *= saturation;
        
        fragColor = vec4(hsv2rgb(hsv), color.a);
    }
    """
    
    parameters = {
        "hue_shift": {
            "type": "float",
            "min": -1.0,
            "max": 1.0,
            "default": 0.0,
            "description": "Hue shift (-1 to 1)"
        },
        "saturation": {
            "type": "float",
            "min": 0.0,
            "max": 3.0,
            "default": 1.0,
            "description": "Saturation multiplier"
        }
    }


class ColorInvertShader(GLSLShaderEffect):
    """Invert colors with intensity"""
    
    name = "Color Invert"
    description = "Invert colors"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform float intensity;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec4 color = texture(u_texture, v_texcoord);
        vec3 inverted = vec3(1.0) - color.rgb;
        fragColor = vec4(mix(color.rgb, inverted, intensity), color.a);
    }
    """
    
    parameters = {
        "intensity": {
            "type": "float",
            "min": 0.0,
            "max": 1.0,
            "default": 1.0,
            "description": "Invert intensity"
        }
    }


class VignetteShader(GLSLShaderEffect):
    """Vignette darkening effect"""
    
    name = "Vignette"
    description = "Darken edges of image"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform float intensity;
    uniform float radius;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec4 color = texture(u_texture, v_texcoord);
        vec2 uv = v_texcoord - 0.5;
        float dist = length(uv);
        float vignette = smoothstep(radius, radius - 0.5, dist);
        fragColor = vec4(mix(color.rgb * 0.2, color.rgb, vignette), color.a);
    }
    """
    
    parameters = {
        "intensity": {
            "type": "float",
            "min": 0.0,
            "max": 1.0,
            "default": 0.5,
            "description": "Vignette intensity"
        },
        "radius": {
            "type": "float",
            "min": 0.1,
            "max": 2.0,
            "default": 0.8,
            "description": "Vignette radius"
        }
    }


# ============================================================================
# Stylization Effects
# ============================================================================

class EdgeDetectShader(GLSLShaderEffect):
    """Sobel edge detection"""
    
    name = "Edge Detect"
    description = "Detect edges using Sobel filter"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float threshold;
    uniform float intensity;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 texel = 1.0 / u_resolution;
        
        // Sobel kernels
        float tl = texture(u_texture, v_texcoord + vec2(-texel.x, texel.y)).r;
        float tm = texture(u_texture, v_texcoord + vec2(0.0, texel.y)).r;
        float tr = texture(u_texture, v_texcoord + vec2(texel.x, texel.y)).r;
        float ml = texture(u_texture, v_texcoord + vec2(-texel.x, 0.0)).r;
        float mr = texture(u_texture, v_texcoord + vec2(texel.x, 0.0)).r;
        float bl = texture(u_texture, v_texcoord + vec2(-texel.x, -texel.y)).r;
        float bm = texture(u_texture, v_texcoord + vec2(0.0, -texel.y)).r;
        float br = texture(u_texture, v_texcoord + vec2(texel.x, -texel.y)).r;
        
        float gx = -tl + tr - 2.0 * ml + 2.0 * mr - bl + br;
        float gy = tl + 2.0 * tm + tr - bl - 2.0 * bm - br;
        
        float edge = length(vec2(gx, gy));
        edge = smoothstep(threshold, threshold + 0.1, edge);
        
        vec4 original = texture(u_texture, v_texcoord);
        fragColor = mix(original, vec4(edge, edge, edge, 1.0), intensity);
    }
    """
    
    parameters = {
        "threshold": {
            "type": "float",
            "min": 0.0,
            "max": 1.0,
            "default": 0.1,
            "description": "Edge threshold"
        },
        "intensity": {
            "type": "float",
            "min": 0.0,
            "max": 1.0,
            "default": 1.0,
            "description": "Effect intensity"
        }
    }


class PosterizeShader(GLSLShaderEffect):
    """Color posterization effect"""
    
    name = "Posterize"
    description = "Reduce color levels"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform float levels;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec4 color = texture(u_texture, v_texcoord);
        vec3 posterized = floor(color.rgb * levels) / levels;
        fragColor = vec4(posterized, color.a);
    }
    """
    
    parameters = {
        "levels": {
            "type": "float",
            "min": 2.0,
            "max": 32.0,
            "default": 8.0,
            "description": "Color levels"
        }
    }


class OilPaintShader(GLSLShaderEffect):
    """Oil painting effect"""
    
    name = "Oil Paint"
    description = "Artistic oil painting effect"
    
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform vec2 u_resolution;
    uniform float radius;
    uniform int levels;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        vec2 texel = 1.0 / u_resolution;
        vec3 m[8];
        vec3 s[8];
        
        // Initialize
        for (int i = 0; i < 8; i++) {
            m[i] = vec3(0.0);
            s[i] = vec3(0.0);
        }
        
        // Sample neighborhood
        for (float y = -radius; y <= radius; y += 1.0) {
            for (float x = -radius; x <= radius; x += 1.0) {
                vec3 color = texture(u_texture, v_texcoord + vec2(x, y) * texel).rgb;
                float intensity = (color.r + color.g + color.b) / 3.0;
                int level = int(intensity * float(levels));
                level = clamp(level, 0, 7);
                
                m[level] += color;
                s[level] += color * color;
            }
        }
        
        // Find dominant level
        float minSigma = 1e10;
        vec3 result = vec3(0.0);
        for (int i = 0; i < 8; i++) {
            if (m[i].r > 0.0) {
                vec3 sigma = sqrt(abs(s[i] / m[i].r - (m[i] / m[i].r) * (m[i] / m[i].r)));
                float sigma2 = sigma.r + sigma.g + sigma.b;
                if (sigma2 < minSigma) {
                    minSigma = sigma2;
                    result = m[i] / m[i].r;
                }
            }
        }
        
        fragColor = vec4(result, 1.0);
    }
    """
    
    parameters = {
        "radius": {
            "type": "float",
            "min": 1.0,
            "max": 10.0,
            "default": 4.0,
            "description": "Brush radius"
        },
        "levels": {
            "type": "int",
            "min": 2,
            "max": 8,
            "default": 4,
            "description": "Intensity levels"
        }
    }
