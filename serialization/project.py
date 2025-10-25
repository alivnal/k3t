"""
Project Serialization System
Save and load complete projects including node graphs, animations, and settings
"""

import json
import os
from typing import Dict, Any, Optional, List
from datetime import datetime

from animation.keyframe import AnimationController
from animation.binding import AnimationBindingManager


class ProjectSerializer:
    """Handles saving and loading of complete video processor projects"""

    def __init__(self):
        self.version = "1.0"
        self.metadata = {}

    def save_project(self, filename: str, node_graph_data: Dict[str, Any],
                    animation_controller: AnimationController,
                    binding_manager: AnimationBindingManager,
                    settings: Dict[str, Any] = None) -> bool:
        """
        Save complete project to file

        Args:
            filename: Output filename
            node_graph_data: Node graph state from NodeGraphWidget
            animation_controller: Animation system state
            binding_manager: Animation bindings state
            settings: Additional application settings

        Returns:
            Success status
        """
        try:
            # Create project data structure
            project_data = {
                'metadata': {
                    'version': self.version,
                    'created': datetime.now().isoformat(),
                    'application': 'Video Processor',
                    'description': 'Realtime video effects with node-based editing'
                },
                'node_graph': node_graph_data,
                'animation': animation_controller.save_to_dict(),
                'bindings': binding_manager.save_bindings(),
                'settings': settings or {}
            }

            # Ensure directory exists
            os.makedirs(os.path.dirname(filename), exist_ok=True)

            # Save to JSON file
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(project_data, f, indent=2, ensure_ascii=False)

            print(f"[ProjectSerializer] ✅ Project saved to {filename}")
            return True

        except Exception as e:
            print(f"[ProjectSerializer] ❌ Failed to save project: {e}")
            return False

    def load_project(self, filename: str) -> Optional[Dict[str, Any]]:
        """
        Load project from file

        Args:
            filename: Input filename

        Returns:
            Project data dictionary or None if failed
        """
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                project_data = json.load(f)

            # Validate project structure
            if not self._validate_project_data(project_data):
                print("[ProjectSerializer] ❌ Invalid project file structure")
                return None

            print(f"[ProjectSerializer] ✅ Project loaded from {filename}")
            print(f"[ProjectSerializer] 📊 Version: {project_data['metadata'].get('version', 'unknown')}")
            print(f"[ProjectSerializer] 📊 Nodes: {len(project_data.get('node_graph', {}).get('nodes', {}))}")
            print(f"[ProjectSerializer] 📊 Animation tracks: {len(project_data.get('animation', {}).get('tracks', {}))}")

            return project_data

        except Exception as e:
            print(f"[ProjectSerializer] ❌ Failed to load project: {e}")
            return None

    def _validate_project_data(self, data: Dict[str, Any]) -> bool:
        """Validate project data structure"""
        required_keys = ['metadata', 'node_graph', 'animation', 'bindings']
        for key in required_keys:
            if key not in data:
                print(f"[ProjectSerializer] Missing required key: {key}")
                return False

        # Check metadata
        metadata = data.get('metadata', {})
        if 'version' not in metadata:
            print("[ProjectSerializer] Missing version in metadata")
            return False

        return True

    def get_project_info(self, filename: str) -> Optional[Dict[str, Any]]:
        """Get project information without loading full data"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                # Read just the metadata section
                content = f.read(1024)  # Read first 1KB
                # Simple JSON parsing for metadata
                start = content.find('"metadata"')
                if start == -1:
                    return None

                # Find the metadata object
                brace_count = 0
                end = start
                for i in range(start, len(content)):
                    if content[i] == '{':
                        brace_count += 1
                    elif content[i] == '}':
                        brace_count -= 1
                        if brace_count == 0:
                            end = i + 1
                            break

                if brace_count != 0:
                    return None

                metadata_str = content[start:end]
                # This is a simplified approach - in production use proper JSON streaming
                return {'filename': filename, 'metadata': 'parsed'}

        except Exception as e:
            print(f"[ProjectSerializer] Failed to read project info: {e}")
            return None

    def export_template(self, filename: str, template_type: str = "basic") -> bool:
        """Export a project template"""
        templates = {
            'basic': {
                'description': 'Basic video processing setup',
                'node_graph': {
                    'nodes': {},
                    'connections': []
                },
                'animation': {'tracks': {}, 'duration': 10.0, 'loop': True, 'speed': 1.0},
                'bindings': {'bindings': []},
                'settings': {'theme': 'dark', 'autosave': True}
            },
            'vj': {
                'description': 'VJ performance setup with audio reactivity',
                'node_graph': {
                    'nodes': {},
                    'connections': []
                },
                'animation': {'tracks': {}, 'duration': 60.0, 'loop': True, 'speed': 1.0},
                'bindings': {'bindings': []},
                'settings': {'theme': 'dark', 'audio_input': True, 'fullscreen': True}
            }
        }

        if template_type not in templates:
            print(f"[ProjectSerializer] Unknown template type: {template_type}")
            return False

        template = templates[template_type]
        template['metadata'] = {
            'version': self.version,
            'created': datetime.now().isoformat(),
            'application': 'Video Processor',
            'description': template['description'],
            'template': template_type
        }

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(template, f, indent=2, ensure_ascii=False)

            print(f"[ProjectSerializer] ✅ Template '{template_type}' exported to {filename}")
            return True

        except Exception as e:
            print(f"[ProjectSerializer] ❌ Failed to export template: {e}")
            return False