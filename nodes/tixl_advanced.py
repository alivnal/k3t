"""
Advanced Tixl Features: Compute Shaders, 3D Fields, Feedback Loops
Inspired by Tixl's advanced shader capabilities
"""

from nodes.shader_graph import ShaderGraphNode


# ============================================================================
# COMPUTE SHADERS - For parallel processing
# ============================================================================

class ComputeShaderNode(ShaderGraphNode):
    """
    Compute shader node for parallel processing
    Tixl feature: GPU compute for data processing
    """
    
    def __init__(self, node_id: str, work_groups_x=16, work_groups_y=16):
        super().__init__(node_id, "compute_shader")
        self.work_groups_x = work_groups_x
        self.work_groups_y = work_groups_y
        
    def generate_code(self, ctx) -> str:
        return f"""
// Compute Shader Node: {self.node_id}
#version 430
layout(local_size_x = {self.work_groups_x}, local_size_y = {self.work_groups_y}) in;

layout(rgba8, binding = 0) uniform image2D img_input;
layout(rgba8, binding = 1) uniform image2D img_output;

void compute_{self.node_id}() {{
    ivec2 pixel_coords = ivec2(gl_GlobalInvocationID.xy);
    vec4 pixel = imageLoad(img_input, pixel_coords);
    
    // Parallel processing here
    imageStore(img_output, pixel_coords, pixel);
}}
"""


class ParticleSystemNode(ShaderGraphNode):
    """
    GPU particle system using compute shaders
    Tixl feature: Real-time particle simulation
    """
    
    def __init__(self, node_id: str, particle_count=10000):
        super().__init__(node_id, "particle_system")
        self.particle_count = particle_count
        
    def generate_code(self, ctx) -> str:
        return f"""
// Particle System: {self.node_id}
struct Particle {{
    vec2 position;
    vec2 velocity;
    vec4 color;
}};

layout(std430, binding = 0) buffer ParticleBuffer {{
    Particle particles[{self.particle_count}];
}};

void update_particles_{self.node_id}(float dt) {{
    uint id = gl_GlobalInvocationID.x;
    if (id >= {self.particle_count}) return;
    
    // Update particle physics
    particles[id].position += particles[id].velocity * dt;
    particles[id].velocity.y += -9.81 * dt; // gravity
    
    // Boundary check
    if (particles[id].position.y < 0.0) {{
        particles[id].position.y = 0.0;
        particles[id].velocity.y *= -0.8; // bounce
    }}
}}
"""


# ============================================================================
# 3D FIELDS - Volumetric effects
# ============================================================================

