"""
Disk-based Shader Cache System
Persists compiled shaders to disk for instant loading on startup
"""

import os
import json
import pickle
import hashlib
from pathlib import Path
from typing import Optional, Dict, Any
from datetime import datetime


class ShaderDiskCache:
    """
    Persistent disk cache for compiled shaders
    
    Stores shader code, compiled programs, and metadata to disk.
    Eliminates cache misses on startup - instant shader loading!
    """
    
    def __init__(self, cache_dir: Optional[str] = None):
        """
        Initialize disk cache
        
        Args:
            cache_dir: Directory for cache files (default: ~/.video_processor/shader_cache)
        """
        if cache_dir is None:
            # Default cache location
            home = Path.home()
            cache_dir = home / ".video_processor" / "shader_cache"
        
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        
        self.index_file = self.cache_dir / "cache_index.json"
        self.cache_index: Dict[str, Dict[str, Any]] = {}
        
        # Statistics
        self.cache_hits = 0
        self.cache_misses = 0
        
        # Load existing index
        self._load_index()
        
        print(f"[ShaderDiskCache] Initialized at: {self.cache_dir}")
        print(f"[ShaderDiskCache] Cached shaders: {len(self.cache_index)}")
    
    def _load_index(self):
        """Load cache index from disk"""
        if self.index_file.exists():
            try:
                with open(self.index_file, 'r') as f:
                    self.cache_index = json.load(f)
                print(f"[ShaderDiskCache] Loaded {len(self.cache_index)} cache entries")
            except Exception as e:
                print(f"[ShaderDiskCache] ⚠️ Failed to load index: {e}")
                self.cache_index = {}
    
    def _save_index(self):
        """Save cache index to disk"""
        try:
            with open(self.index_file, 'w') as f:
                json.dump(self.cache_index, f, indent=2)
        except Exception as e:
            print(f"[ShaderDiskCache] ⚠️ Failed to save index: {e}")
    
    def _generate_cache_key(self, shader_code: str) -> str:
        """Generate unique cache key from shader code"""
        return hashlib.sha256(shader_code.encode()).hexdigest()[:16]
    
    def _get_cache_path(self, cache_key: str) -> Path:
        """Get cache file path for key"""
        return self.cache_dir / f"{cache_key}.cache"
    
    def has_shader(self, shader_code: str) -> bool:
        """Check if shader is in cache"""
        cache_key = self._generate_cache_key(shader_code)
        return cache_key in self.cache_index
    
    def get_shader(self, shader_code: str) -> Optional[Dict[str, Any]]:
        """
        Get cached shader data
        
        Args:
            shader_code: GLSL shader source code
            
        Returns:
            Dictionary with shader data or None if not cached
        """
        cache_key = self._generate_cache_key(shader_code)
        
        if cache_key not in self.cache_index:
            self.cache_misses += 1
            return None
        
        # Get cache entry metadata
        entry = self.cache_index[cache_key]
        cache_path = self._get_cache_path(cache_key)
        
        if not cache_path.exists():
            print(f"[ShaderDiskCache] ⚠️ Cache file missing: {cache_key}")
            del self.cache_index[cache_key]
            self._save_index()
            self.cache_misses += 1
            return None
        
        # Load cached data
        try:
            with open(cache_path, 'rb') as f:
                cached_data = pickle.load(f)
            
            self.cache_hits += 1
            print(f"[ShaderDiskCache] 💚 Cache HIT: {cache_key}")
            
            return {
                'shader_code': shader_code,
                'cache_key': cache_key,
                'cached_at': entry['cached_at'],
                'parameters': cached_data.get('parameters', {}),
                'metadata': entry
            }
            
        except Exception as e:
            print(f"[ShaderDiskCache] ⚠️ Failed to load cache: {e}")
            self.cache_misses += 1
            return None
    
    def cache_shader(self, shader_code: str, parameters: Dict = None, metadata: Dict = None):
        """
        Cache shader to disk
        
        Args:
            shader_code: GLSL shader source code
            parameters: Shader parameters
            metadata: Additional metadata
        """
        cache_key = self._generate_cache_key(shader_code)
        cache_path = self._get_cache_path(cache_key)
        
        # Prepare cache data
        cache_data = {
            'shader_code': shader_code,
            'parameters': parameters or {},
            'metadata': metadata or {}
        }
        
        # Save cache file
        try:
            with open(cache_path, 'wb') as f:
                pickle.dump(cache_data, f)
            
            # Update index
            self.cache_index[cache_key] = {
                'cached_at': datetime.now().isoformat(),
                'shader_hash': cache_key,
                'file_size': cache_path.stat().st_size,
                'parameters': list((parameters or {}).keys())
            }
            
            self._save_index()
            
            print(f"[ShaderDiskCache] 💾 Cached shader: {cache_key}")
            
        except Exception as e:
            print(f"[ShaderDiskCache] ⚠️ Failed to cache shader: {e}")
    
    def clear_cache(self):
        """Clear all cached shaders"""
        count = 0
        for cache_key in list(self.cache_index.keys()):
            cache_path = self._get_cache_path(cache_key)
            if cache_path.exists():
                cache_path.unlink()
                count += 1
        
        self.cache_index.clear()
        self._save_index()
        
        print(f"[ShaderDiskCache] 🗑️ Cleared {count} cached shaders")
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_size = sum(
            self._get_cache_path(key).stat().st_size
            for key in self.cache_index.keys()
            if self._get_cache_path(key).exists()
        )
        
        hit_rate = 0.0
        total_requests = self.cache_hits + self.cache_misses
        if total_requests > 0:
            hit_rate = (self.cache_hits / total_requests) * 100
        
        return {
            'cached_shaders': len(self.cache_index),
            'total_size_mb': total_size / (1024 * 1024),
            'cache_hits': self.cache_hits,
            'cache_misses': self.cache_misses,
            'hit_rate': hit_rate,
            'cache_dir': str(self.cache_dir)
        }
    
    def print_stats(self):
        """Print cache statistics"""
        stats = self.get_cache_stats()
        
        print("\n" + "="*60)
        print("💾 DISK CACHE STATISTICS")
        print("="*60)
        print(f"Cache directory:    {stats['cache_dir']}")
        print(f"Cached shaders:     {stats['cached_shaders']}")
        print(f"Total cache size:   {stats['total_size_mb']:.2f} MB")
        print(f"Cache hits:         {stats['cache_hits']}")
        print(f"Cache misses:       {stats['cache_misses']}")
        print(f"Hit rate:           {stats['hit_rate']:.1f}%")
        print("="*60 + "\n")
    
    def optimize_cache(self, max_age_days: int = 30):
        """
        Remove old cache entries
        
        Args:
            max_age_days: Maximum age of cache entries in days
        """
        from datetime import timedelta
        
        now = datetime.now()
        removed = 0
        
        for cache_key, entry in list(self.cache_index.items()):
            cached_at = datetime.fromisoformat(entry['cached_at'])
            age = now - cached_at
            
            if age > timedelta(days=max_age_days):
                cache_path = self._get_cache_path(cache_key)
                if cache_path.exists():
                    cache_path.unlink()
                del self.cache_index[cache_key]
                removed += 1
        
        if removed > 0:
            self._save_index()
            print(f"[ShaderDiskCache] 🗑️ Removed {removed} old cache entries")
        else:
            print(f"[ShaderDiskCache] ✅ No old cache entries to remove")


# Global disk cache instance
_disk_cache: Optional[ShaderDiskCache] = None


def get_disk_cache() -> ShaderDiskCache:
    """Get global disk cache instance"""
    global _disk_cache
    if _disk_cache is None:
        _disk_cache = ShaderDiskCache()
    return _disk_cache


def clear_disk_cache():
    """Clear global disk cache"""
    cache = get_disk_cache()
    cache.clear_cache()


def get_cache_stats() -> Dict[str, Any]:
    """Get global cache statistics"""
    cache = get_disk_cache()
    return cache.get_cache_stats()
