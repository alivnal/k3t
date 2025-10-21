"""
Test parameter control - verify parameters actually affect shader output
"""

import sys
import numpy as np
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

print("=" * 80)
print("🎛️  PARAMETER CONTROL TEST")
print("=" * 80)
print()

# Create test frame
test_frame = np.zeros((1080, 1920, 3), dtype=np.uint8)
for y in range(1080):
    for x in range(1920):
        test_frame[y, x] = [
            int((x / 1920) * 255),
            int((y / 1080) * 255),
            128
        ]

from plugins.advanced_glsl_shaders import WaveDistortionShader

print("🔬 Testing WaveDistortionShader parameter control\n")

# Test 1: amplitude changes
print("📊 Test 1: Amplitude Parameter")
shader = WaveDistortionShader()

results = []
for amp in [0.0, 0.05, 0.10, 0.20, 0.30]:
    shader.params = {'amplitude': amp, 'frequency': 10.0, 'speed': 0.0}
    result = shader.process_frame(test_frame.copy())
    diff = np.sum(np.abs(result.astype(float) - test_frame.astype(float)))
    results.append((amp, diff))
    print(f"   amplitude={amp:.2f} → diff={diff:,.0f}")

# Check if differences are increasing
increasing = all(results[i][1] < results[i+1][1] for i in range(len(results)-1) if results[i][0] > 0)
if increasing:
    print("   ✅ PASS: Amplitude increases create larger differences")
else:
    print("   ⚠️  WARNING: Amplitude changes not creating expected pattern")

# Test 2: frequency changes
print("\n📊 Test 2: Frequency Parameter")
shader = WaveDistortionShader()

results = []
for freq in [1.0, 5.0, 10.0, 20.0, 50.0]:
    shader.params = {'amplitude': 0.10, 'frequency': freq, 'speed': 0.0}
    result = shader.process_frame(test_frame.copy())
    diff = np.sum(np.abs(result.astype(float) - test_frame.astype(float)))
    results.append((freq, diff))
    print(f"   frequency={freq:.1f} → diff={diff:,.0f}")

if all(r[1] > 100000 for r in results):
    print("   ✅ PASS: All frequency values produce visible effects")
else:
    print("   ⚠️  WARNING: Some frequency values too subtle")

# Test 3: Parameter isolation (change one, others stay same)
print("\n📊 Test 3: Parameter Isolation")
shader = WaveDistortionShader()

# Set baseline
shader.params = {'amplitude': 0.10, 'frequency': 10.0, 'speed': 0.0}
result1 = shader.process_frame(test_frame.copy())
diff1 = np.sum(np.abs(result1.astype(float) - test_frame.astype(float)))

# Change only amplitude
shader.params = {'amplitude': 0.20, 'frequency': 10.0, 'speed': 0.0}
result2 = shader.process_frame(test_frame.copy())
diff2 = np.sum(np.abs(result2.astype(float) - test_frame.astype(float)))

# Change only frequency
shader.params = {'amplitude': 0.10, 'frequency': 20.0, 'speed': 0.0}
result3 = shader.process_frame(test_frame.copy())
diff3 = np.sum(np.abs(result3.astype(float) - test_frame.astype(float)))

print(f"   Baseline (amp=0.10, freq=10.0): {diff1:,.0f}")
print(f"   Double amplitude (amp=0.20):    {diff2:,.0f}")
print(f"   Double frequency (freq=20.0):   {diff3:,.0f}")

if diff2 > diff1 and diff3 != diff1:
    print("   ✅ PASS: Individual parameter changes affect output independently")
else:
    print("   ⚠️  WARNING: Parameters may not be working correctly")

# Test 4: Extreme values
print("\n📊 Test 4: Extreme Parameter Values")
test_cases = [
    {'amplitude': 0.50, 'frequency': 50.0, 'speed': 0.0, 'name': 'MAXIMUM effect'},
    {'amplitude': 0.01, 'frequency': 1.0, 'speed': 0.0, 'name': 'MINIMUM effect'},
]

for test in test_cases:
    shader.params = test.copy()
    del shader.params['name']
    result = shader.process_frame(test_frame.copy())
    diff = np.sum(np.abs(result.astype(float) - test_frame.astype(float)))
    print(f"   {test['name']}: {diff:,.0f}")
    
    if test['name'] == 'MAXIMUM effect' and diff < 500000:
        print("      ⚠️  Maximum effect may not be dramatic enough")
    elif test['name'] == 'MINIMUM effect' and diff > 100000:
        print("      ⚠️  Minimum effect may be too strong")
    else:
        print("      ✅ Value produces expected effect level")

print("\n" + "=" * 80)
print("✅ PARAMETER CONTROL TEST COMPLETE")
print("=" * 80)