class VolumetricNoiseNode(ShaderGraphNode):
    """
    3D Perlin noise field
    Tixl feature: Volumetric noise for clouds, smoke
    """
    
    def __init__(self, node_id: str, scale=1.0, octaves=4):
        super().__init__(node_id, "volumetric_noise")
        self.scale = scale
        self.octaves = octaves
        
    def generate_code(self, ctx) -> str:
        return f"""
// 3D Volumetric Noise: {self.node_id}
vec3 mod289_3d(vec3 x) {{
    return x - floor(x * (1.0 / 289.0)) * 289.0;
}}

vec4 mod289_4d(vec4 x) {{
    return x - floor(x * (1.0 / 289.0)) * 289.0;
}}

vec4 permute(vec4 x) {{
    return mod289_4d(((x*34.0)+1.0)*x);
}}

vec4 taylorInvSqrt(vec4 r) {{
    return 1.79284291400159 - 0.85373472095314 * r;
}}

float snoise3d(vec3 v) {{
    const vec2 C = vec2(1.0/6.0, 1.0/3.0);
    const vec4 D = vec4(0.0, 0.5, 1.0, 2.0);
    
    // First corner
    vec3 i  = floor(v + dot(v, C.yyy));
    vec3 x0 = v - i + dot(i, C.xxx);
    
    // Other corners
    vec3 g = step(x0.yzx, x0.xyz);
    vec3 l = 1.0 - g;
    vec3 i1 = min(g.xyz, l.zxy);
    vec3 i2 = max(g.xyz, l.zxy);
    
    vec3 x1 = x0 - i1 + C.xxx;
    vec3 x2 = x0 - i2 + C.yyy;
    vec3 x3 = x0 - D.yyy;
    
    // Permutations
    i = mod289_3d(i);
    vec4 p = permute(permute(permute(
        i.z + vec4(0.0, i1.z, i2.z, 1.0))
        + i.y + vec4(0.0, i1.y, i2.y, 1.0))
        + i.x + vec4(0.0, i1.x, i2.x, 1.0));
    
    // Gradients
    float n_ = 0.142857142857;
    vec3 ns = n_ * D.wyz - D.xzx;
    
    vec4 j = p - 49.0 * floor(p * ns.z * ns.z);
    
    vec4 x_ = floor(j * ns.z);
    vec4 y_ = floor(j - 7.0 * x_);
    
    vec4 x = x_ *ns.x + ns.yyyy;
    vec4 y = y_ *ns.x + ns.yyyy;
    vec4 h = 1.0 - abs(x) - abs(y);
    
    vec4 b0 = vec4(x.xy, y.xy);
    vec4 b1 = vec4(x.zw, y.zw);
    
    vec4 s0 = floor(b0)*2.0 + 1.0;
    vec4 s1 = floor(b1)*2.0 + 1.0;
    vec4 sh = -step(h, vec4(0.0));
    
    vec4 a0 = b0.xzyw + s0.xzyw*sh.xxyy;
    vec4 a1 = b1.xzyw + s1.xzyw*sh.zzww;
    
    vec3 p0 = vec3(a0.xy, h.x);
    vec3 p1 = vec3(a0.zw, h.y);
    vec3 p2 = vec3(a1.xy, h.z);
    vec3 p3 = vec3(a1.zw, h.w);
    
    // Normalise gradients
    vec4 norm = taylorInvSqrt(vec4(dot(p0,p0), dot(p1,p1), dot(p2,p2), dot(p3,p3)));
    p0 *= norm.x;
    p1 *= norm.y;
    p2 *= norm.z;
    p3 *= norm.w;
    
    // Mix final noise value
    vec4 m = max(0.6 - vec4(dot(x0,x0), dot(x1,x1), dot(x2,x2), dot(x3,x3)), 0.0);
    m = m * m;
    return 42.0 * dot(m*m, vec4(dot(p0,x0), dot(p1,x1), dot(p2,x2), dot(p3,x3)));
}}

float volumetric_noise_{self.node_id}(vec3 p) {{
    float value = 0.0;
    float amplitude = 1.0;
    float frequency = {self.scale};
    
    for (int i = 0; i < {self.octaves}; i++) {{
        value += amplitude * snoise3d(p * frequency);
        frequency *= 2.0;
        amplitude *= 0.5;
    }}
    
    return value;
}}
"""


class RayMarchingNode(ShaderGraphNode):
    """
    3D ray marching for volumetric rendering
    Tixl feature: Real-time 3D rendering in 2D shader
    """
    
    def __init__(self, node_id: str, max_steps=64, max_distance=100.0):
        super().__init__(node_id, "ray_marching")
        self.max_steps = max_steps
        self.max_distance = max_distance
        
    def generate_code(self, ctx) -> str:
        return f"""
// Ray Marching: {self.node_id}
float sdf_sphere(vec3 p, float radius) {{
    return length(p) - radius;
}}

float sdf_box(vec3 p, vec3 b) {{
    vec3 q = abs(p) - b;
    return length(max(q, 0.0)) + min(max(q.x, max(q.y, q.z)), 0.0);
}}

float scene_sdf_{self.node_id}(vec3 p) {{
    // Define your 3D scene here
    float sphere = sdf_sphere(p - vec3(0.0, 1.0, 0.0), 1.0);
    float ground = p.y;
    return min(sphere, ground);
}}

vec4 ray_march_{self.node_id}(vec3 ray_origin, vec3 ray_direction) {{
    float depth = 0.0;
    
    for (int i = 0; i < {self.max_steps}; i++) {{
        vec3 p = ray_origin + ray_direction * depth;
        float dist = scene_sdf_{self.node_id}(p);
        
        if (dist < 0.001) {{
            // Hit! Calculate lighting
            vec3 normal = normalize(vec3(
                scene_sdf_{self.node_id}(p + vec3(0.001, 0.0, 0.0)) - dist,
                scene_sdf_{self.node_id}(p + vec3(0.0, 0.001, 0.0)) - dist,
                scene_sdf_{self.node_id}(p + vec3(0.0, 0.0, 0.001)) - dist
            ));
            
            vec3 light_dir = normalize(vec3(1.0, 1.0, -1.0));
            float diffuse = max(dot(normal, light_dir), 0.0);
            
            return vec4(vec3(diffuse), 1.0);
        }}
        
        depth += dist;
        
        if (depth > {self.max_distance}) break;
    }}
    
    // Sky color
    return vec4(0.5, 0.7, 1.0, 1.0);
}}
"""


# ============================================================================
# FEEDBACK LOOPS - Temporal effects
# ============================================================================

