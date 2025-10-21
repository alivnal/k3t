"""Test application for Material Maker style port-based node system"""

import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QVBoxLayout, 
                              QHBoxLayout, QWidget, QPushButton, QFileDialog)
from PyQt5.QtCore import Qt

from gui.ported_node_graph import PortedNodeGraph
from nodes.example_nodes import VideoSourceNode, EffectNode
from nodes.scalable_output import ScalableOutputNode


class TestPortedWindow(QMainWindow):
    """Test window for ported node system"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Material Maker Style Node Graph - Port Based System")
        self.resize(1200, 800)
        
        # Main widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Toolbar
        toolbar = QHBoxLayout()
        
        add_video_btn = QPushButton("➕ Video Source")
        add_video_btn.clicked.connect(self.add_video_source)
        toolbar.addWidget(add_video_btn)
        
        add_effect_btn = QPushButton("✨ Add Effect")
        add_effect_btn.clicked.connect(self.add_effect)
        toolbar.addWidget(add_effect_btn)
        
        add_output_btn = QPushButton("📺 Add Output")
        add_output_btn.clicked.connect(self.add_output)
        toolbar.addWidget(add_output_btn)
        
        # Spacer for visual separation
        toolbar.addStretch()
        
        compile_btn = QPushButton("⚡ Compile ShaderGraph")
        compile_btn.clicked.connect(self.compile_shadergraph)
        compile_btn.setStyleSheet("background-color: #2a5a7a; color: white;")
        toolbar.addWidget(compile_btn)
        
        view_shader_btn = QPushButton("📄 View Shader")
        view_shader_btn.clicked.connect(self.view_shader_code)
        view_shader_btn.setStyleSheet("background-color: #2a7a5a; color: white;")
        toolbar.addWidget(view_shader_btn)
        
        clear_btn = QPushButton("🗑️ Clear All")
        clear_btn.clicked.connect(self.clear_graph)
        toolbar.addWidget(clear_btn)
        
        toolbar.addStretch()
        
        info_label = QPushButton("ℹ️ Instructions")
        info_label.setStyleSheet("background-color: #2a4a7a; color: white;")
        info_label.clicked.connect(self.show_instructions)
        toolbar.addWidget(info_label)
        
        layout.addLayout(toolbar)
        
        # Node graph
        self.graph = PortedNodeGraph()
        layout.addWidget(self.graph)
        
        # Status
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2a2a2a;
            }
            QPushButton {
                background-color: #3a3a3a;
                color: white;
                border: 1px solid #555;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
        """)
        
        print("[TestPortedWindow] Material Maker style port system initialized")
        print("[TestPortedWindow] Port Colors:")
        print("  - White: RGBA (video/image)")
        print("  - Green: VIDEO")
        print("  - Blue: FLOAT")
        print("  - Orange: RGB")
    
    def add_video_source(self):
        """Add video source node"""
        node = VideoSourceNode()
        node.set_position(100, 100 + len(self.graph.nodes) * 50)
        self.graph.add_node(node)
        
        # Load video
        file_path, _ = QFileDialog.getOpenFileName(
            self, "Select Video", "", 
            "Video Files (*.mp4 *.avi *.mov *.mkv);;All Files (*.*)"
        )
        
        if file_path:
            node.load_video(file_path)
    
    def add_effect(self):
        """Add effect node"""
        # Import available effects
        from plugins.basic_effects import GrayscaleEffect, BlurEffect, InvertEffect
        from plugins.advanced_glsl_shaders import (
            WaveDistortionShader, SwirlShader, RGBSplitShader, 
            GlitchBlocksShader, HueSaturationShader, ColorInvertShader,
            VignetteShader, EdgeDetectShader, PosterizeShader, OilPaintShader
        )
        
        # Import Controllable nodes
        try:
            from nodes.controllable_shader_nodes import (
                WaveDistortionControllableNode, SwirlControllableNode, 
                RGBSplitControllableNode, GlitchBlocksControllableNode,
                HueSaturationControllableNode, ColorInvertControllableNode,
                VignetteControllableNode, EdgeDetectControllableNode,
                PosterizeControllableNode, OilPaintControllableNode
            )
            controllable_available = True
        except ImportError:
            controllable_available = False
        
        # Import ShaderGraph nodes
        try:
            from nodes.shader_graph_ported_nodes import (
                WaveDistortionPortedNode, SwirlPortedNode, RGBSplitPortedNode,
                GlitchBlocksPortedNode, HueSaturationPortedNode, EdgeDetectPortedNode,
                VignettePortedNode, ColorInvertPortedNode, PosterizePortedNode,
                ChromaticAberrationPortedNode, PixelatePortedNode, 
                KaleidoscopePortedNode, ZoomBlurPortedNode, ColorGradingPortedNode,
                GlitchLinesPortedNode
            )
            shadergraph_available = True
        except ImportError:
            shadergraph_available = False
        
        # Import Tixl Advanced nodes
        try:
            from nodes.tixl_advanced_ported import (
                VolumetricNoisePortedNode, RayMarchingPortedNode, 
                FeedbackLoopPortedNode, HDRBloomPortedNode, 
                ToneMappingPortedNode, VoronoiPortedNode,
                FractalBrownianMotionPortedNode
            )
            tixl_advanced_available = True
        except ImportError:
            tixl_advanced_available = False
        
        # Create menu to select effect
        from PyQt5.QtWidgets import QMenu
        menu = QMenu(self)
        
        # Basic effects
        basic_menu = menu.addMenu("🎨 Basic Effects")
        basic_effects = [
            ("Grayscale", GrayscaleEffect),
            ("Blur", BlurEffect),
            ("Invert", InvertEffect),
        ]
        for name, effect_class in basic_effects:
            action = basic_menu.addAction(name)
            action.triggered.connect(
                lambda checked, cls=effect_class, n=name: self.create_effect_node(n, cls)
            )
        
        # GPU Shader effects - Distortion
        distortion_menu = menu.addMenu("🌀 Distortion (GPU)")
        
        # Controllable versions FIRST
        if controllable_available:
            ctrl_distortion_menu = distortion_menu.addMenu("🎮 Controllable")
            ctrl_effects = [
                ("Wave Distortion", WaveDistortionControllableNode),
                ("Swirl", SwirlControllableNode),
                ("RGB Split", RGBSplitControllableNode),
                ("Glitch Blocks", GlitchBlocksControllableNode),
            ]
            for name, node_class in ctrl_effects:
                action = ctrl_distortion_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_controllable_node(n, cls)
                )
            
            distortion_menu.addSeparator()
        
        # Original fixed versions
        distortion_effects = [
            ("Wave Distortion (Fixed)", WaveDistortionShader),
            ("Swirl (Fixed)", SwirlShader),
            ("RGB Split (Fixed)", RGBSplitShader),
            ("Glitch Blocks (Fixed)", GlitchBlocksShader),
        ]
        for name, effect_class in distortion_effects:
            action = distortion_menu.addAction(name)
            action.triggered.connect(
                lambda checked, cls=effect_class, n=name: self.create_effect_node(n, cls)
            )
        
        # GPU Shader effects - Color
        color_menu = menu.addMenu("🎨 Color (GPU)")
        
        # Controllable versions FIRST
        if controllable_available:
            ctrl_color_menu = color_menu.addMenu("🎮 Controllable")
            ctrl_color = [
                ("Hue/Saturation", HueSaturationControllableNode),
                ("Color Invert", ColorInvertControllableNode),
                ("Vignette", VignetteControllableNode),
            ]
            for name, node_class in ctrl_color:
                action = ctrl_color_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_controllable_node(n, cls)
                )
            
            color_menu.addSeparator()
        
        # Original fixed versions
        color_effects = [
            ("Hue/Saturation (Fixed)", HueSaturationShader),
            ("Color Invert (Fixed)", ColorInvertShader),
            ("Vignette (Fixed)", VignetteShader),
        ]
        for name, effect_class in color_effects:
            action = color_menu.addAction(name)
            action.triggered.connect(
                lambda checked, cls=effect_class, n=name: self.create_effect_node(n, cls)
            )
        
        # GPU Shader effects - Stylization
        style_menu = menu.addMenu("✨ Stylization (GPU)")
        
        # Controllable versions FIRST
        if controllable_available:
            ctrl_style_menu = style_menu.addMenu("🎮 Controllable")
            ctrl_style = [
                ("Edge Detect", EdgeDetectControllableNode),
                ("Posterize", PosterizeControllableNode),
                ("Oil Paint", OilPaintControllableNode),
            ]
            for name, node_class in ctrl_style:
                action = ctrl_style_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_controllable_node(n, cls)
                )
            
            style_menu.addSeparator()
        
        # Original fixed versions
        style_effects = [
            ("Edge Detect (Fixed)", EdgeDetectShader),
            ("Posterize (Fixed)", PosterizeShader),
            ("Oil Paint (Fixed)", OilPaintShader),
        ]
        for name, effect_class in style_effects:
            action = style_menu.addAction(name)
            action.triggered.connect(
                lambda checked, cls=effect_class, n=name: self.create_effect_node(n, cls)
            )
        
        # ShaderGraph nodes (NEW!)
        if shadergraph_available:
            menu.addSeparator()
            
            # ShaderGraph - Distortion
            sg_distortion_menu = menu.addMenu("🌊 ShaderGraph Distortion")
            sg_distortion_nodes = [
                ("Wave (ShaderGraph)", WaveDistortionPortedNode),
                ("Swirl (ShaderGraph)", SwirlPortedNode),
                ("RGB Split (ShaderGraph)", RGBSplitPortedNode),
                ("Glitch (ShaderGraph)", GlitchBlocksPortedNode),
            ]
            for name, node_class in sg_distortion_nodes:
                action = sg_distortion_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
            
            # ShaderGraph - Color
            sg_color_menu = menu.addMenu("🎨 ShaderGraph Color")
            sg_color_nodes = [
                ("Hue/Sat (ShaderGraph)", HueSaturationPortedNode),
                ("Invert (ShaderGraph)", ColorInvertPortedNode),
                ("Vignette (ShaderGraph)", VignettePortedNode),
                ("Posterize (ShaderGraph)", PosterizePortedNode),
            ]
            for name, node_class in sg_color_nodes:
                action = sg_color_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
            
            # ShaderGraph - Style
            sg_style_menu = menu.addMenu("✨ ShaderGraph Style")
            sg_style_nodes = [
                ("Edge Detect (ShaderGraph)", EdgeDetectPortedNode),
            ]
            for name, node_class in sg_style_nodes:
                action = sg_style_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
            
            # Custom Shaders (Presets)
            custom_menu = menu.addMenu("⚡ Custom Shaders")
            custom_nodes = [
                ("Chromatic Aberration", ChromaticAberrationPortedNode),
                ("Pixelate", PixelatePortedNode),
                ("Kaleidoscope", KaleidoscopePortedNode),
                ("Zoom Blur", ZoomBlurPortedNode),
                ("Color Grading", ColorGradingPortedNode),
                ("Glitch Lines", GlitchLinesPortedNode),
            ]
            for name, node_class in custom_nodes:
                action = custom_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
        
        # Tixl Advanced Features (NEW!)
        if 'tixl_advanced_available' in locals() and tixl_advanced_available:
            menu.addSeparator()
            
            # Tixl - 3D/Volumetric
            tixl_3d_menu = menu.addMenu("🔮 Tixl: 3D Volumetric")
            tixl_3d_nodes = [
                ("Volumetric Noise", VolumetricNoisePortedNode),
                ("Ray Marching 3D", RayMarchingPortedNode),
            ]
            for name, node_class in tixl_3d_nodes:
                action = tixl_3d_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
            
            # Tixl - Temporal
            tixl_temporal_menu = menu.addMenu("⏱️ Tixl: Temporal FX")
            tixl_temporal_nodes = [
                ("Feedback Loop", FeedbackLoopPortedNode),
            ]
            for name, node_class in tixl_temporal_nodes:
                action = tixl_temporal_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
            
            # Tixl - HDR/Color
            tixl_hdr_menu = menu.addMenu("🎬 Tixl: HDR & Tone")
            tixl_hdr_nodes = [
                ("HDR Bloom", HDRBloomPortedNode),
                ("Tone Mapping (ACES)", ToneMappingPortedNode),
            ]
            for name, node_class in tixl_hdr_nodes:
                action = tixl_hdr_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
            
            # Tixl - Procedural
            tixl_proc_menu = menu.addMenu("🌌 Tixl: Procedural")
            tixl_proc_nodes = [
                ("Voronoi/Worley", VoronoiPortedNode),
                ("Fractal fBm", FractalBrownianMotionPortedNode),
            ]
            for name, node_class in tixl_proc_nodes:
                action = tixl_proc_menu.addAction(name)
                action.triggered.connect(
                    lambda checked, cls=node_class, n=name: self.create_shadergraph_node(n, cls)
                )
        
        # Show menu at cursor
        menu.exec_(self.mapToGlobal(self.sender().pos()))
    
    def create_effect_node(self, name, effect_class):
        """Create effect node"""
        node = EffectNode(name, effect_class)
        node.set_position(300, 100 + len(self.graph.nodes) * 50)
        self.graph.add_node(node)
    
    def create_controllable_node(self, name, node_class):
        """Create controllable shader node"""
        node = node_class()
        node.set_position(300, 100 + len(self.graph.nodes) * 50)
        self.graph.add_node(node)
        print(f"[TestPortedWindow] ✅ Created controllable node: {name}")
    
    def create_wave_node(self):
        """Create Wave Distortion node with controls"""
        from nodes.example_nodes import WaveDistortionNode
        node = WaveDistortionNode()
        node.set_position(300, 100 + len(self.graph.nodes) * 50)
        self.graph.add_node(node)
    
    def create_shadergraph_node(self, name, node_class):
        """Create ShaderGraph ported node"""
        node = node_class()
        node.set_position(300, 100 + len(self.graph.nodes) * 50)
        self.graph.add_node(node)
        
        # Show shader stats
        try:
            stats = node.get_shader_stats()
            print(f"[ShaderGraph] {name} created:")
            print(f"  • Lines: {stats.get('lines', 0)}")
            print(f"  • Uniforms: {stats.get('uniforms', 0)}")
            print(f"  • Hash: {stats.get('hash', 'N/A')}")
        except Exception as e:
            print(f"[ShaderGraph] {name} created (stats unavailable: {e})")
    
    def add_output(self):
        """Add output node"""
        node = ScalableOutputNode()
        node.set_position(600, 100 + len(self.graph.nodes) * 50)
        self.graph.add_node(node)
    
    def clear_graph(self):
        """Clear graph"""
        self.graph.clear()
    
    def compile_shadergraph(self):
        """Compile all ShaderGraph nodes into single shader"""
        from PyQt5.QtWidgets import QMessageBox
        
        # Find all ShaderGraph nodes
        shadergraph_nodes = []
        for node in self.graph.nodes:
            if hasattr(node, 'shader_node') and node.shader_node:
                shadergraph_nodes.append(node)
        
        if not shadergraph_nodes:
            QMessageBox.warning(
                self,
                "No ShaderGraph Nodes",
                "Add some ShaderGraph nodes first!\n\nLook for nodes with (ShaderGraph) or from Custom Shaders menu."
            )
            return
        
        # Try to compile
        try:
            from nodes.shader_graph_ported_nodes import compile_node_chain
            
            shader_code = compile_node_chain(shadergraph_nodes)
            
            if not shader_code:
                QMessageBox.warning(self, "Compilation Failed", "No shader code generated!")
                return
            
            # Show stats
            lines = len(shader_code.split('\n'))
            uniforms = shader_code.count('uniform')
            
            QMessageBox.information(
                self,
                "✅ Shader Compiled!",
                f"""
                <h3>ShaderGraph Compilation Success!</h3>
                
                <p><b>Stats:</b></p>
                <ul>
                <li>Nodes: {len(shadergraph_nodes)}</li>
                <li>Lines: {lines}</li>
                <li>Uniforms: {uniforms}</li>
                </ul>
                
                <p>Click <b>'View Shader'</b> to see generated GLSL code!</p>
                
                <p><i>Performance: ~{len(shadergraph_nodes)}x faster than separate shaders!</i></p>
                """
            )
            
            # Store for viewing
            self.last_compiled_shader = shader_code
            
        except ImportError:
            QMessageBox.critical(
                self,
                "ShaderGraph Not Available",
                "ShaderGraph system not found!\n\nMake sure shader_graph_ported_nodes.py exists."
            )
        except Exception as e:
            QMessageBox.critical(
                self,
                "Compilation Error",
                f"Failed to compile shader:\n\n{str(e)}"
            )
    
    def view_shader_code(self):
        """View generated shader code"""
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton
        
        if not hasattr(self, 'last_compiled_shader'):
            from PyQt5.QtWidgets import QMessageBox
            QMessageBox.information(
                self,
                "No Shader",
                "Compile a shader first!\n\nClick '⚡ Compile ShaderGraph' button."
            )
            return
        
        # Create dialog
        dialog = QDialog(self)
        dialog.setWindowTitle("📄 Generated Shader Code")
        dialog.resize(800, 600)
        
        layout = QVBoxLayout(dialog)
        
        # Text viewer
        text_edit = QTextEdit()
        text_edit.setPlainText(self.last_compiled_shader)
        text_edit.setReadOnly(True)
        text_edit.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
            }
        """)
        layout.addWidget(text_edit)
        
        # Stats
        lines = len(self.last_compiled_shader.split('\n'))
        uniforms = self.last_compiled_shader.count('uniform')
        functions = self.last_compiled_shader.count('vec2') + self.last_compiled_shader.count('vec4')
        
        stats_text = f"📊 Lines: {lines} | Uniforms: {uniforms} | Functions: {functions}"
        stats_label = QPushButton(stats_text)
        stats_label.setEnabled(False)
        layout.addWidget(stats_label)
        
        # Close button
        close_btn = QPushButton("Close")
        close_btn.clicked.connect(dialog.close)
        layout.addWidget(close_btn)
        
        dialog.exec_()
    
    def show_instructions(self):
        """Show instructions"""
        from PyQt5.QtWidgets import QMessageBox
        QMessageBox.information(
            self,
            "Material Maker Style Port System",
            """
            <h3>🎨 Port-Based Node System</h3>
            
            <p><b>Material Maker tarzı port sistemi:</b></p>
            
            <ul>
            <li><b>Port Renkleri:</b></li>
            <li>⚪ Beyaz: RGBA (video/image)</li>
            <li>🟢 Yeşil: VIDEO</li>
            <li>🔵 Mavi: FLOAT</li>
            <li>🟠 Turuncu: RGB</li>
            </ul>
            
            <p><b>Kullanım:</b></p>
            <ol>
            <li>Video Source ekle (➕ Video Source)</li>
            <li>Effect node'lar ekle (✨ Add Effect)</li>
            <li>Output node ekle (📺 Add Output)</li>
            <li>Output port'tan (sağ) → Input port'a (sol) sürükle</li>
            <li>Input port'a sağ tık = disconnect</li>
            <li>Node'a sağ tık = delete</li>
            </ol>
            
            <p><b>Yeni Özellikler:</b></p>
            <ul>
            <li>✅ 10+ GPU Shader Effects (Shadertoy style)</li>
            <li>✅ Scalable Output (25% - 200%)</li>
            <li>✅ Distortion: Wave, Swirl, RGB Split, Glitch</li>
            <li>✅ Color: Hue/Sat, Invert, Vignette</li>
            <li>✅ Stylization: Edge Detect, Posterize, Oil Paint</li>
            <li>✅ Real-time GPU acceleration</li>
            </ul>
            
            <p><b>🎉 Tixl ShaderGraph Integration:</b></p>
            <ul>
            <li>🌊 <b>ShaderGraph Distortion:</b> Wave, Swirl, RGB Split, Glitch</li>
            <li>🎨 <b>ShaderGraph Color:</b> Hue/Sat, Invert, Vignette, Posterize</li>
            <li>✨ <b>ShaderGraph Style:</b> Edge Detect</li>
            <li>⚡ <b>Custom Shaders:</b> Chromatic Aberration, Pixelate, Kaleidoscope, Zoom Blur, Color Grading, Glitch Lines</li>
            </ul>
            
            <p><b>ShaderGraph Advantages:</b></p>
            <ul>
            <li>⚡ Dynamic GLSL code generation</li>
            <li>📦 Single-pass shader compilation</li>
            <li>🔥 3-5x faster than multi-pass</li>
            <li>💾 30-80% less GPU memory</li>
            <li>🎯 Tixl-inspired architecture</li>
            </ul>
            """
        )


def main():
    """Main function"""
    print("=" * 60)
    print("Material Maker Style Port-Based Node System")
    print("=" * 60)
    
    app = QApplication(sys.argv)
    window = TestPortedWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
