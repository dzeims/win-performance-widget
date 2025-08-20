"""
System metrics collection module for Windows desktop widget.
Provides CPU, Memory, Disk, Network, and GPU usage statistics.
"""

import time
import psutil
from typing import Dict, Optional, Tuple
from dataclasses import dataclass

# GPU library imports with fallback logic
GPUTIL_AVAILABLE = False
PYNVML_AVAILABLE = False
WMI_AVAILABLE = False

try:
    import GPUtil
    GPUTIL_AVAILABLE = True
except ImportError:
    pass

try:
    import pynvml
    pynvml.nvmlInit()
    PYNVML_AVAILABLE = True
except:
    pass

# Try WMI as fallback for Windows GPU monitoring
try:
    import subprocess
    import json
    WMI_AVAILABLE = True  # We'll test nvidia-smi when actually needed
except:
    WMI_AVAILABLE = False

GPU_AVAILABLE = GPUTIL_AVAILABLE or PYNVML_AVAILABLE or WMI_AVAILABLE


class NetSampler:
    """Network speed sampler that calculates MB/s based on deltas since last call."""
    
    def __init__(self) -> None:
        """Initialize the network sampler."""
        self._last_bytes_sent: Optional[int] = None
        self._last_bytes_recv: Optional[int] = None
        self._last_time: Optional[float] = None
    
    def get_speed(self) -> Tuple[float, float]:
        """Get network upload/download speed in MB/s since last call.
        
        Returns:
            Tuple[float, float]: (upload_mbps, download_mbps)
        """
        try:
            current_time = time.time()
            stats = psutil.net_io_counters()
            
            if stats is None:
                return 0.0, 0.0
            
            current_sent = stats.bytes_sent
            current_recv = stats.bytes_recv
            
            # First call - initialize and return 0
            if (self._last_bytes_sent is None or 
                self._last_bytes_recv is None or 
                self._last_time is None):
                self._last_bytes_sent = current_sent
                self._last_bytes_recv = current_recv
                self._last_time = current_time
                return 0.0, 0.0
            
            # Calculate time delta
            time_delta = current_time - self._last_time
            if time_delta <= 0:
                return 0.0, 0.0
            
            # Calculate byte deltas
            sent_delta = current_sent - self._last_bytes_sent
            recv_delta = current_recv - self._last_bytes_recv
            
            # Convert to MB/s (1 MB = 1024 * 1024 bytes)
            upload_mbps = sent_delta / (1024 * 1024 * time_delta)
            download_mbps = recv_delta / (1024 * 1024 * time_delta)
            
            # Update for next call
            self._last_bytes_sent = current_sent
            self._last_bytes_recv = current_recv
            self._last_time = current_time
            
            # Ensure non-negative values
            return max(0.0, upload_mbps), max(0.0, download_mbps)
            
        except Exception:
            return 0.0, 0.0
    
    def reset(self) -> None:
        """Reset the sampler state."""
        self._last_bytes_sent = None
        self._last_bytes_recv = None
        self._last_time = None


@dataclass
class SystemMetrics:
    """Data class for system performance metrics."""
    cpu_percent: float
    cpu_per_core: list[float]  # Per-core CPU usage
    memory_percent: float
    disk_percent: float
    network_up_mbps: float
    network_down_mbps: float
    gpu_percent: Optional[float]
    cpu_freq_mhz: Optional[float] = None  # Current CPU frequency in MHz
    disk_active_time: Optional[float] = None  # Disk active time percentage
    disk_avg_response_time: Optional[float] = None  # Average response time in ms
    disk_read_speed: Optional[float] = None  # Read speed in MB/s
    disk_write_speed: Optional[float] = None  # Write speed in MB/s


