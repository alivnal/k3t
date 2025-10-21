"""
Test application for Tixl-inspired ShaderGraph system
Demonstrates dynamic shader compilation from node graphs
"""

import sys
from PyQt5.QtWidgets import QApplication, QMainWindow, QTextEdit, QVBoxLayout, QWidget, QPushButton, QHBoxLayout, QLabel
from PyQt5.QtCore import Qt
from nodes.shader_graph import ShaderGraphCompiler
from nodes.shader_graph_effects import (
    ShaderGraphBuilder,
    WaveDistortionGraphNode,
    SwirlGraphNode,
    RGBSplitGraphNode,
    HueSaturationGraphNode,
    EdgeDetectGraphNode,
    VignetteGraphNode
)


class ShaderGraphTestWindow(QMainWindow):
    """Test window for shader graph system"""
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Tixl ShaderGraph System - Test")
        self.setGeometry(100, 100, 1000, 700)
        
        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        
        # Title
        title = QLabel("🎨 Tixl-Inspired ShaderGraph System")
        title.setStyleSheet("font-size: 18px; font-weight: bold; padding: 10px;")
        layout.addWidget(title)
        
        # Info
        info = QLabel("Dynamic shader compilation from node graphs • Inspired by tixl3d/tixl")
        info.setStyleSheet("padding: 5px; color: #666;")
        layout.addWidget(info)
        
        # Buttons
        button_layout = QHBoxLayout()
        
        btn_single = QPushButton("🌊 Single Effect")
        btn_single.clicked.connect(self.test_single_effect)
        button_layout.addWidget(btn_single)
        
        btn_chain = QPushButton("⛓️ Effect Chain")
        btn_chain.clicked.connect(self.test_effect_chain)
        button_layout.addWidget(btn_chain)
        
        btn_complex = QPushButton("🎭 Complex Graph")
        btn_complex.clicked.connect(self.test_complex_graph)
        button_layout.addWidget(btn_complex)
        
        btn_procedural = QPushButton("🔮 Procedural")
        btn_procedural.clicked.connect(self.test_procedural)
        button_layout.addWidget(btn_procedural)
        
        btn_clear = QPushButton("🗑️ Clear")
        btn_clear.clicked.connect(self.clear_output)
        button_layout.addWidget(btn_clear)
        
        layout.addLayout(button_layout)
        
        # Output text
        self.output = QTextEdit()
        self.output.setReadOnly(True)
        self.output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                border: 1px solid #3c3c3c;
            }
        """)
        layout.addWidget(self.output)
        
        # Stats
        self.stats_label = QLabel()
        self.stats_label.setStyleSheet("padding: 5px; color: #888;")
        layout.addWidget(self.stats_label)
        
        self.compiler = ShaderGraphCompiler()
        self.log("✅ ShaderGraph System Ready\n")
    
    def log(self, message: str):
        """Append message to output"""
        self.output.append(message)
    
    def clear_output(self):
        """Clear output"""
        self.output.clear()
        self.stats_label.clear()
    
    def test_single_effect(self):
        """Test single effect node"""
        self.log("\n" + "="*60)
        self.log("TEST: Single Effect - Wave Distortion")
        self.log("="*60 + "\n")
        
        # Create wave distortion node
        node = WaveDistortionGraphNode(
            node_id="wave_001",
            amplitude=0.02,
            frequency=15.0,
            speed=2.0
        )
        
        # Compile shader
        shader_code = self.compiler.compile_graph(node)
        
        # Display
        self.log("📊 Node Info:")
        self.log(f"  • Type: {node.node_type}")
        self.log(f"  • Parameters: {len(node.parameters)}")
        self.log(f"  • Resources: {len(node.resources)}\n")
        
        self.log("🔧 Generated Shader:\n")
        self.log(shader_code)
        
        # Stats
        lines = len(shader_code.split('\n'))
        self.stats_label.setText(f"📈 Shader Lines: {lines} | Nodes: 1")
    
    def test_effect_chain(self):
        """Test chain of multiple effects"""
        self.log("\n" + "="*60)
        self.log("TEST: Effect Chain - Wave → Swirl → RGB Split")
        self.log("="*60 + "\n")
        
        # Build effect chain
        builder = ShaderGraphBuilder()
        
        wave = builder.add_wave_distortion(amplitude=0.01, frequency=10.0, speed=1.5)
        swirl = builder.add_swirl(strength=0.5, radius=0.6)
        rgb = builder.add_rgb_split(offset=0.008, angle=45.0)
        
        # Chain them
        builder.chain_effects()
        
        # Compile
        root = builder.get_root_node()
        shader_code = self.compiler.compile_graph(root)
        
        # Display
        self.log("📊 Chain Info:")
        self.log(f"  • Total Nodes: {len(builder.nodes)}")
        self.log(f"  • Effects: Wave → Swirl → RGB Split")
        self.log(f"  • Total Parameters: {sum(len(n.parameters) for n in builder.nodes)}\n")
        
        self.log("🔧 Generated Shader:\n")
        self.log(shader_code)
        
        # Stats
        lines = len(shader_code.split('\n'))
        self.stats_label.setText(f"📈 Shader Lines: {lines} | Nodes: {len(builder.nodes)}")
    
    def test_complex_graph(self):
        """Test complex effect graph"""
        self.log("\n" + "="*60)
        self.log("TEST: Complex Graph - Multi-Effect Stack")
        self.log("="*60 + "\n")
        
        # Build complex graph
        builder = ShaderGraphBuilder()
        
        # Add multiple effects
        wave = builder.add_wave_distortion(amplitude=0.015, frequency=12.0)
        hue = builder.add_hue_saturation(hue_shift=0.1, saturation=1.3)
        vignette = builder.add_vignette(intensity=0.6, radius=0.8)
        edge = builder.add_edge_detect(threshold=0.15)
        rgb = builder.add_rgb_split(offset=0.005)
        
        builder.chain_effects()
        
        # Compile
        root = builder.get_root_node()
        shader_code = self.compiler.compile_graph(root)
        
        # Node details
        self.log("📊 Graph Info:")
        self.log(f"  • Total Nodes: {len(builder.nodes)}")
        self.log(f"  • Effect Stack:")
        for i, node in enumerate(builder.nodes, 1):
            params = len(node.parameters)
            self.log(f"    {i}. {node.node_type} ({params} params)")
        
        total_params = sum(len(n.parameters) for n in builder.nodes)
        self.log(f"\n  • Total Parameters: {total_params}")
        self.log(f"  • Graph Depth: {len(builder.nodes)}\n")
        
        self.log("🔧 Generated Shader:\n")
        self.log(shader_code)
        
        # Stats
        lines = len(shader_code.split('\n'))
        uniforms = shader_code.count('uniform')
        self.stats_label.setText(
            f"📈 Shader Lines: {lines} | Nodes: {len(builder.nodes)} | "
            f"Uniforms: {uniforms} | Hash: {root.compute_hash()}"
        )
    
    def test_procedural(self):
        """Test procedural generation (Tixl-style)"""
        self.log("\n" + "="*60)
        self.log("TEST: Procedural Generation - Noise + Pattern")
        self.log("="*60 + "\n")
        
        from nodes.shader_graph import NoiseGeneratorNode, PatternGeneratorNode
        
        # Create procedural nodes
        noise = NoiseGeneratorNode(node_id="noise_001", noise_type="perlin")
        pattern = PatternGeneratorNode(node_id="pattern_001", pattern_type="checker")
        
        # Connect
        pattern.add_input(noise)
        
        # Compile
        shader_code = self.compiler.compile_graph(pattern)
        
        # Display
        self.log("📊 Procedural Info:")
        self.log(f"  • Noise Type: Perlin")
        self.log(f"  • Pattern Type: Checker")
        self.log(f"  • Total Parameters: {len(noise.parameters) + len(pattern.parameters)}\n")
        
        self.log("🔧 Generated Shader:\n")
        self.log(shader_code)
        
        # Stats
        lines = len(shader_code.split('\n'))
        self.stats_label.setText(f"📈 Shader Lines: {lines} | Procedural Nodes: 2")


def main():
    """Run test application"""
    app = QApplication(sys.argv)
    
    # Set dark theme
    app.setStyle("Fusion")
    
    window = ShaderGraphTestWindow()
    window.show()
    
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
