"""
Animation system with keyframes and interpolation
"""

from PyQt5.QtCore import QTimer, QObject, pyqtSignal
from enum import Enum
import time


class InterpolationMode(Enum):
    """Keyframe interpolation modes"""
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    STEP = "step"
    BEZIER = "bezier"


class Keyframe:
    """A single keyframe in an animation track"""

    def __init__(self, time, value, interpolation=InterpolationMode.LINEAR):
        self.time = time
        self.value = value
        self.interpolation = interpolation

    def __repr__(self):
        return f"Keyframe(time={self.time}, value={self.value}, mode={self.interpolation})"


class AnimationTrack:
    """A track containing keyframes for a single parameter"""

    def __init__(self, name):
        self.name = name
        self.keyframes = []
        self.duration = 0.0

    def add_keyframe(self, time, value, interpolation=InterpolationMode.LINEAR):
        """Add a keyframe at the specified time"""
        keyframe = Keyframe(time, value, interpolation)

        # Insert in chronological order
        insert_index = 0
        for i, kf in enumerate(self.keyframes):
            if kf.time > time:
                break
            insert_index = i + 1

        self.keyframes.insert(insert_index, keyframe)
        self.update_duration()

    def remove_keyframe_at_time(self, time, tolerance=0.01):
        """Remove keyframe at or near the specified time"""
        for i, kf in enumerate(self.keyframes):
            if abs(kf.time - time) <= tolerance:
                self.keyframes.pop(i)
                self.update_duration()
                return True
        return False

    def get_value_at_time(self, time):
        """Get interpolated value at the specified time"""
        if not self.keyframes:
            return 0.0

        if time <= self.keyframes[0].time:
            return self.keyframes[0].value

        if time >= self.keyframes[-1].time:
            return self.keyframes[-1].value

        # Find surrounding keyframes
        for i in range(len(self.keyframes) - 1):
            kf1 = self.keyframes[i]
            kf2 = self.keyframes[i + 1]

            if kf1.time <= time <= kf2.time:
                return self.interpolate(kf1, kf2, time)

        return self.keyframes[-1].value

    def interpolate(self, kf1, kf2, time):
        """Interpolate between two keyframes"""
        t = (time - kf1.time) / (kf2.time - kf1.time)

        if kf1.interpolation == InterpolationMode.STEP:
            return kf1.value
        elif kf1.interpolation == InterpolationMode.LINEAR:
            return kf1.value + (kf2.value - kf1.value) * t
        elif kf1.interpolation == InterpolationMode.EASE_IN:
            t = t * t
            return kf1.value + (kf2.value - kf1.value) * t
        elif kf1.interpolation == InterpolationMode.EASE_OUT:
            t = 1 - (1 - t) * (1 - t)
            return kf1.value + (kf2.value - kf1.value) * t
        elif kf1.interpolation == InterpolationMode.EASE_IN_OUT:
            if t < 0.5:
                t = 2 * t * t
            else:
                t = 1 - (-2 * t + 2) ** 2 / 2
            return kf1.value + (kf2.value - kf1.value) * t
        else:
            # Default to linear
            return kf1.value + (kf2.value - kf1.value) * t

    def update_duration(self):
        """Update track duration based on keyframes"""
        if self.keyframes:
            self.duration = max(kf.time for kf in self.keyframes)
        else:
            self.duration = 0.0


class AnimationController(QObject):
    """Controls animation playback and timing"""

    time_changed = pyqtSignal(float)
    playback_started = pyqtSignal()
    playback_stopped = pyqtSignal()

    def __init__(self):
        super().__init__()
        self.tracks = {}
        self.current_time = 0.0
        self.duration = 0.0
        self.is_playing = False
        self.loop = False

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_time)
        self.last_update = time.time()

    def add_track(self, name, track):
        """Add an animation track"""
        self.tracks[name] = track
        self.update_duration()

    def remove_track(self, name):
        """Remove an animation track"""
        if name in self.tracks:
            del self.tracks[name]
            self.update_duration()

    def update_duration(self):
        """Update total animation duration"""
        if self.tracks:
            self.duration = max(track.duration for track in self.tracks.values())
        else:
            self.duration = 0.0

    def seek(self, time):
        """Seek to a specific time"""
        self.update_duration()  # Update duration before seeking
        self.current_time = max(0, min(time, self.duration))
        self.time_changed.emit(self.current_time)

    def play(self):
        """Start playback"""
        if not self.is_playing:
            self.is_playing = True
            self.last_update = time.time()
            self.timer.start(16)  # ~60 FPS
            self.playback_started.emit()

    def pause(self):
        """Pause playback"""
        if self.is_playing:
            self.is_playing = False
            self.timer.stop()

    def stop(self):
        """Stop playback and reset to beginning"""
        self.is_playing = False
        self.timer.stop()
        self.seek(0)
        self.playback_stopped.emit()

    def update_time(self):
        """Update current time during playback"""
        if not self.is_playing:
            return

        current_time = time.time()
        delta = current_time - self.last_update
        self.last_update = current_time

        self.current_time += delta

        if self.current_time >= self.duration:
            if self.loop:
                self.current_time = 0.0
            else:
                self.stop()
                return

        self.time_changed.emit(self.current_time)


class AnimationBindingManager:
    """Manages bindings between node parameters and animation tracks"""

    def __init__(self, animation_controller):
        self.animation_controller = animation_controller
        self.bindings = {}  # node_id -> {param_name -> track_name}
        self.track_counter = 0

    def create_binding(self, node_id, param_name, getter, setter):
        """Create a binding between a parameter and an animation track"""
        track_name = f"{node_id}_{param_name}"

        # Create animation track
        track = AnimationTrack(track_name)
        self.animation_controller.add_track(track_name, track)

        # Store binding info
        if node_id not in self.bindings:
            self.bindings[node_id] = {}
        self.bindings[node_id][param_name] = track_name

        # Add initial keyframe with current value
        initial_value = getter()
        track.add_keyframe(0.0, initial_value)

        # Connect to time changes for live updates
        def on_time_changed(time):
            if track_name in self.animation_controller.tracks:
                value = self.animation_controller.tracks[track_name].get_value_at_time(time)
                setter(value)

        self.animation_controller.time_changed.connect(on_time_changed)

        return track_name

    def remove_binding(self, track_name):
        """Remove a binding"""
        self.animation_controller.remove_track(track_name)

        # Remove from bindings dict
        for node_id, params in self.bindings.items():
            for param_name, t_name in params.items():
                if t_name == track_name:
                    del params[param_name]
                    if not params:
                        del self.bindings[node_id]
                    return

    def get_node_bindings(self, node_id):
        """Get bindings for a specific node"""
        return self.bindings.get(node_id, {})