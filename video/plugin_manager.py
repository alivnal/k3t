"""
Plugin manager for discovering and loading effect plugins
"""
import os
import importlib.util
import inspect
from typing import Dict, Type, List
from video.effects import GlitchEffect


class PluginManager:
    """Manages loading and registering effect plugins"""
    
    def __init__(self, plugin_dir: str = "plugins"):
        self.plugin_dir = plugin_dir
        self.effect_classes: Dict[str, Type[GlitchEffect]] = {}
        
    def discover_plugins(self):
        """Discover and load all plugins from the plugins directory"""
        if not os.path.exists(self.plugin_dir):
            os.makedirs(self.plugin_dir)
            print(f"[PluginManager] Created plugins directory: {self.plugin_dir}")
            return
            
        for filename in os.listdir(self.plugin_dir):
            if filename.endswith('.py') and not filename.startswith('__'):
                plugin_path = os.path.join(self.plugin_dir, filename)
                self._load_plugin(plugin_path)
                
        print(f"[PluginManager] Loaded {len(self.effect_classes)} effects")
        
    def _load_plugin(self, plugin_path: str):
        """Load a single plugin file"""
        try:
            # Load the module
            spec = importlib.util.spec_from_file_location("plugin", plugin_path)
            if spec and spec.loader:
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
                
                # Find all GlitchEffect subclasses
                for name, obj in inspect.getmembers(module):
                    if (inspect.isclass(obj) and 
                        issubclass(obj, GlitchEffect) and 
                        obj is not GlitchEffect and
                        not inspect.isabstract(obj) and  # Skip abstract classes
                        # Skip base classes (they have generic names)
                        obj.name not in ["ImageMagick Effect", "OpenCV Effect", "Procedural Effect"]):
                        self.register_effect(obj)
                        
        except Exception as e:
            print(f"[PluginManager] Error loading plugin {plugin_path}: {e}")
            
    def register_effect(self, effect_class: Type[GlitchEffect]):
        """Register an effect class"""
        self.effect_classes[effect_class.name] = effect_class
        print(f"[PluginManager] Registered: {effect_class.name}")
        
    def get_effect_classes(self) -> Dict[str, Type[GlitchEffect]]:
        """Get all registered effect classes"""
        return self.effect_classes
        
    def list_effects(self) -> List[str]:
        """Get list of all effect names"""
        return list(self.effect_classes.keys())
        
    def get_effect(self, name: str) -> Type[GlitchEffect]:
        """Get effect class by name"""
        return self.effect_classes.get(name)
        
    def create_effect(self, name: str) -> GlitchEffect:
        """Create an instance of an effect by name"""
        if name in self.effect_classes:
            return self.effect_classes[name]()
        raise ValueError(f"Effect '{name}' not found")
