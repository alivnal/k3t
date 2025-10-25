"""
Basic video effects
"""


class BaseEffect:
    """Base class for video effects"""

    name = "Base Effect"
    description = "Base effect class"

    def __init__(self):
        self.params = {}

    def process_frame(self, frame):
        """Process a single frame"""
        return frame


class BrightnessEffect(BaseEffect):
    """Brightness adjustment effect"""

    name = "Brightness"
    description = "Adjust image brightness"

    def __init__(self):
        super().__init__()
        self.params = {
            'brightness': {
                'type': 'float',
                'default': 0.0,
                'min': -1.0,
                'max': 1.0,
                'description': 'Brightness adjustment (-1.0 to 1.0)'
            },
            'contrast': {
                'type': 'float',
                'default': 1.0,
                'min': 0.0,
                'max': 2.0,
                'description': 'Contrast adjustment (0.0 to 2.0)'
            }
        }

    def process_frame(self, frame):
        """Apply brightness and contrast adjustment"""
        if frame is None:
            return None

        # Simple brightness/contrast adjustment
        brightness = self.params.get('brightness', 0.0)
        contrast = self.params.get('contrast', 1.0)

        # Apply adjustments (simplified implementation)
        adjusted = frame.copy()
        adjusted = adjusted * contrast + brightness * 255

        # Clamp values
        adjusted = adjusted.clip(0, 255).astype(frame.dtype)

        return adjusted


class BlurEffect(BaseEffect):
    """Gaussian blur effect"""

    name = "Blur"
    description = "Apply Gaussian blur"

    def __init__(self):
        super().__init__()
        self.params = {
            'blur_radius': {
                'type': 'float',
                'default': 1.0,
                'min': 0.0,
                'max': 10.0,
                'description': 'Blur radius (0.0 to 10.0)'
            },
            'enabled': {
                'type': 'bool',
                'default': True,
                'description': 'Enable/disable effect'
            }
        }

    def process_frame(self, frame):
        """Apply Gaussian blur"""
        if frame is None or not self.params.get('enabled', True):
            return frame

        # Simplified blur implementation
        # In a real implementation, this would use cv2.GaussianBlur
        radius = int(self.params.get('blur_radius', 1.0))
        if radius > 0:
            # Very basic blur for demonstration
            import cv2
            return cv2.GaussianBlur(frame, (radius * 2 + 1, radius * 2 + 1), 0)

        return frame