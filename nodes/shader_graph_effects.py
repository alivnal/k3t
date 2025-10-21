"""
Convert existing GLSL shader effects to ShaderGraph nodes
Tixl-inspired code generation for dynamic shader assembly
"""

from typing import Dict, Any
from nodes.shader_graph import ShaderGraphNode


class WaveDistortionGraphNode(ShaderGraphNode):
    """
    Wave distortion effect as shader graph node
    Inspired by: Tixl's IGraphNodeOp interface
    """
    
    def __init__(self, node_id: str, amplitude: float = 0.01, frequency: float = 10.0, speed: float = 1.0):
        super().__init__(node_id, "WaveDistortion")
        
        # Add parameters (will become uniforms)
        self.add_parameter("float", "amplitude", amplitude)
        self.add_parameter("float", "frequency", frequency)
        self.add_parameter("float", "speed", speed)
    
    def get_definitions(self) -> str:
        """Generate uniform declarations"""
        base_defs = super().get_definitions()
        
        # Add helper function
        function_def = f"""
// Wave Distortion Function
vec2 {self.prefix}distort(vec2 uv, float time) {{
    float wave = sin(uv.y * {self.prefix}frequency + time * {self.prefix}speed);
    uv.x += wave * {self.prefix}amplitude;
    return uv;
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        """Generate main shader code"""
        return f"""
    // Apply wave distortion
    uv = {self.prefix}distort(uv, {context['time']});
"""


class SwirlGraphNode(ShaderGraphNode):
    """Swirl/vortex distortion effect"""
    
    def __init__(self, node_id: str, strength: float = 1.0, radius: float = 0.5, center_x: float = 0.5, center_y: float = 0.5):
        super().__init__(node_id, "Swirl")
        
        self.add_parameter("float", "strength", strength)
        self.add_parameter("float", "radius", radius)
        self.add_parameter("float2", "center", (center_x, center_y))
    
    def get_definitions(self) -> str:
        base_defs = super().get_definitions()
        
        function_def = f"""
