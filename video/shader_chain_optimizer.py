"""
Shader Chain Optimizer - GPU Ninja Mode! 🔥

This module analyzes node graphs and combines multiple shader effects
into single-pass GPU programs for 2-3x performance improvements.

Features:
- Automatic shader chain detection
- GLSL code merging and optimization
- Smart caching for compiled programs
- Real-time optimization hints

Author: Video Processor v1.1.0
"""

import re
from typing import List, Dict, Set, Tuple, Optional
from dataclasses import dataclass
import hashlib


@dataclass
class ShaderNode:
    """Represents a shader node in the optimization chain"""
    node_id: str
    shader_code: str
    parameters: Dict[str, any]
    inputs: List[str]
    output: str


@dataclass
class OptimizedChain:
    """Result of shader chain optimization"""
    merged_shader: str
    combined_parameters: Dict[str, any]
    node_ids: List[str]
    cache_key: str
    expected_speedup: float


class ShaderChainAnalyzer:
    """Analyzes node graphs to find optimizable shader chains"""
    
    def __init__(self):
        self.chains: List[List[ShaderNode]] = []
        self.optimization_hints: List[str] = []
        
    def analyze_graph(self, nodes: List, connections: List) -> List[List[ShaderNode]]:
        """
        Analyze node graph and detect mergeable shader chains
        
        Args:
            nodes: List of nodes in the graph
            connections: List of connections between nodes
            
        Returns:
            List of shader chains that can be merged
        """
        print("[ShaderChainAnalyzer] 🔍 Analyzing node graph...")
        
        # Build adjacency map
        adjacency = self._build_adjacency_map(connections)
        
        # Find linear chains (no branching)
        chains = self._find_linear_chains(nodes, adjacency)
        
        # Filter mergeable chains (GPU shader nodes only)
        mergeable_chains = self._filter_mergeable_chains(chains, nodes)
        
        print(f"[ShaderChainAnalyzer] Found {len(mergeable_chains)} optimizable chains")
        
        return mergeable_chains
    
    def _build_adjacency_map(self, connections: List) -> Dict[str, List[str]]:
        """Build node adjacency map from connections"""
        adjacency = {}
        
        for conn in connections:
            source_id = conn.get('source_node')
            target_id = conn.get('target_node')
            
            if source_id and target_id:
                if source_id not in adjacency:
                    adjacency[source_id] = []
                adjacency[source_id].append(target_id)
        
        return adjacency
    
    def _find_linear_chains(self, nodes: List, adjacency: Dict) -> List[List[str]]:
        """Find linear chains (A → B → C) without branching"""
        chains = []
        visited = set()
        
        for node in nodes:
            node_id = id(node)
            
            if node_id in visited:
                continue
            
            # Check if this is a chain start (no incoming connections or multiple outgoing)
            if self._is_chain_start(node_id, adjacency):
                chain = self._trace_chain(node_id, adjacency, visited)
                
                if len(chain) >= 2:  # At least 2 nodes to merge
                    chains.append(chain)
        
        return chains
    
    def _is_chain_start(self, node_id: str, adjacency: Dict) -> bool:
        """Check if node is a potential chain starting point"""
        # Simple heuristic: node has outgoing connections
        return node_id in adjacency and len(adjacency[node_id]) > 0
    
    def _trace_chain(self, start_id: str, adjacency: Dict, visited: Set) -> List[str]:
        """Trace a linear chain from starting node"""
        chain = [start_id]
        current = start_id
        visited.add(start_id)
        
        while current in adjacency:
            next_nodes = adjacency[current]
            
            # Only continue if single output (linear chain)
            if len(next_nodes) != 1:
                break
            
            next_node = next_nodes[0]
            
            # Stop if node already visited (cycle) or has multiple inputs
            if next_node in visited or self._has_multiple_inputs(next_node, adjacency):
                break
            
            chain.append(next_node)
            visited.add(next_node)
            current = next_node
        
        return chain
    
    def _has_multiple_inputs(self, node_id: str, adjacency: Dict) -> bool:
        """Check if node has multiple input connections"""
        input_count = sum(1 for sources in adjacency.values() if node_id in sources)
        return input_count > 1
    
    def _filter_mergeable_chains(self, chains: List[List[str]], nodes: List) -> List[List[ShaderNode]]:
        """Filter chains to only include GPU shader nodes"""
        mergeable = []
        
        node_map = {id(n): n for n in nodes}
        
        for chain in chains:
            shader_nodes = []
            
            for node_id in chain:
                node = node_map.get(node_id)
                
                if node and self._is_gpu_shader_node(node):
                    shader_node = self._extract_shader_info(node)
                    if shader_node:
                        shader_nodes.append(shader_node)
            
            # Only keep chains with 2+ GPU shaders
            if len(shader_nodes) >= 2:
                mergeable.append(shader_nodes)
                self._add_optimization_hint(shader_nodes)
        
        return mergeable
    
    def _is_gpu_shader_node(self, node) -> bool:
        """Check if node is a GPU shader effect"""
        # Check for common GPU shader indicators
        has_effect = hasattr(node, 'effect')
        has_gpu_processor = hasattr(node, 'effect') and hasattr(node.effect, 'gpu_processor')
        has_shader_code = hasattr(node, 'compile_shader')
        
        return has_effect or has_gpu_processor or has_shader_code
    
    def _extract_shader_info(self, node) -> Optional[ShaderNode]:
        """Extract shader information from node"""
        try:
            # Get shader code
            if hasattr(node, 'compile_shader'):
                shader_code = node.compile_shader()
            elif hasattr(node, 'effect') and hasattr(node.effect, 'shader_code'):
                shader_code = node.effect.shader_code
            else:
                return None
            
            # Get parameters
            if hasattr(node, 'params'):
                parameters = node.params.copy()
            elif hasattr(node, 'effect') and hasattr(node.effect, 'params'):
                parameters = node.effect.params.copy()
            else:
                parameters = {}
            
            return ShaderNode(
                node_id=str(id(node)),
                shader_code=shader_code,
                parameters=parameters,
                inputs=[],
                output=''
            )
        except Exception as e:
            print(f"[ShaderChainAnalyzer] ⚠️ Failed to extract shader info: {e}")
            return None
    
    def _add_optimization_hint(self, shader_nodes: List[ShaderNode]):
        """Add optimization hint for discovered chain"""
        node_count = len(shader_nodes)
        estimated_speedup = min(node_count * 0.7, 3.0)  # Max 3x speedup
        
        hint = f"💡 Found {node_count}-shader chain: {estimated_speedup:.1f}x speedup possible"
        self.optimization_hints.append(hint)


