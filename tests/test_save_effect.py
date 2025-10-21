"""Test: Save processed video to file to verify effect is working"""

import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import QApplication

sys.path.insert(0, '.')
app = QApplication(sys.argv)

from nodes.video_source import VideoSourceNode
from nodes.shader_graph_ported_nodes import WaveDistortionPortedNode

print("=" * 60)
print("Testing Effect and Saving Output Video")
print("=" * 60)

# Create nodes
video_node = VideoSourceNode()
wave_node = WaveDistortionPortedNode()

# Load a video (you need to specify your video path)
video_path = r"C:\Users\ialiu\Desktop\test_video.mp4"  # CHANGE THIS!
video_node.video_path = video_path
video_node.video_capture = cv2.VideoCapture(video_path)

if not video_node.video_capture.isOpened():
    print(f"❌ ERROR: Could not open video: {video_path}")
    print("Please edit test_save_effect.py and set correct video_path!")
    sys.exit(1)

# Get video properties
width = int(video_node.video_capture.get(cv2.CAP_PROP_FRAME_WIDTH))
height = int(video_node.video_capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
fps = int(video_node.video_capture.get(cv2.CAP_PROP_FPS))
total_frames = int(video_node.video_capture.get(cv2.CAP_PROP_FRAME_COUNT))

print(f"\n📹 Video loaded: {width}x{height} @ {fps} FPS, {total_frames} frames")

# Create output video writer
output_path = "output_with_wave_effect.mp4"
fourcc = cv2.VideoWriter_fourcc(*'mp4v')
out = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

print(f"\n🎬 Processing video with Wave effect...")
print(f"   Output: {output_path}")

frame_count = 0
max_frames = min(150, total_frames)  # Process first 150 frames (5 seconds @ 30fps)

while frame_count < max_frames:
    # Get frame from video
    video_frame = video_node.process()
    if video_frame is None:
        break
    
    # Apply effect
    effect_frame = wave_node.process(video_frame)
    
    # Write to output
    if effect_frame is not None:
        out.write(effect_frame)
        frame_count += 1
        
        if frame_count % 30 == 0:
            print(f"   Processed {frame_count}/{max_frames} frames...")
    else:
        print(f"   ⚠️ Frame {frame_count}: Effect returned None!")

# Release everything
out.release()
video_node.video_capture.release()

print(f"\n✅ DONE! Processed {frame_count} frames")
print(f"📁 Output saved to: {output_path}")
print(f"\n👀 Play the video to see the wave effect!")
print(f"   Command: vlc {output_path}")
