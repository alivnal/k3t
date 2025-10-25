"""
GPU-accelerated video processor using ModernGL
Inspired by TouchDesigner's real-time rendering
"""
import numpy as np
import moderngl
import cv2
from typing import Optional, Dict


class GPUProcessor:
    """GPU-based video frame processor with optimization support"""
    
    def __init__(self, width=1920, height=1080, enable_optimization=True, enable_disk_cache=True):
        self.width = width
        self.height = height
        self.enable_optimization = enable_optimization
        self.enable_disk_cache = enable_disk_cache
        
        # Create ModernGL context
        self.ctx = moderngl.create_standalone_context()
        
        # Optimization: Program cache (memory)
        self.shader_cache: Dict[str, moderngl.Program] = {}
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Track last uniform values to avoid redundant updates
        self.last_uniforms: Dict[str, any] = {}
        
        # Texture caching for performance
        self.texture_cache: Dict[tuple, moderngl.Texture] = {}
        self.last_frame_size = None
        
        # Disk cache
        self.disk_cache = None
        if enable_disk_cache:
            try:
                from video.shader_disk_cache import get_disk_cache
                self.disk_cache = get_disk_cache()
                print("[GPUProcessor] Disk cache enabled")
            except ImportError:
                print(f"[GPUProcessor] ⚠️ Disk cache not available")
        
        # Create framebuffer for rendering
        self.fbo = self.ctx.framebuffer(
            color_attachments=[self.ctx.texture((width, height), 4)]
        )
        
        # Create texture for input
        self.input_texture = self.ctx.texture((width, height), 3)
        # ModernGL uses tuples directly: (min_filter, mag_filter)
        # 0x2600 = GL_NEAREST, 0x2601 = GL_LINEAR
        self.input_texture.filter = (0x2601, 0x2601)
        
        # Vertex shader for full-screen quad
        self.vertex_shader = """
        #version 330
        in vec2 in_vert;
        in vec2 in_texcoord;
        out vec2 v_texcoord;
        
        void main() {
            gl_Position = vec4(in_vert, 0.0, 1.0);
            v_texcoord = in_texcoord;
        }
        """
        
        # Default passthrough fragment shader
        self.default_fragment_shader = """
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
        
        # Create full-screen quad
        vertices = np.array([
            # Position      # TexCoord
            -1.0, -1.0,     0.0, 0.0,
            1.0, -1.0,      1.0, 0.0,
            -1.0, 1.0,      0.0, 1.0,
            1.0, 1.0,       1.0, 1.0,
        ], dtype='f4')
        
        self.vbo = self.ctx.buffer(vertices)
        
        # Current shader program
        self.program = None
        self.set_shader(self.default_fragment_shader)
        
        # Time counter for animated shaders
        self.time = 0.0
        
    def set_shader(self, fragment_shader_code, cache_key=None):
        """Set custom fragment shader with optional caching"""
        
        # Check memory cache first
        if cache_key and self.enable_optimization and cache_key in self.shader_cache:
            self.program = self.shader_cache[cache_key]
            self.cache_hits += 1
            print(f"[GPUProcessor] Memory cache HIT ({cache_key[:8]}...)")
            
            # Recreate VAO
            self.vao = self.ctx.vertex_array(
                self.program,
                [(self.vbo, '2f 2f', 'in_vert', 'in_texcoord')]
            )
            return True
        
        # Check disk cache
        if cache_key and self.enable_disk_cache and self.disk_cache:
            cached_data = self.disk_cache.get_shader(fragment_shader_code)
            if cached_data:
                print(f"[GPUProcessor] Disk cache HIT ({cache_key[:8]}...)")
                # Note: We still need to compile (ModernGL programs can't be serialized)
                # But we know the shader is valid and have metadata
                pass
            
        try:
            self.cache_misses += 1
            if cache_key:
                print(f"[GPUProcessor] Cache MISS - Compiling ({cache_key[:8]}...)")
            
            self.program = self.ctx.program(
                vertex_shader=self.vertex_shader,
                fragment_shader=fragment_shader_code
            )
            
            self.vao = self.ctx.vertex_array(
                self.program,
                [
                    (self.vbo, '2f 2f', 'in_vert', 'in_texcoord')
                ]
            )
            
            # Set uniforms
            if 'u_texture' in self.program:
                self.program['u_texture'].value = 0
            if 'u_resolution' in self.program:
                self.program['u_resolution'].value = (self.width, self.height)
            
            # Store in memory cache
            if cache_key and self.enable_optimization:
                self.shader_cache[cache_key] = self.program
                print(f"[GPUProcessor] Memory cached ({cache_key[:8]}... | cache size: {len(self.shader_cache)})")
            
            # Store in disk cache
            if cache_key and self.enable_disk_cache and self.disk_cache:
                if not self.disk_cache.has_shader(fragment_shader_code):
                    self.disk_cache.cache_shader(
                        fragment_shader_code,
                        metadata={'cache_key': cache_key}
                    )
                
            print("[GPUProcessor] Shader compiled successfully")
            return True
            
        except Exception as e:
            print(f"[GPUProcessor] Shader compilation error: {e}")
            # Fallback to default shader
            if self.program is None:
                self.program = self.ctx.program(
                    vertex_shader=self.vertex_shader,
                    fragment_shader=self.default_fragment_shader
                )
                self.vao = self.ctx.vertex_array(
                    self.program,
                    [(self.vbo, '2f 2f', 'in_vert', 'in_texcoord')]
                )
            return False
            
    def process_frame(self, frame, shader_params=None):
        """Process a frame using current shader"""
        if frame is None:
            return None
            
        # Resize frame if needed
        frame_size = (frame.shape[1], frame.shape[0])  # (width, height)
        if frame_size != (self.width, self.height):
            frame = cv2.resize(frame, (self.width, self.height))
            frame_size = (self.width, self.height)
        
        # Use cached texture if available and size matches
        if frame_size != self.last_frame_size:
            # Create or reuse texture
            if frame_size in self.texture_cache:
                self.input_texture = self.texture_cache[frame_size]
            else:
                self.input_texture = self.ctx.texture(frame_size, 3)
                self.input_texture.filter = (0x2601, 0x2601)  # GL_LINEAR
                self.texture_cache[frame_size] = self.input_texture
            self.last_frame_size = frame_size
        
        # Update time
        self.time += 0.016  # ~60 FPS increment
        
        # Upload frame to texture (only when necessary)
        rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        self.input_texture.write(rgb_frame.tobytes())
        
        # Set shader uniforms (only if changed - major optimization!)
        if 'u_time' in self.program:
            self.program['u_time'].value = self.time
            
        # Set custom parameters (skip unchanged values)
        if shader_params:
            for param_name, param_value in shader_params.items():
                # Try with param_name directly first (no u_ prefix)
                if param_name in self.program:
                    # Only update if value changed
                    last_value = self.last_uniforms.get(param_name)
                    if last_value != param_value:
                        self.program[param_name].value = param_value
                        self.last_uniforms[param_name] = param_value
                        # Print only on change (not every frame!)
                        if last_value is not None:
                            print(f"[GPUProcessor] ✏️ {param_name}: {last_value} → {param_value}")
                # Also try with u_ prefix for backward compatibility
                else:
                    uniform_name = f'u_{param_name}'
                    if uniform_name in self.program:
                        # Only update if value changed
                        last_value = self.last_uniforms.get(uniform_name)
                        if last_value != param_value:
                            self.program[uniform_name].value = param_value
                            self.last_uniforms[uniform_name] = param_value
                            # Print only on change (not every frame!)
                            if last_value is not None:
                                print(f"[GPUProcessor] ✏️ {uniform_name}: {last_value} → {param_value}")
        
        # Render to framebuffer
        self.fbo.use()
        self.ctx.clear(0.0, 0.0, 0.0, 1.0)
        self.input_texture.use(0)
        # 0x0005 = GL_TRIANGLE_STRIP
        self.vao.render(mode=5)
        
        # Read back pixels
        data = self.fbo.read(components=3)
        img = np.frombuffer(data, dtype=np.uint8).reshape((self.height, self.width, 3))
        
        # Flip vertically (OpenGL coordinate system)
        img = np.flipud(img)
        
        # Convert back to BGR for OpenCV
        bgr_img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        
        return bgr_img
    
    def get_cache_stats(self):
        """Get shader cache statistics"""
        total = self.cache_hits + self.cache_misses
        hit_rate = (self.cache_hits / total * 100) if total > 0 else 0
        
        return {
            'cache_size': len(self.shader_cache),
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'hit_rate': hit_rate
        }
    
    def clear_cache(self):
        """Clear shader cache"""
        self.shader_cache.clear()
        self.cache_hits = 0
        self.cache_misses = 0
        print("[GPUProcessor] 🧹 Shader cache cleared")
        
    def release(self):
        """Release GPU resources"""
        self.ctx.release()
