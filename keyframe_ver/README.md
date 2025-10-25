# Video Processor

A node-based video effects editor with keyframe animation support built with PyQt5.

## Features

- **Node-based Effects Pipeline**: Visual node editor for chaining video effects
- **Keyframe Animation**: Timeline-based animation with multiple interpolation modes
- **Real-time Preview**: Live parameter updates during animation playback
- **Plugin System**: Extensible effects architecture
- **PyQt5 GUI**: Modern, responsive interface

## Installation

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Run the application:
```bash
python main.py
```

## Project Structure

```
src/
├── gui/                 # Main GUI components
│   └── main_window.py   # Main application window
├── nodes/               # Node system
│   ├── node_graph.py    # Node graph widget
│   ├── ported_node.py   # Base node classes
│   └── effect_nodes.py  # Effect node implementations
├── animation/           # Animation system
│   ├── keyframe.py      # Keyframe and animation logic
│   └── timeline.py      # Timeline widget
├── effects/             # Video effects
└── plugins/             # Plugin system
```

## Usage

1. **Efekt Ekleme**: Node kütüphanesinden efektleri çift tıklayarak grafiğe ekleyin.
2. **Bağlantı Oluşturma**: Bir çıkış portundan bir giriş portuna tıklayıp sürükleyerek bağlantı oluşturun.
3. **Animasyon**: Efekt parametrelerine sağ tıklayarak animasyon parçasına bağlayın.
4. **Zaman Çizelgesi**: Zaman çizelgesinde anahtar kareler ekleyin, düzenleyin ve oynatımı kontrol edin.

## Development

Proje modüler bir mimari kullanır:

- **Arayüz Katmanı**: PyQt5 ile modern arayüz
- **Node Sistemi**: Portlar ve bağlantılar ile görsel programlama
- **Animasyon Sistemi**: Anahtar kare tabanlı parametre animasyonu
- **Efekt Sistemi**: Eklenti tabanlı video işleme efektleri

## Requirements

- Python 3.8+
- PyQt5
- NumPy
- OpenCV
- Pillow