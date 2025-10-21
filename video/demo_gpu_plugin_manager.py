"""
GPU Plugin Manager Demo
Shows how to use GPU-accelerated effects with the plugin system
"""

import numpy as np
import cv2
import sys
import io
import os

# Fix Windows console encoding
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

# Add current directory to path
sys.path.insert(0, os.path.dirname(__file__))

from gpu_plugin_manager import get_gpu_plugin_manager


def demo_gpu_effects():
    """Demonstrate GPU effects usage"""
    print("="*60)
    print("🎬 GPU PLUGIN MANAGER DEMO")
    print("="*60)
    
    # Get manager
    manager = get_gpu_plugin_manager()
    
    # List available effects
    effects = manager.list_effects()
    print(f"\n✨ Available GPU Effects ({len(effects)}):")
    for effect in effects:
        print(f"   - {effect}")
    
    # Create test video frame (HD)
    print("\n📹 Creating test frame (1280x720 HD)...")
    width, height = 1280, 720
    
    # Create colorful test pattern
    frame = np.zeros((height, width, 3), dtype=np.uint8)
    frame[:height//2, :width//2] = [255, 0, 0]      # Blue
    frame[:height//2, width//2:] = [0, 255, 0]      # Green
    frame[height//2:, :width//2] = [0, 0, 255]      # Red
    frame[height//2:, width//2:] = [255, 255, 0]    # Cyan
    
    # Add some noise
    noise = np.random.randint(0, 50, frame.shape, dtype=np.uint8)
    frame = cv2.add(frame, noise)
    
    # Process with each effect
    results = {}
    
    print("\n🔧 Processing with GPU effects...")
    
    # Voronoi
    print("\n   1. Voronoi Cells...")
    results['voronoi'] = manager.process(
        'gpu_voronoi', frame,
        scale=15.0, phase=0.0, intensity=0.7
    )
    
    # Blur
    print("   2. Gaussian Blur...")
    results['blur'] = manager.process(
        'gpu_blur', frame,
        radius=10.0
    )
    
    # Edge Detection
    print("   3. Edge Detection...")
    results['edges'] = manager.process(
        'gpu_edge_detect', frame,
        intensity=3.0
    )
    
    # Pixelate
    print("   4. Pixelate...")
    results['pixelate'] = manager.process(
        'gpu_pixelate', frame,
        blockSize=15.0
    )
    
    # Save results
    print("\n💾 Saving results...")
    cv2.imwrite('demo_original.png', frame)
    print("   ✅ Saved: demo_original.png")
    
    for name, result in results.items():
        filename = f'demo_{name}.png'
        cv2.imwrite(filename, result)
        print(f"   ✅ Saved: {filename}")
    
    # Create comparison grid (2x2)
    top = np.hstack([results['voronoi'], results['blur']])
    bottom = np.hstack([results['edges'], results['pixelate']])
    grid = np.vstack([top, bottom])
    
    # Resize to fit
    grid = cv2.resize(grid, (1920, 1080))
    cv2.imwrite('demo_grid.png', grid)
    print("   ✅ Saved: demo_grid.png (comparison)")
    
    # Print statistics
    manager.print_stats()
    
    # Cleanup
    manager.release_all()
    
    print("\n✅ Demo complete!")


def demo_real_time_processing():
    """Demonstrate real-time video processing"""
    print("\n" + "="*60)
    print("🎥 REAL-TIME PROCESSING DEMO")
    print("="*60)
    
    manager = get_gpu_plugin_manager()
    
    # Simulate video processing (30 frames)
    width, height = 1280, 720
    num_frames = 30
    
    print(f"\n📹 Processing {num_frames} frames at {width}x{height}...")
    print("   (Simulating real-time video)")
    
    import time
    
    effects_sequence = [
        ('gpu_voronoi', {'scale': 10.0, 'phase': 0.0, 'intensity': 0.8}),
        ('gpu_blur', {'radius': 5.0}),
        ('gpu_edge_detect', {'intensity': 2.0}),
        ('gpu_pixelate', {'blockSize': 10.0})
    ]
    
    total_time = 0
    
    for i in range(num_frames):
        # Generate random frame
        frame = np.random.randint(0, 255, (height, width, 3), dtype=np.uint8)
        
        # Apply random effect
        effect_name, params = effects_sequence[i % len(effects_sequence)]
        
        start = time.time()
        result = manager.process(effect_name, frame, **params)
        elapsed = time.time() - start
        
        total_time += elapsed
        
        if i % 10 == 0:
            fps = 1.0 / elapsed
            print(f"   Frame {i+1:2d}/{num_frames}: {effect_name:20} "
                  f"{fps:6.1f} FPS ({elapsed*1000:5.1f}ms)")
    
    avg_fps = num_frames / total_time
    avg_time = (total_time / num_frames) * 1000
    
    print(f"\n📊 Results:")
    print(f"   Total time: {total_time:.2f}s")
    print(f"   Average FPS: {avg_fps:.1f}")
    print(f"   Average frame time: {avg_time:.1f}ms")
    
    manager.print_stats()
    manager.release_all()
    
    print("\n✅ Real-time demo complete!")


if __name__ == "__main__":
    # Run demos
    demo_gpu_effects()
    demo_real_time_processing()
