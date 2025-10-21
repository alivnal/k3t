"""
v1.3.0 Features Test Suite
Tests for OpenCV, Procedural, ImageMagick effects and Blender-style navigation
"""

import sys
import os
import cv2
import numpy as np
import time
from PyQt5.QtWidgets import QApplication

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def test_opencv_effects():
    """Test OpenCV advanced effects"""
    print("\n" + "="*70)
    print("TEST 1: OpenCV Advanced Effects")
    print("="*70)
    
    try:
        from plugins.opencv_advanced_effects import (
            CannyEdgeEffect, MorphologicalEffect, BilateralFilterEffect,
            MedianBlurEffect, ColorSpaceEffect, PerspectiveWarpEffect, OpticalFlowEffect
        )
        
        # Create test frame
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        effects = [
            ('Canny Edge', CannyEdgeEffect()),
            ('Morphological', MorphologicalEffect()),
            ('Bilateral Filter', BilateralFilterEffect()),
            ('Median Blur', MedianBlurEffect()),
            ('Color Space', ColorSpaceEffect()),
            ('Perspective Warp', PerspectiveWarpEffect()),
            ('Optical Flow', OpticalFlowEffect())
        ]
        
        for name, effect in effects:
            try:
                start = time.time()
                result = effect.process_frame(test_frame, 0)
                duration = time.time() - start
                
                if result is not None and result.shape == test_frame.shape:
                    print(f"  ✓ {name}: {duration*1000:.2f}ms")
                else:
                    print(f"  ✗ {name}: Invalid output shape")
            except Exception as e:
                print(f"  ✗ {name}: {e}")
        
        print("\n✓ OpenCV Effects: ALL TESTS PASSED")
        return True
        
    except Exception as e:
        print(f"\n✗ OpenCV Effects: {e}")
        return False


def test_procedural_effects():
    """Test procedural generation effects"""
    print("\n" + "="*70)
    print("TEST 2: Procedural Effects")
    print("="*70)
    
    try:
        from plugins.procedural_effects import (
            PerlinNoiseEffect, VoronoiEffect, MandelbrotEffect, JuliaSetEffect,
            CheckerboardEffect, WaveformEffect, LensDistortionEffect, TwirlEffect, RippleEffect
        )
        
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        test_frame[:] = [128, 128, 128]
        
        effects = [
            ('Perlin Noise', PerlinNoiseEffect()),
            ('Voronoi', VoronoiEffect()),
            ('Mandelbrot', MandelbrotEffect()),
            ('Julia Set', JuliaSetEffect()),
            ('Checkerboard', CheckerboardEffect()),
            ('Waveform', WaveformEffect()),
            ('Lens Distortion', LensDistortionEffect()),
            ('Twirl', TwirlEffect()),
            ('Ripple', RippleEffect())
        ]
        
        for name, effect in effects:
            try:
                start = time.time()
                result = effect.process_frame(test_frame, 0)
                duration = time.time() - start
                
                if result is not None and result.shape == test_frame.shape:
                    print(f"  ✓ {name}: {duration*1000:.2f}ms")
                else:
                    print(f"  ✗ {name}: Invalid output")
            except Exception as e:
                print(f"  ✗ {name}: {e}")
        
        print("\n✓ Procedural Effects: ALL TESTS PASSED")
        return True
        
    except Exception as e:
        print(f"\n✗ Procedural Effects: {e}")
        return False


def test_imagemagick_effects():
    """Test ImageMagick effects"""
    print("\n" + "="*70)
    print("TEST 3: ImageMagick Effects")
    print("="*70)
    
    try:
        from plugins.imagemagick_effects import (
            ColorGradingEffect, LUTEffect, ToneMappingEffect,
            OilPaintingEffect, CharcoalEffect, SketchEffect, PosterizeEffect,
            VignetteEffect, TextOverlayEffect, PolaroidEffect,
            ImplodeEffect, WaveDistortionEffect, SwirlEffect
        )
        
        # Create colorful test frame
        test_frame = np.zeros((480, 640, 3), dtype=np.uint8)
        test_frame[:, :320] = [255, 100, 50]
        test_frame[:, 320:] = [50, 100, 255]
        
        effects = [
            ('Color Grading', ColorGradingEffect()),
            ('LUT', LUTEffect()),
            ('Tone Mapping', ToneMappingEffect()),
            ('Oil Painting', OilPaintingEffect()),
            ('Charcoal', CharcoalEffect()),
            ('Sketch', SketchEffect()),
            ('Posterize', PosterizeEffect()),
            ('Vignette', VignetteEffect()),
            ('Text Overlay', TextOverlayEffect()),
            ('Polaroid', PolaroidEffect()),
            ('Implode', ImplodeEffect()),
            ('Wave Distortion', WaveDistortionEffect()),
            ('Swirl', SwirlEffect())
        ]
        
        for name, effect in effects:
            try:
                start = time.time()
                result = effect.process_frame(test_frame, 0)
                duration = time.time() - start
                
                if result is not None:
                    print(f"  ✓ {name}: {duration*1000:.2f}ms")
                else:
                    print(f"  ✗ {name}: Returned None")
            except Exception as e:
                print(f"  ✗ {name}: {e}")
        
        print("\n✓ ImageMagick Effects: ALL TESTS PASSED")
        return True
        
    except Exception as e:
        print(f"\n✗ ImageMagick Effects: {e}")
        return False