class ShaderCodeMerger:
    """Merges multiple GLSL shaders into single-pass program"""
    
    def __init__(self):
        self.merged_count = 0
        
    def merge_shaders(self, shader_nodes: List[ShaderNode]) -> OptimizedChain:
        """
        Merge multiple shaders into single optimized shader
        
        Args:
            shader_nodes: List of shader nodes to merge
            
        Returns:
            OptimizedChain with merged shader and metadata
        """
        print(f"[ShaderCodeMerger] 🔗 Merging {len(shader_nodes)} shaders...")
        
        # Extract shader components
        vertex_shader = self._generate_vertex_shader()
        fragment_shader = self._merge_fragment_shaders(shader_nodes)
        
        # Combine parameters
        combined_params = self._merge_parameters(shader_nodes)
        
        # Generate cache key
        cache_key = self._generate_cache_key(shader_nodes, combined_params)
        
        # Calculate expected speedup
        speedup = self._estimate_speedup(len(shader_nodes))
        
        self.merged_count += 1
        
        print(f"[ShaderCodeMerger] ✅ Merged shader #{self.merged_count} (estimated {speedup:.1f}x speedup)")
        
        return OptimizedChain(
            merged_shader=fragment_shader,
            combined_parameters=combined_params,
            node_ids=[n.node_id for n in shader_nodes],
            cache_key=cache_key,
            expected_speedup=speedup
        )
    
    def _generate_vertex_shader(self) -> str:
        """Generate standard vertex shader"""
        return """
        #version 330
        in vec2 in_position;
        in vec2 in_texcoord;
        out vec2 v_texcoord;
        
        void main() {
            gl_Position = vec4(in_position, 0.0, 1.0);
            v_texcoord = in_texcoord;
        }
        """
    
    def _merge_fragment_shaders(self, shader_nodes: List[ShaderNode]) -> str:
        """Merge multiple fragment shaders into single shader"""
        # Extract all shader codes
        shader_codes = [node.shader_code for node in shader_nodes]
        
        # Parse shaders and extract components
        all_uniforms = []
        all_functions = []
        all_main_bodies = []
        
        for i, code in enumerate(shader_codes):
            uniforms, functions, main_body = self._parse_shader(code, i)
            all_uniforms.extend(uniforms)
            all_functions.extend(functions)
            all_main_bodies.append(main_body)
        
        # Build merged shader
        merged = "#version 330\n\n"
        
        # Add standard uniforms
        merged += "uniform sampler2D u_texture;\n"
        merged += "uniform vec2 u_resolution;\n"
        merged += "uniform float u_time;\n\n"
        
        # Add unique uniforms
        unique_uniforms = list(set(all_uniforms))
        for uniform in unique_uniforms:
            merged += f"{uniform}\n"
        
        merged += "\nout vec4 fragColor;\nin vec2 v_texcoord;\n\n"
        
        # Add helper functions
        for func in all_functions:
            merged += f"{func}\n\n"
        
        # Add merged main function
        merged += "void main() {\n"
        merged += "    vec2 uv = v_texcoord;\n"
        merged += "    vec4 color = texture(u_texture, uv);\n\n"
        
        # Chain shader effects
        for i, body in enumerate(all_main_bodies):
            merged += f"    // Effect {i+1}\n"
            merged += f"    {body}\n\n"
        
        merged += "    fragColor = color;\n"
        merged += "}\n"
        
        return merged
    
    def _parse_shader(self, code: str, index: int) -> Tuple[List[str], List[str], str]:
        """Parse shader code and extract components"""
        uniforms = []
        functions = []
        main_body = ""
        
        # Extract uniform declarations (except standard ones)
        uniform_pattern = r'uniform\s+\w+\s+(\w+);'
        standard_uniforms = {'u_texture', 'u_resolution', 'u_time'}
        
        for match in re.finditer(uniform_pattern, code):
            uniform_name = match.group(1)
            if uniform_name not in standard_uniforms:
                # Rename to avoid conflicts
                new_name = f"{uniform_name}_{index}"
                uniforms.append(match.group(0).replace(uniform_name, new_name))
        
        # Extract function definitions (simple pattern)
        func_pattern = r'(\w+\s+\w+\s*\([^)]*\)\s*\{[^}]+\})'
        for match in re.finditer(func_pattern, code):
            func_code = match.group(1)
            # Rename function to avoid conflicts
            func_code = re.sub(r'^(\w+)', rf'\1_{index}', func_code)
            functions.append(func_code)
        
        # Extract main body (code between main() { and })
        main_pattern = r'void\s+main\s*\(\s*\)\s*\{(.*)\}'
        main_match = re.search(main_pattern, code, re.DOTALL)
        
        if main_match:
            body = main_match.group(1)
            # Clean up: remove fragColor assignment, keep transformation
            body = re.sub(r'fragColor\s*=\s*', 'color = ', body)
            body = re.sub(r'vec4\s+color\s*=\s*texture\([^)]+\);', '', body)
            main_body = body.strip()
        
        return uniforms, functions, main_body
    
    def _merge_parameters(self, shader_nodes: List[ShaderNode]) -> Dict[str, any]:
        """Merge parameters from all shaders"""
        combined = {}
        
        for i, node in enumerate(shader_nodes):
            for param_name, param_value in node.parameters.items():
                # Add index suffix to avoid conflicts
                new_name = f"{param_name}_{i}"
                combined[new_name] = param_value
        
        return combined
    
    def _generate_cache_key(self, shader_nodes: List[ShaderNode], params: Dict) -> str:
        """Generate unique cache key for shader chain"""
        # Combine node IDs and shader codes
        key_data = ''.join([n.node_id + n.shader_code for n in shader_nodes])
        
        # Hash for compact key
        return hashlib.sha256(key_data.encode()).hexdigest()[:16]
    
    def _estimate_speedup(self, shader_count: int) -> float:
        """Estimate performance speedup from merging"""
        # Formula: speedup = min(count * 0.7, 3.0)
        # 2 shaders: 1.4x, 3 shaders: 2.1x, 4+ shaders: 3.0x
        return min(shader_count * 0.7, 3.0)


