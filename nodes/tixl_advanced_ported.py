"""
Tixl Advanced Features - Ported Node Versions
Integration of advanced Tixl features with the port system
"""

from nodes.ported_node import PortedNode
from nodes.port_types import PortType
from nodes.tixl_advanced import (
    VolumetricNoiseNode, RayMarchingNode, FeedbackLoopNode,
    HDRBloomNode, ToneMappingNode, VoronoiNode, 
    FractalBrownianMotionNode
)
from nodes.shader_graph import ShaderGraphCompiler


class TixlAdvancedPortedNode(PortedNode):
    """Base class for advanced Tixl nodes with ports"""
    
    def __init__(self, title: str):
        super().__init__(title)
        self.shader_node = None
        self.compiler = ShaderGraphCompiler()
        self.gpu_processor = None
        
        self.add_input("input", PortType.VIDEO, "Input")
        self.add_output("output", PortType.VIDEO, "Output")
    
    def compile_shader(self) -> str:
        """Compile shader code"""
        if not self.shader_node:
            return ""
        return self.compiler.compile_graph(self.shader_node)
    
    def process(self, input_frame):
        """Process with GPU acceleration"""
        if input_frame is None:
            return None
        
        # Initialize GPU on first frame
        if self.gpu_processor is None:
            shader_code = self.compile_shader()
            if shader_code:
                try:
                    from video.gpu_processor import GPUProcessor
                    h, w = input_frame.shape[:2]
                    self.gpu_processor = GPUProcessor(w, h)
                    self.gpu_processor.set_shader(shader_code)
                    print(f"[{self.title}] ✅ Tixl GPU shader loaded")
                except Exception as e:
                    print(f"[{self.title}] ⚠️ GPU failed: {e}")
                    return input_frame
        
        # Process frame
        if self.gpu_processor:
            try:
                params = self.get_shader_params()
                return self.gpu_processor.process_frame(input_frame, params)
            except:
                pass
        
        return input_frame
    
    def get_shader_params(self) -> dict:
        """Get shader parameters"""
        return {}


# ============================================================================
# 3D VOLUMETRIC
# ============================================================================

class VolumetricNoisePortedNode(TixlAdvancedPortedNode):
    """3D volumetric noise - Tixl feature"""
    
    def __init__(self):
        super().__init__("Volumetric Noise")
        self.scale = 1.0
        self.octaves = 4
        
        self.shader_node = VolumetricNoiseNode(
            node_id=f"vol_noise_{id(self)}",
            scale=self.scale,
            octaves=self.octaves
        )
        
        self.setToolTip("3D Perlin noise field\nTixl: Volumetric rendering")
    
    def get_shader_params(self) -> dict:
        return {'scale': self.scale, 'octaves': self.octaves}


class RayMarchingPortedNode(TixlAdvancedPortedNode):
    """3D ray marching - Tixl feature"""
    
    def __init__(self):
        super().__init__("Ray Marching 3D")
        self.max_steps = 64
        self.max_distance = 100.0
        
        self.shader_node = RayMarchingNode(
            node_id=f"raymarch_{id(self)}",
            max_steps=self.max_steps,
            max_distance=self.max_distance
        )
        
        self.setToolTip("3D scene rendering via ray marching\nTixl: Real-time 3D in 2D shader")
    
    def get_shader_params(self) -> dict:
        return {'max_steps': self.max_steps, 'max_distance': self.max_distance}


# ============================================================================
# TEMPORAL EFFECTS
# ============================================================================

class FeedbackLoopPortedNode(TixlAdvancedPortedNode):
    """Feedback loop - Tixl feature with frame history"""
    
    def __init__(self):
        super().__init__("Feedback Loop")
        self.feedback_amount = 0.9
        self.blend_mode = "mix"
        self.previous_frame = None  # Store previous frame
        
        self.shader_node = FeedbackLoopNode(
            node_id=f"feedback_{id(self)}",
            feedback_amount=self.feedback_amount,
            blend_mode=self.blend_mode
        )
        
        self.setToolTip("Temporal feedback effect\nTixl: Previous frame blending")
    
    def process(self, input_frame):
        """Process with feedback loop effect"""
        if input_frame is None:
            return None
        
        import numpy as np
        import cv2
        
        # First frame: no feedback yet
        if self.previous_frame is None:
            self.previous_frame = input_frame.copy()
            print(f"[{self.title}] 🔄 First frame - initializing feedback buffer")
            return input_frame
        
        # Blend current frame with previous frame
        try:
            # Ensure same shape
            if self.previous_frame.shape != input_frame.shape:
                self.previous_frame = cv2.resize(self.previous_frame, 
                                                 (input_frame.shape[1], input_frame.shape[0]))
            
            # Blend: current * (1-feedback) + previous * feedback
            alpha = self.feedback_amount
            output = cv2.addWeighted(input_frame, 1.0 - alpha, 
                                    self.previous_frame, alpha, 0)
            
            # Store current output as previous for next frame
            self.previous_frame = output.copy()
            
            print(f"[{self.title}] ✅ Feedback applied (amount: {self.feedback_amount:.2f})")
            return output
            
        except Exception as e:
            print(f"[{self.title}] ❌ Feedback error: {e}")
            self.previous_frame = input_frame.copy()
            return input_frame
    
    def get_shader_params(self) -> dict:
        return {'feedback_amount': self.feedback_amount}


