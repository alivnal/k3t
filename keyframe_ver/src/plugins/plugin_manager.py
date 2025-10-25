"""
Plugin manager for loading video effects
"""

import importlib
import inspect
import sys
import os

# Add src directory to path if not already there
current_dir = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.dirname(current_dir)
if src_dir not in sys.path:
    sys.path.insert(0, src_dir)

from effects.basic_effects import BaseEffect, BrightnessEffect, BlurEffect


class PluginManager:
    """Manages loading and registration of video effects"""

    def __init__(self):
        self.effects = {}
        self.load_builtin_effects()

    def load_builtin_effects(self):
        """Load built-in effects"""
        # Register basic effects
        self.register_effect(BrightnessEffect)
        self.register_effect(BlurEffect)

    def register_effect(self, effect_class):
        """Register an effect class"""
        if hasattr(effect_class, 'name'):
            effect_name = effect_class.name
        else:
            effect_name = effect_class.__name__

        self.effects[effect_name] = effect_class

    def get_effect_classes(self):
        """Get all registered effect classes"""
        return self.effects

    def get_effect_class(self, name):
        """Get a specific effect class by name"""
        return self.effects.get(name)

    def load_plugin(self, module_name):
        """Load effects from a plugin module"""
        try:
            module = importlib.import_module(module_name)

            # Find all effect classes in the module
            for name, obj in inspect.getmembers(module):
                if (inspect.isclass(obj) and
                    hasattr(obj, 'process_frame') and
                    obj != BaseEffect):
                    self.register_effect(obj)

        except ImportError as e:
            print(f"Failed to load plugin {module_name}: {e}")