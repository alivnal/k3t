"""
Quick test: Do effects actually work?
"""
import cv2
import numpy as np

print("Testing effect processing...")

# Create test frame
frame = np.zeros((480, 640, 3), dtype=np.uint8)
cv2.circle(frame, (320, 240), 100, (0, 255, 0), -1)
cv2.rectangle(frame, (100, 100), (200, 200), (255, 0, 0), -1)

print(f"✅ Test frame created: {frame.shape}")

# Test 1: Import shader effect directly
try:
    from plugins.advanced_glsl_shaders import WaveDistortionShader
    print("✅ WaveDistortionShader imported")
    
    # Create shader
    wave_shader = WaveDistortionShader()
    print(f"✅ Shader created")
    
    # Test process
    result = wave_shader.process_frame(frame)
    
    if result is not None:
        print(f"✅ Process returned result: {result.shape}")
        
        # Check if result is different from input
        diff = np.abs(result.astype(float) - frame.astype(float)).sum()
        if diff > 0:
            print(f"✅✅ Effect WORKING! Output different from input! (diff: {diff})")
        else:
            print("⚠️ Output same as input - effect not applied")
    else:
        print("❌ Process returned None")
        
except Exception as e:
    print(f"❌ Error: {e}")
    import traceback
    traceback.print_exc()

print("\nTest complete!")