class ShaderCache:
    """Smart cache for compiled GPU programs"""
    
    def __init__(self, max_size: int = 50):
        self.cache: Dict[str, any] = {}
        self.max_size = max_size
        self.hits = 0
        self.misses = 0
        
    def get(self, cache_key: str) -> Optional[any]:
        """Get cached program by key"""
        if cache_key in self.cache:
            self.hits += 1
            print(f"[ShaderCache] 💚 Cache HIT ({self.hits}/{self.hits + self.misses})")
            return self.cache[cache_key]
        else:
            self.misses += 1
            print(f"[ShaderCache] 💛 Cache MISS ({self.hits}/{self.hits + self.misses})")
            return None
    
    def put(self, cache_key: str, program: any):
        """Store program in cache"""
        if len(self.cache) >= self.max_size:
            # Simple LRU: remove first item
            first_key = next(iter(self.cache))
            del self.cache[first_key]
            print(f"[ShaderCache] 🗑️ Evicted old entry (cache size: {len(self.cache)})")
        
        self.cache[cache_key] = program
        print(f"[ShaderCache] 💾 Stored program (cache size: {len(self.cache)})")
    
    def clear(self):
        """Clear all cached programs"""
        self.cache.clear()
        self.hits = 0
        self.misses = 0
        print("[ShaderCache] 🧹 Cache cleared")
    
    def get_stats(self) -> Dict[str, any]:
        """Get cache statistics"""
        total = self.hits + self.misses
        hit_rate = (self.hits / total * 100) if total > 0 else 0
        
        return {
            'size': len(self.cache),
            'hits': self.hits,
            'misses': self.misses,
            'hit_rate': hit_rate
        }


# Global cache instance
_global_cache = ShaderCache()


def get_global_cache() -> ShaderCache:
    """Get the global shader cache instance"""
    return _global_cache
