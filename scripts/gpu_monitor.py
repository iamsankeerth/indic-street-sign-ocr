#!/usr/bin/env python3
"""
GPU Memory Monitor using nvidia-ml-py (pynvml)
Monitors GPU memory and utilization during inference.
Optimized for NVIDIA RTX 2050 with CUDA 12.5 on Windows.
"""

import threading
import time
from datetime import datetime
from typing import Dict, List, Optional, Any


class GPUMemoryMonitor:
    """
    Thread-safe GPU memory monitor using NVIDIA Management Library.
    Samples GPU metrics at regular intervals during model inference.
    """
    
    def __init__(self, gpu_id: int = 0, interval: float = 0.5):
        """
        Initialize GPU monitor.
        
        Args:
            gpu_id: GPU device ID (0 for first GPU)
            interval: Sampling interval in seconds
        """
        self.gpu_id = gpu_id
        self.interval = interval
        self.monitoring = False
        self.data: List[Dict[str, Any]] = []
        self.thread: Optional[threading.Thread] = None
        self.start_time: Optional[float] = None
        
        # Try to initialize NVML
        self.nvml_available = False
        self.handle = None
        self.gpu_name = "Unknown"
        
        try:
            import pynvml
            self.pynvml = pynvml
            self.pynvml.nvmlInit()
            self.handle = self.pynvml.nvmlDeviceGetHandleByIndex(gpu_id)
            self.gpu_name = self.pynvml.nvmlDeviceGetName(self.handle)
            self.nvml_available = True
        except ImportError:
            print("Warning: nvidia-ml-py not installed. GPU monitoring disabled.")
            print("Install with: pip install nvidia-ml-py")
        except Exception as e:
            print(f"Warning: Could not initialize NVML: {e}")
            print("GPU monitoring will be disabled.")
    
    def _sample(self) -> Dict[str, Any]:
        """Take a single sample of GPU metrics."""
        if not self.nvml_available or not self.handle:
            return {}
        
        sample = {
            'timestamp': time.time() - self.start_time if self.start_time else 0,
            'datetime': datetime.now().isoformat(),
            'gpu_id': self.gpu_id
        }
        
        try:
            # Memory info
            mem_info = self.pynvml.nvmlDeviceGetMemoryInfo(self.handle)
            sample['memory_used_mb'] = mem_info.used / (1024 ** 2)
            sample['memory_free_mb'] = mem_info.free / (1024 ** 2)
            sample['memory_total_mb'] = mem_info.total / (1024 ** 2)
            sample['memory_utilization_percent'] = (mem_info.used / mem_info.total) * 100
            
            # GPU utilization
            try:
                util = self.pynvml.nvmlDeviceGetUtilizationRates(self.handle)
                sample['gpu_utilization_percent'] = util.gpu
                sample['memory_controller_utilization'] = util.memory
            except:
                pass
            
            # Temperature
            try:
                sample['temperature_c'] = self.pynvml.nvmlDeviceGetTemperature(
                    self.handle, 
                    self.pynvml.NVML_TEMPERATURE_GPU
                )
            except:
                pass
            
            # Power usage
            try:
                power = self.pynvml.nvmlDeviceGetPowerUsage(self.handle)
                sample['power_watts'] = power / 1000.0  # Convert mW to W
            except:
                pass
            
        except Exception as e:
            sample['error'] = str(e)
        
        return sample
    
    def _monitor_loop(self):
        """Background monitoring loop."""
        self.start_time = time.time()
        
        while self.monitoring:
            sample = self._sample()
            if sample:
                self.data.append(sample)
            time.sleep(self.interval)
    
    def start(self):
        """Start monitoring in background thread."""
        if not self.nvml_available:
            print("GPU monitoring not available (NVML not initialized)")
            return False
        
        if self.monitoring:
            print("Monitoring already running")
            return True
        
        self.monitoring = True
        self.data = []
        self.thread = threading.Thread(target=self._monitor_loop, daemon=True)
        self.thread.start()
        print(f"Started GPU monitoring: {self.gpu_name} (sampling every {self.interval}s)")
        return True
    
    def stop(self) -> List[Dict[str, Any]]:
        """Stop monitoring and return collected data."""
        if not self.monitoring:
            return self.data
        
        self.monitoring = False
        if self.thread:
            self.thread.join(timeout=2.0)
        
        # Shutdown NVML
        if self.nvml_available:
            try:
                self.pynvml.nvmlShutdown()
            except:
                pass
        
        print(f"Stopped GPU monitoring. Collected {len(self.data)} samples")
        return self.data
    
    def get_summary(self) -> Dict[str, Any]:
        """Get summary statistics of the monitoring session."""
        if not self.data:
            return {
                'gpu_name': self.gpu_name,
                'samples': 0,
                'duration_seconds': 0,
                'error': 'No data collected'
            }
        
        memory_values = [d.get('memory_used_mb', 0) for d in self.data if 'memory_used_mb' in d]
        gpu_util_values = [d.get('gpu_utilization_percent', 0) for d in self.data if 'gpu_utilization_percent' in d]
        
        summary = {
            'gpu_name': self.gpu_name,
            'gpu_id': self.gpu_id,
            'samples': len(self.data),
            'duration_seconds': self.data[-1].get('timestamp', 0) if self.data else 0,
            'peak_memory_mb': max(memory_values) if memory_values else 0,
            'min_memory_mb': min(memory_values) if memory_values else 0,
            'avg_memory_mb': sum(memory_values) / len(memory_values) if memory_values else 0,
            'final_memory_mb': memory_values[-1] if memory_values else 0,
        }
        
        if gpu_util_values:
            summary['avg_gpu_utilization'] = sum(gpu_util_values) / len(gpu_util_values)
            summary['peak_gpu_utilization'] = max(gpu_util_values)
        
        # Temperature
        temps = [d.get('temperature_c') for d in self.data if d.get('temperature_c')]
        if temps:
            summary['peak_temperature_c'] = max(temps)
            summary['avg_temperature_c'] = sum(temps) / len(temps)
        
        # Power
        power_values = [d.get('power_watts') for d in self.data if d.get('power_watts')]
        if power_values:
            summary['peak_power_watts'] = max(power_values)
            summary['avg_power_watts'] = sum(power_values) / len(power_values)
        
        return summary
    
    def get_current_memory(self) -> Optional[float]:
        """Get current GPU memory usage in MB."""
        if not self.nvml_available or not self.handle:
            return None
        
        try:
            mem_info = self.pynvml.nvmlDeviceGetMemoryInfo(self.handle)
            return mem_info.used / (1024 ** 2)
        except:
            return None
    
    def save_to_json(self, filepath: str):
        """Save monitoring data to JSON file."""
        import json
        
        output = {
            'gpu_name': self.gpu_name,
            'gpu_id': self.gpu_id,
            'sampling_interval_seconds': self.interval,
            'summary': self.get_summary(),
            'data': self.data
        }
        
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(output, f, indent=2)
        
        print(f"Saved GPU monitoring data to: {filepath}")


