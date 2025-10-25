"""
Test Keyframe Animation System
"""

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from animation.keyframe import AnimationController, InterpolationMode
import time


def test_basic_animation():
    """Test basic keyframe animation"""
    print("🎬 Testing Keyframe Animation System")
    print("=" * 50)

    # Create animation controller
    controller = AnimationController()

    # Create a track for testing
    track = controller.create_track("test_param", 0.0)

    # Add keyframes
    track.add_keyframe(0.0, 0.0, InterpolationMode.LINEAR)
    track.add_keyframe(1.0, 1.0, InterpolationMode.EASE_OUT)
    track.add_keyframe(2.0, 0.5, InterpolationMode.EASE_IN_OUT)
    track.add_keyframe(3.0, 0.0, InterpolationMode.LINEAR)

    print(f"Created track with {len(track.keyframes)} keyframes")
    print(f"Animation duration: {controller.duration} seconds")

    # Test interpolation at different times
    test_times = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0]

    print("\n📊 Interpolation Test:")
    print("Time  | Value")
    print("------|-------")

    for t in test_times:
        value = track.get_value_at_time(t)
        print(f"{t:5.1f} | {value:5.3f}")

    # Test playback
    print("\n▶️  Playback Test:")
    controller.play()

    for i in range(20):  # 20 frames
        controller.update()
        current_values = controller.get_current_values()
        print(f"{controller.current_time:.1f}s: {current_values}")
        time.sleep(0.1)  # Slow motion for testing

    controller.pause()
    print("⏸️  Animation paused")

    # Test serialization
    print("\n💾 Serialization Test:")
    data = controller.save_to_dict()
    print(f"Saved {len(data['tracks'])} tracks to dictionary")

    # Create new controller and load
    new_controller = AnimationController()
    new_controller.load_from_dict(data)

    print(f"Loaded {len(new_controller.tracks)} tracks")
    print(f"Duration: {new_controller.duration} seconds")

    # Verify loaded data
    loaded_track = new_controller.get_track("test_param")
    if loaded_track:
        print(f"Loaded track has {len(loaded_track.keyframes)} keyframes")
        test_value = loaded_track.get_value_at_time(1.5)
        print(f"Test value at 1.5s: {test_value:.3f}")

    print("\n✅ Animation system test completed!")


if __name__ == "__main__":
    test_basic_animation()