# ============================================================================
# HDR & COLOR
# ============================================================================

class HDRBloomPortedNode(TixlAdvancedPortedNode):
    """HDR Bloom - Tixl feature"""
    
    def __init__(self):
        super().__init__("HDR Bloom")
        self.threshold = 1.0
        self.intensity = 0.5
        self.blur_passes = 5
        
        self.shader_node = HDRBloomNode(
            node_id=f"bloom_{id(self)}",
            threshold=self.threshold,
            intensity=self.intensity,
            blur_passes=self.blur_passes
        )
        
        self.setToolTip("HDR Bloom with multi-pass blur\nTixl: Realistic glow")
    
    def get_shader_params(self) -> dict:
        return {
            'threshold': self.threshold,
            'intensity': self.intensity,
            'blur_passes': self.blur_passes
        }


class ToneMappingPortedNode(TixlAdvancedPortedNode):
    """Tone mapping - Tixl feature"""
    
    def __init__(self):
        super().__init__("Tone Mapping")
        self.mode = "aces"
        self.exposure = 1.0
        
        self.shader_node = ToneMappingNode(
            node_id=f"tonemap_{id(self)}",
            mode=self.mode,
            exposure=self.exposure
        )
        
        self.setToolTip("HDR tone mapping (ACES, Reinhard, etc.)\nTixl: Cinematic grading")
    
    def get_shader_params(self) -> dict:
        return {'exposure': self.exposure}


# ============================================================================
# PROCEDURAL
# ============================================================================

class VoronoiPortedNode(TixlAdvancedPortedNode):
    """Voronoi/Worley noise - Tixl feature"""
    
    def __init__(self):
        super().__init__("Voronoi")
        self.scale = 5.0
        self.cell_type = "F1"
        
        # Don't use shader_node, use direct shader
        self.shader_node = None
        
        self.setToolTip("Voronoi/Worley cellular patterns\nTixl: Procedural generation")
    
    def get_shader_params(self) -> dict:
        return {'scale': self.scale}
    
    def compile_shader(self) -> str:
        """Generate Voronoi shader directly"""
        return f"""
#version 330
uniform sampler2D u_texture;
uniform vec2 u_resolution;
uniform float u_time;
uniform float scale;

in vec2 v_texcoord;
out vec4 fragColor;

// Random function
vec2 random2(vec2 p) {{
    return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), 
                          dot(p, vec2(269.5, 183.3)))) * 43758.5453);
}}

// Voronoi noise
float voronoi(vec2 uv) {{
    uv *= scale;
    vec2 i = floor(uv);
    vec2 f = fract(uv);
    
    float minDist = 1.0;
    
    for (int y = -1; y <= 1; y++) {{
        for (int x = -1; x <= 1; x++) {{
            vec2 neighbor = vec2(float(x), float(y));
            vec2 point = random2(i + neighbor);
            point = 0.5 + 0.5 * sin(u_time + 6.2831 * point);
            
            vec2 diff = neighbor + point - f;
            float dist = length(diff);
            
            minDist = min(minDist, dist);
        }}
    }}
    
    return minDist;
}}

void main() {{
    vec2 uv = v_texcoord;
    
    // Get Voronoi pattern
    float pattern = voronoi(uv);
    
    // Blend with original texture
    vec4 original = texture(u_texture, uv);
    vec3 voronoiColor = vec3(pattern);
    
    // Mix based on pattern
    fragColor = vec4(mix(original.rgb, voronoiColor, 0.5), original.a);
}}
"""


class FractalBrownianMotionPortedNode(TixlAdvancedPortedNode):
    """Fractal Brownian Motion - Tixl feature"""
    
    def __init__(self):
        super().__init__("Fractal fBm")
        self.octaves = 8
        self.lacunarity = 2.0
        self.gain = 0.5
        
        self.shader_node = FractalBrownianMotionNode(
            node_id=f"fbm_{id(self)}",
            octaves=self.octaves,
            lacunarity=self.lacunarity,
            gain=self.gain
        )
        
        self.setToolTip("Fractal Brownian Motion\nTixl: Multi-octave noise")
    
    def get_shader_params(self) -> dict:
        return {
            'octaves': self.octaves,
            'lacunarity': self.lacunarity,
            'gain': self.gain
        }


# Export all ported nodes
__all__ = [
    'VolumetricNoisePortedNode',
    'RayMarchingPortedNode',
    'FeedbackLoopPortedNode',
    'HDRBloomPortedNode',
    'ToneMappingPortedNode',
    'VoronoiPortedNode',
    'FractalBrownianMotionPortedNode'
]