class MetricsCollector:
    """Collects system performance metrics with minimal overhead."""
    
    def __init__(self) -> None:
        """Initialize the metrics collector."""
        self._net_sampler = NetSampler()
        self._system_drive: str = 'C:\\'
        
        # Initialize disk IO tracking
        try:
            self._disk_io_counters = psutil.disk_io_counters()
            self._last_disk_io_time = time.time()
        except Exception as e:
            print(f"Warning: Disk IO monitoring unavailable: {e}")
            self._disk_io_counters = None
            self._last_disk_io_time = None
        
        # Get system drive letter
        try:
            self._system_drive = psutil.disk_usage('/').mountpoint
        except:
            self._system_drive = 'C:\\'
            
        # Initialize GPU handle for pynvml if available
        self._gpu_handle = None
        if PYNVML_AVAILABLE:
            try:
                self._gpu_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
            except:
                pass
    
    def get_cpu_percent(self) -> float:
        """Get current CPU usage percentage."""
        try:
            return psutil.cpu_percent(interval=None)
        except Exception:
            return 0.0
    
    def get_cpu_per_core(self) -> list[float]:
        """Get CPU usage percentage for each core."""
        try:
            return psutil.cpu_percent(interval=None, percpu=True)
        except Exception:
            return []
    
    def get_memory_percent(self) -> float:
        """Get current memory usage percentage."""
        try:
            return psutil.virtual_memory().percent
        except Exception:
            return 0.0
    
    def get_disk_percent(self) -> float:
        """Get current disk usage percentage for system drive."""
        try:
            return psutil.disk_usage(self._system_drive).percent
        except Exception:
            return 0.0
    
    def get_disk_performance(self) -> Tuple[Optional[float], Optional[float], Optional[float], Optional[float]]:
        """Get disk performance metrics: active time, response time, read speed, write speed.
        
        Returns:
            Tuple[float, float, float, float]: (active_time_percent, avg_response_ms, read_mbps, write_mbps)
        """
        try:
            current_io = psutil.disk_io_counters()
            current_time = time.time()
            
            if current_io is None:
                return None, None, None, None
            
            # Check if disk IO monitoring is available (first time setup failed)
            if self._disk_io_counters is None or self._last_disk_io_time is None:
                # Initialize for next call
                self._disk_io_counters = current_io
                self._last_disk_io_time = current_time
                return None, None, None, None
            
            time_delta = current_time - self._last_disk_io_time
            if time_delta <= 0:
                return None, None, None, None
            
            # Calculate read/write speeds in MB/s
            read_bytes_delta = current_io.read_bytes - self._disk_io_counters.read_bytes
            write_bytes_delta = current_io.write_bytes - self._disk_io_counters.write_bytes
            
            read_mbps = (read_bytes_delta / time_delta) / (1024 * 1024)  # Convert to MB/s
            write_mbps = (write_bytes_delta / time_delta) / (1024 * 1024)
            
            # Calculate disk active time percentage
            read_time_delta = current_io.read_time - self._disk_io_counters.read_time
            write_time_delta = current_io.write_time - self._disk_io_counters.write_time
            total_io_time = read_time_delta + write_time_delta
            
            # Active time as percentage of elapsed time (convert ms to percentage)
            active_time_percent = min(100.0, (total_io_time / (time_delta * 1000)) * 100)
            
            # Calculate average response time
            total_operations = (current_io.read_count - self._disk_io_counters.read_count + 
                              current_io.write_count - self._disk_io_counters.write_count)
            
            if total_operations > 0:
                avg_response_time = total_io_time / total_operations  # Already in ms from psutil
            else:
                avg_response_time = 0.0
            
            # Update stored values for next calculation
            self._disk_io_counters = current_io
            self._last_disk_io_time = current_time
            
            return active_time_percent, avg_response_time, read_mbps, write_mbps
            
        except Exception as e:
            print(f"Disk performance monitoring error: {e}")
            return None, None, None, None
    
    def get_network_speed(self) -> Tuple[float, float]:
        """Get network upload/download speed in MB/s using NetSampler.
        
        Returns:
            Tuple[float, float]: (upload_mbps, download_mbps)
        """
        return self._net_sampler.get_speed()
    
    def get_cpu_freq_mhz(self) -> Optional[float]:
        """Get current CPU frequency in MHz.
        
        Returns:
            Optional[float]: Current CPU frequency in MHz, None if not available
        """
        try:
            cpu_freq = psutil.cpu_freq()
            if cpu_freq is not None:
                return cpu_freq.current
        except Exception:
            pass
        return None
    
    def get_gpu_percent(self) -> Optional[float]:
        """Get current GPU usage percentage.
        
        Tries GPUtil first (gpus[0].load * 100), then fallbacks to 
        pynvml (nvmlDeviceGetUtilizationRates), and finally nvidia-smi command.
        Returns None if GPU not present. Never raises exceptions.
        """
        if not GPU_AVAILABLE:
            return None
        
        # Try GPUtil first (simpler API)
        if GPUTIL_AVAILABLE:
            try:
                gpus = GPUtil.getGPUs()
                if gpus and len(gpus) > 0:
                    return gpus[0].load * 100.0
            except Exception:
                pass
        
        # Fallback to pynvml for NVIDIA GPUs
        if PYNVML_AVAILABLE and self._gpu_handle is not None:
            try:
                utilization = pynvml.nvmlDeviceGetUtilizationRates(self._gpu_handle)
                return float(utilization.gpu)
            except Exception:
                pass
        
        # Final fallback: nvidia-smi command
        if WMI_AVAILABLE:
            try:
                import subprocess
                result = subprocess.run(
                    ['nvidia-smi', '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits'], 
                    capture_output=True, text=True, timeout=3
                )
                if result.returncode == 0:
                    gpu_util = result.stdout.strip()
                    return float(gpu_util)
            except Exception:
                pass
        
        # No GPU available or all methods failed
        return None
    
    def collect_all_metrics(self) -> SystemMetrics:
        """Collect all system metrics in one call."""
        network_up, network_down = self.get_network_speed()
        disk_active_time, disk_response_time, disk_read_speed, disk_write_speed = self.get_disk_performance()
        
        return SystemMetrics(
            cpu_percent=self.get_cpu_percent(),
            cpu_per_core=self.get_cpu_per_core(),
            cpu_freq_mhz=self.get_cpu_freq_mhz(),
            memory_percent=self.get_memory_percent(),
            disk_percent=self.get_disk_percent(),
            network_up_mbps=network_up,
            network_down_mbps=network_down,
            gpu_percent=self.get_gpu_percent(),
            disk_active_time=disk_active_time,
            disk_avg_response_time=disk_response_time,
            disk_read_speed=disk_read_speed,
            disk_write_speed=disk_write_speed
        )