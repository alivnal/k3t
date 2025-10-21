# Video Processor - Real-time Node-based Video Effects

[![Python](https://img.shields.io/badge/Python-3.11%2B-blue)](https://www.python.org/)
[![PyQt5](https://img.shields.io/badge/GUI-PyQt5-green)](https://www.riverbankcomputing.com/software/pyqt/)
[![OpenCV](https://img.shields.io/badge/Vision-OpenCV-red)](https://opencv.org/)
[![ModernGL](https://img.shields.io/badge/GPU-ModernGL-orange)](https://moderngl.readthedocs.io/)

Real-time video effects processor with a node-based visual editor. Connect video sources, effects, and outputs using an intuitive drag-and-drop interface.

##  Features

-  **Real-time Video Processing** - Process video at 10-15 FPS with optimizations
-  **Node-based Workflow** - Visual programming with drag-and-drop connections
-  **53+ Effects** - OpenCV, ImageMagick, GPU shaders, and procedural effects
-  **GPU Acceleration** - GLSL shaders for high-performance effects
-  **Live Parameter Control** - Adjust effect parameters in real-time
-  **Plugin System** - Easy to extend with custom effects

##  Quick Start

### Installation

```bash
# Clone repository
git clone <repository-url>
cd video-processor-python

# Install dependencies
pip install -r requirements.txt

# Run application
python main.py
```

### Basic Usage

1. **Add Video Source** - Click " Video Source" and load a video file
2. **Add Effects** - Choose from the " Add Effect" menu
3. **Add Output** - Click " Output" to preview results
4. **Connect Nodes** - Drag from output ports (right) to input ports (left)
5. **Adjust Parameters** - Use sliders to control effect settings

##  Project Structure

```
video-processor-python/
 main.py                 # Application entry point
 requirements.txt        # Python dependencies
 .gitignore             # Git ignore rules

 core/                  # Core systems
    op_system.py      # Operation system

 gui/                   # User interface
    main_window.py    # Main application window
    node_graph.py     # Node graph widget
    dark_theme.py     # Dark theme stylesheet

 nodes/                 # Node implementations
    ported_node.py    # Base port-based node
    port_types.py     # Port type definitions
    video_source.py   # Video input node
    output_node.py    # Video output/preview node
    effect_nodes.py   # Effect node factory

 plugins/               # Effect plugins
    basic_effects.py          # Basic image effects
    opencv_advanced_effects.py # OpenCV effects
    glsl_shaders.py           # GPU shader effects
    imagemagick_effects.py    # ImageMagick effects
    procedural_effects.py     # Procedural generators
    ...

 video/                 # Video processing
    plugin_manager.py # Plugin loading system
    gpu_processor.py  # GPU shader processor
    effects.py        # Base effect classes

 tests/                 # Test files
 docs/                  # Documentation
 examples/              # Example scripts
```

##  Available Effects

### OpenCV (Computer Vision)
- Canny Edges
- Bilateral Filter
- Morphology Operations
- Optical Flow
- Color Space Conversions

### GPU Shaders (GLSL)
- Chromatic Aberration
- Kaleidoscope
- Mirror Effects
- Pixelation
- Tunnel Vision

### ImageMagick
- Charcoal
- Oil Painting
- Sketch
- Polaroid
- Implode/Explode

### Procedural
- Mandelbrot Set
- Julia Set
- Perlin Noise
- Voronoi Cells
- Checkerboard

### Basic
- Blur, Sharpen
- Invert, Grayscale
- Edge Detect
- RGB Split
- Color adjustments

##  Performance Optimizations

The application includes several performance optimizations:

- **Video Downscaling** - 50% resolution (4x faster)
- **Frame Skipping** - Process every 3rd frame (3x faster)
- **Fast Interpolation** - INTER_NEAREST for resizing
- **Silent Mode** - No debug logging during processing

**Expected Performance:** 10-15 FPS on Full HD video with effects

##  Configuration

Edit `nodes/video_source.py` to adjust downscale factor:
```python
self.downscale_factor = 0.5  # 50% size (default)
```

Edit `nodes/output_node.py` to adjust frame skipping:
```python
if self.frame_skip % 3 != 0:  # Every 3rd frame (default)
```

##  Documentation

See `docs/` directory for detailed documentation:
- Architecture guides
- Feature documentation
- Implementation details
- Version history

##  Contributing

Contributions are welcome! Please feel free to submit pull requests.

##  License

[Your License Here]

##  Acknowledgments

- PyQt5 for the GUI framework
- OpenCV for computer vision
- ModernGL for GPU acceleration
- NumPy for array operations
