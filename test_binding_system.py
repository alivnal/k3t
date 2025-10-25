#!/usr/bin/env python3
"""
Comprehensive test for the animation binding system (logic only)
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from animation.keyframe import AnimationController
from animation.binding import AnimationBindingManager

class MockEffect:
    """Mock effect for testing"""
    def __init__(self):
        self.params = {'test_param': 0.5}

class MockNode:
    """Mock node for testing"""
    def __init__(self, effect, binding_manager=None):
        self.parameter_controls = {}  # <-- move this line to the top!
        self.effect = effect
        self.binding_manager = binding_manager
        self.node_id = str(id(self))

def test_animation_binding_logic():
    """Test the core animation binding logic"""
    print("🧪 Testing Animation Binding Logic...")

    # Initialize components
    animation_controller = AnimationController()
    binding_manager = AnimationBindingManager(animation_controller)

    # Create mock node
    effect = MockEffect()
    node = MockNode(effect, binding_manager)

    param_name = 'test_param'
    print(f"🔗 Testing binding for parameter: {param_name}")

    # Test binding
    track_name = binding_manager.create_binding(
        node.node_id, param_name,
        lambda: node.effect.params.get(param_name, 0.0),
        lambda v: node.effect.params.__setitem__(param_name, v)
    )

    print(f"✅ Created binding: {track_name}")

    # Verify binding exists
    bindings = binding_manager.get_node_bindings(node.node_id)
    if param_name not in bindings:
        print("❌ Binding not registered")
        return False

    if bindings[param_name] != track_name:
        print("❌ Binding track name mismatch")
        return False

    print("✅ Binding registered correctly")

    # Test adding keyframes
    track = animation_controller.get_track(track_name)
    if not track:
        print("❌ Animation track not created")
        return False

    # Add some keyframes
    track.add_keyframe(0.0, 0.0)
    track.add_keyframe(1.0, 1.0)
    track.add_keyframe(2.0, 0.5)

    print("✅ Added keyframes to track")

    # Test animation playback
    animation_controller.seek(0.0)
    values = animation_controller.get_current_values()
    if track_name not in values:
        print("❌ Track not found in current values")
        return False

    print(f"✅ Animation value at t=0: {values[track_name]}")

    animation_controller.seek(1.0)
    values = animation_controller.get_current_values()
    print(f"✅ Animation value at t=1: {values[track_name]}")

    # Test binding update
    binding_manager.update_all_bindings()
    current_param_value = node.effect.params.get(param_name, 0.0)
    print(f"✅ Parameter updated via binding: {current_param_value}")

    # Test serialization
    binding_data = binding_manager.save_bindings()
    print(f"✅ Binding data serialized: {len(binding_data['bindings'])} bindings")

    # Test loading bindings
    new_binding_manager = AnimationBindingManager(animation_controller)

    def node_getter(node_id_str):
        if node_id_str == node.node_id:
            return node
        return None

    new_binding_manager.load_bindings(binding_data, node_getter)
    print("✅ Binding data loaded successfully")

    # Verify loaded binding
    loaded_bindings = new_binding_manager.get_node_bindings(node.node_id)
    if param_name not in loaded_bindings:
        print("❌ Loaded binding not found")
        return False

    print("✅ All binding logic tests passed!")
    return True

if __name__ == "__main__":
    success = test_animation_binding_logic()
    print("🎯 Test result:", "PASSED" if success else "FAILED")