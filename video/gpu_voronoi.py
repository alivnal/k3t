"""
GPU-Accelerated Voronoi using ModernGL Compute Shader
Based on Tixl's VoronoiCells.hlsl shader
"""

import moderngl
import numpy as np
from typing import Optional, Tuple
import cv2


class GPUVoronoi:
    """GPU-accelerated Voronoi using compute shaders"""
    
    # Compute shader code (simplified Voronoi)
    COMPUTE_SHADER = """
    #version 430
    
    layout(local_size_x = 16, local_size_y = 16) in;
    
    layout(rgba8, binding = 0) uniform image2D outputImage;
    
    uniform vec2 resolution;
    uniform float scale;
    uniform float phase;
    
    float mod289(float x){return x - floor(x * (1.0 / 289.0)) * 289.0;}
    vec2 mod289(vec2 x){return x - floor(x * (1.0 / 289.0)) * 289.0;}
    
    vec2 hash22(vec2 p) {
        p = mod289(p);
        float h = mod289(dot(p, vec2(127.1, 311.7)));
        return fract(sin(vec2(h, h + 0.1)) * 43758.5453);
    }
    
    void main() {
        ivec2 pixelCoords = ivec2(gl_GlobalInvocationID.xy);
        
        if(pixelCoords.x >= int(resolution.x) || pixelCoords.y >= int(resolution.y)) {
            return;
        }
        
        vec2 uv = vec2(pixelCoords) / resolution;
        float aspectRatio = resolution.x / resolution.y;
        uv.x *= aspectRatio;
        
        vec2 p = uv * scale;
        vec2 n = floor(p);
        vec2 f = fract(p);
        
        // Find closest cell
        float md = 8.0;
        vec2 mr;
        
        for(int j = -1; j <= 1; j++) {
            for(int i = -1; i <= 1; i++) {
                vec2 g = vec2(float(i), float(j));
                vec2 o = hash22(n + g);
                o = 0.5 + 0.5 * sin(phase + 6.2831 * o);
                
                vec2 r = g + o - f;
                float d = dot(r, r);
                
                if(d < md) {
                    md = d;
                    mr = r;
                }
            }
        }
        
        // Calculate border distance
        md = 8.0;
        for(int j = -1; j <= 1; j++) {
            for(int i = -1; i <= 1; i++) {
                vec2 g = vec2(float(i), float(j));
                vec2 o = hash22(n + g);
                o = 0.5 + 0.5 * sin(phase + 6.2831 * o);
                
                vec2 r = g + o - f;
                
                if(dot(mr - r, mr - r) > 0.00001) {
                    md = min(md, dot(0.5 * (mr + r), normalize(r - mr)));
                }
            }
        }
        
        // Color based on distance
        vec3 col = vec3(0.0);
        col = mix(vec3(1.0, 1.0, 0.0), vec3(0.0), smoothstep(0.04, 0.07, md));
        
        imageStore(outputImage, pixelCoords, vec4(col, 1.0));
    }
    """
    
    def __init__(self):
        """Initialize GPU context and shader"""
        self.ctx: Optional[moderngl.Context] = None
        self.program: Optional[moderngl.ComputeShader] = None
        self.texture: Optional[moderngl.Texture] = None
        self.initialized = False
        self.last_size = (0, 0)
        
    def _init_gl(self):
        """Initialize OpenGL context (lazy)"""
        if self.initialized:
            return
            
        try:
            # Create standalone context
            self.ctx = moderngl.create_standalone_context()
            
            # Compile compute shader
            self.program = self.ctx.compute_shader(self.COMPUTE_SHADER)
            
            self.initialized = True
            print("[GPUVoronoi] ✅ GPU context initialized")
            
        except Exception as e:
            print(f"[GPUVoronoi] ❌ GPU initialization failed: {e}")
            self.initialized = False
    
    def _ensure_texture(self, width: int, height: int):
        """Ensure texture exists with correct size"""
        if self.texture is None or self.last_size != (width, height):
            if self.texture:
                self.texture.release()
            
            self.texture = self.ctx.texture((width, height), 4, dtype='f1')
            self.texture.bind_to_image(0, read=False, write=True)
            self.last_size = (width, height)
    
    def process(self, width: int, height: int, 
                scale: float = 10.0, 
                phase: float = 0.0) -> np.ndarray:
        """
        Process Voronoi on GPU
        
        Args:
            width, height: Output dimensions
            scale: Voronoi scale
            phase: Animation phase
            
        Returns:
            np.ndarray: RGB image (height, width, 3)
        """
        # Lazy init
        if not self.initialized:
            self._init_gl()
            
        if not self.initialized:
            # Fallback to black frame
            return np.zeros((height, width, 3), dtype=np.uint8)
        
        try:
            # Ensure texture
            self._ensure_texture(width, height)
            
            # Set uniforms
            self.program['resolution'].value = (width, height)
            self.program['scale'].value = scale
            self.program['phase'].value = phase
            
            # Dispatch compute shader
            group_x = (width + 15) // 16
            group_y = (height + 15) // 16
            self.program.run(group_x, group_y)
            
            # Read back result
            data = self.texture.read()
            img = np.frombuffer(data, dtype=np.uint8).reshape(height, width, 4)
            
            # Convert RGBA to BGR for OpenCV
            return cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
            
        except Exception as e:
            print(f"[GPUVoronoi] ❌ Processing error: {e}")
            import traceback
            traceback.print_exc()
            return np.zeros((height, width, 3), dtype=np.uint8)
    
    def release(self):
        """Release GPU resources"""
        if self.texture:
            self.texture.release()
        if self.ctx:
            self.ctx.release()
        self.initialized = False


# Global singleton instance
_gpu_voronoi: Optional[GPUVoronoi] = None


def get_gpu_voronoi() -> GPUVoronoi:
    """Get global GPU Voronoi instance"""
    global _gpu_voronoi
    if _gpu_voronoi is None:
        _gpu_voronoi = GPUVoronoi()
    return _gpu_voronoi
