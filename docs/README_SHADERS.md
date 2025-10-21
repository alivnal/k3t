# 🎨 Material Maker Style Video Processor

**Port-based node system with GPU-accelerated shader effects**

## ✨ Features

### 🔌 Port System (Material Maker Style)
- **Type-safe connections**: Port renkleriyle tip kontrolü
- **Color-coded ports**: 
  - ⚪ White: RGBA (video/image)
  - 🟢 Green: VIDEO
  - 🔵 Blue: FLOAT
  - 🟠 Orange: RGB
- **Drag-drop connections**: Output → Input sürükle
- **Bezier curves**: Smooth connection çizgileri
- **Auto-disconnect**: Input port'lar tek bağlantı

### 🎬 Scalable Output Node
- **Zoom controls**: 25% - 200% scale
- **Preset buttons**: 50%, 100%, 150%, 200%
- **Smooth slider**: İstediğin scale ayarla
- **Real-time 60 FPS**: TouchDesigner tarzı preview
- **FPS counter**: Gerçek zamanlı performans

### 🌀 GPU Shader Effects (10+ Shadertoy-compatible)

#### Distortion Effects
- **Wave Distortion**: Sine wave dalgaları
  - `amplitude`: Distortion gücü (0.0 - 0.5)
  - `frequency`: Dalga frekansı (1.0 - 50.0)
  - `speed`: Animasyon hızı (0.0 - 10.0)

- **Swirl**: Vortex döngü efekti
  - `strength`: Döngü gücü (0.0 - 20.0)
  - `radius`: Efekt yarıçapı (0.1 - 1.0)

- **RGB Split**: Chromatic aberration glitch
  - `offset`: Kanal ayrımı (0.0 - 0.1)
  - `angle`: Ayrım açısı (0° - 360°)

- **Glitch Blocks**: Dijital block glitch
  - `blockSize`: Block boyutu (10.0 - 200.0)
  - `intensity`: Glitch yoğunluğu (0.0 - 1.0)

#### Color Effects
- **Hue/Saturation**: HSV renk ayarı
  - `hue_shift`: Renk kayması (-1.0 - 1.0)
  - `saturation`: Doygunluk (0.0 - 3.0)

- **Color Invert**: Renk tersine çevirme
  - `intensity`: Ters çevirme gücü (0.0 - 1.0)

- **Vignette**: Kenar kararması
  - `intensity`: Karartma gücü (0.0 - 1.0)
  - `radius`: Karartma yarıçapı (0.1 - 2.0)

#### Stylization Effects
- **Edge Detect**: Sobel edge detection
  - `threshold`: Kenar eşiği (0.0 - 1.0)
  - `intensity`: Efekt yoğunluğu (0.0 - 1.0)

- **Posterize**: Renk seviyesi azaltma
  - `levels`: Renk seviyesi (2.0 - 32.0)

- **Oil Paint**: Yağlı boya efekti
  - `radius`: Fırça yarıçapı (1.0 - 10.0)
  - `levels`: Yoğunluk seviyeleri (2 - 8)

## 🚀 Usage

### Installation
```bash
cd C:\Users\ialiu\Desktop\video-processor-python
C:\Users\ialiu\Desktop\glitch_v1d30_new\.venv\Scripts\python.exe test_ported_nodes.py
```

### Workflow
1. **➕ Video Source**: Video dosyası yükle
2. **✨ Add Effect**: Menüden effect seç
   - 🎨 Basic Effects (Grayscale, Blur, Invert)
   - 🌀 Distortion (GPU) - Wave, Swirl, RGB Split, Glitch
   - 🎨 Color (GPU) - Hue/Sat, Invert, Vignette
   - ✨ Stylization (GPU) - Edge, Posterize, Oil Paint
3. **📺 Add Output**: Preview node ekle
4. **Connect**: Output port (sağ) → Input port (sol) sürükle
5. **Scale**: Output'u slider ile resize et
6. **Chain**: Birden fazla effect zincirle!

