"""
Auto-Optimizing GPU Processor Wrapper
Automatically detects and merges shader chains for maximum performance
"""

import numpy as np
from typing import Optional, List, Dict
from video.gpu_processor import GPUProcessor
from video.shader_chain_optimizer import ShaderChainAnalyzer, ShaderCodeMerger, OptimizedChain


class AutoOptimizingGPUProcessor:
    """
    GPU Processor with automatic shader chain optimization
    
    Detects when multiple effects are chained and automatically merges
    them into single-pass shaders for 2-3x performance improvement.
    """
    
    def __init__(self, width: int = 1920, height: int = 1080):
        self.width = width
        self.height = height
        
        # Base GPU processor
        self.gpu = GPUProcessor(width, height, enable_optimization=True)
        
        # Optimization components
        self.analyzer = ShaderChainAnalyzer()
        self.merger = ShaderCodeMerger()
        
        # Merged shader cache
        self.merged_shaders: Dict[str, OptimizedChain] = {}
        self.current_chain_key: Optional[str] = None
        
        # Statistics
        self.merge_attempts = 0
        self.successful_merges = 0
        self.total_speedup = 0.0
        
        print("[AutoOptimizingGPU] 🔥 Auto-optimization enabled!")
    
    def process_chain(self, frame: np.ndarray, shader_chain: List[Dict]) -> np.ndarray:
        """
        Process frame through shader chain with automatic optimization
        
        Args:
            frame: Input video frame
            shader_chain: List of shader definitions with code and params
                         Format: [{'code': str, 'params': dict}, ...]
        
        Returns:
            Processed frame
        """
        if not shader_chain or len(shader_chain) < 2:
            # Single shader or empty - use normal processing
            if shader_chain:
                shader_info = shader_chain[0]
                self.gpu.set_shader(shader_info['code'])
                return self.gpu.process_frame(frame, shader_info.get('params'))
            return frame
        
        # Try to merge chain
        chain_key = self._generate_chain_key(shader_chain)
        
        # Check if we already have this merged
        if chain_key in self.merged_shaders:
            print(f"[AutoOptimizingGPU] 💚 Using cached merged shader")
            optimized = self.merged_shaders[chain_key]
            self.gpu.set_shader(optimized.merged_shader, cache_key=optimized.cache_key)
            return self.gpu.process_frame(frame, optimized.combined_parameters)
        
        # Try to merge
        self.merge_attempts += 1
        print(f"[AutoOptimizingGPU] 🔗 Attempting to merge {len(shader_chain)} shaders...")
        
        try:
            # Convert to ShaderNode format
            from video.shader_chain_optimizer import ShaderNode
            shader_nodes = []
            for i, shader_info in enumerate(shader_chain):
                shader_nodes.append(ShaderNode(
                    node_id=f"chain_{i}",
                    shader_code=shader_info['code'],
                    parameters=shader_info.get('params', {}),
                    inputs=[],
                    output=''
                ))
            
            # Merge shaders
            optimized = self.merger.merge_shaders(shader_nodes)
            
            # Cache merged shader
            self.merged_shaders[chain_key] = optimized
            self.successful_merges += 1
            self.total_speedup += optimized.expected_speedup
            
            print(f"[AutoOptimizingGPU] ✅ Merged successfully! Expected {optimized.expected_speedup:.1f}x speedup")
            
            # Process with merged shader
            self.gpu.set_shader(optimized.merged_shader, cache_key=optimized.cache_key)
            return self.gpu.process_frame(frame, optimized.combined_parameters)
            
        except Exception as e:
            print(f"[AutoOptimizingGPU] ⚠️ Merge failed: {e}")
            print(f"[AutoOptimizingGPU] Falling back to sequential processing")
            
            # Fallback: process sequentially
            result = frame
            for shader_info in shader_chain:
                self.gpu.set_shader(shader_info['code'])
                result = self.gpu.process_frame(result, shader_info.get('params'))
            return result
    
    def _generate_chain_key(self, shader_chain: List[Dict]) -> str:
        """Generate unique key for shader chain"""
        import hashlib
        
        # Combine all shader codes
        combined = ''.join([s['code'] for s in shader_chain])
        return hashlib.sha256(combined.encode()).hexdigest()[:16]
    
    def get_optimization_stats(self) -> Dict:
        """Get optimization statistics"""
        avg_speedup = self.total_speedup / self.successful_merges if self.successful_merges > 0 else 0.0
        success_rate = (self.successful_merges / self.merge_attempts * 100) if self.merge_attempts > 0 else 0.0
        
        return {
            'merge_attempts': self.merge_attempts,
            'successful_merges': self.successful_merges,
            'success_rate': success_rate,
            'avg_speedup': avg_speedup,
            'cached_chains': len(self.merged_shaders)
        }
    
    def print_stats(self):
        """Print optimization statistics"""
        stats = self.get_optimization_stats()
        
        print("\n" + "="*60)
        print("🔥 AUTO-OPTIMIZATION STATISTICS")
        print("="*60)
        print(f"Merge attempts:     {stats['merge_attempts']}")
        print(f"Successful merges:  {stats['successful_merges']}")
        print(f"Success rate:       {stats['success_rate']:.1f}%")
        print(f"Average speedup:    {stats['avg_speedup']:.2f}x")
        print(f"Cached chains:      {stats['cached_chains']}")
        print("="*60 + "\n")


class ChainDetector:
    """
    Automatically detects shader chains from node graph
    """
    
    def __init__(self):
        self.detected_chains: List[List] = []
        
    def detect_chains(self, nodes: List, connections: List) -> List[List]:
        """
        Detect shader chains in node graph
        
        Args:
            nodes: List of all nodes
            connections: List of connections between nodes
            
        Returns:
            List of detected chains (each chain is a list of nodes)
        """
        chains = []
        visited = set()
        
        # Build adjacency map
        adjacency = {}
        for conn in connections:
            source = conn.get('from_node')
            target = conn.get('to_node')
            if source and target:
                if source not in adjacency:
                    adjacency[source] = []
                adjacency[source].append(target)
        
        # Find chains starting from GPU shader nodes
        for node in nodes:
            if node in visited:
                continue
            
            if self._is_gpu_shader_node(node):
                chain = self._trace_chain(node, adjacency, visited)
                if len(chain) >= 2:  # At least 2 shaders
                    chains.append(chain)
                    print(f"[ChainDetector] 🔗 Found {len(chain)}-node chain")
        
        self.detected_chains = chains
        return chains
    
    def _is_gpu_shader_node(self, node) -> bool:
        """Check if node is a GPU shader effect"""
        # Check for common GPU shader indicators
        return (hasattr(node, 'effect') and 
                hasattr(node.effect, 'gpu_processor') or
                hasattr(node, 'compile_shader'))
    
    def _trace_chain(self, start_node, adjacency: Dict, visited: set) -> List:
        """Trace a shader chain from starting node"""
        chain = [start_node]
        visited.add(start_node)
        current = start_node
        
        while current in adjacency:
            next_nodes = adjacency[current]
            
            # Only continue if single output (linear chain)
            if len(next_nodes) != 1:
                break
            
            next_node = next_nodes[0]
            
            # Stop if not a GPU shader node
            if not self._is_gpu_shader_node(next_node):
                break
            
            # Stop if already visited
            if next_node in visited:
                break
            
            chain.append(next_node)
            visited.add(next_node)
            current = next_node
        
        return chain
