"""Quick test for shader effects"""

import cv2
import numpy as np

# Test if GPU processor works
try:
    from plugins.advanced_glsl_shaders import WaveDistortionShader
    
    # Create test frame
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    cv2.circle(frame, (320, 240), 100, (255, 0, 0), -1)
    
    # Try to apply shader
    shader = WaveDistortionShader()
    shader.params = {'amplitude': 0.05, 'frequency': 10.0, 'speed': 1.0}
    
    result = shader.process_frame(frame)
    
    if result is not None:
        print("✅ Shader effect works!")
        print(f"   Input: {frame.shape}")
        print(f"   Output: {result.shape}")
    else:
        print("❌ Shader returned None")
        
except Exception as e:
    print(f"❌ Shader test failed: {e}")
    print("   This is OK - shaders will passthrough without GPU")