### Controls
- **Left Mouse**: Node/port sürükle
- **Right Mouse on Port**: Disconnect
- **Right Mouse on Node**: Delete node
- **Output Slider**: Preview scale (25% - 200%)
- **Preset Buttons**: Hızlı scale seç

## 🏗️ Architecture

### Node System
```python
# PortedNode base class
class PortedNode(QWidget):
    def setup_ports(self):
        self.add_input("in", PortType.VIDEO, "Input")
        self.add_output("out", PortType.VIDEO, "Output")
    
    def process(self, input_data):
        # Process and return
        return result
```

### Port Types
```python
class PortType:
    RGBA = "rgba"    # White - Video/Image
    RGB = "rgb"      # Orange - RGB
    FLOAT = "f"      # Blue - Float
    VIDEO = "video"  # Green - Video
    ANY = "any"      # Gray - Any type
```

### Shader Effects
```python
class MyShader(GLSLShaderEffect):
    fragment_shader = """
    #version 330
    uniform sampler2D u_texture;
    uniform float u_time;
    uniform float my_param;
    
    in vec2 v_texcoord;
    out vec4 fragColor;
    
    void main() {
        // Your shader code
        fragColor = texture(u_texture, v_texcoord);
    }
    """
    
    parameters = {
        "my_param": {
            "type": "float",
            "min": 0.0,
            "max": 1.0,
            "default": 0.5
        }
    }
```

## 📋 Files

### Core System
- `nodes/port_types.py` - Port tip sistemi
- `nodes/ported_node.py` - Base node class
- `gui/ported_node_graph.py` - Node graph manager
- `nodes/scalable_output.py` - Scalable output node

### Effects
- `plugins/advanced_glsl_shaders.py` - 10+ GPU shader effects
- `plugins/basic_effects.py` - CPU basic effects
- `nodes/example_nodes.py` - Example node implementations

### Test
- `test_ported_nodes.py` - Test application

## 🎯 Material Maker Features Implemented

✅ Port-based connection system  
✅ Type-safe port colors  
✅ `get_input_defs()` / `get_output_defs()` API  
✅ Bezier curve connections  
✅ Port hover detection  
✅ Context menu (delete)  
✅ Real-time preview  
✅ GPU shader pipeline  
✅ `.serialize()` / `.deserialize()`  

## 🔜 TODO

- [ ] Port groups (multi-port groups)
- [ ] MMGenGraph (subgraph nodes)
- [ ] Parameter UI controls (sliders per effect)
- [ ] Reroute nodes
- [ ] Buffer nodes (caching)
- [ ] Port previews (small thumbnails)
- [ ] Shader code generation view
- [ ] Export video functionality
- [ ] Load/Save graph (.mmg format)

## 📊 Performance

- **Real-time**: 60 FPS target
- **GPU Accelerated**: ModernGL + GLSL shaders
- **Scalable Output**: 25% - 200% zoom
- **Chain Processing**: Recursive node processing

## 🎨 Examples

### Basic Chain
```
Video Source → Grayscale → Output
```

### Multi-Effect Chain
```
Video Source → Wave Distortion → RGB Split → Vignette → Output
```

### Complex Chain
```
Video Source → Swirl → Hue/Saturation → Edge Detect → Output (150%)
```

## 🐛 Debugging

Terminal output shows:
- `[PortedNodeGraph] Connected: X[0] -> Y[0]` - Bağlantılar
- `[VideoSourceNode] Loaded: path` - Video yükleme
- `[ScalableOutputNode] Resized to WxH` - Output resize
- FPS counter on output node

## 💡 Tips

1. **Shader Performance**: GPU effects daha hızlı
2. **Output Scale**: Küçük scale = daha yüksek FPS
3. **Chain Order**: Effect sırası önemli!
4. **Port Colors**: Uyumsuz tipleri bağlayamazsın
5. **Right-click**: Delete veya disconnect için

---

**Material Maker inspired, GPU accelerated, real-time video processing!** 🚀