class FeedbackLoopNode(ShaderGraphNode):
    """
    Feedback loop for temporal effects
    Tixl feature: Using previous frame as input
    """
    
    def __init__(self, node_id: str, feedback_amount=0.9, blend_mode="mix"):
        super().__init__(node_id, "feedback")
        self.feedback_amount = feedback_amount
        self.blend_mode = blend_mode  # mix, add, multiply, screen
        
    def generate_code(self, ctx) -> str:
        blend_func = {
            "mix": f"mix(current, feedback, {self.feedback_amount})",
            "add": f"current + feedback * {self.feedback_amount}",
            "multiply": f"current * (1.0 + feedback * {self.feedback_amount})",
            "screen": f"1.0 - (1.0 - current) * (1.0 - feedback * {self.feedback_amount})"
        }.get(self.blend_mode, f"mix(current, feedback, {self.feedback_amount})")
        
        return f"""
// Feedback Loop: {self.node_id}
uniform sampler2D u_previous_frame;

vec4 apply_feedback_{self.node_id}(vec2 uv, vec4 current) {{
    vec4 feedback = texture(u_previous_frame, uv);
    return {blend_func};
}}
"""


class MotionBlurNode(ShaderGraphNode):
    """
    Motion blur using velocity buffer
    Tixl feature: Per-pixel motion blur
    """
    
    def __init__(self, node_id: str, samples=8, intensity=1.0):
        super().__init__(node_id, "motion_blur")
        self.samples = samples
        self.intensity = intensity
        
    def generate_code(self, ctx) -> str:
        return f"""
// Motion Blur: {self.node_id}
uniform sampler2D u_velocity;

vec4 motion_blur_{self.node_id}(vec2 uv, sampler2D tex) {{
    vec2 velocity = texture(u_velocity, uv).xy * {self.intensity};
    vec4 color = vec4(0.0);
    
    for (int i = 0; i < {self.samples}; i++) {{
        float t = float(i) / float({self.samples} - 1);
        vec2 offset = velocity * (t - 0.5);
        color += texture(tex, uv + offset);
    }}
    
    return color / float({self.samples});
}}
"""


# ============================================================================
# ADVANCED COLOR - HDR & Tone Mapping
# ============================================================================

class HDRBloomNode(ShaderGraphNode):
    """
    HDR Bloom with multiple passes
    Tixl feature: Multi-pass bloom for realistic glow
    """
    
    def __init__(self, node_id: str, threshold=1.0, intensity=0.5, blur_passes=5):
        super().__init__(node_id, "hdr_bloom")
        self.threshold = threshold
        self.intensity = intensity
        self.blur_passes = blur_passes
        
    def generate_code(self, ctx) -> str:
        return f"""
// HDR Bloom: {self.node_id}
vec3 extract_bright_{self.node_id}(vec3 color) {{
    float brightness = dot(color, vec3(0.2126, 0.7152, 0.0722));
    return (brightness > {self.threshold}) ? color : vec3(0.0);
}}

vec3 apply_bloom_{self.node_id}(vec2 uv, sampler2D tex) {{
    vec3 original = texture(tex, uv).rgb;
    vec3 bright = extract_bright_{self.node_id}(original);
    
    // Gaussian blur (simplified)
    vec3 bloom = bright;
    float weight = 1.0;
    
    for (int level = 1; level <= {self.blur_passes}; level++) {{
        float offset = float(level) * 0.001;
        bloom += texture(tex, uv + vec2(offset, 0.0)).rgb * 0.25;
        bloom += texture(tex, uv - vec2(offset, 0.0)).rgb * 0.25;
        bloom += texture(tex, uv + vec2(0.0, offset)).rgb * 0.25;
        bloom += texture(tex, uv - vec2(0.0, offset)).rgb * 0.25;
        weight += 1.0;
    }}
    
    bloom /= weight;
    
    return original + bloom * {self.intensity};
}}
"""


