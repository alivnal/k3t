"""
Keyframe Animation System
Advanced keyframe-based animation with interpolation and timeline control
"""

from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass
from enum import Enum
import time as time_module


class InterpolationMode(Enum):
    """Keyframe interpolation modes"""
    LINEAR = "linear"
    EASE_IN = "ease_in"
    EASE_OUT = "ease_out"
    EASE_IN_OUT = "ease_in_out"
    STEP = "step"
    BEZIER = "bezier"


@dataclass
class Keyframe:
    """Single keyframe data point"""
    time: float  # Time in seconds
    value: Any   # Value at this keyframe
    interpolation: InterpolationMode = InterpolationMode.LINEAR
    ease_in: float = 0.0  # Bezier control point (0-1)
    ease_out: float = 1.0 # Bezier control point (0-1)

    def __post_init__(self):
        if isinstance(self.value, (int, float)):
            self.value = float(self.value)


class AnimationTrack:
    """Animation track containing keyframes for a single parameter"""

    def __init__(self, name: str, default_value: Any = 0.0, on_changed: Optional[Callable[[], None]] = None):
        self.name = name
        self.default_value = default_value
        self.keyframes: List[Keyframe] = []
        self.enabled = True
        self._on_changed = on_changed

    def add_keyframe(self, time: float, value: Any, interpolation: InterpolationMode = InterpolationMode.LINEAR):
        """Add a keyframe at specified time"""
        keyframe = Keyframe(time, value, interpolation)

        # Insert in chronological order
        for i, kf in enumerate(self.keyframes):
            if kf.time > time:
                self.keyframes.insert(i, keyframe)
                if self._on_changed:
                    self._on_changed()
                return
            elif kf.time == time:
                # Replace existing keyframe
                self.keyframes[i] = keyframe
                if self._on_changed:
                    self._on_changed()
                return

        # Add at end
        self.keyframes.append(keyframe)
        if self._on_changed:
            self._on_changed()

    def remove_keyframe_at_time(self, time: float):
        """Remove keyframe at specified time"""
        original_len = len(self.keyframes)
        self.keyframes = [kf for kf in self.keyframes if kf.time != time]
        if self._on_changed and len(self.keyframes) != original_len:
            self._on_changed()

    def remove_keyframe(self, keyframe: Keyframe) -> None:
        """Remove a specific keyframe instance."""
        if keyframe in self.keyframes:
            self.keyframes.remove(keyframe)
            if self._on_changed:
                self._on_changed()

    def get_value_at_time(self, time: float) -> Any:
        """Get interpolated value at specified time"""
        if not self.keyframes:
            return self.default_value

        # Find surrounding keyframes
        prev_kf = None
        next_kf = None

        for kf in self.keyframes:
            if kf.time <= time:
                prev_kf = kf
            if kf.time >= time:
                next_kf = kf
                break

        # Handle edge cases
        if prev_kf is None:
            return self.keyframes[0].value if self.keyframes else self.default_value
        if next_kf is None:
            return prev_kf.value
        if prev_kf.time == next_kf.time:
            return prev_kf.value

        # Interpolate between keyframes
        return self._interpolate(prev_kf, next_kf, time)

    def _interpolate(self, kf1: Keyframe, kf2: Keyframe, time: float) -> Any:
        """Interpolate between two keyframes"""
        t = (time - kf1.time) / (kf2.time - kf1.time)

        # Apply easing based on interpolation mode
        if kf1.interpolation == InterpolationMode.LINEAR:
            t_interp = t
        elif kf1.interpolation == InterpolationMode.EASE_IN:
            t_interp = t * t
        elif kf1.interpolation == InterpolationMode.EASE_OUT:
            t_interp = 1 - (1 - t) * (1 - t)
        elif kf1.interpolation == InterpolationMode.EASE_IN_OUT:
            t_interp = 3 * t * t - 2 * t * t * t
        elif kf1.interpolation == InterpolationMode.STEP:
            t_interp = 0.0 if t < 1.0 else 1.0
        elif kf1.interpolation == InterpolationMode.BEZIER:
            t_interp = self._bezier_interpolation(t, kf1.ease_out, kf2.ease_in)
        else:
            t_interp = t

        # Interpolate values
        if isinstance(kf1.value, (int, float)) and isinstance(kf2.value, (int, float)):
            return kf1.value + (kf2.value - kf1.value) * t_interp
        elif isinstance(kf1.value, (list, tuple)) and isinstance(kf2.value, (list, tuple)):
            # Vector interpolation
            return [a + (b - a) * t_interp for a, b in zip(kf1.value, kf2.value)]
        else:
            # Non-interpolatable values - use step interpolation
            return kf1.value if t < 0.5 else kf2.value

    def get_value_range(self) -> Tuple[float, float]:
        """Return (min, max) for numeric keyframes; provide sensible defaults."""
        numeric_values = [kf.value for kf in self.keyframes if isinstance(kf.value, (int, float))]
        if not numeric_values:
            if isinstance(self.default_value, (int, float)):
                base = float(self.default_value)
                return base, base + 1.0
            return 0.0, 1.0

        vmin = min(numeric_values)
        vmax = max(numeric_values)
        if vmin == vmax:
            vmax = vmin + 1.0
        return float(vmin), float(vmax)

    def move_keyframe(self, keyframe: Keyframe, new_time: float) -> None:
        """Move an existing keyframe to a new time while maintaining ordering."""
        if keyframe not in self.keyframes:
            return

        keyframe.time = new_time
        self.keyframes.sort(key=lambda kf: kf.time)
        if self._on_changed:
            self._on_changed()

    def set_keyframe_value(self, keyframe: Keyframe, value: Any) -> None:
        """Update the stored value for a keyframe."""
        if keyframe not in self.keyframes:
            return

        if isinstance(keyframe.value, (int, float)) and isinstance(value, (int, float)):
            keyframe.value = float(value)
        else:
            keyframe.value = value

        if self._on_changed:
            self._on_changed()

    def _bezier_interpolation(self, t: float, p1: float, p2: float) -> float:
        """Cubic bezier interpolation using control points"""
        # Simple cubic bezier approximation
        # p0 = 0, p1 = ease_out, p2 = ease_in, p3 = 1
        u = 1 - t
        return 3 * u * u * t * p1 + 3 * u * t * t * p2 + t * t * t

    def get_duration(self) -> float:
        """Get total duration of animation track"""
        if not self.keyframes:
            return 0.0
        return max(kf.time for kf in self.keyframes)

    def clear(self):
        """Clear all keyframes"""
        self.keyframes.clear()
        if self._on_changed:
            self._on_changed()