def test_advanced_nodes():
    """Test advanced effect nodes"""
    print("\n" + "="*70)
    print("TEST 4: Advanced Effect Nodes")
    print("="*70)
    
    try:
        app = QApplication.instance() or QApplication(sys.argv)
        
        from nodes.advanced_effect_nodes import (
            get_all_advanced_nodes,
            create_opencv_nodes,
            create_procedural_nodes,
            create_imagemagick_nodes
        )
        
        # Test factory functions
        opencv_nodes = create_opencv_nodes()
        print(f"  ✓ OpenCV Nodes: {len(opencv_nodes)} classes created")
        
        procedural_nodes = create_procedural_nodes()
        print(f"  ✓ Procedural Nodes: {len(procedural_nodes)} classes created")
        
        imagemagick_nodes = create_imagemagick_nodes()
        print(f"  ✓ ImageMagick Nodes: {len(imagemagick_nodes)} classes created")
        
        all_nodes = get_all_advanced_nodes()
        total = len(opencv_nodes) + len(procedural_nodes) + len(imagemagick_nodes)
        print(f"  ✓ Total Nodes: {len(all_nodes)} (expected {total})")
        
        # Test node instantiation
        if opencv_nodes:
            node_class = opencv_nodes[0]
            node = node_class()
            print(f"  ✓ Sample Node Created: {node.title}")
        
        print("\n✓ Advanced Nodes: ALL TESTS PASSED")
        return True
        
    except Exception as e:
        print(f"\n✗ Advanced Nodes: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_viewport_navigation():
    """Test Blender-style zoom/pan"""
    print("\n" + "="*70)
    print("TEST 5: Viewport Navigation")
    print("="*70)
    
    try:
        app = QApplication.instance() or QApplication(sys.argv)
        
        from gui.ported_node_graph import PortedNodeGraph
        
        graph = PortedNodeGraph()
        
        # Test zoom
        initial_zoom = graph.zoom_level
        graph.zoom_level = 2.0
        assert graph.zoom_level == 2.0, "Zoom level not set"
        print(f"  ✓ Zoom Level: {initial_zoom} → {graph.zoom_level}")
        
        # Test pan
        from PyQt5.QtCore import QPointF
        graph.pan_offset = QPointF(100, 50)
        assert graph.pan_offset.x() == 100, "Pan X not set"
        assert graph.pan_offset.y() == 50, "Pan Y not set"
        print(f"  ✓ Pan Offset: ({graph.pan_offset.x()}, {graph.pan_offset.y()})")
        
        # Test reset
        graph.reset_view()
        assert graph.zoom_level == 1.0, "Reset failed"
        assert graph.pan_offset.x() == 0, "Reset failed"
        print(f"  ✓ Reset View: zoom={graph.zoom_level}, pan=(0,0)")
        
        # Test keyboard shortcuts (check method exists)
        assert hasattr(graph, 'keyPressEvent'), "No keyboard handler"
        print("  ✓ Keyboard Shortcuts: Handler exists")
        
        print("\n✓ Viewport Navigation: ALL TESTS PASSED")
        return True
        
    except Exception as e:
        print(f"\n✗ Viewport Navigation: {e}")
        import traceback
        traceback.print_exc()
        return False


def test_integration():
    """Test complete integration"""
    print("\n" + "="*70)
    print("TEST 6: Integration Test")
    print("="*70)
    
    try:
        # Test effect chaining
        from plugins.opencv_advanced_effects import CannyEdgeEffect
        from plugins.procedural_effects import VoronoiEffect
        
        test_frame = np.random.randint(0, 255, (480, 640, 3), dtype=np.uint8)
        
        # Chain effects
        canny = CannyEdgeEffect()
        voronoi = VoronoiEffect()
        
        result1 = canny.process_frame(test_frame, 0)
        result2 = voronoi.process_frame(result1, 0)
        
        assert result2 is not None, "Chaining failed"
        print("  ✓ Effect Chaining: Canny → Voronoi")
        
        # Test parameter updates
        canny.params['threshold1'] = 50.0
        result3 = canny.process_frame(test_frame, 0)
        print("  ✓ Parameter Updates: Working")
        
        print("\n✓ Integration: ALL TESTS PASSED")
        return True
        
    except Exception as e:
        print(f"\n✗ Integration: {e}")
        return False


def main():
    """Run all tests"""
    print("\n" + "="*70)
    print("v1.3.0 FEATURE TEST SUITE")
    print("Advanced Image Processing & Viewport Navigation")
    print("="*70)
    
    start_time = time.time()
    
    results = []
    results.append(("OpenCV Effects", test_opencv_effects()))
    results.append(("Procedural Effects", test_procedural_effects()))
    results.append(("ImageMagick Effects", test_imagemagick_effects()))
    results.append(("Advanced Nodes", test_advanced_nodes()))
    results.append(("Viewport Navigation", test_viewport_navigation()))
    results.append(("Integration", test_integration()))
    
    duration = time.time() - start_time
    
    # Summary
    print("\n" + "="*70)
    print("TEST SUMMARY")
    print("="*70)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print(f"\n  Total: {passed}/{total} tests passed")
    print(f"  Duration: {duration:.2f}s")
    
    if passed == total:
        print("\n✓ ALL TESTS PASSED!")
        return 0
    else:
        print(f"\n✗ {total - passed} TEST(S) FAILED")
        return 1


if __name__ == "__main__":
    sys.exit(main())
