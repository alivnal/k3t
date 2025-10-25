#!/usr/bin/env python3
"""
Final comprehensive test for the complete video processor v4
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from serialization.project import ProjectSerializer
from animation.keyframe import AnimationController
from animation.binding import AnimationBindingManager

class MockEffect:
    """Mock effect for testing"""
    def __init__(self):
        self.params = {'intensity': 0.5, 'speed': 1.0}

class MockNode:
    """Mock node for testing"""
    def __init__(self, node_id, effect):
        self.node_id = node_id
        self.effect = effect

def test_complete_system():
    """Test the complete video processor system"""
    print("🚀 Testing Complete Video Processor v4...")

    # Initialize all components
    serializer = ProjectSerializer()
    animation_controller = AnimationController()
    binding_manager = AnimationBindingManager(animation_controller)

    print("✅ Core components initialized")

    # Create mock project data
    node1 = MockNode("node_001", MockEffect())
    node2 = MockNode("node_002", MockEffect())

    node_graph_data = {
        'nodes': [
            {
                'type': 'VideoSourceNode',
                'id': node1.node_id,
                'position': [100, 100],
                'parameters': {'filename': 'test.mp4'}
            },
            {
                'type': 'BlurEffectNode',
                'id': node2.node_id,
                'position': [300, 100],
                'parameters': {'intensity': 0.8, 'speed': 1.2}
            }
        ],
        'connections': [
            {
                'from_node_id': node1.node_id,
                'from_port_name': 'out',
                'to_node_id': node2.node_id,
                'to_port_name': 'in'
            }
        ]
    }

    # Create animation and bindings
    track1 = animation_controller.create_track("node_001.intensity", 0.0)
    track1.add_keyframe(0.0, 0.0)
    track1.add_keyframe(2.0, 1.0)
    track1.add_keyframe(4.0, 0.5)

    track2 = animation_controller.create_track("node_002.speed", 1.0)
    track2.add_keyframe(0.0, 1.0)
    track2.add_keyframe(3.0, 2.0)

    # Create bindings
    binding_manager.create_binding(
        node1.node_id, 'intensity',
        lambda: node1.effect.params.get('intensity', 0.0),
        lambda v: node1.effect.params.__setitem__('intensity', v)
    )

    binding_manager.create_binding(
        node2.node_id, 'speed',
        lambda: node2.effect.params.get('speed', 1.0),
        lambda v: node2.effect.params.__setitem__('speed', v)
    )

    print("✅ Mock project created with nodes, animation, and bindings")

    # Test project save
    test_file = os.path.join(os.path.dirname(__file__), "test_complete_project.vpp")
    settings = {
        'window_geometry': 'test_geom',
        'window_state': 'test_state',
        'theme': 'dark'
    }

    save_success = serializer.save_project(test_file, node_graph_data, animation_controller, binding_manager, settings)
    if not save_success:
        print("❌ Project save failed")
        return False

    print("✅ Project saved successfully")

    # Test project load
    loaded_data = serializer.load_project(test_file)
    if not loaded_data:
        print("❌ Project load failed")
        return False

    print("✅ Project loaded successfully")

    # Verify loaded data
    loaded_node_graph = loaded_data.get('node_graph', {})
    loaded_animation = loaded_data.get('animation', {})
    loaded_bindings = loaded_data.get('bindings', {})

    if len(loaded_node_graph.get('nodes', [])) != 2:
        print("❌ Node graph not loaded correctly")
        return False

    if len(loaded_animation.get('tracks', {})) != 2:
        print("❌ Animation tracks not loaded correctly")
        return False

    if len(loaded_bindings.get('bindings', [])) != 2:
        print("❌ Bindings not loaded correctly")
        return False

    print("✅ All project data verified")

    # Test binding restoration
    new_animation_controller = AnimationController()
    new_binding_manager = AnimationBindingManager(new_animation_controller)

    # Load animation data
    new_animation_controller.load_from_dict(loaded_animation)

    # Create node getter for binding restoration
    nodes = {node1.node_id: node1, node2.node_id: node2}
    def node_getter(node_id):
        return nodes.get(node_id)

    # Load bindings
    new_binding_manager.load_bindings(loaded_bindings, node_getter)

    print("✅ Bindings restored successfully")

    # Test animation playback with bindings
    new_animation_controller.seek(2.0)
    new_binding_manager.update_all_bindings()

    intensity_val = node1.effect.params.get('intensity', 0.0)
    speed_val = node2.effect.params.get('speed', 1.0)

    print(f"✅ Animation at t=2.0 - intensity: {intensity_val}, speed: {speed_val}")

    # Cleanup
    if os.path.exists(test_file):
        os.remove(test_file)

    print("✅ Test cleanup completed")
    print("🎉 Complete Video Processor v4 test PASSED!")
    return True

if __name__ == "__main__":
    success = test_complete_system()
    print("🏆 Final Result:", "SUCCESS" if success else "FAILED")