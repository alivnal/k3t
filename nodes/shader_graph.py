"""
Tixl-inspired ShaderGraph System for dynamic shader code generation
Based on https://github.com/tixl3d/tixl shader graph architecture
"""

from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import hashlib


@dataclass
class ShaderParameter:
    """Shader parameter definition (Tixl style)"""
    shader_type: str  # "float", "float2", "float3", "float4", etc.
    name: str
    value: Any
    
    def to_hlsl_declaration(self) -> str:
        """Generate HLSL parameter declaration"""
        return f"{self.shader_type} {self.name};"
    
    def __hash__(self):
        return hash((self.shader_type, self.name, str(self.value)))


@dataclass
class ShaderResource:
    """Shader resource reference (texture, buffer, etc.)"""
    type: str  # "Texture2D", "StructuredBuffer", etc.
    name: str
    register: str  # "t0", "t1", "u0", etc.
    
    def to_hlsl_declaration(self) -> str:
        """Generate HLSL resource declaration"""
        return f"{self.type}<float4> {self.name} : register({self.register});"


class ShaderGraphNode:
    """
    Tixl-style shader graph node that generates GLSL/HLSL code dynamically
    Inspired by: Core/DataTypes/ShaderGraphNode.cs
    """
    
    def __init__(self, node_id: str, node_type: str):
        self.node_id = node_id
        self.node_type = node_type
        self.parameters: List[ShaderParameter] = []
        self.resources: List[ShaderResource] = []
        self.input_nodes: List['ShaderGraphNode'] = []
        self.generated_code: str = ""
        self.prefix = f"{node_type}_{node_id[:8]}_"
        
    def add_parameter(self, param_type: str, name: str, value: Any):
        """Add parameter to shader (Tixl: ShaderGraphNode.Parameter)"""
        param = ShaderParameter(param_type, f"{self.prefix}{name}", value)
        self.parameters.append(param)
        return param
    
    def add_resource(self, res_type: str, name: str, register: str):
        """Add resource (texture, buffer) to shader"""
        resource = ShaderResource(res_type, f"{self.prefix}{name}", register)
        self.resources.append(resource)
        return resource
    
    def add_input(self, input_node: 'ShaderGraphNode'):
        """Connect input node (Tixl: InputSlot)"""
        if input_node not in self.input_nodes:
            self.input_nodes.append(input_node)
    
    def get_definitions(self) -> str:
        """Generate shader definitions (Tixl: AddDefinitions)"""
        definitions = []
        
        # Add resource declarations
        for res in self.resources:
            definitions.append(res.to_hlsl_declaration())
        
        # Add parameter declarations (as uniforms)
        if self.parameters:
            definitions.append(f"\n// {self.node_type} Parameters")
            for param in self.parameters:
                definitions.append(f"uniform {param.to_hlsl_declaration()}")
        
        return "\n".join(definitions)
    
    def get_code(self, context: Dict[str, Any]) -> str:
        """Generate shader code for this node (Tixl: GetPostShaderCode)"""
        # Implement in subclasses
        return self.generated_code
    
    def collect_resources(self) -> List[ShaderResource]:
        """Collect all resources from this node and inputs (Tixl: CollectResources)"""
        resources = list(self.resources)
        for input_node in self.input_nodes:
            resources.extend(input_node.collect_resources())
        return resources
    
    def compute_hash(self) -> str:
        """Compute hash for shader caching (Tixl: hash combination)"""
        hash_str = f"{self.node_type}_{self.node_id}"
        for param in self.parameters:
            hash_str += f"_{param.name}_{param.value}"
        return hashlib.md5(hash_str.encode()).hexdigest()[:16]


class CodeAssembleContext:
    """
    Context for assembling shader code from graph
    Inspired by: Core/DataTypes/ShaderGraph/CodeAssembleContext.cs
    """
    
    def __init__(self):
        self.definitions: List[str] = []
        self.functions: List[str] = []
        self.main_code: List[str] = []
        self.includes: List[str] = []
        
    def add_definition(self, code: str):
        """Add definition (uniform, struct, etc.)"""
        if code not in self.definitions:
            self.definitions.append(code)
    
    def add_function(self, code: str):
        """Add helper function"""
        if code not in self.functions:
            self.functions.append(code)
    
    def add_main_code(self, code: str):
        """Add code to main function"""
        self.main_code.append(code)
    
    def add_include(self, path: str):
        """Add include directive"""
        if path not in self.includes:
            self.includes.append(path)
    
    def assemble(self, template: str) -> str:
        """Assemble final shader code"""
        shader_code = template
        
        # Replace template tags (Tixl style: ToHlslTemplateTag)
        shader_code = shader_code.replace("<<<INCLUDES>>>", "\n".join(self.includes))
        shader_code = shader_code.replace("<<<DEFINITIONS>>>", "\n".join(self.definitions))
        shader_code = shader_code.replace("<<<FUNCTIONS>>>", "\n".join(self.functions))
        shader_code = shader_code.replace("<<<MAIN_CODE>>>", "\n".join(self.main_code))
        
        return shader_code


