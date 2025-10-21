"""
Comprehensive Shader Test Suite
Tests all GLSL shaders for compilation and functionality
"""

import cv2
import numpy as np
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from plugins.glsl_shaders import (
    ChromaticAberrationShader,
    PixelateShader,
    KaleidoscopeShader,
    DatamoshShader,
    MirrorShader,
    TunnelShader
)

from plugins.advanced_glsl_shaders import (
    WaveDistortionShader,
    SwirlShader,
    RGBSplitShader,
    GlitchBlocksShader,
    HueSaturationShader,
    ColorInvertShader,
    VignetteShader,
    EdgeDetectShader,
    PosterizeShader,
    OilPaintShader
)

def create_test_frame():
    """Create a colorful test pattern"""
    frame = np.zeros((480, 640, 3), dtype=np.uint8)
    # Gradient background
    for y in range(480):
        frame[y, :] = [int(255 * y / 480), 128, int(255 * (1 - y / 480))]
    
    # Color squares
    cv2.rectangle(frame, (100, 100), (200, 200), (255, 0, 0), -1)  # Blue
    cv2.rectangle(frame, (250, 100), (350, 200), (0, 255, 0), -1)  # Green
    cv2.rectangle(frame, (400, 100), (500, 200), (0, 0, 255), -1)  # Red
    cv2.rectangle(frame, (175, 250), (275, 350), (255, 255, 0), -1)  # Cyan
    cv2.rectangle(frame, (325, 250), (425, 350), (255, 0, 255), -1)  # Magenta
    
    return frame

def test_shader(shader_class, shader_name, params=None):
    """Test a single shader"""
    try:
        # Create shader instance
        shader = shader_class()
        
        # Create test frame
        frame = create_test_frame()
        
        # Process frame (shaders use process_frame, not apply)
        result = shader.process_frame(frame, frame_index=0)
        
        # Validate output
        if result is None:
            return False, "Returned None"
        
        if not isinstance(result, np.ndarray):
            return False, f"Wrong type: {type(result)}"
        
        if result.shape != frame.shape:
            return False, f"Shape mismatch: {result.shape} != {frame.shape}"
        
        if result.dtype != np.uint8:
            return False, f"Wrong dtype: {result.dtype}"
        
        # Check if result is different from input (shader actually did something)
        if np.array_equal(result, frame):
            return False, "No change (shader didn't process)"
        
        return True, "OK"
        
    except Exception as e:
        return False, f"Exception: {str(e)[:50]}"

def main():
    print("\n" + "="*60)
    print("         SHADER FUNCTIONALITY TEST SUITE")
    print("="*60)
    
    # Define all shaders to test
    shaders = [
        # Basic GLSL Shaders
        ("ChromaticAberration", ChromaticAberrationShader, {"intensity": 0.02}),
        ("Pixelate", PixelateShader, {"pixel_size": 10}),
        ("Kaleidoscope", KaleidoscopeShader, {"segments": 8}),
        ("Datamosh", DatamoshShader, {"intensity": 0.3}),
        ("Mirror", MirrorShader, {"mode": "horizontal"}),
        ("Tunnel", TunnelShader, {"zoom": 1.5}),
        
        # Advanced GLSL Shaders
        ("WaveDistortion", WaveDistortionShader, {"amplitude": 10, "frequency": 2}),
        ("Swirl", SwirlShader, {"angle": 2.0, "radius": 200}),
        ("RGBSplit", RGBSplitShader, {"offset": 10}),
        ("GlitchBlocks", GlitchBlocksShader, {"intensity": 0.5}),
        ("HueSaturation", HueSaturationShader, {"hue_shift": 0.5, "saturation": 1.5}),
        ("ColorInvert", ColorInvertShader, None),
        ("Vignette", VignetteShader, {"strength": 0.5, "radius": 0.8}),
        ("EdgeDetect", EdgeDetectShader, {"threshold": 100}),
        ("Posterize", PosterizeShader, {"levels": 4}),
        ("OilPaint", OilPaintShader, {"radius": 5, "levels": 8})
    ]
    
    results = []
    passed = 0
    failed = 0
    
    print("\n🧪 Testing Shaders...\n")
    
    for name, shader_class, params in shaders:
        success, message = test_shader(shader_class, name, params)
        results.append((name, success, message))
        
        if success:
            print(f"  ✅ {name:25s} - {message}")
            passed += 1
        else:
            print(f"  ❌ {name:25s} - {message}")
            failed += 1
    
    # Summary
    print("\n" + "="*60)
    print("                    RESULTS")
    print("="*60)
    print(f"\n  ✅ Passed: {passed}/{len(shaders)}")
    print(f"  ❌ Failed: {failed}/{len(shaders)}")
    print(f"  📊 Success Rate: {100 * passed / len(shaders):.1f}%")
    
    if failed > 0:
        print("\n⚠️  FAILED SHADERS:")
        for name, success, message in results:
            if not success:
                print(f"     - {name}: {message}")
    
    print("\n" + "="*60)
    
    if passed == len(shaders):
        print("  🎉 ALL SHADERS WORKING!")
        return 0
    else:
        print(f"  ⚠️  {failed} shader(s) need fixing")
        return 1

if __name__ == "__main__":
    exit(main())