class DummyGPUMonitor:
    """Dummy monitor for when NVML is not available."""
    
    def __init__(self, *args, **kwargs):
        self.gpu_name = "N/A (NVML not available)"
        self.data = []
    
    def start(self):
        print("GPU monitoring disabled (NVML not available)")
        return False
    
    def stop(self):
        return []
    
    def get_summary(self):
        return {'gpu_name': self.gpu_name, 'samples': 0, 'error': 'NVML not available'}
    
    def get_current_memory(self):
        return None
    
    def save_to_json(self, filepath):
        pass


def create_monitor(gpu_id: int = 0, interval: float = 0.5):
    """Factory function to create appropriate monitor."""
    try:
        import pynvml
        return GPUMemoryMonitor(gpu_id, interval)
    except ImportError:
        return DummyGPUMonitor(gpu_id, interval)


if __name__ == "__main__":
    # Test the monitor
    print("Testing GPU Memory Monitor...")
    print("-" * 60)
    
    monitor = create_monitor(gpu_id=0, interval=0.5)
    
    if monitor.start():
        print(f"Monitoring {monitor.gpu_name} for 5 seconds...")
        time.sleep(5)
        data = monitor.stop()
        
        summary = monitor.get_summary()
        print("\nMonitoring Summary:")
        print(f"  GPU: {summary['gpu_name']}")
        print(f"  Duration: {summary['duration_seconds']:.2f}s")
        print(f"  Samples: {summary['samples']}")
        print(f"  Peak Memory: {summary['peak_memory_mb']:.2f} MB")
        print(f"  Avg Memory: {summary['avg_memory_mb']:.2f} MB")
        
        if 'avg_gpu_utilization' in summary:
            print(f"  Avg GPU Util: {summary['avg_gpu_utilization']:.1f}%")
        
        # Save test data
        monitor.save_to_json('test_gpu_monitor.json')
    else:
        print("Could not start monitoring. Check NVML installation.")
