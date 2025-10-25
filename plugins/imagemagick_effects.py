"""
ImageMagick Effects - Professional Image Processing
Leverages Wand (ImageMagick) for advanced compositing and color grading
"""

import cv2
import numpy as np
from video.effects import GlitchEffect
from wand.image import Image
from wand.color import Color
from wand.drawing import Drawing
import io
from abc import abstractmethod


class ImageMagickEffect(GlitchEffect):
    """Base class for ImageMagick-powered effects (abstract)"""
    
    name = "ImageMagick Effect"
    description = "Professional image processing with ImageMagick"
    
    parameters = {}
    
    def __init__(self):
        super().__init__()
        self.params = {}
        for param_name, param_info in self.parameters.items():
            if 'default' in param_info:
                self.params[param_name] = param_info['default']
    
    def _numpy_to_wand(self, frame: np.ndarray) -> Image:
        """Convert NumPy array to Wand Image"""
        # OpenCV uses BGR, convert to RGB
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        
        # Encode to PNG bytes
        success, buffer = cv2.imencode('.png', rgb)
        if not success:
            return None
        
        # Create Wand image from bytes
        img = Image(blob=buffer.tobytes())
        return img
    
    def _wand_to_numpy(self, img: Image) -> np.ndarray:
        """Convert Wand Image to NumPy array"""
        # Export as PNG bytes
        blob = img.make_blob(format='png')
        
        # Decode with OpenCV
        nparr = np.frombuffer(blob, np.uint8)
        rgb = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        # Convert RGB back to BGR
        bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
        return bgr


# ============================================================================
# COLOR GRADING & ADJUSTMENT
# ============================================================================

class ColorGradingEffect(ImageMagickEffect):
    """Professional color grading with lift/gamma/gain"""
    
    name = "Color Grading"
    description = "Cinematic color grading controls"
    
    parameters = {
        'lift_r': {
            'type': 'float',
            'default': 0.0,
            'min': -1.0,
            'max': 1.0,
            'label': 'Lift Red'
        },
        'lift_g': {
            'type': 'float',
            'default': 0.0,
            'min': -1.0,
            'max': 1.0,
            'label': 'Lift Green'
        },
        'lift_b': {
            'type': 'float',
            'default': 0.0,
            'min': -1.0,
            'max': 1.0,
            'label': 'Lift Blue'
        },
        'gamma_r': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 3.0,
            'label': 'Gamma Red'
        },
        'gamma_g': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 3.0,
            'label': 'Gamma Green'
        },
        'gamma_b': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 3.0,
            'label': 'Gamma Blue'
        },
        'gain_r': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 2.0,
            'label': 'Gain Red'
        },
        'gain_g': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 2.0,
            'label': 'Gain Green'
        },
        'gain_b': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 2.0,
            'label': 'Gain Blue'
        },
        'saturation': {
            'type': 'float',
            'default': 100.0,
            'min': 0.0,
            'max': 200.0,
            'label': 'Saturation %'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            # Apply lift (shadows)
            img.level(black=float(self.params['lift_r']), channel='red')
            img.level(black=float(self.params['lift_g']), channel='green')
            img.level(black=float(self.params['lift_b']), channel='blue')
            
            # Apply gamma (midtones)
            img.gamma(float(self.params['gamma_r']), channel='red')
            img.gamma(float(self.params['gamma_g']), channel='green')
            img.gamma(float(self.params['gamma_b']), channel='blue')
            
            # Apply gain (highlights)
            img.evaluate(
                operator='multiply',
                value=self.params['gain_r'],
                channel='red'
            )
            img.evaluate(
                operator='multiply',
                value=self.params['gain_g'],
                channel='green'
            )
            img.evaluate(
                operator='multiply',
                value=self.params['gain_b'],
                channel='blue'
            )
            
            # Adjust saturation
            img.modulate(saturation=self.params['saturation'])
            
            result = self._wand_to_numpy(img)
        
        return result


class LUTEffect(ImageMagickEffect):
    """Apply color lookup tables (LUTs)"""
    
    name = "LUT"
    description = "Color lookup table application"
    
    parameters = {
        'lut_type': {
            'type': 'choice',
            'default': 'cinematic',
            'choices': ['cinematic', 'vintage', 'cold', 'warm', 'bleach', 'cross_process'],
            'label': 'LUT Type'
        },
        'strength': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 1.0,
            'label': 'Strength'
        }
    }
    
    def _apply_lut(self, img: Image, lut_type: str):
        """Apply predefined LUT"""
        if lut_type == 'cinematic':
            # Orange and teal look
            img.function('polynomial', arguments=[1.2, 0.1, 0.0], channel='red')
            img.function('polynomial', arguments=[0.9, 0.0, 0.0], channel='green')
            img.function('polynomial', arguments=[0.8, 0.2, 0.0], channel='blue')
        
        elif lut_type == 'vintage':
            # Warm, desaturated look
            img.modulate(saturation=70)
            img.colorize(color=Color('rgb(20,10,0)'), alpha=Color('rgb(10%,10%,10%)'))
        
        elif lut_type == 'cold':
            # Cool blue tones
            img.blue_shift(factor=1.3)
        
        elif lut_type == 'warm':
            # Warm orange tones
            img.colorize(color=Color('rgb(30,15,0)'), alpha=Color('rgb(15%,15%,15%)'))
        
        elif lut_type == 'bleach':
            # Bleach bypass effect
            img.modulate(saturation=50)
            img.level(black=0.1, white=0.9)
            img.sigmoidal_contrast(sharpen=True, strength=3)
        
        else:  # cross_process
            # Cross processing look
            img.function('polynomial', arguments=[1.1, 0.2, 0.0], channel='red')
            img.function('polynomial', arguments=[1.0, -0.1, 0.0], channel='green')
            img.function('polynomial', arguments=[0.9, 0.15, 0.0], channel='blue')
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            with img.clone() as lut_img:
                self._apply_lut(lut_img, self.params['lut_type'])
                
                # Blend with original based on strength
                if self.params['strength'] < 1.0:
                    img.composite(
                        lut_img,
                        operator='blend',
                        arguments=f"{int(self.params['strength'] * 100)}"
                    )
                    result = self._wand_to_numpy(img)
                else:
                    result = self._wand_to_numpy(lut_img)
        
        return result


