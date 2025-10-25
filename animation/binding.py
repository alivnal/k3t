"""
Animation Binding System
Connects node parameters to animation tracks
"""

from typing import Dict, Any, Optional, Callable, List
from animation.keyframe import AnimationController


class AnimationBinding:
    """Binds a node parameter to an animation track"""

    def __init__(self, node_id: str, param_name: str, track_name: str,
                 getter: Callable[[], Any], setter: Callable[[Any], None]):
        self.node_id = node_id
        self.param_name = param_name
        self.track_name = track_name
        self.getter = getter
        self.setter = setter
        self.enabled = True

    def update_from_animation(self, value: Any):
        """Update the node parameter from animation value"""
        if self.enabled:
            self.setter(value)

    def get_current_value(self) -> Any:
        """Get current value from node parameter"""
        return self.getter()


class AnimationBindingManager:
    """Manages animation bindings between nodes and animation tracks"""

    def __init__(self, animation_controller: AnimationController):
        self.animation_controller = animation_controller
        self.bindings: Dict[str, AnimationBinding] = {}  # track_name -> binding
        self.node_bindings: Dict[str, Dict[str, str]] = {}  # node_id -> {param_name -> track_name}
        self._listeners: List[Callable[[], None]] = []

    # ------------------------------------------------------------------
    def register_change_listener(self, listener: Callable[[], None]):
        """Register a callback fired when bindings/tracks change."""
        if listener not in self._listeners:
            self._listeners.append(listener)

    def _notify_change(self):
        for listener in list(self._listeners):
            try:
                listener()
            except Exception as exc:
                print(f"[AnimationBindingManager] Listener error: {exc}")

    def create_binding(
        self,
        node_id: str,
        param_name: str,
        getter: Callable[[], Any],
        setter: Callable[[Any], None],
        display_name: Optional[str] = None,
    ) -> str:
        """Create a new animation binding for a node parameter"""
        base_name = display_name or f"{node_id}.{param_name}"

        # Ensure track name uniqueness across bindings/tracks
        suffix = 1
        track_name = base_name
        while track_name in self.bindings or self.animation_controller.get_track(track_name):
            track_name = f"{base_name}_{suffix}"
            suffix += 1

        # Create animation track
        current_value = getter()
        track = self.animation_controller.create_track(track_name, current_value)

        # Create binding
        binding = AnimationBinding(node_id, param_name, track_name, getter, setter)
        self.bindings[track_name] = binding

        # Register node binding
        if node_id not in self.node_bindings:
            self.node_bindings[node_id] = {}
        self.node_bindings[node_id][param_name] = track_name

        self._notify_change()
        return track_name

    def remove_binding(self, track_name: str):
        """Remove an animation binding"""
        if track_name in self.bindings:
            binding = self.bindings[track_name]

            # Remove from node bindings
            if binding.node_id in self.node_bindings:
                if binding.param_name in self.node_bindings[binding.node_id]:
                    del self.node_bindings[binding.node_id][binding.param_name]

            # Remove track
            self.animation_controller.remove_track(track_name)

            # Remove binding
            del self.bindings[track_name]
            self._notify_change()

    def get_binding(self, track_name: str) -> Optional[AnimationBinding]:
        """Get binding by track name"""
        return self.bindings.get(track_name)

    def get_node_bindings(self, node_id: str) -> Dict[str, str]:
        """Get all bindings for a node"""
        return self.node_bindings.get(node_id, {})

    def update_all_bindings(self):
        """Update all bound parameters from current animation values"""
        current_values = self.animation_controller.get_current_values()

        for track_name, value in current_values.items():
            if track_name in self.bindings:
                self.bindings[track_name].update_from_animation(value)

    def add_keyframe_to_binding(self, track_name: str, time: float = None):
        """Add a keyframe to a binding at current time"""
        if track_name not in self.bindings:
            return

        binding = self.bindings[track_name]
        if time is None:
            time = self.animation_controller.current_time

        current_value = binding.get_current_value()
        track = self.animation_controller.get_track(track_name)
        if track:
            track.add_keyframe(time, current_value)
            self._notify_change()

    def save_bindings(self) -> Dict[str, Any]:
        """Save binding configuration"""
        return {
            'bindings': [
                {
                    'node_id': binding.node_id,
                    'param_name': binding.param_name,
                    'track_name': binding.track_name,
                    'enabled': binding.enabled
                }
                for binding in self.bindings.values()
            ]
        }

    def load_bindings(self, data: Dict[str, Any], node_getter: Callable[[str], Any]):
        """Load binding configuration"""
        # Clear existing bindings
        self.bindings.clear()
        self.node_bindings.clear()

        for binding_data in data.get('bindings', []):
            node_id = binding_data['node_id']
            param_name = binding_data['param_name']
            track_name = binding_data['track_name']

            # Get node (this needs to be provided by caller)
            node = node_getter(node_id)
            if node is None:
                continue

            # Create getter/setter functions
            def make_getter(n=node, p=param_name):
                return lambda: getattr(n, p, 0.0)

            def make_setter(n=node, p=param_name):
                return lambda v: setattr(n, p, v)

            # Recreate binding
            binding = AnimationBinding(node_id, param_name, track_name,
                                     make_getter(), make_setter())
            binding.enabled = binding_data.get('enabled', True)

            self.bindings[track_name] = binding

            # Register node binding
            if node_id not in self.node_bindings:
                self.node_bindings[node_id] = {}
            self.node_bindings[node_id][param_name] = track_name

        self._notify_change()

