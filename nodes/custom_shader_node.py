"""
Custom Shader Node - User-editable GLSL code
Inspired by: Tixl's CustomPixelShader.cs
Allows users to write custom GLSL fragment shader code with multiple texture inputs
"""

from typing import Dict, Any, List
from nodes.shader_graph import ShaderGraphNode, ShaderParameter


class CustomShaderNode(ShaderGraphNode):
    """
    User-editable custom shader node
    Inspired by: Operators/Lib/image/fx/custom/CustomPixelShader.cs
    
    Features:
    - Multiple texture inputs (up to 4)
    - Custom parameters (A, B, C, D)
    - User-editable GLSL code
    - Resolution parameter
    - Time parameter
    """
    
    DEFAULT_CODE = """// Custom Shader Code
// Available inputs:
//   - tex0, tex1, tex2, tex3: input textures
//   - uv: texture coordinates (vec2)
//   - resolution: screen resolution (vec2)
//   - time: animation time (float)
//   - paramA, paramB, paramC, paramD: custom parameters
//
// Example - Simple color tint:
vec4 color = texture(tex0, uv);
color.rgb *= vec3(paramA, paramB, paramC);
return color;
"""
    
    def __init__(self, 
                 node_id: str,
                 custom_code: str = None,
                 param_a: float = 1.0,
                 param_b: float = 1.0,
                 param_c: float = 1.0,
                 param_d: float = 1.0,
                 num_inputs: int = 1):
        super().__init__(node_id, "CustomShader")
        
        # User code
        self.custom_code = custom_code or self.DEFAULT_CODE
        self.num_inputs = min(num_inputs, 4)  # Max 4 texture inputs
        
        # Add texture resources
        for i in range(self.num_inputs):
            self.add_resource("Texture2D", f"tex{i}", f"t{i}")
        
        # Add parameters
        self.add_parameter("float", "paramA", param_a)
        self.add_parameter("float", "paramB", param_b)
        self.add_parameter("float", "paramC", param_c)
        self.add_parameter("float", "paramD", param_d)
    
    def get_definitions(self) -> str:
        """Generate shader definitions with custom function"""
        base_defs = super().get_definitions()
        
        # Create texture samplers
        texture_defs = []
        for i in range(self.num_inputs):
            texture_defs.append(f"uniform sampler2D {self.prefix}tex{i};")
        
        # Create custom function
        function_def = f"""
// Custom Shader Function
vec4 {self.prefix}custom_func(vec2 uv, vec2 resolution, float time, 
                               float paramA, float paramB, float paramC, float paramD) {{
    // Texture samplers
"""
        
        for i in range(self.num_inputs):
            function_def += f"    sampler2D tex{i} = {self.prefix}tex{i};\n"
        
        function_def += f"""
    // User code
    {self._indent_code(self.custom_code, 1)}
}}
"""
        
        return base_defs + "\n" + "\n".join(texture_defs) + "\n" + function_def
    
    def get_code(self, context: Dict[str, Any]) -> str:
        """Generate main shader code"""
        return f"""
    // Apply custom shader
    fragColor = {self.prefix}custom_func(
        uv, 
        u_resolution, 
        {context['time']},
        {self.prefix}paramA,
        {self.prefix}paramB,
        {self.prefix}paramC,
        {self.prefix}paramD
    );
"""
    
    def _indent_code(self, code: str, level: int = 0) -> str:
        """Indent user code properly"""
        indent = "    " * level
        lines = code.split('\n')
        return '\n'.join(indent + line if line.strip() else '' for line in lines)
    
    def set_custom_code(self, code: str):
        """Update custom GLSL code"""
        self.custom_code = code
    
    def validate_code(self) -> tuple[bool, str]:
        """
        Basic syntax validation
        Returns: (is_valid, error_message)
        """
        # Check for common errors
        if 'void main()' in self.custom_code:
            return False, "Don't define main() - code runs inside custom function"
        
        # Check for return statement
        if 'return' not in self.custom_code:
            return False, "Missing return statement - must return vec4"
        
        # Check for dangerous operations
        dangerous = ['system', 'exec', 'import', '#include']
        for keyword in dangerous:
            if keyword in self.custom_code.lower():
                return False, f"Dangerous keyword detected: {keyword}"
        
        return True, "OK"