class ToneMappingEffect(ImageMagickEffect):
    """HDR tone mapping and local contrast"""
    
    name = "Tone Mapping"
    description = "HDR-style tone mapping"
    
    parameters = {
        'strength': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 3.0,
            'label': 'Strength'
        },
        'local_contrast': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 3.0,
            'label': 'Local Contrast'
        },
        'shadow_detail': {
            'type': 'float',
            'default': 0.0,
            'min': 0.0,
            'max': 1.0,
            'label': 'Shadow Detail'
        },
        'highlight_compress': {
            'type': 'float',
            'default': 0.0,
            'min': 0.0,
            'max': 1.0,
            'label': 'Highlight Compression'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            # Local contrast enhancement
            if self.params['local_contrast'] > 0:
                img.unsharp_mask(
                    radius=0,
                    sigma=self.params['local_contrast'] * 2,
                    amount=self.params['strength'],
                    threshold=0
                )
            
            # Shadow detail recovery
            if self.params['shadow_detail'] > 0:
                with img.clone() as shadow_img:
                    shadow_img.level(black=0, white=0.5)
                    shadow_img.brightness_contrast(
                        brightness=self.params['shadow_detail'] * 50
                    )
                    img.composite(shadow_img, operator='lighten')
            
            # Highlight compression
            if self.params['highlight_compress'] > 0:
                img.sigmoidal_contrast(
                    sharpen=False,
                    strength=self.params['highlight_compress'] * 5,
                    midpoint=0.8
                )
            
            result = self._wand_to_numpy(img)
        
        return result


# ============================================================================
# ARTISTIC EFFECTS
# ============================================================================

class OilPaintingEffect(ImageMagickEffect):
    """Oil painting artistic effect"""
    
    name = "Oil Painting"
    description = "Painterly oil painting effect"
    
    parameters = {
        'radius': {
            'type': 'float',
            'default': 3.0,
            'min': 1.0,
            'max': 10.0,
            'label': 'Brush Size'
        },
        'sigma': {
            'type': 'float',
            'default': 1.0,
            'min': 0.5,
            'max': 5.0,
            'label': 'Paint Thickness'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            img.oil_paint(radius=self.params['radius'], sigma=self.params['sigma'])
            result = self._wand_to_numpy(img)
        
        return result


class CharcoalEffect(ImageMagickEffect):
    """Charcoal sketch effect"""
    
    name = "Charcoal"
    description = "Charcoal drawing effect"
    
    parameters = {
        'radius': {
            'type': 'float',
            'default': 2.0,
            'min': 0.5,
            'max': 10.0,
            'label': 'Line Thickness'
        },
        'sigma': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 5.0,
            'label': 'Detail'
        },
        'color': {
            'type': 'bool',
            'default': False,
            'label': 'Preserve Color'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            if not self.params['color']:
                img.charcoal(radius=self.params['radius'], sigma=self.params['sigma'])
            else:
                # Preserve color by applying to lightness only
                with img.clone() as gray:
                    gray.transform_colorspace('hsl')
                    gray.charcoal(radius=self.params['radius'], sigma=self.params['sigma'])
                    
                    # Blend charcoal texture with color
                    img.composite(gray, operator='multiply')
            
            result = self._wand_to_numpy(img)
        
        return result


class SketchEffect(ImageMagickEffect):
    """Pencil sketch effect"""
    
    name = "Sketch"
    description = "Pencil sketch drawing"
    
    parameters = {
        'radius': {
            'type': 'float',
            'default': 0.0,
            'min': 0.0,
            'max': 10.0,
            'label': 'Line Width'
        },
        'sigma': {
            'type': 'float',
            'default': 1.0,
            'min': 0.1,
            'max': 5.0,
            'label': 'Softness'
        },
        'angle': {
            'type': 'float',
            'default': 45.0,
            'min': 0.0,
            'max': 360.0,
            'label': 'Stroke Angle'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            img.sketch(
                radius=self.params['radius'],
                sigma=self.params['sigma'],
                angle=self.params['angle']
            )
            result = self._wand_to_numpy(img)
        
        return result


class PosterizeEffect(ImageMagickEffect):
    """Posterize/quantize colors"""
    
    name = "Posterize"
    description = "Reduce color levels for poster effect"
    
    parameters = {
        'levels': {
            'type': 'int',
            'default': 4,
            'min': 2,
            'max': 16,
            'label': 'Color Levels'
        },
        'dither': {
            'type': 'bool',
            'default': False,
            'label': 'Dither'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            if self.params['dither']:
                img.posterize(levels=self.params['levels'], dither='riemersma')
            else:
                img.posterize(levels=self.params['levels'])
            
            result = self._wand_to_numpy(img)
        
        return result


# ============================================================================
# COMPOSITING & BLENDING
# ============================================================================

class VignetteEffect(ImageMagickEffect):
    """Vignette darkening effect"""
    
    name = "Vignette"
    description = "Darkened corners effect"
    
    parameters = {
        'x': {
            'type': 'float',
            'default': 0.0,
            'min': -100.0,
            'max': 100.0,
            'label': 'Horizontal Offset'
        },
        'y': {
            'type': 'float',
            'default': 0.0,
            'min': -100.0,
            'max': 100.0,
            'label': 'Vertical Offset'
        },
        'radius': {
            'type': 'float',
            'default': 0.0,
            'min': 0.0,
            'max': 100.0,
            'label': 'Inner Radius'
        },
        'strength': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 2.0,
            'label': 'Strength'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            img.vignette(
                radius=float(self.params['radius']),
                sigma=float(self.params['strength'] * 10),
                x=int(self.params['x']),
                y=int(self.params['y'])
            )
            result = self._wand_to_numpy(img)
        
        return result


class TextOverlayEffect(ImageMagickEffect):
    """Add text overlay to images"""
    
    name = "Text Overlay"
    description = "Add customizable text"
    
    parameters = {
        'text': {
            'type': 'string',
            'default': 'Sample Text',
            'label': 'Text'
        },
        'font_size': {
            'type': 'int',
            'default': 48,
            'min': 12,
            'max': 200,
            'label': 'Font Size'
        },
        'x': {
            'type': 'float',
            'default': 0.5,
            'min': 0.0,
            'max': 1.0,
            'label': 'X Position'
        },
        'y': {
            'type': 'float',
            'default': 0.5,
            'min': 0.0,
            'max': 1.0,
            'label': 'Y Position'
        },
        'color_r': {
            'type': 'int',
            'default': 255,
            'min': 0,
            'max': 255,
            'label': 'Color R'
        },
        'color_g': {
            'type': 'int',
            'default': 255,
            'min': 0,
            'max': 255,
            'label': 'Color G'
        },
        'color_b': {
            'type': 'int',
            'default': 255,
            'min': 0,
            'max': 255,
            'label': 'Color B'
        },
        'opacity': {
            'type': 'float',
            'default': 1.0,
            'min': 0.0,
            'max': 1.0,
            'label': 'Opacity'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            # Create drawing context
            with Drawing() as draw:
                draw.font_size = self.params['font_size']
                draw.fill_color = Color(
                    f"rgb({self.params['color_r']},{self.params['color_g']},{self.params['color_b']})"
                )
                draw.fill_opacity = self.params['opacity']
                draw.text_alignment = 'center'
                
                # Calculate position
                x = int(img.width * self.params['x'])
                y = int(img.height * self.params['y'])
                
                # Draw text
                draw.text(x, y, self.params['text'])
                draw(img)
            
            result = self._wand_to_numpy(img)
        
        return result


class PolaroidEffect(ImageMagickEffect):
    """Polaroid photo frame effect"""
    
    name = "Polaroid"
    description = "Instant photo frame"
    
    parameters = {
        'angle': {
            'type': 'float',
            'default': 0.0,
            'min': -45.0,
            'max': 45.0,
            'label': 'Rotation'
        },
        'caption': {
            'type': 'string',
            'default': '',
            'label': 'Caption'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            # Apply polaroid effect
            img.polaroid(angle=self.params['angle'], caption=self.params['caption'])
            
            # Resize to original dimensions (polaroid adds border)
            img.resize(width=frame.shape[1], height=frame.shape[0])
            
            result = self._wand_to_numpy(img)
        
        return result


# ============================================================================
# DISTORTION & MORPHOLOGY
# ============================================================================

class ImplodeEffect(ImageMagickEffect):
    """Implode/explode distortion"""
    
    name = "Implode"
    description = "Spherical implosion distortion"
    
    parameters = {
        'amount': {
            'type': 'float',
            'default': 0.5,
            'min': -2.0,
            'max': 2.0,
            'label': 'Amount'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            img.implode(amount=self.params['amount'])
            result = self._wand_to_numpy(img)
        
        return result


class WaveDistortionEffect(ImageMagickEffect):
    """Sine wave distortion"""
    
    name = "Wave Distortion"
    description = "Wavy distortion effect"
    
    parameters = {
        'amplitude': {
            'type': 'float',
            'default': 10.0,
            'min': 0.0,
            'max': 100.0,
            'label': 'Amplitude'
        },
        'wavelength': {
            'type': 'float',
            'default': 50.0,
            'min': 10.0,
            'max': 200.0,
            'label': 'Wavelength'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            img.wave(
                amplitude=self.params['amplitude'],
                wave_length=self.params['wavelength']
            )
            img.resize(width=frame.shape[1], height=frame.shape[0])
            result = self._wand_to_numpy(img)
        
        return result


class SwirlEffect(ImageMagickEffect):
    """Swirl/twirl distortion"""
    
    name = "Swirl"
    description = "Rotational swirl effect"
    
    parameters = {
        'degree': {
            'type': 'float',
            'default': 90.0,
            'min': -360.0,
            'max': 360.0,
            'label': 'Degrees'
        }
    }
    
    def process_frame(self, frame: np.ndarray, frame_index: int = -1) -> np.ndarray:
        if frame is None:
            return None
        
        with self._numpy_to_wand(frame) as img:
            img.swirl(degree=self.params['degree'])
            result = self._wand_to_numpy(img)
        
        return result


# Export all effects
__all__ = [
    'ImageMagickEffect',
    'ColorGradingEffect',
    'LUTEffect',
    'ToneMappingEffect',
    'OilPaintingEffect',
    'CharcoalEffect',
    'SketchEffect',
    'PosterizeEffect',
    'VignetteEffect',
    'TextOverlayEffect',
    'PolaroidEffect',
    'ImplodeEffect',
    'WaveDistortionEffect',
    'SwirlEffect'
]

