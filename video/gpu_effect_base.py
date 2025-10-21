"""
GPU-Accelerated Effect Base Class
Unified GPU compute shader infrastructure for all effects
"""

import moderngl
import numpy as np
import cv2
from typing import Optional, Dict, Any
from abc import ABC, abstractmethod


class GPUEffectBase(ABC):
    """
    Base class for GPU-accelerated effects using compute shaders
    
    Features:
    - Automatic GPU context management
    - Texture upload/download pipeline
    - Compute shader compilation and caching
    - CPU fallback on GPU failure
    - Performance monitoring
    """
    
    def __init__(self, shader_code: str = None):
        """
        Initialize GPU effect
        
        Args:
            shader_code: GLSL compute shader source (optional)
        """
        self.ctx: Optional[moderngl.Context] = None
        self.program: Optional[moderngl.ComputeShader] = None
        self.input_texture: Optional[moderngl.Texture] = None
        self.output_texture: Optional[moderngl.Texture] = None
        self.initialized = False
        self.last_size = (0, 0)
        self.shader_code = shader_code or self.get_default_shader()
        self.gpu_available = True
        
        # Performance stats
        self.gpu_frames = 0
        self.cpu_frames = 0
    
    @abstractmethod
    def get_default_shader(self) -> str:
        """
        Return default GLSL compute shader code
        Must be implemented by subclass
        """
        pass
    
    @abstractmethod
    def process_cpu(self, frame: np.ndarray, **params) -> np.ndarray:
        """
        CPU fallback processing
        Must be implemented by subclass
        """
        pass
    
    def _init_gl(self):
        """Initialize OpenGL context (lazy)"""
        if self.initialized:
            return
            
        try:
            # Create standalone context
            self.ctx = moderngl.create_standalone_context()
            
            # Compile compute shader
            self.program = self.ctx.compute_shader(self.shader_code)
            
            self.initialized = True
            self.gpu_available = True
            print(f"[{self.__class__.__name__}] ✅ GPU context initialized")
            
        except Exception as e:
            print(f"[{self.__class__.__name__}] ⚠️ GPU init failed: {e}")
            print(f"[{self.__class__.__name__}] → Falling back to CPU")
            self.initialized = False
            self.gpu_available = False
    
    def _ensure_textures(self, width: int, height: int):
        """Ensure textures exist with correct size"""
        if self.input_texture is None or self.last_size != (width, height):
            if self.input_texture:
                self.input_texture.release()
            if self.output_texture:
                self.output_texture.release()
            
            # Input texture (RGBA8)
            self.input_texture = self.ctx.texture((width, height), 4, dtype='f1')
            
            # Output texture (RGBA8, writable)
            self.output_texture = self.ctx.texture((width, height), 4, dtype='f1')
            self.output_texture.bind_to_image(0, read=False, write=True)
            
            self.last_size = (width, height)
    
    def set_uniform(self, name: str, value: Any):
        """
        Safely set shader uniform
        
        Args:
            name: Uniform name
            value: Uniform value
        """
        try:
            if name in self.program._members:
                self.program[name].value = value
        except Exception as e:
            print(f"[{self.__class__.__name__}] ⚠️ Uniform '{name}' error: {e}")
    
    def set_uniforms(self, uniforms: Dict[str, Any]):
        """
        Set multiple uniforms at once
        
        Args:
            uniforms: Dictionary of uniform name -> value
        """
        for name, value in uniforms.items():
            self.set_uniform(name, value)
    
    def process(self, frame: np.ndarray, **params) -> np.ndarray:
        """
        Process frame with GPU or CPU fallback
        
        Args:
            frame: Input BGR image (height, width, 3)
            **params: Effect parameters passed to shader
            
        Returns:
            np.ndarray: Processed BGR image
        """
        if frame is None or frame.size == 0:
            return frame
        
        # Try GPU first
        if self.gpu_available:
            try:
                result = self._process_gpu(frame, **params)
                self.gpu_frames += 1
                return result
            except Exception as e:
                print(f"[{self.__class__.__name__}] ⚠️ GPU processing failed: {e}")
                print(f"[{self.__class__.__name__}] → Falling back to CPU")
                self.gpu_available = False
        
        # CPU fallback
        self.cpu_frames += 1
        return self.process_cpu(frame, **params)
    
    def _process_gpu(self, frame: np.ndarray, **params) -> np.ndarray:
        """
        Internal GPU processing
        
        Args:
            frame: Input BGR image
            **params: Shader parameters
            
        Returns:
            Processed BGR image
        """
        # Lazy init
        if not self.initialized:
            self._init_gl()
            
        if not self.initialized:
            raise RuntimeError("GPU not initialized")
        
        height, width = frame.shape[:2]
        
        # Ensure textures
        self._ensure_textures(width, height)
        
        # Convert BGR to RGBA
        if frame.shape[2] == 3:
            rgba = cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA)
        else:
            rgba = frame.copy()
        
        # Upload to GPU
        self.input_texture.write(rgba.tobytes())
        
        # Bind textures
        self.input_texture.bind_to_image(1, read=True, write=False)
        self.output_texture.bind_to_image(0, read=False, write=True)
        
        # Set uniforms
        self.set_uniform('resolution', (width, height))
        self.set_uniforms(params)
        
        # Dispatch compute shader
        group_x = (width + 15) // 16
        group_y = (height + 15) // 16
        self.program.run(group_x, group_y)
        
        # Read back result
        data = self.output_texture.read()
        img = np.frombuffer(data, dtype=np.uint8).reshape(height, width, 4)
        
        # Convert RGBA to BGR
        return cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
    
    def get_stats(self) -> Dict[str, int]:
        """Get processing statistics"""
        total = self.gpu_frames + self.cpu_frames
        return {
            'gpu_frames': self.gpu_frames,
            'cpu_frames': self.cpu_frames,
            'total_frames': total,
            'gpu_percentage': (self.gpu_frames / total * 100) if total > 0 else 0
        }
    
    def release(self):
        """Release GPU resources"""
        if self.input_texture:
            self.input_texture.release()
        if self.output_texture:
            self.output_texture.release()
        if self.ctx:
            self.ctx.release()
        self.initialized = False
        self.gpu_available = False


class GPUPassthroughEffect(GPUEffectBase):
    """Simple passthrough effect for testing GPU pipeline"""
    
    def get_default_shader(self) -> str:
        return """
        #version 430
        
        layout(local_size_x = 16, local_size_y = 16) in;
        
        layout(rgba8, binding = 0) uniform image2D outputImage;
        layout(rgba8, binding = 1) uniform image2D inputImage;
        
        uniform vec2 resolution;
        
        void main() {
            ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
            
            if(pos.x >= int(resolution.x) || pos.y >= int(resolution.y)) {
                return;
            }
            
            vec4 color = imageLoad(inputImage, pos);
            imageStore(outputImage, pos, color);
        }
        """
    
    def process_cpu(self, frame: np.ndarray, **params) -> np.ndarray:
        return frame.copy()
