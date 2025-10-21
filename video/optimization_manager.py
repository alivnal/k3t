"""
Optimization Manager - Coordinates shader chain optimization

This module ties together the analyzer, merger, and cache to provide
automatic shader chain optimization with minimal user intervention.

Usage:
    manager = OptimizationManager()
    manager.enable_optimization()
    optimized_frame = manager.process_with_optimization(frame, nodes, connections)
"""

from typing import List, Dict, Optional, Tuple
import numpy as np
from .shader_chain_optimizer import (
    ShaderChainAnalyzer,
    ShaderCodeMerger,
    ShaderCache,
    OptimizedChain,
    get_global_cache
)


class OptimizationManager:
    """Manages shader chain optimization across the application"""
    
    def __init__(self):
        self.analyzer = ShaderChainAnalyzer()
        self.merger = ShaderCodeMerger()
        self.cache = get_global_cache()
        
        self.enabled = True
        self.optimized_chains: Dict[str, OptimizedChain] = {}
        self.performance_stats = {
            'frames_processed': 0,
            'chains_optimized': 0,
            'avg_speedup': 0.0,
            'total_time_saved': 0.0
        }
        
        print("[OptimizationManager] 🔥 Initialized - GPU Ninja Mode!")
    
    def enable_optimization(self):
        """Enable shader chain optimization"""
        self.enabled = True
        print("[OptimizationManager] ✅ Optimization ENABLED")
    
    def disable_optimization(self):
        """Disable shader chain optimization"""
        self.enabled = False
        print("[OptimizationManager] ⏸️ Optimization DISABLED")
    
    def analyze_and_optimize(self, nodes: List, connections: List) -> List[OptimizedChain]:
        """
        Analyze node graph and create optimized shader chains
        
        Args:
            nodes: List of nodes in the graph
            connections: List of connections between nodes
            
        Returns:
            List of optimized shader chains
        """
        if not self.enabled:
            return []
        
        print("[OptimizationManager] 🔍 Analyzing graph for optimization opportunities...")
        
        # Analyze graph
        mergeable_chains = self.analyzer.analyze_graph(nodes, connections)
        
        if not mergeable_chains:
            print("[OptimizationManager] ℹ️ No optimizable chains found")
            return []
        
        # Merge chains
        optimized = []
        for chain in mergeable_chains:
            opt_chain = self.merger.merge_shaders(chain)
            optimized.append(opt_chain)
            
            # Store for reuse
            self.optimized_chains[opt_chain.cache_key] = opt_chain
        
        # Update stats
        self.performance_stats['chains_optimized'] += len(optimized)
        
        # Print optimization summary
        self._print_optimization_summary(optimized)
        
        return optimized
    
    def get_optimization_hints(self) -> List[str]:
        """Get optimization hints from analyzer"""
        return self.analyzer.optimization_hints
    
    def get_cache_stats(self) -> Dict:
        """Get shader cache statistics"""
        return self.cache.get_stats()
    
    def get_performance_stats(self) -> Dict:
        """Get performance statistics"""
        return self.performance_stats.copy()
    
    def clear_cache(self):
        """Clear shader cache"""
        self.cache.clear()
        self.optimized_chains.clear()
        print("[OptimizationManager] 🧹 Cleared cache and optimized chains")
    
    def _print_optimization_summary(self, optimized: List[OptimizedChain]):
        """Print optimization summary"""
        print("\n" + "="*60)
        print("🔥 OPTIMIZATION SUMMARY")
        print("="*60)
        
        for i, chain in enumerate(optimized, 1):
            node_count = len(chain.node_ids)
            speedup = chain.expected_speedup
            
            print(f"\n Chain #{i}:")
            print(f"   Nodes merged: {node_count}")
            print(f"   Expected speedup: {speedup:.1f}x")
            print(f"   Cache key: {chain.cache_key}")
        
        total_speedup = sum(c.expected_speedup for c in optimized) / len(optimized)
        print(f"\n Average speedup: {total_speedup:.1f}x")
        print("="*60 + "\n")


class OptimizationHintWidget:
    """UI widget to display optimization hints"""
    
    def __init__(self, manager: OptimizationManager):
        self.manager = manager
        self.hints: List[str] = []
        
    def update_hints(self):
        """Update hints from manager"""
        self.hints = self.manager.get_optimization_hints()
        
    def get_hint_text(self) -> str:
        """Get formatted hint text"""
        if not self.hints:
            return "✅ No optimization opportunities detected"
        
        text = "💡 Optimization Opportunities:\n"
        for hint in self.hints:
            text += f"  {hint}\n"
        
        # Add cache stats
        cache_stats = self.manager.get_cache_stats()
        text += f"\n📊 Cache: {cache_stats['size']} shaders, "
        text += f"{cache_stats['hit_rate']:.1f}% hit rate"
        
        return text


def create_optimization_manager() -> OptimizationManager:
    """Factory function to create optimization manager"""
    return OptimizationManager()
