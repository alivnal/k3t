"""
GPU-Accelerated Effects using GPUEffectBase
Collection of compute shader effects optimized for real-time performance
"""

import numpy as np
import cv2
from video.gpu_effect_base import GPUEffectBase


class GPUVoronoiEffect(GPUEffectBase):
    """GPU-accelerated Voronoi diagram effect"""

    # Parameter metadata for UI binding
    parameters = {
        'scale': {'type': 'float', 'min': 1.0, 'max': 50.0, 'default': 10.0},
        'phase': {'type': 'float', 'min': 0.0, 'max': 6.2831, 'default': 0.0},
        'intensity': {'type': 'float', 'min': 0.0, 'max': 1.0, 'default': 1.0},
    }
    
    def get_default_shader(self) -> str:
        return """
        #version 430
        
        layout(local_size_x = 16, local_size_y = 16) in;
        
        layout(rgba8, binding = 0) uniform image2D outputImage;
        layout(rgba8, binding = 1) uniform image2D inputImage;
        
        uniform vec2 resolution;
        uniform float scale;
        uniform float phase;
        uniform float intensity;
        
        float mod289(float x){return x - floor(x * (1.0 / 289.0)) * 289.0;}
        vec2 mod289(vec2 x){return x - floor(x * (1.0 / 289.0)) * 289.0;}
        
        vec2 hash22(vec2 p) {
            p = mod289(p);
            float h = mod289(dot(p, vec2(127.1, 311.7)));
            return fract(sin(vec2(h, h + 0.1)) * 43758.5453);
        }
        
        void main() {
            ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
            
            if(pos.x >= int(resolution.x) || pos.y >= int(resolution.y)) {
                return;
            }
            
            vec2 uv = vec2(pos) / resolution;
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
            
            // Get original color
            vec4 original = imageLoad(inputImage, pos);
            
            // Create Voronoi pattern
            vec3 voronoi = vec3(0.0);
            voronoi = mix(vec3(1.0, 1.0, 0.0), vec3(0.0), smoothstep(0.04, 0.07, md));
            
            // Blend with original
            vec3 result = mix(original.rgb, voronoi, intensity);
            
            imageStore(outputImage, pos, vec4(result, 1.0));
        }
        """
    
    def process_cpu(self, frame: np.ndarray, **params) -> np.ndarray:
        """CPU fallback - simple edge detection"""
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 100, 200)
        return cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR)


class GPUBlurEffect(GPUEffectBase):
    """GPU-accelerated Gaussian blur"""
    
    def get_default_shader(self) -> str:
        return """
        #version 430
        
        layout(local_size_x = 16, local_size_y = 16) in;
        
        layout(rgba8, binding = 0) uniform image2D outputImage;
        layout(rgba8, binding = 1) uniform image2D inputImage;
        
        uniform vec2 resolution;
        uniform float radius;
        
        void main() {
            ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
            
            if(pos.x >= int(resolution.x) || pos.y >= int(resolution.y)) {
                return;
            }
            
            int r = int(radius);
            vec4 sum = vec4(0.0);
            float count = 0.0;
            
            // Simple box blur
            for(int y = -r; y <= r; y++) {
                for(int x = -r; x <= r; x++) {
                    ivec2 samplePos = pos + ivec2(x, y);
                    if(samplePos.x >= 0 && samplePos.x < int(resolution.x) &&
                       samplePos.y >= 0 && samplePos.y < int(resolution.y)) {
                        sum += imageLoad(inputImage, samplePos);
                        count += 1.0;
                    }
                }
            }
            
            imageStore(outputImage, pos, sum / count);
        }
        """
    
    def process_cpu(self, frame: np.ndarray, **params) -> np.ndarray:
        radius = int(params.get('radius', 5))
        kernel_size = radius * 2 + 1
        return cv2.GaussianBlur(frame, (kernel_size, kernel_size), 0)


