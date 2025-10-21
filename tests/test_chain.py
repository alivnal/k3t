"""
Test script to verify node chain processing
"""
import sys
sys.path.insert(0, 'C:\\Users\\ialiu\\Desktop\\video-processor-python')

from PyQt5.QtWidgets import QApplication, QWidget
from nodes.video_source import VideoSourceNode
from nodes.shader_effect import ShaderEffectNode
from nodes.output_node import OutputNode
from video.plugin_manager import PluginManager
import cv2
import numpy as np

# Create QApplication
app = QApplication(sys.argv)

# Create mock parent widget
class MockParentWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.connections = []

# Initialize plugin manager
print("[Test] Initializing plugin manager...")
plugin_manager = PluginManager("C:\\Users\\ialiu\\Desktop\\video-processor-python\\plugins")
plugin_manager.discover_plugins()
print(f"[Test] Loaded {len(plugin_manager.get_effect_classes())} effects")

# Create nodes
print("[Test] Creating nodes...")
video_node = VideoSourceNode()
shader1 = ShaderEffectNode(plugin_manager=plugin_manager)
shader2 = ShaderEffectNode(plugin_manager=plugin_manager)
output_node = OutputNode()

# Set parent widget
mock_parent = MockParentWidget()
video_node.set_parent_widget(mock_parent)
shader1.set_parent_widget(mock_parent)
shader2.set_parent_widget(mock_parent)
output_node.set_parent_widget(mock_parent)

# Create connections
print("[Test] Creating connections...")
mock_parent.connections = [
    {'from_node': video_node, 'from_port': 'output', 'to_node': shader1, 'to_port': 'input'},
    {'from_node': shader1, 'from_port': 'output', 'to_node': shader2, 'to_port': 'input'},
    {'from_node': shader2, 'from_port': 'output', 'to_node': output_node, 'to_port': 'input'},
]

# Load test video
test_video = "C:/Users/ialiu/Desktop/vid/hitomi_downloaded_etc/Belladonna.of.Sadness.1973.1080p.TRSub.mp4"
video_node.video_capture = cv2.VideoCapture(test_video)
if video_node.video_capture.isOpened():
    print(f"[Test] Video loaded: {test_video}")
else:
    print("[Test] ERROR: Failed to load video")
    # Create a test frame
    print("[Test] Creating synthetic test frame...")
    test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
    test_frame[:, :] = [100, 150, 200]  # Orange-ish color

# Select effects
print("[Test] Selecting effects...")
shader1.effect_combo.setCurrentIndex(1)  # Select second effect
shader1.on_effect_changed(shader1.effect_combo.currentText())
print(f"[Test] Shader1 effect: {shader1.effect_combo.currentText()}")

shader2.effect_combo.setCurrentIndex(2)  # Select third effect
shader2.on_effect_changed(shader2.effect_combo.currentText())
print(f"[Test] Shader2 effect: {shader2.effect_combo.currentText()}")

# Test processing chain
print("\n[Test] Testing chain processing...")
print("=" * 50)

# Process through chain
result = output_node.process_chain(video_node)
if result is not None:
    print(f"[Test] ✅ SUCCESS! Output shape: {result.shape}")
    
    # Save result to test
    cv2.imwrite("test_output.jpg", result)
    print("[Test] Saved test_output.jpg")
else:
    print("[Test] ❌ FAILED! No output received")

print("=" * 50)
print("[Test] Test complete")
