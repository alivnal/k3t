"""
Simple Node Workflow Test
Tests basic node system functionality
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np
import cv2

# Initialize Qt for node system (nodes use QObject)
try:
    from PyQt6.QtWidgets import QApplication
except ImportError:
    from PySide6.QtWidgets import QApplication
import sys as qt_sys
app = QApplication(qt_sys.argv)

print("\n" + "="*70)
print("              NODE WORKFLOW TEST")
print("="*70)

print("\n[1/5] Testing Module Imports...")
try:
    from nodes.base_node import BaseNode
    print("  [OK] BaseNode")
    from nodes.ported_node import PortedNode
    print("  [OK] PortedNode")
    from nodes.effect_nodes import EffectNodeBase, EffectNodeFactory
    print("  [OK] EffectNodeBase, EffectNodeFactory")
    print("  [SUCCESS] All node modules imported\n")
except Exception as e:
    print(f"  [FAIL] Import error: {e}")
    sys.exit(1)

print("[2/5] Testing Node Creation...")
try:
    # Create a simple effect node
    factory = EffectNodeFactory()
    print(f"  [OK] EffectNodeFactory created")
    print(f"  [INFO] Factory has {len(dir(factory))} methods")
    print("  [SUCCESS] Node creation works\n")
except Exception as e:
    print(f"  [FAIL] Creation error: {e}\n")
    sys.exit(1)

print("[3/5] Testing Port System...")
try:
    # Test creating a node with ports
    class TestNode(PortedNode):
        def __init__(self):
            super().__init__()
            self.name = "TestNode"
            self.add_input("input_frame", "Image")
            self.add_output("output_frame", "Image")
            
        def compute(self):
            # Pass through
            frame = self.get_input_value("input_frame")
            self.set_output_value("output_frame", frame)
            return True
    
    node = TestNode()
    print(f"  [OK] Node created with {len(node.inputs)} inputs, {len(node.outputs)} outputs")
    print(f"  [OK] Input port: {list(node.inputs.keys())}")
    print(f"  [OK] Output port: {list(node.outputs.keys())}")
    print("  [SUCCESS] Port system works\n")
except Exception as e:
    print(f"  [FAIL] Port error: {e}\n")
    sys.exit(1)

print("[4/5] Testing Data Flow...")
try:
    # Create test frame
    test_frame = np.zeros((100, 100, 3), dtype=np.uint8)
    test_frame[25:75, 25:75] = [0, 255, 0]  # Green square
    
    # Set input
    node.set_input_value("input_frame", test_frame)
    print(f"  [OK] Input set: {test_frame.shape}")
    
    # Compute
    result = node.compute()
    print(f"  [OK] Compute result: {result}")
    
    # Get output
    output_frame = node.get_output_value("output_frame")
    print(f"  [OK] Output retrieved: {output_frame.shape if output_frame is not None else None}")
    
    # Verify
    if output_frame is not None and np.array_equal(test_frame, output_frame):
        print("  [OK] Data matches (pass-through successful)")
        print("  [SUCCESS] Data flow works\n")
    else:
        print("  [FAIL] Data mismatch\n")
        sys.exit(1)
except Exception as e:
    print(f"  [FAIL] Data flow error: {e}\n")
    sys.exit(1)

print("[5/5] Testing Node Connection...")
try:
    # Create second node
    node2 = TestNode()
    node2.name = "TestNode2"
    
    # Connect nodes
    node.outputs["output_frame"].connect(node2.inputs["input_frame"])
    print(f"  [OK] Connected: {node.name} -> {node2.name}")
    
    # Flow data through chain
    node.set_input_value("input_frame", test_frame)
    node.compute()
    
    # Second node should get data from first node's output
    node2.compute()
    final_output = node2.get_output_value("output_frame")
    
    if final_output is not None and np.array_equal(test_frame, final_output):
        print(f"  [OK] Data flowed through chain: Node1 -> Node2")
        print("  [SUCCESS] Node connection works\n")
    else:
        print("  [FAIL] Chain data mismatch\n")
        sys.exit(1)
except Exception as e:
    print(f"  [FAIL] Connection error: {e}\n")
    sys.exit(1)

print("="*70)
print("             ALL TESTS PASSED!")
print("="*70)
print("\n [OK] Module imports")
print(" [OK] Node creation")
print(" [OK] Port system")
print(" [OK] Data flow")
print(" [OK] Node connections")
print("\n[SUCCESS] Node workflow is functional!")
print("="*70 + "\n")