class ShaderGraphCompiler:
    """
    Compiles shader graph into executable GLSL code
    Inspired by: Operators/Lib/field/render/_/GenerateShaderGraphCode.cs
    """
    
    # Default GLSL template (Shadertoy compatible)
    DEFAULT_TEMPLATE = """
#version 330

<<<INCLUDES>>>

<<<DEFINITIONS>>>

<<<FUNCTIONS>>>

uniform sampler2D u_texture;
uniform vec2 u_resolution;
uniform float u_time;

in vec2 v_texcoord;
out vec4 fragColor;

void main() {
    vec2 uv = v_texcoord;
    
    <<<MAIN_CODE>>>
    
    fragColor = texture(u_texture, uv);
}
"""
    
    def __init__(self, template: Optional[str] = None):
        self.template = template or self.DEFAULT_TEMPLATE
        self.context = CodeAssembleContext()
        
    def compile_graph(self, root_node: ShaderGraphNode) -> str:
        """
        Compile shader graph starting from root node
        This recursively processes all connected nodes (Tixl: GenerateShaderGraphCode)
        """
        self.context = CodeAssembleContext()
        
        # Collect all nodes (depth-first traversal)
        visited = set()
        nodes = []
        self._collect_nodes(root_node, visited, nodes)
        
        # Process each node
        for node in reversed(nodes):  # Process from inputs to output
            # Add definitions
            self.context.add_definition(node.get_definitions())
            
            # Add node-specific code
            node_code = node.get_code({"time": "u_time", "uv": "uv"})
            if node_code:
                self.context.add_main_code(node_code)
        
        # Assemble final shader
        return self.context.assemble(self.template)
    
    def _collect_nodes(self, node: ShaderGraphNode, visited: set, nodes: list):
        """Recursively collect all nodes in graph"""
        if node.node_id in visited:
            return
        
        visited.add(node.node_id)
        
        # Process inputs first
        for input_node in node.input_nodes:
            self._collect_nodes(input_node, visited, nodes)
        
        nodes.append(node)
    
    def compile_to_file(self, root_node: ShaderGraphNode, output_path: str):
        """Compile and save shader to file"""
        shader_code = self.compile_graph(root_node)
        with open(output_path, 'w') as f:
            f.write(shader_code)
        return shader_code


# ============================================================================
# Procedural Texture Generator Nodes (Tixl-inspired)
# ============================================================================

class NoiseGeneratorNode(ShaderGraphNode):
    """
    Procedural noise generator
    Inspired by: Operators/Lib/image/generate/noise/
    """
    
    def __init__(self, node_id: str, noise_type: str = "perlin"):
        super().__init__(node_id, "NoiseGenerator")
        self.noise_type = noise_type
        
        # Add parameters
        self.add_parameter("float", "scale", 1.0)
        self.add_parameter("float", "octaves", 4.0)
        self.add_parameter("float", "persistence", 0.5)
        self.add_parameter("float2", "offset", (0.0, 0.0))
    
    def get_code(self, context: Dict[str, Any]) -> str:
        """Generate noise code"""
        return f"""
    // Noise: {self.noise_type}
    vec2 noiseUV = {context['uv']} * {self.prefix}scale + {self.prefix}offset;
    float noise = 0.0;
    float amplitude = 1.0;
    float frequency = 1.0;
    
    for(int i = 0; i < int({self.prefix}octaves); i++) {{
        noise += amplitude * fract(sin(dot(noiseUV * frequency, vec2(12.9898, 78.233))) * 43758.5453);
        amplitude *= {self.prefix}persistence;
        frequency *= 2.0;
    }}
"""


class PatternGeneratorNode(ShaderGraphNode):
    """
    Procedural pattern generator
    Inspired by: Operators/Lib/image/generate/pattern/
    """
    
    def __init__(self, node_id: str, pattern_type: str = "grid"):
        super().__init__(node_id, "PatternGenerator")
        self.pattern_type = pattern_type
        
        self.add_parameter("float2", "tiling", (8.0, 8.0))
        self.add_parameter("float", "rotation", 0.0)
        self.add_parameter("float4", "color_a", (1.0, 1.0, 1.0, 1.0))
        self.add_parameter("float4", "color_b", (0.0, 0.0, 0.0, 1.0))
    
    def get_code(self, context: Dict[str, Any]) -> str:
        if self.pattern_type == "grid":
            return f"""
    // Grid Pattern
    vec2 grid = fract({context['uv']} * {self.prefix}tiling);
    float pattern = step(0.5, grid.x) * step(0.5, grid.y);
    vec4 result = mix({self.prefix}color_a, {self.prefix}color_b, pattern);
"""
        elif self.pattern_type == "checker":
            return f"""
    // Checker Pattern
    vec2 checker = floor({context['uv']} * {self.prefix}tiling);
    float pattern = mod(checker.x + checker.y, 2.0);
    vec4 result = mix({self.prefix}color_a, {self.prefix}color_b, pattern);
"""
        else:
            return "// Unknown pattern"


class FieldToImageNode(ShaderGraphNode):
    """
    Convert 3D field to 2D image
    Inspired by: Operators/Lib/image/fx/distort/FieldToImage.cs
    """
    
    def __init__(self, node_id: str):
        super().__init__(node_id, "FieldToImage")
        
        self.add_parameter("float3", "center", (0.5, 0.5, 0.0))
        self.add_parameter("float", "depth", 0.5)
        self.add_parameter("float", "scale", 1.0)
    
    def get_code(self, context: Dict[str, Any]) -> str:
        return f"""
    // Field to Image
    vec3 fieldPos = vec3({context['uv']}, {self.prefix}depth);
    fieldPos = (fieldPos - {self.prefix}center) * {self.prefix}scale;
"""
