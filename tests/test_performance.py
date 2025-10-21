"""
Performance Testing Script
Tests FPS under different configurations
"""

import sys
import os
import time
import cv2
import numpy as np
from PyQt5.QtWidgets import QApplication

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)) + "/..")

# Initialize QApplication for headless testing
app = QApplication(sys.argv)

from video.plugin_manager import PluginManager
from nodes.video_source import VideoSourceNode
from nodes.output_node import OutputNode
from nodes.effect_nodes import EffectNodeFactory

def create_test_video(path, width=1920, height=1080, fps=30, duration=5):
    """Create a test video file"""
    print(f"📹 Creating test video: {width}x{height} @ {fps}fps, {duration}s")
    
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(path, fourcc, fps, (width, height))
    
    total_frames = fps * duration
    for i in range(total_frames):
        # Create colorful test pattern
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        
        # Gradient background
        for y in range(height):
            color_val = int(255 * (y / height))
            frame[y, :] = [color_val, 128, 255 - color_val]
        
        # Moving circle
        center_x = int(width * (0.2 + 0.6 * (i / total_frames)))
        center_y = height // 2
        cv2.circle(frame, (center_x, center_y), 50, (255, 255, 255), -1)
        
        # Frame counter
        cv2.putText(frame, f"Frame {i}", (50, 100), 
                   cv2.FONT_HERSHEY_SIMPLEX, 2, (255, 255, 255), 3)
        
        out.write(frame)
    
    out.release()
    print(f"✅ Test video created: {path}")

def test_processing_speed(video_path, config_name, downscale=1.0, frame_skip=1, effect_count=0):
    """Test processing speed with given configuration"""
    print(f"\n{'='*60}")
    print(f"🧪 Testing: {config_name}")
    print(f"{'='*60}")
    print(f"   Downscale: {downscale}x")
    print(f"   Frame skip: Every {frame_skip} frame(s)")
    print(f"   Effects: {effect_count} effect(s)")
    
    # Create video source
    video_node = VideoSourceNode()
    video_node.downscale_factor = downscale
    
    # Load video directly without dialog
    video_node.video_path = video_path
    video_node.video_capture = cv2.VideoCapture(video_path)
    
    if not video_node.video_capture.isOpened():
        print("❌ Failed to load video")
        return None
    
    # Get video info
    total_frames = int(video_node.video_capture.get(cv2.CAP_PROP_FRAME_COUNT))
    original_fps = video_node.video_capture.get(cv2.CAP_PROP_FPS)
    width = int(video_node.video_capture.get(cv2.CAP_PROP_FRAME_WIDTH) * downscale)
    height = int(video_node.video_capture.get(cv2.CAP_PROP_FRAME_HEIGHT) * downscale)
    
    print(f"   Video: {total_frames} frames @ {original_fps}fps")
    print(f"   Resolution: {width}x{height}")
    
    # Load effects if needed
    effect_nodes = []
    if effect_count > 0:
        import sys
        import io
        
        # Suppress plugin manager output
        old_stdout = sys.stdout
        sys.stdout = io.StringIO()
        
        pm = PluginManager()
        pm.discover_plugins()
        
        sys.stdout = old_stdout
        
        # Get all effect classes
        all_effects = pm.get_effect_classes()
        available_effects = list(all_effects.keys())
        
        for i in range(min(effect_count, len(available_effects))):
            effect_name = available_effects[i]
            effect_class = all_effects[effect_name]
            effect_node = EffectNodeFactory.create_node(effect_class)
            if effect_node:
                effect_nodes.append(effect_node)
    
    # Process frames
    processed_frames = 0
    skipped_frames = 0
    start_time = time.time()
    
    video_node.video_capture.set(cv2.CAP_PROP_POS_FRAMES, 0)  # Reset to start
    
    for frame_idx in range(total_frames):
        # Frame skip logic
        if frame_idx % frame_skip != 0:
            skipped_frames += 1
            video_node.video_capture.read()  # Skip frame
            continue
        
        # Read frame
        frame = video_node.read_frame()
        if frame is None:
            break
        
        # Apply effects
        for effect_node in effect_nodes:
            frame = effect_node.process(frame)
        
        processed_frames += 1
        
        # Progress indicator
        if processed_frames % 30 == 0:
            elapsed = time.time() - start_time
            current_fps = processed_frames / elapsed if elapsed > 0 else 0
            print(f"   Progress: {processed_frames}/{total_frames//frame_skip} frames, "
                  f"FPS: {current_fps:.1f}", end='\r')
    
    end_time = time.time()
    elapsed_time = end_time - start_time
    
    # Calculate results
    processing_fps = processed_frames / elapsed_time if elapsed_time > 0 else 0
    effective_fps = (processed_frames * frame_skip) / elapsed_time if elapsed_time > 0 else 0
    
    # Release video capture
    if video_node.video_capture:
        video_node.video_capture.release()
    
    print("\n")
    print(f"📊 RESULTS:")
    print(f"   ⏱️  Processing time: {elapsed_time:.2f}s")
    print(f"   🎞️  Processed frames: {processed_frames}")
    print(f"   ⏩ Skipped frames: {skipped_frames}")
    print(f"   🚀 Processing FPS: {processing_fps:.1f} fps")
    print(f"   🎯 Effective FPS: {effective_fps:.1f} fps (accounting for skip)")
    
    return {
        'config': config_name,
        'downscale': downscale,
        'frame_skip': frame_skip,
        'effect_count': effect_count,
        'processed_frames': processed_frames,
        'skipped_frames': skipped_frames,
        'elapsed_time': elapsed_time,
        'processing_fps': processing_fps,
        'effective_fps': effective_fps
    }

