#!/usr/bin/env python3
"""
Test script for project serialization functionality
"""

import sys
import os
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from serialization.project import ProjectSerializer
from animation.keyframe import AnimationController
from animation.binding import AnimationBindingManager

def test_project_serialization():
    """Test basic project save/load functionality"""
    print("Testing project serialization...")

    # Create components
    serializer = ProjectSerializer()
    animation_controller = AnimationController()
    binding_manager = AnimationBindingManager(animation_controller)

    # Create some test animation data
    track = animation_controller.create_track("test_track", 0.0)
    track.add_keyframe(0.0, 0.0)
    track.add_keyframe(1.0, 1.0)
    track.add_keyframe(2.0, 0.5)

    # Test data
    node_graph_data = {
        'nodes': [
            {
                'type': 'VideoSourceNode',
                'id': 1,
                'position': [100, 100],
                'parameters': {'filename': 'test.mp4'}
            }
        ],
        'connections': []
    }

    settings = {
        'window_geometry': 'test_geometry',
        'window_state': 'test_state',
        'theme': 'dark'
    }

    # Test save
    test_file = os.path.join(os.path.dirname(__file__), "test_project.vpp")
    save_success = serializer.save_project(test_file, node_graph_data, animation_controller, binding_manager, settings)

    if save_success:
        print("✓ Project saved successfully")
    else:
        print("❌ Failed to save project")
        return False

    # Test load
    loaded_data = serializer.load_project(test_file)

    if loaded_data:
        print("✓ Project loaded successfully")
        print(f"  - Animation tracks: {len(loaded_data.get('animation', {}).get('tracks', {}))}")
        print(f"  - Node graph nodes: {len(loaded_data.get('node_graph', {}).get('nodes', []))}")
        print(f"  - Settings: {loaded_data.get('settings', {})}")
    else:
        print("❌ Failed to load project")
        return False

    # Cleanup
    if os.path.exists(test_file):
        os.remove(test_file)
        print("✓ Test file cleaned up")

    return True

if __name__ == "__main__":
    test_success = test_project_serialization()
    print("Test result:", "PASSED" if test_success else "FAILED")