class ToneMappingNode(ShaderGraphNode):
    """
    HDR tone mapping (ACES, Reinhard, etc.)
    Tixl feature: Cinematic color grading
    """
    
    def __init__(self, node_id: str, mode="aces", exposure=1.0):
        super().__init__(node_id, "tone_mapping")
        self.mode = mode  # aces, reinhard, filmic, uncharted
        self.exposure = exposure
        
    def generate_code(self, ctx) -> str:
        return f"""
// Tone Mapping: {self.node_id}
vec3 aces_tonemap(vec3 x) {{
    float a = 2.51;
    float b = 0.03;
    float c = 2.43;
    float d = 0.59;
    float e = 0.14;
    return clamp((x * (a * x + b)) / (x * (c * x + d) + e), 0.0, 1.0);
}}

vec3 reinhard_tonemap(vec3 x) {{
    return x / (x + vec3(1.0));
}}

vec3 filmic_tonemap(vec3 x) {{
    vec3 X = max(vec3(0.0), x - 0.004);
    return (X * (6.2 * X + 0.5)) / (X * (6.2 * X + 1.7) + 0.06);
}}

vec3 uncharted2_tonemap(vec3 x) {{
    float A = 0.15;
    float B = 0.50;
    float C = 0.10;
    float D = 0.20;
    float E = 0.02;
    float F = 0.30;
    return ((x * (A * x + C * B) + D * E) / (x * (A * x + B) + D * F)) - E / F;
}}

vec3 tone_map_{self.node_id}(vec3 color) {{
    color *= {self.exposure};
    
    {"return aces_tonemap(color);" if self.mode == "aces" else ""}
    {"return reinhard_tonemap(color);" if self.mode == "reinhard" else ""}
    {"return filmic_tonemap(color);" if self.mode == "filmic" else ""}
    {"return uncharted2_tonemap(color) / uncharted2_tonemap(vec3(11.2));" if self.mode == "uncharted" else ""}
    
    return color;
}}
"""


# ============================================================================
# PROCEDURAL GENERATION - Advanced patterns
# ============================================================================

class VoronoiNode(ShaderGraphNode):
    """
    Voronoi/Worley noise
    Tixl feature: Cellular patterns
    """
    
    def __init__(self, node_id: str, scale=5.0, cell_type="F1"):
        super().__init__(node_id, "voronoi")
        self.scale = scale
        self.cell_type = cell_type  # F1, F2, F2-F1
        
    def generate_code(self, ctx) -> str:
        return f"""
// Voronoi Noise: {self.node_id}
vec2 random2_{self.node_id}(vec2 p) {{
    return fract(sin(vec2(dot(p, vec2(127.1, 311.7)), 
                          dot(p, vec2(269.5, 183.3)))) * 43758.5453);
}}

vec3 voronoi_{self.node_id}(vec2 uv) {{
    uv *= {self.scale};
    vec2 i = floor(uv);
    vec2 f = fract(uv);
    
    float minDist1 = 1.0;
    float minDist2 = 1.0;
    vec2 minPoint = vec2(0.0);
    
    for (int y = -1; y <= 1; y++) {{
        for (int x = -1; x <= 1; x++) {{
            vec2 neighbor = vec2(float(x), float(y));
            vec2 point = random2_{self.node_id}(i + neighbor);
            point = 0.5 + 0.5 * sin(u_time + 6.2831 * point);
            
            vec2 diff = neighbor + point - f;
            float dist = length(diff);
            
            if (dist < minDist1) {{
                minDist2 = minDist1;
                minDist1 = dist;
                minPoint = point;
            }} else if (dist < minDist2) {{
                minDist2 = dist;
            }}
        }}
    }}
    
    {"return vec3(minDist1);" if self.cell_type == "F1" else ""}
    {"return vec3(minDist2);" if self.cell_type == "F2" else ""}
    {"return vec3(minDist2 - minDist1);" if self.cell_type == "F2-F1" else ""}
    
    return vec3(minDist1);
}}
"""


class FractalBrownianMotionNode(ShaderGraphNode):
    """
    Fractal Brownian Motion (fBm)
    Tixl feature: Multi-octave procedural noise
    """
    
    def __init__(self, node_id: str, octaves=8, lacunarity=2.0, gain=0.5):
        super().__init__(node_id, "fbm")
        self.octaves = octaves
        self.lacunarity = lacunarity
        self.gain = gain
        
    def generate_code(self, ctx) -> str:
        return f"""
// Fractal Brownian Motion: {self.node_id}
float noise_{self.node_id}(vec2 p) {{
    return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}}

float fbm_{self.node_id}(vec2 p) {{
    float value = 0.0;
    float amplitude = 1.0;
    float frequency = 1.0;
    
    for (int i = 0; i < {self.octaves}; i++) {{
        value += amplitude * noise_{self.node_id}(p * frequency);
        frequency *= {self.lacunarity};
        amplitude *= {self.gain};
    }}
    
    return value;
}}
"""


# Export all advanced nodes
__all__ = [
    'ComputeShaderNode',
    'ParticleSystemNode',
    'VolumetricNoiseNode',
    'RayMarchingNode',
    'FeedbackLoopNode',
    'MotionBlurNode',
    'HDRBloomNode',
    'ToneMappingNode',
    'VoronoiNode',
    'FractalBrownianMotionNode'
]
