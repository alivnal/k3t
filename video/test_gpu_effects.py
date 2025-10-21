"""
Test GPU-accelerated effects
Compare GPU vs CPU performance
"""

import numpy as np
import cv2
import time
import sys
import io

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add parent directory to path
import os
sys.path.insert(0, os.path.abspath('..'))

from video.gpu_effects import (
    GPUVoronoiEffect,
    GPUBlurEffect,
    GPUEdgeDetectEffect,
    GPUPixelateEffect
)


def test_gpu_effect(effect_class, name: str, params: dict, test_image: np.ndarray):
    """Test a single GPU effect"""
    print(f"\n{'='*60}")
    print(f"🧪 Testing: {name}")
    print(f"{'='*60}")
    
    # Create effect
    effect = effect_class()
    
    # Warm-up
    for _ in range(5):
        _ = effect.process(test_image, **params)
    
    # Benchmark
    iterations = 30
    start = time.time()
    
    for _ in range(iterations):
        result = effect.process(test_image, **params)
    
    elapsed = time.time() - start
    fps = iterations / elapsed
    
    stats = effect.get_stats()
    
    print(f"\n📊 Results:")
    print(f"   FPS: {fps:.1f}")
    print(f"   Frame time: {(elapsed/iterations)*1000:.1f}ms")
    print(f"   GPU frames: {stats['gpu_frames']}")
    print(f"   CPU frames: {stats['cpu_frames']}")
    print(f"   GPU usage: {stats['gpu_percentage']:.1f}%")
    
    # Save result
    filename = f"gpu_{name.lower().replace(' ', '_')}_result.png"
    cv2.imwrite(filename, result)
    print(f"\n✅ Saved: {filename}")
    
    effect.release()
    
    return fps, stats


def main():
    """Run all GPU effect tests"""
    print("="*60)
    print("🚀 GPU EFFECTS PERFORMANCE TEST")
    print("="*60)
    
    # Create test image (HD resolution)
    width, height = 1280, 720
    test_image = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
    
    print(f"\n📐 Test Image: {width}x{height} (HD)")
    print(f"   Size: {test_image.nbytes / 1024 / 1024:.1f}MB")
    
    results = {}
    
    # Test Voronoi
    fps, stats = test_gpu_effect(
        GPUVoronoiEffect,
        "Voronoi Cells",
        {'scale': 10.0, 'phase': 0.0, 'intensity': 0.8},
        test_image
    )
    results['Voronoi'] = fps
    
    # Test Blur
    fps, stats = test_gpu_effect(
        GPUBlurEffect,
        "Gaussian Blur",
        {'radius': 5.0},
        test_image
    )
    results['Blur'] = fps
    
    # Test Edge Detect
    fps, stats = test_gpu_effect(
        GPUEdgeDetectEffect,
        "Edge Detection",
        {'intensity': 2.0},
        test_image
    )
    results['Edge'] = fps
    
    # Test Pixelate
    fps, stats = test_gpu_effect(
        GPUPixelateEffect,
        "Pixelate",
        {'blockSize': 10.0},
        test_image
    )
    results['Pixelate'] = fps
    
    # Summary
    print(f"\n{'='*60}")
    print("📈 PERFORMANCE SUMMARY (HD 1280x720)")
    print(f"{'='*60}")
    
    for name, fps in results.items():
        bar = '█' * int(fps / 10)
        print(f"   {name:15} {fps:6.1f} FPS {bar}")
    
    avg_fps = sum(results.values()) / len(results)
    print(f"\n   Average: {avg_fps:.1f} FPS")
    
    print(f"\n{'='*60}")
    print("✅ ALL TESTS COMPLETE!")
    print(f"{'='*60}")


if __name__ == "__main__":
    main()