class GPUEdgeDetectEffect(GPUEffectBase):
    """GPU-accelerated Sobel edge detection"""
    
    def get_default_shader(self) -> str:
        return """
        #version 430
        
        layout(local_size_x = 16, local_size_y = 16) in;
        
        layout(rgba8, binding = 0) uniform image2D outputImage;
        layout(rgba8, binding = 1) uniform image2D inputImage;
        
        uniform vec2 resolution;
        uniform float intensity;
        
        float luminance(vec3 color) {
            return dot(color, vec3(0.299, 0.587, 0.114));
        }
        
        void main() {
            ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
            
            if(pos.x >= int(resolution.x) || pos.y >= int(resolution.y)) {
                return;
            }
            
            // Sobel kernels
            float gx = 0.0;
            float gy = 0.0;
            
            for(int y = -1; y <= 1; y++) {
                for(int x = -1; x <= 1; x++) {
                    ivec2 samplePos = pos + ivec2(x, y);
                    if(samplePos.x >= 0 && samplePos.x < int(resolution.x) &&
                       samplePos.y >= 0 && samplePos.y < int(resolution.y)) {
                        vec4 texSample = imageLoad(inputImage, samplePos);
                        float lum = luminance(texSample.rgb);
                        
                        // Sobel X
                        float kx = float(x);
                        if(y == -1) kx *= 1.0;
                        else if(y == 1) kx *= 1.0;
                        else kx *= 2.0;
                        gx += lum * kx;
                        
                        // Sobel Y
                        float ky = float(y);
                        if(x == -1) ky *= 1.0;
                        else if(x == 1) ky *= 1.0;
                        else ky *= 2.0;
                        gy += lum * ky;
                    }
                }
            }
            
            float magnitude = sqrt(gx * gx + gy * gy) * intensity;
            vec3 edges = vec3(magnitude);
            
            imageStore(outputImage, pos, vec4(edges, 1.0));
        }
        """
    
    def process_cpu(self, frame: np.ndarray, **params) -> np.ndarray:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        sobelx = cv2.Sobel(gray, cv2.CV_64F, 1, 0, ksize=3)
        sobely = cv2.Sobel(gray, cv2.CV_64F, 0, 1, ksize=3)
        magnitude = np.sqrt(sobelx**2 + sobely**2)
        magnitude = np.clip(magnitude, 0, 255).astype(np.uint8)
        return cv2.cvtColor(magnitude, cv2.COLOR_GRAY2BGR)


class GPUPixelateEffect(GPUEffectBase):
    """GPU-accelerated pixelation effect"""
    
    def get_default_shader(self) -> str:
        return """
        #version 430
        
        layout(local_size_x = 16, local_size_y = 16) in;
        
        layout(rgba8, binding = 0) uniform image2D outputImage;
        layout(rgba8, binding = 1) uniform image2D inputImage;
        
        uniform vec2 resolution;
        uniform float blockSize;
        
        void main() {
            ivec2 pos = ivec2(gl_GlobalInvocationID.xy);
            
            if(pos.x >= int(resolution.x) || pos.y >= int(resolution.y)) {
                return;
            }
            
            // Calculate block center
            ivec2 blockPos = ivec2(
                int(float(pos.x) / blockSize) * int(blockSize) + int(blockSize * 0.5),
                int(float(pos.y) / blockSize) * int(blockSize) + int(blockSize * 0.5)
            );
            
            // Clamp to image bounds
            blockPos = clamp(blockPos, ivec2(0), ivec2(resolution) - 1);
            
            // Sample center of block
            vec4 color = imageLoad(inputImage, blockPos);
            
            imageStore(outputImage, pos, color);
        }
        """
    
    def process_cpu(self, frame: np.ndarray, **params) -> np.ndarray:
        block_size = int(params.get('blockSize', 10))
        h, w = frame.shape[:2]
        small_h, small_w = h // block_size, w // block_size
        small = cv2.resize(frame, (small_w, small_h), interpolation=cv2.INTER_NEAREST)
        return cv2.resize(small, (w, h), interpolation=cv2.INTER_NEAREST)
