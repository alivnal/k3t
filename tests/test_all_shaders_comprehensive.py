"""
Comprehensive Shader Testing - Tests ALL shaders individually with DRAMATIC parameters
This ensures each shader works BEFORE integrating into GUI
"""

import sys
import numpy as np
import cv2
from pathlib import Path

# Add paths
sys.path.insert(0, str(Path(__file__).parent))

print("=" * 80)
print("🔬 COMPREHENSIVE SHADER TEST SUITE")
print("=" * 80)
print()

# Create test frame (colorful pattern for better visibility)
print("📸 Creating test frame (1080x1920 colorful gradient)...")
test_frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
for y in range(1080):
    for x in range(1920):
        test_frame[y, x] = [
            int((x / 1920) * 255),  # Red gradient
            int((y / 1080) * 255),  # Green gradient
            128  # Blue constant
        ]

print(f"   ✅ Test frame created: {test_frame.shape}\n")

# Import all shaders
try:
    from plugins.advanced_glsl_shaders import (
        WaveDistortionShader,
        SwirlShader,
        RGBSplitShader,
        GlitchBlocksShader,
        HueSaturationShader,
        EdgeDetectShader,
        VignetteShader,
        ColorInvertShader,
        PosterizeShader
    )
    print("✅ All shader classes imported successfully\n")
except Exception as e:
    print(f"❌ CRITICAL: Failed to import shaders: {e}\n")
    sys.exit(1)

# Define tests with DRAMATIC parameters (very visible effects)
shader_tests = [
    {
        'name': 'Wave Distortion',
        'class': WaveDistortionShader,
        'params': {'amplitude': 0.30, 'frequency': 10.0, 'speed': 2.0},  # 30% distortion!
        'min_diff': 500000  # Expect significant change
    },
    {
        'name': 'Swirl',
        'class': SwirlShader,
        'params': {'strength': 3.0, 'radius': 0.5},  # Strong swirl
        'min_diff': 800000
    },
    {
        'name': 'RGB Split',
        'class': RGBSplitShader,
        'params': {'offset': 0.10},  # 10% channel separation
        'min_diff': 300000
    },
    {
        'name': 'Glitch Blocks',
        'class': GlitchBlocksShader,
        'params': {'block_size': 30, 'intensity': 0.7},  # Large blocks, high intensity
        'min_diff': 200000
    },
    {
        'name': 'Hue/Saturation',
        'class': HueSaturationShader,
        'params': {'hue_shift': 0.5, 'saturation': 2.0},  # 180° hue shift, 2x saturation
        'min_diff': 1000000
    },
    {
        'name': 'Edge Detect',
        'class': EdgeDetectShader,
        'params': {'threshold': 0.1},
        'min_diff': 500000
    },
    {
        'name': 'Vignette',
        'class': VignetteShader,
        'params': {'intensity': 0.8, 'radius': 0.5},  # Strong vignette
        'min_diff': 200000
    },
    {
        'name': 'Color Invert',
        'class': ColorInvertShader,
        'params': {},
        'min_diff': 1000000  # Complete color inversion
    },
    {
        'name': 'Posterize',
        'class': PosterizeShader,
        'params': {'levels': 4},  # Only 4 color levels
        'min_diff': 300000
    }
]

# Run tests
results = {
    'passed': [],
    'failed': [],
    'errors': []
}

print("🧪 RUNNING TESTS:")
print("-" * 80)

for test in shader_tests:
    name = test['name']
    ShaderClass = test['class']
    params = test['params']
    min_diff = test['min_diff']
    
    print(f"\n🔍 Testing: {name}")
    print(f"   Parameters: {params}")
    
    try:
        # Create shader instance
        shader = ShaderClass()
        
        # Check if shader has params attribute
        if not hasattr(shader, 'params'):
            print(f"   ⚠️  WARNING: Shader missing 'params' attribute, adding it...")
            shader.params = {}
        
        # Set parameters
        shader.params.update(params)
        print(f"   ✅ Shader created and configured")
        
        # Process frame
        result = shader.process_frame(test_frame.copy())
        
        if result is None:
            print(f"   ❌ FAILED: process_frame() returned None")
            results['failed'].append({
                'name': name,
                'reason': 'Returned None'
            })
            continue
        
        # Check result shape
        if result.shape != test_frame.shape:
            print(f"   ❌ FAILED: Wrong shape - expected {test_frame.shape}, got {result.shape}")
            results['failed'].append({
                'name': name,
                'reason': f'Shape mismatch: {result.shape}'
            })
            continue
        
        # Calculate pixel difference
        diff = np.sum(np.abs(result.astype(float) - test_frame.astype(float)))
        
        print(f"   📊 Pixel difference: {diff:,.0f}")
        
        # Check if effect is visible enough
        if diff < min_diff:
            print(f"   ⚠️  WARNING: Effect too subtle! Expected at least {min_diff:,.0f}")
            print(f"   💡 Effect works but may not be visible to users")
            results['failed'].append({
                'name': name,
                'reason': f'Too subtle (diff: {diff:,.0f} < {min_diff:,.0f})'
            })
        else:
            print(f"   ✅✅ PASS: Effect is VISIBLE and WORKING!")
            results['passed'].append(name)
            
            # Save comparison image
            comparison = np.hstack([
                cv2.resize(test_frame[:540, :960], (480, 270)),
                cv2.resize(result[:540, :960], (480, 270))
            ])
            cv2.imwrite(f'test_output_{name.replace(" ", "_").lower()}.jpg', comparison)
            print(f"   💾 Saved comparison: test_output_{name.replace(' ', '_').lower()}.jpg")
    
    except Exception as e:
        print(f"   ❌ ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        results['errors'].append({
            'name': name,
            'error': str(e)
        })

# Print summary
print("\n" + "=" * 80)
print("📋 TEST SUMMARY")
print("=" * 80)

print(f"\n✅ PASSED ({len(results['passed'])} shaders):")
for name in results['passed']:
    print(f"   • {name}")

if results['failed']:
    print(f"\n⚠️  FAILED ({len(results['failed'])} shaders):")
    for item in results['failed']:
        print(f"   • {item['name']}: {item['reason']}")

if results['errors']:
    print(f"\n❌ ERRORS ({len(results['errors'])} shaders):")
    for item in results['errors']:
        print(f"   • {item['name']}: {item['error']}")

total = len(shader_tests)
passed = len(results['passed'])
print(f"\n🎯 OVERALL: {passed}/{total} shaders working properly")

if passed == total:
    print("✅✅✅ ALL SHADERS WORKING! Ready for GUI integration!")
else:
    print(f"⚠️  {total - passed} shaders need attention before GUI testing")

print("\n" + "=" * 80)
