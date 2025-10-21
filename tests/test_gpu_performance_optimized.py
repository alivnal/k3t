"""
GPU Performance Test - Optimized Version
Test FPS improvements from:
- Uniform value caching
- RGBA buffer reuse
- Reduced logging
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import time
import cv2
import numpy as np
from video.gpu_plugin_manager import GPUPluginManager

def test_gpu_performance_optimized():
    """Test GPU performance with optimizations"""
    
    print("\n" + "="*70)
    print("GPU PERFORMANCE TEST - OPTIMIZED")
    print("="*70)
    
    # Create test frame
    width, height = 1920, 1080
    test_frame = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
    
    # Get GPU manager
    manager = GPUPluginManager()
    
    # Test each effect
    effects = ['gpu_voronoi', 'gpu_blur', 'gpu_edge_detect', 'gpu_pixelate']
    
    results = {}
    
    for effect_name in effects:
        print(f"\n📊 Testing {effect_name.upper()}...")
        
        # Warm-up (compile shader, allocate textures)
        print("  Warm-up: 10 frames...")
        for _ in range(10):
            _ = manager.process(effect_name, test_frame)
        
        # Performance test
        num_frames = 300  # 5 seconds at 60 FPS
        print(f"  Performance test: {num_frames} frames...")
        
        start_time = time.perf_counter()
        
        for i in range(num_frames):
            result = manager.process(effect_name, test_frame)
            
            if i == 0:
                # Verify output
                assert result is not None, f"{effect_name} returned None"
                assert result.shape == test_frame.shape, f"{effect_name} shape mismatch"
                assert result.dtype == np.uint8, f"{effect_name} dtype mismatch"
        
        elapsed = time.perf_counter() - start_time
        fps = num_frames / elapsed
        ms_per_frame = (elapsed / num_frames) * 1000
        
        results[effect_name] = {
            'fps': fps,
            'ms_per_frame': ms_per_frame,
            'frames': num_frames,
            'time': elapsed
        }
        
        # Color-coded output
        if fps >= 60:
            color = '\033[92m'  # Green
            status = "✅ REAL-TIME"
        elif fps >= 30:
            color = '\033[93m'  # Yellow
            status = "⚠️  ACCEPTABLE"
        else:
            color = '\033[91m'  # Red
            status = "❌ TOO SLOW"
        
        print(f"  {color}{fps:.1f} FPS{'\033[0m'} ({ms_per_frame:.2f} ms/frame) - {status}")
    
    # Summary
    print("\n" + "="*70)
    print("PERFORMANCE SUMMARY")
    print("="*70)
    
    for effect_name, data in results.items():
        print(f"{effect_name:20s}: {data['fps']:6.1f} FPS  ({data['ms_per_frame']:5.2f} ms/frame)")
    
    avg_fps = sum(r['fps'] for r in results.values()) / len(results)
    print(f"\n{'AVERAGE':20s}: {avg_fps:6.1f} FPS")
    
    # Get manager stats
    stats = manager.get_statistics()
    print(f"\n📈 GPU Manager Stats:")
    print(f"   Total processed: {stats['total_processed']}")
    print(f"   Cache hits: {stats['cache_hits']}")
    print(f"   Cache misses: {stats['cache_misses']}")
    if stats['cache_hits'] + stats['cache_misses'] > 0:
        hit_rate = stats['cache_hits'] / (stats['cache_hits'] + stats['cache_misses']) * 100
        print(f"   Cache hit rate: {hit_rate:.1f}%")
    
    # Performance targets
    print(f"\n🎯 Performance Targets:")
    print(f"   ✅ Real-time (≥60 FPS): {sum(1 for r in results.values() if r['fps'] >= 60)}/{len(results)}")
    print(f"   ⚠️  Acceptable (≥30 FPS): {sum(1 for r in results.values() if r['fps'] >= 30)}/{len(results)}")
    print(f"   ❌ Too slow (<30 FPS): {sum(1 for r in results.values() if r['fps'] < 30)}/{len(results)}")
    
    # Success criteria
    if avg_fps >= 60:
        print(f"\n✅ SUCCESS: Average {avg_fps:.1f} FPS - Real-time capable!")
        return True
    elif avg_fps >= 30:
        print(f"\n⚠️  ACCEPTABLE: Average {avg_fps:.1f} FPS - Usable but not ideal")
        return True
    else:
        print(f"\n❌ FAILED: Average {avg_fps:.1f} FPS - Too slow for real-time")
        return False

if __name__ == '__main__':
    success = test_gpu_performance_optimized()
    sys.exit(0 if success else 1)
