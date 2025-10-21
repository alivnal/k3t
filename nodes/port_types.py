"""Port types and definitions (Material Maker style)"""

try:
    from PyQt5.QtGui import QColor
except ImportError:
    from PyQt5.QtCore import QColor


class PortType:
    """Port type definitions"""
    
    # Type constants
    RGBA = "rgba"
    RGB = "rgb"
    FLOAT = "f"
    VIDEO = "video"
    IMAGE = "image"
    ANY = "any"
    
    # Type colors (Material Maker style)
    COLORS = {
        RGBA: QColor(255, 255, 255),      # White
        RGB: QColor(255, 200, 100),        # Orange
        FLOAT: QColor(150, 150, 255),      # Blue
        VIDEO: QColor(100, 255, 150),      # Green
        IMAGE: QColor(255, 150, 255),      # Pink
        ANY: QColor(128, 128, 128),        # Gray
    }
    
    @staticmethod
    def get_color(port_type: str) -> QColor:
        """Get color for port type"""
        return PortType.COLORS.get(port_type, PortType.COLORS[PortType.ANY])
    
    @staticmethod
    def is_compatible(from_type: str, to_type: str) -> bool:
        """Check if two port types are compatible"""
        if from_type == PortType.ANY or to_type == PortType.ANY:
            return True
        if from_type == to_type:
            return True
        # RGBA can convert to RGB
        if from_type == PortType.RGBA and to_type == PortType.RGB:
            return True
        # RGB can convert to RGBA (add alpha)
        if from_type == PortType.RGB and to_type == PortType.RGBA:
            return True
        # VIDEO/IMAGE are compatible with RGBA
        if from_type in [PortType.VIDEO, PortType.IMAGE] and to_type == PortType.RGBA:
            return True
        if from_type == PortType.RGBA and to_type in [PortType.VIDEO, PortType.IMAGE]:
            return True
        return False


class PortDefinition:
    """Port definition (input or output)"""
    
    def __init__(self, name: str, port_type: str, label: str = None, 
                 description: str = None, group_size: int = 1):
        self.name = name
        self.type = port_type
        self.label = label or name
        self.description = description or ""
        self.group_size = group_size  # For multi-port groups (e.g., RGB = 3 ports)
        
    def to_dict(self):
        """Convert to dictionary"""
        return {
            "name": self.name,
            "type": self.type,
            "label": self.label,
            "description": self.description,
            "group_size": self.group_size
        }
    
    @staticmethod
    def from_dict(data):
        """Create from dictionary"""
        return PortDefinition(
            name=data.get("name", ""),
            port_type=data.get("type", PortType.ANY),
            label=data.get("label"),
            description=data.get("description"),
            group_size=data.get("group_size", 1)
        )


class Port:
    """Actual port instance on a node"""
    
    def __init__(self, node, definition: PortDefinition, is_input: bool, index: int = 0):
        self.node = node
        self.definition = definition
        self.is_input = is_input
        self.index = index
        self.connected_port = None  # For single connections
        
    @property
    def name(self):
        return self.definition.name
    
    @property
    def type(self):
        return self.definition.type
    
    @property
    def color(self):
        return PortType.get_color(self.type)
    
    def can_connect_to(self, other_port) -> bool:
        """Check if this port can connect to another"""
        if self.is_input == other_port.is_input:
            return False  # Can't connect input to input or output to output
        if self.node == other_port.node:
            return False  # Can't connect to self
        
        # Check type compatibility
        if self.is_input:
            return PortType.is_compatible(other_port.type, self.type)
        else:
            return PortType.is_compatible(self.type, other_port.type)
    
    def connect(self, other_port):
        """Connect to another port"""
        if not self.can_connect_to(other_port):
            return False
        
        # Disconnect existing connection (inputs can only have one connection)
        if self.is_input and self.connected_port:
            self.disconnect()
        if other_port.is_input and other_port.connected_port:
            other_port.disconnect()
        
        # Create bidirectional connection
        self.connected_port = other_port
        other_port.connected_port = self
        return True
    
    def disconnect(self):
        """Disconnect from connected port"""
        if self.connected_port:
            other = self.connected_port
            self.connected_port = None
            if other.connected_port == self:
                other.connected_port = None
    
    def __repr__(self):
        direction = "input" if self.is_input else "output"
        return f"Port({self.node.title}.{self.name}[{direction}:{self.type}])"
