"""
Video processing operators - Cables.gl style
"""
import cv2
import numpy as np
from core.op_system import Op, PortType


class VideoSourceOp(Op):
    """Video source operator - loads video file"""
    
    name = "VideoSource"
    category = "Video"
    summary = "Load video from file"
    
    def __init__(self, patch, op_id: str):
        self.cap = None
        self.current_frame = None
        self.frame_count = 0
        self.fps = 0
        super().__init__(patch, op_id)
        
    def init_ports(self):
        """Create ports"""
        self.add_in_port("file_path", PortType.STRING, "")
        self.add_in_port("frame_index", PortType.VALUE, 0)
        self.add_out_port("texture", PortType.TEXTURE)
        self.add_out_port("width", PortType.VALUE)
        self.add_out_port("height", PortType.VALUE)
        self.add_out_port("fps", PortType.VALUE)
        
        # Setup triggers
        self.ports_in["file_path"].on_change(lambda v: self.load_video(v))
        self.ports_in["frame_index"].on_change(lambda v: self.seek_frame(v))
        
    def load_video(self, file_path: str):
        """Load video file"""
        if not file_path:
            return
            
        if self.cap:
            self.cap.release()
            
        self.cap = cv2.VideoCapture(file_path)
        
        if not self.cap.isOpened():
            print(f"[VideoSourceOp] Failed to load: {file_path}")
            return
            
        self.frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        width = int(self.cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        height = int(self.cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        
        print(f"[VideoSourceOp] Loaded: {file_path}")
        print(f"[VideoSourceOp] Resolution: {width}x{height} @ {self.fps} FPS")
        print(f"[VideoSourceOp] Frame count: {self.frame_count}")
        
        # Set output port values
        self.set_output_value("width", width)
        self.set_output_value("height", height)
        self.set_output_value("fps", self.fps)
        
        # Read first frame
        self.read_frame()
        
    def seek_frame(self, frame_index: int):
        """Seek to specific frame"""
        if self.cap and 0 <= frame_index < self.frame_count:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
            self.read_frame()
            
    def read_frame(self):
        """Read current frame"""
        if not self.cap:
            return
            
        ret, frame = self.cap.read()
        if ret:
            self.current_frame = frame
            self.set_output_value("texture", frame)
        else:
            # Loop video
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
            ret, frame = self.cap.read()
            if ret:
                self.current_frame = frame
                self.set_output_value("texture", frame)
                
    def execute(self):
        """Execute operator"""
        self.read_frame()
        
    def dispose(self):
        """Clean up"""
        if self.cap:
            self.cap.release()
            self.cap = None


class ShaderEffectOp(Op):
    """Shader effect operator - applies effect to texture"""
    
    name = "ShaderEffect"
    category = "Video"
    summary = "Apply effect to video texture"
    
    def __init__(self, patch, op_id: str):
        self.effect = None
        self.effect_name = ""
        self.plugin_manager = None
        super().__init__(patch, op_id)
        
    def init_ports(self):
        """Create ports"""
        self.add_in_port("texture_in", PortType.TEXTURE)
        self.add_in_port("effect_name", PortType.STRING, "Passthrough")
        self.add_in_port("intensity", PortType.VALUE, 1.0)
        self.add_out_port("texture_out", PortType.TEXTURE)
        
        # Setup triggers
        self.ports_in["texture_in"].on_change(lambda v: self.trigger())
        self.ports_in["effect_name"].on_change(lambda v: self.load_effect(v))
        
    def set_plugin_manager(self, plugin_manager):
        """Set plugin manager for effect loading"""
        self.plugin_manager = plugin_manager
        
    def load_effect(self, effect_name: str):
        """Load effect by name"""
        if not self.plugin_manager:
            print("[ShaderEffectOp] No plugin manager set")
            return
            
        if effect_name == self.effect_name and self.effect:
            return  # Already loaded
            
        self.effect_name = effect_name
        effect_class = self.plugin_manager.get_effect(effect_name)
        
        if effect_class:
            self.effect = effect_class()
            print(f"[ShaderEffectOp] Loaded effect: {effect_name}")
        else:
            print(f"[ShaderEffectOp] Effect not found: {effect_name}")
            # Fallback to passthrough - just pass through the input
            self.effect = None
            
    def execute(self):
        """Execute operator"""
        texture_in = self.get_input_value("texture_in")
        
        if texture_in is None:
            return
            
        # Apply effect if available, otherwise passthrough
        if self.effect is None:
            self.set_output_value("texture_out", texture_in)
            return
            
        intensity = self.get_input_value("intensity", 1.0)
        params = {"intensity": intensity}
        
        try:
            texture_out = self.effect.apply(texture_in, params)
            self.set_output_value("texture_out", texture_out)
        except Exception as e:
            print(f"[ShaderEffectOp] Error applying effect: {e}")
            # Passthrough on error
            self.set_output_value("texture_out", texture_in)
            
    def dispose(self):
        """Clean up"""
        if self.effect and hasattr(self.effect, 'dispose'):
            self.effect.dispose()
        self.effect = None


class OutputOp(Op):
    """Output operator - displays video"""
    
    name = "Output"
    category = "Video"
    summary = "Display video output"
    
    def __init__(self, patch, op_id: str):
        self.output_texture = None
        self.on_frame_callback = None
        super().__init__(patch, op_id)
        
    def init_ports(self):
        """Create ports"""
        self.add_in_port("texture_in", PortType.TEXTURE)
        
        # Setup trigger
        self.ports_in["texture_in"].on_change(lambda v: self.trigger())
        
    def set_frame_callback(self, callback):
        """Set callback for frame updates"""
        self.on_frame_callback = callback
        
    def execute(self):
        """Execute operator"""
        texture_in = self.get_input_value("texture_in")
        
        if texture_in is not None:
            self.output_texture = texture_in
            
            # Notify callback
            if self.on_frame_callback:
                self.on_frame_callback(self.output_texture)
                
    def get_output_texture(self):
        """Get current output texture"""
        return self.output_texture
        
    def dispose(self):
        """Clean up"""
        self.output_texture = None
