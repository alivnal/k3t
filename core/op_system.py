"""
Cables.gl-inspired Operator (Op) system
Core architecture for node-based visual programming
"""
from abc import ABC, abstractmethod
from typing import Dict, Any, List, Optional
from enum import IntEnum


class PortType(IntEnum):
    """Port types matching Cables.gl"""
    VALUE = 0          # Numeric value
    FUNCTION = 1       # Trigger/function
    OBJECT = 2         # Generic object
    ARRAY = 3          # Array/list
    DYNAMIC = 4        # Dynamic type
    STRING = 5         # Text string
    TEXTURE = 6        # Video/Image texture


class Port:
    """Port for data flow between operators"""
    
    def __init__(self, op, name: str, port_type: PortType, direction: str):
        self.op = op
        self.name = name
        self.type = port_type
        self.direction = direction  # 'in' or 'out'
        self.value = None
        self.links = []  # Connected ports
        self.on_change_callbacks = []
        
    def set(self, value):
        """Set port value and trigger callbacks"""
        if self.value != value:
            self.value = value
            for callback in self.on_change_callbacks:
                callback(value)
            # Propagate to linked ports
            if self.direction == 'out':
                for linked_port in self.links:
                    linked_port.set(value)
                    
    def get(self):
        """Get port value"""
        return self.value
        
    def on_change(self, callback):
        """Register change callback"""
        self.on_change_callbacks.append(callback)
        
    def link_to(self, other_port):
        """Link this port to another"""
        if self.direction == 'out' and other_port.direction == 'in':
            self.links.append(other_port)
            other_port.links.append(self)
            # Initial value propagation
            if self.value is not None:
                other_port.set(self.value)
                
    def unlink_from(self, other_port):
        """Unlink from another port"""
        if other_port in self.links:
            self.links.remove(other_port)
        if self in other_port.links:
            other_port.links.remove(self)


class Op(ABC):
    """
    Base Operator class - Cables.gl style
    All effects/nodes inherit from this
    """
    
    # Op metadata
    name: str = "BaseOp"
    category: str = "Base"
    summary: str = ""
    
    def __init__(self, patch, op_id: str):
        self.patch = patch
        self.id = op_id
        self.ports_in: Dict[str, Port] = {}
        self.ports_out: Dict[str, Port] = {}
        self.enabled = True
        
        # Create ports defined by subclass
        self.init_ports()
        
    @abstractmethod
    def init_ports(self):
        """Initialize input/output ports"""
        pass
        
    def add_in_port(self, name: str, port_type: PortType, default_value=None):
        """Add input port"""
        port = Port(self, name, port_type, 'in')
        if default_value is not None:
            port.value = default_value
        self.ports_in[name] = port
        return port
        
    def add_out_port(self, name: str, port_type: PortType):
        """Add output port"""
        port = Port(self, name, port_type, 'out')
        self.ports_out[name] = port
        return port
        
    def get_input_value(self, port_name: str, default=None):
        """Get value from input port"""
        if port_name in self.ports_in:
            value = self.ports_in[port_name].get()
            return value if value is not None else default
        return default
        
    def set_output_value(self, port_name: str, value):
        """Set value on output port"""
        if port_name in self.ports_out:
            self.ports_out[port_name].set(value)
            
    def trigger(self):
        """Trigger op execution"""
        if self.enabled:
            self.execute()
            
    @abstractmethod
    def execute(self):
        """Execute operator logic"""
        pass
        
    def dispose(self):
        """Clean up resources"""
        pass


class Patch:
    """
    Patch container for Ops - Cables.gl style
    Manages op lifecycle and connections
    """
    
    def __init__(self):
        self.ops: Dict[str, Op] = {}
        self.links: List[Dict] = []
        self._op_counter = 0
        
    def add_op(self, op_class, op_id: Optional[str] = None) -> Op:
        """Add operator to patch"""
        if op_id is None:
            op_id = f"{op_class.name}_{self._op_counter}"
            self._op_counter += 1
            
        op = op_class(self, op_id)
        self.ops[op_id] = op
        print(f"[Patch] Added Op: {op.name} (ID: {op_id})")
        return op
        
    def remove_op(self, op_id: str):
        """Remove operator from patch"""
        if op_id in self.ops:
            op = self.ops[op_id]
            op.dispose()
            # Remove all links involving this op
            self.links = [link for link in self.links 
                         if link['from_op'] != op_id and link['to_op'] != op_id]
            del self.ops[op_id]
            print(f"[Patch] Removed Op: {op_id}")
            
    def link(self, from_op_id: str, from_port: str, to_op_id: str, to_port: str):
        """Link two op ports"""
        if from_op_id not in self.ops or to_op_id not in self.ops:
            print(f"[Patch] Link failed: Op not found")
            return False
            
        from_op = self.ops[from_op_id]
        to_op = self.ops[to_op_id]
        
        if from_port not in from_op.ports_out:
            print(f"[Patch] Link failed: Output port '{from_port}' not found in {from_op_id}")
            return False
            
        if to_port not in to_op.ports_in:
            print(f"[Patch] Link failed: Input port '{to_port}' not found in {to_op_id}")
            return False
            
        # Create link
        from_op.ports_out[from_port].link_to(to_op.ports_in[to_port])
        
        link = {
            'from_op': from_op_id,
            'from_port': from_port,
            'to_op': to_op_id,
            'to_port': to_port
        }
        self.links.append(link)
        print(f"[Patch] Linked: {from_op_id}.{from_port} -> {to_op_id}.{to_port}")
        return True
        
    def unlink(self, from_op_id: str, from_port: str, to_op_id: str, to_port: str):
        """Unlink two op ports"""
        self.links = [link for link in self.links 
                     if not (link['from_op'] == from_op_id and 
                            link['from_port'] == from_port and
                            link['to_op'] == to_op_id and 
                            link['to_port'] == to_port)]
                            
        if from_op_id in self.ops and to_op_id in self.ops:
            from_op = self.ops[from_op_id]
            to_op = self.ops[to_op_id]
            
            if from_port in from_op.ports_out and to_port in to_op.ports_in:
                from_op.ports_out[from_port].unlink_from(to_op.ports_in[to_port])
                
    def execute(self):
        """Execute all ops in patch"""
        # Topological sort would be better, but for now just trigger all
        for op in self.ops.values():
            op.trigger()
            
    def clear(self):
        """Clear all ops and links"""
        for op in list(self.ops.values()):
            op.dispose()
        self.ops.clear()
        self.links.clear()
        print("[Patch] Cleared all ops and links")