class AnimationController:
    """Main animation controller managing multiple tracks"""

    def __init__(self):
        self.tracks: Dict[str, AnimationTrack] = {}
        self.current_time = 0.0
        self.duration = 0.0
        self.is_playing = False
        self.loop = True
        self.speed = 1.0
        self.last_update = time_module.time()

    def create_track(self, name: str, default_value: Any = 0.0) -> AnimationTrack:
        """Create a new animation track"""
        track = AnimationTrack(name, default_value, on_changed=self._update_duration)
        self.tracks[name] = track
        self._update_duration()
        return track

    def get_track(self, name: str) -> Optional[AnimationTrack]:
        """Get animation track by name"""
        return self.tracks.get(name)

    def remove_track(self, name: str):
        """Remove animation track"""
        if name in self.tracks:
            del self.tracks[name]
            self._update_duration()

    def update(self):
        """Update animation time"""
        if not self.is_playing:
            return

        current_time = time_module.time()
        delta = (current_time - self.last_update) * self.speed
        self.last_update = current_time

        self.current_time += delta

        # Handle looping
        if self.loop and self.duration > 0:
            self.current_time = self.current_time % self.duration

    def play(self):
        """Start animation playback"""
        self.is_playing = True
        self.last_update = time_module.time()

    def pause(self):
        """Pause animation playback"""
        self.is_playing = False

    def stop(self):
        """Stop animation and reset to beginning"""
        self.is_playing = False
        self.current_time = 0.0

    def seek(self, time: float):
        """Seek to specific time"""
        self.current_time = max(0.0, time)
        self.last_update = time_module.time()

    def get_current_values(self) -> Dict[str, Any]:
        """Get current values for all tracks"""
        return {name: track.get_value_at_time(self.current_time)
                for name, track in self.tracks.items()}

    def _update_duration(self):
        """Update total animation duration"""
        self.duration = max((track.get_duration() for track in self.tracks.values()), default=0.0)

    def save_to_dict(self) -> Dict[str, Any]:
        """Serialize animation data to dictionary"""
        return {
            'tracks': {
                name: {
                    'default_value': track.default_value,
                    'enabled': track.enabled,
                    'keyframes': [
                        {
                            'time': kf.time,
                            'value': kf.value,
                            'interpolation': kf.interpolation.value,
                            'ease_in': kf.ease_in,
                            'ease_out': kf.ease_out
                        }
                        for kf in track.keyframes
                    ]
                }
                for name, track in self.tracks.items()
            },
            'duration': self.duration,
            'loop': self.loop,
            'speed': self.speed
        }

    def load_from_dict(self, data: Dict[str, Any]):
        """Load animation data from dictionary"""
        self.tracks.clear()

        for name, track_data in data.get('tracks', {}).items():
            track = AnimationTrack(name, track_data.get('default_value', 0.0), on_changed=self._update_duration)
            track.enabled = track_data.get('enabled', True)

            for kf_data in track_data.get('keyframes', []):
                interpolation = InterpolationMode(kf_data.get('interpolation', 'linear'))
                keyframe = Keyframe(
                    kf_data['time'],
                    kf_data['value'],
                    interpolation,
                    kf_data.get('ease_in', 0.0),
                    kf_data.get('ease_out', 1.0)
                )
                track.keyframes.append(keyframe)

            self.tracks[name] = track

        self.duration = data.get('duration', 0.0)
        self.loop = data.get('loop', True)
        self.speed = data.get('speed', 1.0)