def main():
    print("""
╔═══════════════════════════════════════════════════════════════╗
║           🎬 VIDEO PROCESSOR PERFORMANCE TEST                 ║
╚═══════════════════════════════════════════════════════════════╝
""")
    
    # Test video path
    test_video = "tests/test_video_performance.mp4"
    
    # Create test video if doesn't exist
    if not os.path.exists(test_video):
        create_test_video(test_video, width=1920, height=1080, fps=30, duration=5)
    
    # Test configurations
    print("\n🧪 Running performance tests...\n")
    
    results = []
    
    # 1. Baseline - Full resolution, no skip, no effects
    result = test_processing_speed(
        test_video,
        "BASELINE (Full HD, No Skip)",
        downscale=1.0,
        frame_skip=1,
        effect_count=0
    )
    if result: results.append(result)
    
    # 2. Current optimized settings
    result = test_processing_speed(
        test_video,
        "OPTIMIZED (50% scale, Skip 3x)",
        downscale=0.5,
        frame_skip=3,
        effect_count=0
    )
    if result: results.append(result)
    
    # 3. With single effect
    result = test_processing_speed(
        test_video,
        "OPTIMIZED + 1 Effect",
        downscale=0.5,
        frame_skip=3,
        effect_count=1
    )
    if result: results.append(result)
    
    # 4. With multiple effects
    result = test_processing_speed(
        test_video,
        "OPTIMIZED + 3 Effects",
        downscale=0.5,
        frame_skip=3,
        effect_count=3
    )
    if result: results.append(result)
    
    # 5. Aggressive optimization
    result = test_processing_speed(
        test_video,
        "ULTRA (25% scale, Skip 5x)",
        downscale=0.25,
        frame_skip=5,
        effect_count=0
    )
    if result: results.append(result)
    
    # Summary table
    print(f"\n{'='*80}")
    print("📊 PERFORMANCE COMPARISON")
    print(f"{'='*80}")
    print(f"{'Configuration':<30} {'Scale':<10} {'Skip':<10} {'FPS':<12} {'Speedup':<10}")
    print(f"{'-'*80}")
    
    baseline_fps = results[0]['processing_fps'] if results else 1
    
    for r in results:
        speedup = r['processing_fps'] / baseline_fps
        print(f"{r['config']:<30} {r['downscale']:<10.1f} "
              f"{r['frame_skip']:<10} {r['processing_fps']:<12.1f} "
              f"{speedup:.1f}x")
    
    print(f"{'='*80}")
    
    # Recommendations
    print(f"\n💡 RECOMMENDATIONS:\n")
    
    optimized = [r for r in results if 'OPTIMIZED' in r['config']]
    if optimized:
        best = max(optimized, key=lambda x: x['processing_fps'])
        print(f"✅ Best configuration: {best['config']}")
        print(f"   → {best['processing_fps']:.1f} FPS")
        print(f"   → {best['processing_fps']/baseline_fps:.1f}x faster than baseline")
        
        if best['processing_fps'] >= 30:
            print(f"   ✨ REAL-TIME CAPABLE (30+ FPS)")
        elif best['processing_fps'] >= 15:
            print(f"   ⚡ SMOOTH PLAYBACK (15+ FPS)")
        elif best['processing_fps'] >= 10:
            print(f"   ✓ ACCEPTABLE (10+ FPS)")
        else:
            print(f"   ⚠ NEEDS MORE OPTIMIZATION")
    
    print(f"\n🎯 Current settings achieve {results[1]['processing_fps']:.1f} FPS")
    print(f"   (Original issue was 0.9 FPS → {results[1]['processing_fps']/0.9:.1f}x improvement!)")
    
    print("""
╔═══════════════════════════════════════════════════════════════╗
║                   TEST COMPLETE                               ║
╚═══════════════════════════════════════════════════════════════╝
""")

if __name__ == "__main__":
    main()
