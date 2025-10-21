"""
Video Processor with Cables.gl-style Op architecture
"""
import sys
from PyQt5.QtWidgets import QApplication
from core import Patch
from ops import VideoSourceOp, ShaderEffectOp, OutputOp
from video.plugin_manager import PluginManager


def main():
    print("\n" + "="*60)
    print("Video Processor - Cables.gl Op Architecture")
    print("="*60 + "\n")
    
    # Load plugins
    print("[Main] Loading plugins...")
    plugin_manager = PluginManager()
    plugin_manager.discover_plugins()  # ← BURADA discover_plugins() çağrılmalı
    effects = plugin_manager.list_effects()
    print(f"[Main] Loaded {len(effects)} effects: {', '.join(effects[:5])}...")
    
    # Create Qt application
    print("\n[Main] Creating QApplication...")
    app = QApplication(sys.argv)
    
    # Create patch
    print("[Main] Creating Patch...")
    patch = Patch()
    
    # Add operators
    print("[Main] Adding operators...")
    video_source = patch.add_op(VideoSourceOp, "video_source_1")
    shader_effect = patch.add_op(ShaderEffectOp, "shader_effect_1")
    output = patch.add_op(OutputOp, "output_1")
    
    # Configure shader effect with plugin manager
    shader_effect.set_plugin_manager(plugin_manager)
    
    # Link operators: VideoSource -> ShaderEffect -> Output
    print("[Main] Linking operators...")
    patch.link("video_source_1", "texture", "shader_effect_1", "texture_in")
    patch.link("shader_effect_1", "texture_out", "output_1", "texture_in")
    
    # Test video loading (skip if file doesn't exist)
    print("\n[Main] Testing video loading...")
    test_video = r"C:\Users\ialiu\Desktop\glitch_v1d30_new\test_videos\video.mp4"
    import os
    if os.path.exists(test_video):
        video_source.ports_in["file_path"].set(test_video)
    else:
        print(f"[Main] Video file not found, skipping: {test_video}")
    
    # Test effect switching
    print("\n[Main] Testing effect switching...")
    if "RGB Shift" in effects:
        shader_effect.ports_in["effect_name"].set("RGB Shift")
    else:
        print(f"[Main] Available effects: {effects[:5]}")
        if effects:
            shader_effect.ports_in["effect_name"].set(effects[0])
    
    # Execute patch
    print("\n[Main] Executing patch...")
    patch.execute()
    
    # Check output
    output_frame = output.get_output_texture()
    if output_frame is not None:
        print(f"[Main] ✓ Output received: {output_frame.shape}")
    else:
        print("[Main] ✗ No output frame")
    
    print("\n" + "="*60)
    print("Patch execution complete!")
    print("="*60 + "\n")
    
    return 0


if __name__ == "__main__":
    sys.exit(main())
