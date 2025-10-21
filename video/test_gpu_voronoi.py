"""
Test GPU Voronoi implementation
"""

import numpy as np
import time
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

from gpu_voronoi import get_gpu_voronoi


def test_gpu_voronoi():
    """Test GPU Voronoi performance"""
    print("=" * 60)
    print("🚀 GPU VORONOI TEST")
    print("=" * 60)
    
    voronoi = get_gpu_voronoi()
    
    # Test different resolutions
    resolutions = [
        (640, 480, "SD"),
        (1280, 720, "HD"),
        (1920, 1080, "Full HD"),
    ]
    
    for width, height, name in resolutions:
        print(f"\n📐 Testing {name} ({width}x{height})...")
        
        # Warm-up
        for _ in range(3):
            result = voronoi.process(width, height, scale=10.0)
        
        # Benchmark
        iterations = 30
        start = time.time()
        
        for _ in range(iterations):
            result = voronoi.process(
                width, height,
                scale=10.0,
                phase=0.0
            )
        
        elapsed = time.time() - start
        fps = iterations / elapsed
        
        print(f"✅ Result shape: {result.shape}")
        print(f"✅ FPS: {fps:.1f}")
        print(f"✅ Frame time: {(elapsed/iterations)*1000:.1f}ms")
        
        if result.shape != (height, width, 3):
            print(f"❌ ERROR: Expected shape ({height}, {width}, 3), got {result.shape}")
    
    print("\n" + "=" * 60)
    print("🎯 GPU Voronoi Test Complete!")
    print("=" * 60)


if __name__ == "__main__":
    test_gpu_voronoi()
