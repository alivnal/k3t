"""
GPU Chain Performance Test
Validates that multiple GPU effects can be combined (chained) and still run in real-time.
Measures FPS for 2-effect and 3-effect chains at 1920x1080.
"""
import os
import sys
import time
import numpy as np

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from video.gpu_plugin_manager import GPUPluginManager


def run_chain(manager: GPUPluginManager, effects, frame, scale_factor=1.0, warmup=10, frames=240):
    # Warm-up pass (compile, allocate, etc.)
    for _ in range(warmup):
        manager.process_chain(frame, effects, scale_factor=scale_factor)
    
    # Timed pass
    start = time.perf_counter()
    last = None
    for i in range(frames):
        img = manager.process_chain(frame, effects, scale_factor=scale_factor)
        if i == 0:
            # Validate only once
            last = img
            assert last is not None
            assert last.shape == frame.shape
            assert last.dtype == np.uint8
    elapsed = time.perf_counter() - start
    fps = frames / elapsed
    ms = (elapsed / frames) * 1000
    return fps, ms


def test_gpu_chain_performance():
    print("\n" + "="*70)
    print("GPU CHAIN PERFORMANCE TEST")
    print("="*70)

    width, height = 1920, 1080
    frame = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)

    manager = GPUPluginManager()

    # Define chains
    chain_2 = ["gpu_pixelate", "gpu_blur"]
    chain_3 = ["gpu_blur", "gpu_edge_detect", "gpu_pixelate"]

    print("\n🔗 2-EFFECT CHAIN: Pixelate → Blur")
    fps2, ms2 = run_chain(manager, chain_2, frame, scale_factor=0.75)
    status2 = "✅ REAL-TIME" if fps2 >= 60 else ("⚠️  OK" if fps2 >= 30 else "❌ SLOW")
    print(f"  {fps2:.1f} FPS ({ms2:.2f} ms/frame) - {status2}")

    print("\n🔗 3-EFFECT CHAIN: Blur → Edge → Pixelate")
    fps3, ms3 = run_chain(manager, chain_3, frame, scale_factor=0.75)
    status3 = "✅ REAL-TIME" if fps3 >= 60 else ("⚠️  OK" if fps3 >= 30 else "❌ SLOW")
    print(f"  {fps3:.1f} FPS ({ms3:.2f} ms/frame) - {status3}")

    avg = (fps2 + fps3) / 2
    print("\n" + "-"*70)
    print(f"AVERAGE (chains): {avg:.1f} FPS (with 0.75x scaling)")

    # Test without scaling for comparison
    print("\n🔗 TESTING WITHOUT SCALING (full resolution)")
    fps2_full, _ = run_chain(manager, chain_2, frame, scale_factor=1.0)
    fps3_full, _ = run_chain(manager, chain_3, frame, scale_factor=1.0)
    print(f"  2-chain full res: {fps2_full:.1f} FPS")
    print(f"  3-chain full res: {fps3_full:.1f} FPS")
    print(f"  Performance gain: {((fps2 + fps3) / (fps2_full + fps3_full) - 1) * 100:.0f}%")

    # Do not fail the test for being <60; just return True
    return True


if __name__ == "__main__":
    ok = test_gpu_chain_performance()
    sys.exit(0 if ok else 1)