class CustomShaderPresets:
    """Preset custom shaders for common effects"""
    
    @staticmethod
    def chromatic_aberration() -> str:
        """RGB split effect"""
        return """// Chromatic Aberration
vec2 offset = vec2(paramA * 0.01, 0.0);
float r = texture(tex0, uv + offset).r;
float g = texture(tex0, uv).g;
float b = texture(tex0, uv - offset).b;
return vec4(r, g, b, 1.0);
"""
    
    @staticmethod
    def pixelate() -> str:
        """Pixelation effect"""
        return """// Pixelate
vec2 pixelSize = vec2(paramA, paramA);
vec2 pixelated = floor(uv * resolution / pixelSize) * pixelSize / resolution;
return texture(tex0, pixelated);
"""
    
    @staticmethod
    def kaleidoscope() -> str:
        """Kaleidoscope mirror effect"""
        return """// Kaleidoscope
vec2 center = vec2(0.5, 0.5);
vec2 toCenter = uv - center;
float angle = atan(toCenter.y, toCenter.x);
float radius = length(toCenter);

// Mirror
float segments = paramA;
angle = mod(angle, 3.14159 * 2.0 / segments);
angle = abs(angle - 3.14159 / segments);

vec2 newUV = center + vec2(cos(angle), sin(angle)) * radius;
return texture(tex0, newUV);
"""
    
    @staticmethod
    def zoom_blur() -> str:
        """Radial zoom blur"""
        return """// Zoom Blur
vec2 center = vec2(0.5, 0.5);
vec2 toCenter = uv - center;
vec4 color = vec4(0.0);
int samples = int(paramB);

for(int i = 0; i < samples; i++) {
    float scale = 1.0 + (float(i) / float(samples)) * paramA * 0.1;
    vec2 sampleUV = center + toCenter * scale;
    color += texture(tex0, sampleUV);
}

return color / float(samples);
"""
    
    @staticmethod
    def color_grading() -> str:
        """Simple color grading"""
        return """// Color Grading
vec4 color = texture(tex0, uv);

// Contrast
color.rgb = (color.rgb - 0.5) * paramA + 0.5;

// Brightness
color.rgb += paramB - 1.0;

// Saturation
float gray = dot(color.rgb, vec3(0.299, 0.587, 0.114));
color.rgb = mix(vec3(gray), color.rgb, paramC);

return color;
"""
    
    @staticmethod
    def glitch_lines() -> str:
        """Horizontal glitch lines"""
        return """// Glitch Lines
vec2 newUV = uv;
float line = floor(uv.y * resolution.y / paramA);
float noise = fract(sin(line * 12.9898 + time) * 43758.5453);

if(noise > 0.95) {
    newUV.x += (noise - 0.95) * paramB;
}

return texture(tex0, newUV);
"""
    
    @staticmethod
    def dual_texture_blend() -> str:
        """Blend two textures"""
        return """// Dual Texture Blend
vec4 color1 = texture(tex0, uv);
vec4 color2 = texture(tex1, uv);

// Blend modes
if(paramD < 0.25) {
    // Normal blend
    return mix(color1, color2, paramA);
} else if(paramD < 0.5) {
    // Multiply
    return color1 * color2 * paramA + color1 * (1.0 - paramA);
} else if(paramD < 0.75) {
    // Screen
    vec4 result = vec4(1.0) - (vec4(1.0) - color1) * (vec4(1.0) - color2);
    return mix(color1, result, paramA);
} else {
    // Overlay
    vec4 result = color1.rgb < vec3(0.5) ? 
                  2.0 * color1 * color2 : 
                  vec4(1.0) - 2.0 * (vec4(1.0) - color1) * (vec4(1.0) - color2);
    return mix(color1, result, paramA);
}
"""
    
    @staticmethod
    def wave_distortion() -> str:
        """Animated wave distortion"""
        return """// Wave Distortion
vec2 newUV = uv;
newUV.x += sin(uv.y * paramA + time * paramB) * paramC * 0.01;
return texture(tex0, newUV);
"""
    
    @staticmethod
    def mosaic() -> str:
        """Mosaic/tile effect"""
        return """// Mosaic
vec2 tileSize = vec2(paramA, paramA);
vec2 tiled = floor(uv * resolution / tileSize) * tileSize / resolution;
vec2 center = tiled + (tileSize / resolution) * 0.5;
return texture(tex0, center);
"""
    
    @staticmethod
    def rgb_shift() -> str:
        """RGB channel shift"""
        return """// RGB Shift
vec2 offsetR = vec2(paramA * 0.01, 0.0);
vec2 offsetG = vec2(0.0, paramB * 0.01);
vec2 offsetB = vec2(-paramA * 0.01, -paramB * 0.01);

float r = texture(tex0, uv + offsetR).r;
float g = texture(tex0, uv + offsetG).g;
float b = texture(tex0, uv + offsetB).b;

return vec4(r, g, b, 1.0);
"""


