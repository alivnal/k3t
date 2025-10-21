"""
Test Auto-Optimization System
Tests automatic shader chain merging
"""

import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import QApplication
from video.auto_optimizer import AutoOptimizingGPUProcessor


# Sample shader definitions
SHADER_1_WAVE = """
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    
    // Wave distortion
    float wave = sin(uv.y * 20.0 + iTime) * 0.02;
    uv.x += wave;
    
    vec4 color = texture(iChannel0, uv);
    fragColor = color;
}
"""

SHADER_2_PIXELATE = """
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    
    // Pixelate effect
    float pixelSize = 8.0;
    vec2 pixel = floor(uv * iResolution.xy / pixelSize) * pixelSize;
    vec2 pixelUV = pixel / iResolution.xy;
    
    vec4 color = texture(iChannel0, pixelUV);
    fragColor = color;
}
"""

SHADER_3_GLOW = """
void mainImage(out vec4 fragColor, in vec2 fragCoord) {
    vec2 uv = fragCoord / iResolution.xy;
    
    // Glow effect
    vec4 color = texture(iChannel0, uv);
    float brightness = (color.r + color.g + color.b) / 3.0;
    
    if (brightness > 0.7) {
        color.rgb *= 1.3;
    }
    
    fragColor = color;
}
"""


def create_test_frame(width, height, frame_num):
    """Create test pattern frame"""
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    
    # Moving gradient
    for y in range(height):
        for x in range(width):
            r = int((x / width) * 255)
            g = int((y / height) * 255)
            b = int(((x + frame_num) % width) / width * 255)
            frame[y, x] = [b, g, r]
    
    return frame


def test_auto_optimization():
    """Test automatic shader chain optimization"""
    
    print("\n" + "="*60)
    print("🔥 TESTING AUTO-OPTIMIZATION SYSTEM")
    print("="*60 + "\n")
    
    # Initialize
    width, height = 1920, 1080
    processor = AutoOptimizingGPUProcessor(width, height)
    
    # Define shader chain
    shader_chain = [
        {'code': SHADER_1_WAVE, 'params': {}},
        {'code': SHADER_2_PIXELATE, 'params': {}},
        {'code': SHADER_3_GLOW, 'params': {}}
    ]
    
    print(f"Testing 3-shader chain:")
    print("  1. Wave Distortion")
    print("  2. Pixelate")
    print("  3. Glow Enhancement")
    print()
    
    # Test frames
    num_frames = 10
    
    print("Processing frames...\n")
    
    for i in range(num_frames):
        # Create test frame
        frame = create_test_frame(width, height, i * 10)
        
        # Process through chain
        result = processor.process_chain(frame, shader_chain)
        
        print(f"Frame {i+1}/{num_frames} processed - Shape: {result.shape}")
    
    # Print statistics
    processor.print_stats()
    
    # Show results
    print("Results:")
    stats = processor.get_optimization_stats()
    
    if stats['successful_merges'] > 0:
        print("✅ AUTO-OPTIMIZATION WORKING!")
        print(f"   - {stats['cached_chains']} shader chains merged")
        print(f"   - Average {stats['avg_speedup']:.1f}x speedup expected")
        print(f"   - {stats['success_rate']:.0f}% success rate")
    else:
        print("❌ No optimizations applied")
    
    print("\n" + "="*60 + "\n")


if __name__ == '__main__':
    # Qt application required for some components
    app = QApplication(sys.argv)
    
    try:
        test_auto_optimization()
    except Exception as e:
        print(f"❌ Test failed: {e}")
        import traceback
        traceback.print_exc()
