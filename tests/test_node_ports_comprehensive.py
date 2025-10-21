"""
Test ALL nodes for port visibility and connectivity
"""

import sys
from pathlib import Path
from PyQt5.QtWidgets import QApplication

sys.path.insert(0, str(Path(__file__).parent))

print("=" * 80)
print("🔌 NODE PORT CONNECTIVITY TEST")
print("=" * 80)
print()

app = QApplication(sys.argv)

# Import all node types
from nodes.example_nodes import VideoSourceNode, WaveDistortionNode, EffectNode
from nodes.shader_graph_ported_nodes import (
    WaveDistortionPortedNode,
    SwirlPortedNode,
    RGBSplitPortedNode,
    GlitchBlocksPortedNode
)
from nodes.scalable_output import ScalableOutputNode

node_tests = [
    ('VideoSourceNode', VideoSourceNode),
    ('WaveDistortionNode', WaveDistortionNode),
    ('WaveDistortionPortedNode', WaveDistortionPortedNode),
    ('SwirlPortedNode', SwirlPortedNode),
    ('RGBSplitPortedNode', RGBSplitPortedNode),
    ('GlitchBlocksPortedNode', GlitchBlocksPortedNode),
    ('ScalableOutputNode', ScalableOutputNode),
]

results = {'passed': [], 'failed': []}

for name, NodeClass in node_tests:
    print(f"🧪 Testing: {name}")
    
    try:
        node = NodeClass()
        
        # Check ports
        input_count = len(node.input_ports)
        output_count = len(node.output_ports)
        
        print(f"   📍 Input ports: {input_count}")
        print(f"   📍 Output ports: {output_count}")
        
        # Check port positions
        for i, port in enumerate(node.input_ports):
            pos = node.get_input_port_local_pos(i)
            print(f"      • Input {i} ({port.name}): position {pos}")
        
        for i, port in enumerate(node.output_ports):
            pos = node.get_output_port_local_pos(i)
            print(f"      • Output {i} ({port.name}): position {pos}")
        
        # Check widget size
        print(f"   📏 Node size: {node.width}x{node.height}")
        
        # Validate
        if name == 'VideoSourceNode':
            if output_count == 1:
                print("   ✅ PASS: VideoSourceNode has 1 output")
                results['passed'].append(name)
            else:
                print(f"   ❌ FAIL: Expected 1 output, got {output_count}")
                results['failed'].append(name)
        elif name == 'ScalableOutputNode':
            if input_count == 1:
                print("   ✅ PASS: ScalableOutputNode has 1 input")
                results['passed'].append(name)
            else:
                print(f"   ❌ FAIL: Expected 1 input, got {input_count}")
                results['failed'].append(name)
        else:
            # Effect nodes should have 1 input and 1 output
            if input_count == 1 and output_count == 1:
                print("   ✅ PASS: Effect node has 1 input and 1 output")
                results['passed'].append(name)
            else:
                print(f"   ❌ FAIL: Expected 1 input + 1 output, got {input_count} + {output_count}")
                results['failed'].append(name)
        
        print()
        
    except Exception as e:
        print(f"   ❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        results['failed'].append(name)
        print()

print("=" * 80)
print("📋 PORT TEST SUMMARY")
print("=" * 80)
print(f"\n✅ PASSED: {len(results['passed'])}/{len(node_tests)} nodes")
for name in results['passed']:
    print(f"   • {name}")

if results['failed']:
    print(f"\n❌ FAILED: {len(results['failed'])} nodes")
    for name in results['failed']:
        print(f"   • {name}")

print("\n" + "=" * 80)

app.quit()
