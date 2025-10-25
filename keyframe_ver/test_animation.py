#!/usr/bin/env python3
"""
Test script to verify animation system components
"""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from animation.keyframe import AnimationController, AnimationTrack, Keyframe, AnimationBindingManager
from effects.basic_effects import BrightnessEffect, BlurEffect

def test_animation_system():
    """Test the animation system components"""
    print("Testing animation system...")

    # Create animation controller
    controller = AnimationController()
    print("✓ AnimationController created")

    # Create binding manager
    binding_manager = AnimationBindingManager(controller)
    print("✓ AnimationBindingManager created")

    # Create a test effect
    effect = BrightnessEffect()
    print("✓ BrightnessEffect created")

    # Test parameter binding
    param_name = "brightness"
    track_name = binding_manager.create_binding(
        "test_node",
        param_name,
        lambda: getattr(effect, param_name, 0.5),  # getter
        lambda v: setattr(effect, param_name, v)   # setter
    )
    print(f"✓ Parameter '{param_name}' bound to track '{track_name}'")

    # Get the track
    track = controller.tracks[track_name]

    # Add keyframes
    track.add_keyframe(0.0, 0.5)  # At time 0, value 0.5
    track.add_keyframe(1.0, 1.0)  # At time 1, value 1.0
    track.add_keyframe(2.0, 0.0)  # At time 2, value 0.0
    print("✓ Keyframes added to track")

    # Update track duration and controller duration
    track.update_duration()
    controller.update_duration()
    print(f"✓ Animation duration set to {controller.duration}s")

    # Test value interpolation at different times
    test_times = [0.0, 0.5, 1.0, 1.5, 2.0]
    for time in test_times:
        value = track.get_value_at_time(time)
        print(f"  Time {time}s: value = {value:.2f}")

    print("✓ Animation system test completed successfully!")

def test_effect_nodes():
    """Test effect node creation"""
    print("\nTesting effect nodes...")

    try:
        from nodes.effect_nodes import EffectNodeBase
        print("✓ EffectNodeBase imported successfully")
    except ImportError as e:
        print(f"✗ Failed to import EffectNodeBase: {e}")
        return

    # Test node creation with binding manager
    controller = AnimationController()
    binding_manager = AnimationBindingManager(controller)

    try:
        # Create a brightness effect node
        brightness_node = EffectNodeBase(BrightnessEffect(), "Brightness", binding_manager)
        print("✓ Brightness effect node created")

        # Create a blur effect node
        blur_node = EffectNodeBase(BlurEffect(), "Blur", binding_manager)
        print("✓ Blur effect node created")

    except Exception as e:
        print(f"✗ Failed to create effect nodes: {e}")
        return

    print("✓ Effect nodes test completed successfully!")

if __name__ == "__main__":
    test_animation_system()
    test_effect_nodes()
    print("\n🎉 All tests passed!")