// Swirl Distortion Function
vec2 {self.prefix}distort(vec2 uv) {{
    vec2 toCenter = uv - {self.prefix}center;
    float distance = length(toCenter);
    
    if(distance < {self.prefix}radius) {{
        float percent = 1.0 - (distance / {self.prefix}radius);
        float angle = percent * percent * {self.prefix}strength * 3.14159 * 2.0;
        float s = sin(angle);
        float c = cos(angle);
        toCenter = vec2(
            toCenter.x * c - toCenter.y * s,
            toCenter.x * s + toCenter.y * c
        );
    }}
    
    return toCenter + {self.prefix}center;
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Apply swirl effect
    uv = {self.prefix}distort(uv);
"""


class RGBSplitGraphNode(ShaderGraphNode):
    """Chromatic aberration effect"""
    
    def __init__(self, node_id: str, offset: float = 0.005, angle: float = 0.0):
        super().__init__(node_id, "RGBSplit")
        
        self.add_parameter("float", "offset", offset)
        self.add_parameter("float", "angle", angle)
    
    def get_definitions(self) -> str:
        base_defs = super().get_definitions()
        
        function_def = f"""
// RGB Split Function
vec4 {self.prefix}apply(sampler2D tex, vec2 uv) {{
    float rad = {self.prefix}angle * 3.14159 / 180.0;
    vec2 direction = vec2(cos(rad), sin(rad)) * {self.prefix}offset;
    
    float r = texture(tex, uv + direction).r;
    float g = texture(tex, uv).g;
    float b = texture(tex, uv - direction).b;
    
    return vec4(r, g, b, 1.0);
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Apply RGB split
    fragColor = {self.prefix}apply(u_texture, uv);
"""


class GlitchBlocksGraphNode(ShaderGraphNode):
    """Digital glitch effect with blocks"""
    
    def __init__(self, node_id: str, block_size: float = 20.0, intensity: float = 0.5):
        super().__init__(node_id, "GlitchBlocks")
        
        self.add_parameter("float", "blockSize", block_size)
        self.add_parameter("float", "intensity", intensity)
    
    def get_definitions(self) -> str:
        base_defs = super().get_definitions()
        
        function_def = f"""
// Glitch Blocks Function
vec2 {self.prefix}apply(vec2 uv, float time) {{
    vec2 blockPos = floor(uv * {self.prefix}blockSize);
    float noise = fract(sin(dot(blockPos, vec2(12.9898, 78.233)) + time) * 43758.5453);
    
    if(noise > (1.0 - {self.prefix}intensity)) {{
        uv.x += (noise - 0.5) * 0.1;
    }}
    
    return uv;
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Apply glitch blocks
    uv = {self.prefix}apply(uv, {context['time']});
"""


class HueSaturationGraphNode(ShaderGraphNode):
    """HSV color adjustment"""
    
    def __init__(self, node_id: str, hue_shift: float = 0.0, saturation: float = 1.0, value: float = 1.0):
        super().__init__(node_id, "HueSaturation")
        
        self.add_parameter("float", "hueShift", hue_shift)
        self.add_parameter("float", "saturation", saturation)
        self.add_parameter("float", "value", value)
    
    def get_definitions(self) -> str:
        base_defs = super().get_definitions()
        
        function_def = f"""
// RGB to HSV
vec3 rgb2hsv(vec3 c) {{
    vec4 K = vec4(0.0, -1.0 / 3.0, 2.0 / 3.0, -1.0);
    vec4 p = mix(vec4(c.bg, K.wz), vec4(c.gb, K.xy), step(c.b, c.g));
    vec4 q = mix(vec4(p.xyw, c.r), vec4(c.r, p.yzx), step(p.x, c.r));
    float d = q.x - min(q.w, q.y);
    float e = 1.0e-10;
    return vec3(abs(q.z + (q.w - q.y) / (6.0 * d + e)), d / (q.x + e), q.x);
}}

// HSV to RGB
vec3 hsv2rgb(vec3 c) {{
    vec4 K = vec4(1.0, 2.0 / 3.0, 1.0 / 3.0, 3.0);
    vec3 p = abs(fract(c.xxx + K.xyz) * 6.0 - K.www);
    return c.z * mix(K.xxx, clamp(p - K.xxx, 0.0, 1.0), c.y);
}}

// Adjust HSV
vec4 {self.prefix}adjust(vec4 color) {{
    vec3 hsv = rgb2hsv(color.rgb);
    hsv.x = fract(hsv.x + {self.prefix}hueShift);
    hsv.y *= {self.prefix}saturation;
    hsv.z *= {self.prefix}value;
    return vec4(hsv2rgb(hsv), color.a);
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Adjust HSV
    vec4 color = texture(u_texture, uv);
    fragColor = {self.prefix}adjust(color);
"""


class EdgeDetectGraphNode(ShaderGraphNode):
    """Sobel edge detection"""
    
    def __init__(self, node_id: str, threshold: float = 0.2):
        super().__init__(node_id, "EdgeDetect")
        
        self.add_parameter("float", "threshold", threshold)
    
    def get_definitions(self) -> str:
        base_defs = super().get_definitions()
        
        function_def = f"""
// Edge Detection (Sobel)
vec4 {self.prefix}apply(sampler2D tex, vec2 uv, vec2 resolution) {{
    vec2 texelSize = 1.0 / resolution;
    
    // Sobel kernels
    float gx = 0.0;
    float gy = 0.0;
    
    for(int i = -1; i <= 1; i++) {{
        for(int j = -1; j <= 1; j++) {{
            vec2 offset = vec2(float(i), float(j)) * texelSize;
            float intensity = dot(texture(tex, uv + offset).rgb, vec3(0.299, 0.587, 0.114));
            
            // Sobel X
            if(i == -1) gx -= intensity * float(j == 0 ? 2 : 1);
            if(i == 1) gx += intensity * float(j == 0 ? 2 : 1);
            
            // Sobel Y
            if(j == -1) gy -= intensity * float(i == 0 ? 2 : 1);
            if(j == 1) gy += intensity * float(i == 0 ? 2 : 1);
        }}
    }}
    
    float edge = sqrt(gx * gx + gy * gy);
    edge = step({self.prefix}threshold, edge);
    
    return vec4(vec3(edge), 1.0);
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Apply edge detection
    fragColor = {self.prefix}apply(u_texture, uv, u_resolution);
"""


class VignetteGraphNode(ShaderGraphNode):
    """Vignette darkening effect"""
    
    def __init__(self, node_id: str, intensity: float = 0.5, radius: float = 0.75):
        super().__init__(node_id, "Vignette")
        
        self.add_parameter("float", "intensity", intensity)
        self.add_parameter("float", "radius", radius)
    
    def get_definitions(self) -> str:
        base_defs = super().get_definitions()
        
        function_def = f"""
// Vignette Effect
vec4 {self.prefix}apply(vec4 color, vec2 uv) {{
    vec2 center = uv - vec2(0.5);
    float dist = length(center);
    float vignette = smoothstep({self.prefix}radius, {self.prefix}radius - 0.3, dist);
    vignette = mix(1.0, vignette, {self.prefix}intensity);
    return vec4(color.rgb * vignette, color.a);
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Apply vignette
    vec4 color = texture(u_texture, uv);
    fragColor = {self.prefix}apply(color, uv);
"""


class ColorInvertGraphNode(ShaderGraphNode):
    """Simple color inversion"""
    
    def __init__(self, node_id: str):
        super().__init__(node_id, "ColorInvert")
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Invert colors
    vec4 color = texture(u_texture, uv);
    fragColor = vec4(1.0 - color.rgb, color.a);
"""


class PosterizeGraphNode(ShaderGraphNode):
    """Posterization effect"""
    
    def __init__(self, node_id: str, levels: float = 8.0):
        super().__init__(node_id, "Posterize")
        
        self.add_parameter("float", "levels", levels)
    
    def get_definitions(self) -> str:
        base_defs = super().get_definitions()
        
        function_def = f"""
// Posterize
vec4 {self.prefix}apply(vec4 color) {{
    vec3 c = color.rgb;
    c = floor(c * {self.prefix}levels) / {self.prefix}levels;
    return vec4(c, color.a);
}}
"""
        return base_defs + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Apply posterize
    vec4 color = texture(u_texture, uv);
    fragColor = {self.prefix}apply(color);
"""


# ============================================================================
# Shader Graph Builder - Easy creation of effect chains
# ============================================================================

class ShaderGraphBuilder:
    """
    Helper class for building shader effect chains
    Inspired by Tixl's node graph construction
    """
    
    def __init__(self):
        self.nodes = []
        self.node_counter = 0
    
    def _next_id(self) -> str:
        """Generate unique node ID"""
        self.node_counter += 1
        return f"node_{self.node_counter:04d}"
    
    def add_wave_distortion(self, amplitude: float = 0.01, frequency: float = 10.0, speed: float = 1.0) -> ShaderGraphNode:
        """Add wave distortion effect"""
        node = WaveDistortionGraphNode(self._next_id(), amplitude, frequency, speed)
        self.nodes.append(node)
        return node
    
    def add_swirl(self, strength: float = 1.0, radius: float = 0.5, center_x: float = 0.5, center_y: float = 0.5) -> ShaderGraphNode:
        """Add swirl effect"""
        node = SwirlGraphNode(self._next_id(), strength, radius, center_x, center_y)
        self.nodes.append(node)
        return node
    
    def add_rgb_split(self, offset: float = 0.005, angle: float = 0.0) -> ShaderGraphNode:
        """Add RGB split effect"""
        node = RGBSplitGraphNode(self._next_id(), offset, angle)
        self.nodes.append(node)
        return node
    
    def add_glitch(self, block_size: float = 20.0, intensity: float = 0.5) -> ShaderGraphNode:
        """Add glitch blocks effect"""
        node = GlitchBlocksGraphNode(self._next_id(), block_size, intensity)
        self.nodes.append(node)
        return node
    
    def add_hue_saturation(self, hue_shift: float = 0.0, saturation: float = 1.0, value: float = 1.0) -> ShaderGraphNode:
        """Add HSV adjustment"""
        node = HueSaturationGraphNode(self._next_id(), hue_shift, saturation, value)
        self.nodes.append(node)
        return node
    
    def add_edge_detect(self, threshold: float = 0.2) -> ShaderGraphNode:
        """Add edge detection"""
        node = EdgeDetectGraphNode(self._next_id(), threshold)
        self.nodes.append(node)
        return node
    
    def add_vignette(self, intensity: float = 0.5, radius: float = 0.75) -> ShaderGraphNode:
        """Add vignette effect"""
        node = VignetteGraphNode(self._next_id(), intensity, radius)
        self.nodes.append(node)
        return node
    
    def add_color_invert(self) -> ShaderGraphNode:
        """Add color inversion"""
        node = ColorInvertGraphNode(self._next_id())
        self.nodes.append(node)
        return node
    
    def add_posterize(self, levels: float = 8.0) -> ShaderGraphNode:
        """Add posterize effect"""
        node = PosterizeGraphNode(self._next_id(), levels)
        self.nodes.append(node)
        return node
    
    def chain_effects(self):
        """Connect all nodes in chain (each feeds into next)"""
        for i in range(len(self.nodes) - 1):
            self.nodes[i+1].add_input(self.nodes[i])
    
    def get_root_node(self) -> ShaderGraphNode:
        """Get the final node in chain"""
        return self.nodes[-1] if self.nodes else None
    
    def clear(self):
        """Clear all nodes"""
        self.nodes.clear()
        self.node_counter = 0
