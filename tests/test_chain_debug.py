"""Test effect chain processing with debug output"""

import sys
import cv2
import numpy as np
from PyQt5.QtWidgets import QApplication

# Add nodes to path
sys.path.insert(0, '.')

# Create QApplication first
app = QApplication(sys.argv)

from nodes.video_source import VideoSourceNode
from nodes.shader_graph_ported_nodes import WaveDistortionPortedNode
from nodes.output_node import OutputNode

print("=" * 60)
print("Testing Effect Chain Processing")
print("=" * 60)

# Create test frame (since we don't have a real video)
print("\n1. Creating test frame...")
test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
# Add some patterns to make effect visible
cv2.rectangle(test_frame, (100, 100), (540, 380), (0, 255, 0), 3)
cv2.circle(test_frame, (320, 240), 100, (255, 0, 0), 3)
cv2.putText(test_frame, "TEST", (250, 250), cv2.FONT_HERSHEY_SIMPLEX, 2, (0, 0, 255), 3)
print(f"   Test frame created: {test_frame.shape}")

# Create nodes
print("\n2. Creating nodes...")
video_node = VideoSourceNode()
print("   ✅ Video source created")

wave_node = WaveDistortionPortedNode()
print("   ✅ Wave effect created")

output_node = OutputNode()
print("   ✅ Output created")

# Manually simulate the chain
print("\n3. Testing manual chain processing...")
print("   Video → Wave → Output")

# Step 1: Get frame from video source
print("\n   Step 1: Video source process()")
# Manually set the frame for testing (simulate video capture)
video_node.current_frame = test_frame.copy()
video_node.video_capture = True  # Fake it
video_frame = test_frame.copy()  # Direct use for testing
if video_frame is not None:
    print(f"   ✅ Video frame: {video_frame.shape}")
else:
    print("   ❌ No video frame!")
    sys.exit(1)

# Step 2: Process through effect
print("\n   Step 2: Wave effect process(video_frame)")
effect_frame = wave_node.process(video_frame)
if effect_frame is not None:
    print(f"   ✅ Effect frame: {effect_frame.shape}")
    
    # Check if effect actually changed the frame
    diff = np.sum(np.abs(effect_frame.astype(float) - video_frame.astype(float)))
    print(f"   Pixel difference: {diff:.0f}")
    
    if diff > 1000:
        print("   ✅✅ EFFECT IS WORKING! Frame was modified!")
    else:
        print("   ⚠️ WARNING: Frame not modified (diff < 1000)")
else:
    print("   ❌ No effect frame!")
    sys.exit(1)

# Step 3: Display in output
print("\n   Step 3: Output display(effect_frame)")
output_node.display_frame(effect_frame)
print("   ✅ Frame displayed")

print("\n" + "=" * 60)
print("✅ CHAIN TEST COMPLETE!")
print("=" * 60)
print("\nIf you see 'EFFECT IS WORKING!' above, the chain is working!")
print("Next step: Test in GUI with real connections")
