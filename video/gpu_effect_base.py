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
    
    def __init__(self, shader_code: str = None, shared_texture: Optional[moderngl.Texture] = None, scale_factor: float = 1.0):
        """
        Initialize GPU effect
        
        Args:
            shader_code: GLSL compute shader source (optional)
            shared_texture: Shared texture from previous effect in chain (optional)
            scale_factor: Resolution scaling factor (0.5 = half resolution, faster)
        """
        self.ctx: Optional[moderngl.Context] = None
        self.program: Optional[moderngl.ComputeShader] = None
        self.input_texture: Optional[moderngl.Texture] = None
        self.output_texture: Optional[moderngl.Texture] = None
        self.shared_texture = shared_texture  # For chain optimization
        self.scale_factor = scale_factor  # Performance scaling
        self.initialized = False
        self.last_size = (0, 0)
        self.shader_code = shader_code or self.get_default_shader()
        self.gpu_available = True
        
        # Parameter storage for UI/adapter to write uniforms
        self.params: Dict[str, Any] = {}
        
        # Performance stats
        self.gpu_frames = 0
        self.cpu_frames = 0
        
        # Optimization: Cache RGBA conversion buffer
        self.rgba_buffer: Optional[np.ndarray] = None
        self.rgba_buffer_size = (0, 0)
        
        # Track last uniform values to avoid redundant GPU updates
        self.last_uniforms: Dict[str, Any] = {}
        
        # Performance tracking (detailed)
        self.frame_times = []
        self.last_fps_print = 0
    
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
        """Ensure textures exist with correct size (optimized for reuse)"""
        # No scaling here - scaling is handled in _process_gpu
        
        if self.input_texture is None or self.last_size != (width, height):
            if self.input_texture and self.input_texture != self.shared_texture:
                self.input_texture.release()
            if self.output_texture:
                self.output_texture.release()
            
            # Use shared texture if available (chain optimization)
            if self.shared_texture:
                # Check if shared texture size matches current needs
                shared_size = self.shared_texture.size
                if shared_size == (width, height):
                    self.input_texture = self.shared_texture
                    print(f"[{self.__class__.__name__}] 🔗 Using shared texture from chain")
                else:
                    print(f"[{self.__class__.__name__}] ⚠️ Shared texture size mismatch: {shared_size} vs {(width, height)}")
                    # Create new texture instead of using mismatched shared one
                    self.input_texture = self.ctx.texture((width, height), 4, dtype='f1')
            else:
                # Input texture (RGBA8) - optimized for fast write
                self.input_texture = self.ctx.texture((width, height), 4, dtype='f1')
            
            # Output texture (RGBA8, writable) - optimized for compute write
            self.output_texture = self.ctx.texture((width, height), 4, dtype='f1')
            self.output_texture.bind_to_image(0, read=False, write=True)
            
            self.last_size = (width, height)
            print(f"[{self.__class__.__name__}] 🔄 Textures allocated: {width}x{height} (scale: {self.scale_factor:.1f}x)")
    
    def set_uniform(self, name: str, value: Any, force: bool = False):
        """
        Safely set shader uniform (optimized to skip unchanged values)
        
        Args:
            name: Uniform name
            value: Uniform value
            force: Force update even if value unchanged
        """
        try:
            # Skip if value unchanged (major FPS boost!)
            if not force and name in self.last_uniforms and self.last_uniforms[name] == value:
                return
            
            if name in self.program._members:
                self.program[name].value = value
                self.last_uniforms[name] = value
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
        
        # Merge stored params (from UI) with call-time params (call-time wins)
        merged = {**getattr(self, 'params', {}), **params}
        
        # Try GPU first
        if self.gpu_available:
            try:
                result = self._process_gpu(frame, **merged)
                self.gpu_frames += 1
                return result
            except Exception as e:
                print(f"[{self.__class__.__name__}] ⚠️ GPU processing failed: {e}")
                print(f"[{self.__class__.__name__}] → Falling back to CPU")
                self.gpu_available = False
        
        # CPU fallback
        self.cpu_frames += 1
        return self.process_cpu(frame, **merged)

    # Compatibility for node system expecting process_frame
    def process_frame(self, frame: np.ndarray) -> np.ndarray:
        return self.process(frame)
    
    def _process_gpu(self, frame: np.ndarray, **params) -> np.ndarray:
        """
        Internal GPU processing with chain optimization and scaling
        
        Args:
            frame: Input BGR image
            **params: Shader parameters
            
        Returns:
            Processed BGR image
        """
        import time
        start_time = time.perf_counter()
        
        # Lazy init
        if not self.initialized:
            self._init_gl()
            
        if not self.initialized:
            raise RuntimeError("GPU not initialized")
        
        height, width = frame.shape[:2]
        
        # Apply resolution scaling for performance
        if self.scale_factor < 1.0:
            scaled_width = max(1, int(width * self.scale_factor))
            scaled_height = max(1, int(height * self.scale_factor))
            frame = cv2.resize(frame, (scaled_width, scaled_height), interpolation=cv2.INTER_LINEAR)
            height, width = scaled_height, scaled_width
        
        # Ensure textures
        self._ensure_textures(width, height)
        
        # Convert BGR to RGBA (with buffer reuse for zero-copy optimization)
        if frame.shape[2] == 3:
            # Reuse RGBA buffer if same size (avoid allocation)
            if self.rgba_buffer is None or self.rgba_buffer_size != (height, width):
                self.rgba_buffer = np.empty((height, width, 4), dtype=np.uint8)
                self.rgba_buffer_size = (height, width)
            
            # Fast in-place conversion
            cv2.cvtColor(frame, cv2.COLOR_BGR2RGBA, dst=self.rgba_buffer)
            rgba = self.rgba_buffer
        else:
            rgba = frame
        
        # Upload to GPU (direct buffer write, no extra copy)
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
        result = cv2.cvtColor(img, cv2.COLOR_RGBA2BGR)
        
        # Upscale back to original resolution if scaled down
        if self.scale_factor < 1.0:
            original_height, original_width = frame.shape[:2]
            result = cv2.resize(result, (original_width, original_height), interpolation=cv2.INTER_LINEAR)
        
        # Track performance (every 60 frames = ~1 second)
        elapsed = time.perf_counter() - start_time
        self.frame_times.append(elapsed)
        if len(self.frame_times) > 60:
            self.frame_times.pop(0)
        
        # Print FPS every 60 frames
        if self.gpu_frames > 0 and self.gpu_frames % 60 == 0:
            avg_time = sum(self.frame_times) / len(self.frame_times)
            fps = 1.0 / avg_time if avg_time > 0 else 0
            print(f"[{self.__class__.__name__}] 📊 GPU Performance: {fps:.1f} FPS ({avg_time*1000:.2f} ms/frame)")
        
        return result
    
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