class CustomShaderLibrary:
    """Library of custom shader nodes"""
    
    @staticmethod
    def create_chromatic_aberration(node_id: str, intensity: float = 1.0) -> CustomShaderNode:
        """Create chromatic aberration shader"""
        return CustomShaderNode(
            node_id=node_id,
            custom_code=CustomShaderPresets.chromatic_aberration(),
            param_a=intensity,
            num_inputs=1
        )
    
    @staticmethod
    def create_pixelate(node_id: str, pixel_size: float = 10.0) -> CustomShaderNode:
        """Create pixelation shader"""
        return CustomShaderNode(
            node_id=node_id,
            custom_code=CustomShaderPresets.pixelate(),
            param_a=pixel_size,
            num_inputs=1
        )
    
    @staticmethod
    def create_kaleidoscope(node_id: str, segments: float = 6.0) -> CustomShaderNode:
        """Create kaleidoscope shader"""
        return CustomShaderNode(
            node_id=node_id,
            custom_code=CustomShaderPresets.kaleidoscope(),
            param_a=segments,
            num_inputs=1
        )
    
    @staticmethod
    def create_zoom_blur(node_id: str, strength: float = 0.5, samples: float = 10.0) -> CustomShaderNode:
        """Create zoom blur shader"""
        return CustomShaderNode(
            node_id=node_id,
            custom_code=CustomShaderPresets.zoom_blur(),
            param_a=strength,
            param_b=samples,
            num_inputs=1
        )
    
    @staticmethod
    def create_color_grading(node_id: str, contrast: float = 1.0, 
                           brightness: float = 1.0, saturation: float = 1.0) -> CustomShaderNode:
        """Create color grading shader"""
        return CustomShaderNode(
            node_id=node_id,
            custom_code=CustomShaderPresets.color_grading(),
            param_a=contrast,
            param_b=brightness,
            param_c=saturation,
            num_inputs=1
        )
    
    @staticmethod
    def create_glitch_lines(node_id: str, line_height: float = 8.0, 
                          intensity: float = 0.5) -> CustomShaderNode:
        """Create glitch lines shader"""
        return CustomShaderNode(
            node_id=node_id,
            custom_code=CustomShaderPresets.glitch_lines(),
            param_a=line_height,
            param_b=intensity,
            num_inputs=1
        )
    
    @staticmethod
    def create_dual_blend(node_id: str, blend_amount: float = 0.5, 
                         blend_mode: float = 0.0) -> CustomShaderNode:
        """Create dual texture blend shader"""
        return CustomShaderNode(
            node_id=node_id,
            custom_code=CustomShaderPresets.dual_texture_blend(),
            param_a=blend_amount,
            param_d=blend_mode,
            num_inputs=2
        )
