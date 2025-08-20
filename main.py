"""
Main application file for the Windows desktop system metrics widget.
Implements update_metrics() function with module-level NetSampler singleton.
Now includes persistent settings support.
"""

import time
import threading
import psutil
from typing import Optional, Dict, Union, Tuple
from metrics import NetSampler, MetricsCollector
from settings import get_settings_manager

# Module-level NetSampler singleton
_net_sampler = NetSampler()

# Module-level MetricsCollector for GPU detection
_metrics_collector = MetricsCollector()

# Module-level cache for values and timing
_cache = {
    'cpu': 0.0,
    'cpu_per_core': [],
    'mem': 0.0,
    'disk': 0.0,
    'net': (0.0, 0.0),
    'gpu': None,
    'last_update': 0.0,
    'last_disk_update': 0.0,  # Disk updates less frequently
    'last_gpu_update': 0.0,   # GPU updates less frequently
    'update_count': 0
}

# Update intervals (in seconds) for different metrics
CPU_UPDATE_INTERVAL = 0.2     # Update CPU every 200ms (fast but not every call)
MEM_UPDATE_INTERVAL = 0.3     # Update memory every 300ms (fairly stable)
DISK_UPDATE_INTERVAL = 5.0    # Update disk every 5 seconds (slow changing)
GPU_UPDATE_INTERVAL = 0.5     # Update GPU every 500ms (moderate changing)
NET_UPDATE_INTERVAL = 0.1     # Update network every 100ms minimum


def update_metrics() -> Dict[str, Union[float, Tuple[float, float], None]]:
    """Update and return system metrics as a dictionary with smart caching.
    
    Optimized for <5ms execution time by caching slow-changing metrics
    and updating them at different intervals:
    - CPU/Memory: Every call (fast changing)
    - Network: Every 100ms minimum (fast changing)  
    - GPU: Every 500ms (moderate changing)
    - Disk: Every 5 seconds (slow changing)
    
    Returns:
        dict: {
            'cpu': float,           # CPU usage percentage
            'mem': float,           # Memory usage percentage  
            'disk': float,          # Disk usage percentage (cached)
            'net': (float, float),  # Network (upload_mbps, download_mbps)
            'gpu': float or None    # GPU usage percentage (cached)
        }
    """
    import time
    global _cache
    
    current_time = time.time()
    _cache['update_count'] += 1
    
    # Always update CPU and Memory (lightweight and fast-changing)
    try:
        _cache['cpu'] = psutil.cpu_percent(interval=None)
        _cache['cpu_per_core'] = psutil.cpu_percent(interval=None, percpu=True)
    except Exception as e:
        if _cache['update_count'] <= 3:  # Only print first few errors
            print(f"Error getting CPU: {e}")
        _cache['cpu_per_core'] = []
    
    try:
        _cache['mem'] = psutil.virtual_memory().percent
    except Exception as e:
        if _cache['update_count'] <= 3:
            print(f"Error getting memory: {e}")
    
    # Update Disk only every 5 seconds (slow-changing)
    if (current_time - _cache['last_disk_update']) >= DISK_UPDATE_INTERVAL:
        try:
            _cache['disk'] = psutil.disk_usage("C:\\").percent
            _cache['last_disk_update'] = current_time
        except Exception as e:
            if _cache['update_count'] <= 3:
                print(f"Error getting disk: {e}")
    
    # Update Network with minimum interval to avoid excessive calls
    if (current_time - _cache['last_update']) >= NET_UPDATE_INTERVAL:
        try:
            _cache['net'] = _net_sampler.get_speed()
        except Exception as e:
            if _cache['update_count'] <= 3:
                print(f"Error getting network: {e}")
    
    # Update GPU only every 500ms (moderate changing, potentially expensive)
    if (current_time - _cache['last_gpu_update']) >= GPU_UPDATE_INTERVAL:
        try:
            # Use MetricsCollector for GPU detection (includes nvidia-smi fallback)
            _cache['gpu'] = _metrics_collector.get_gpu_percent()
            _cache['last_gpu_update'] = current_time
            
        except Exception as e:
            if _cache['update_count'] <= 3:
                print(f"Error getting GPU: {e}")
    
    # Update last_update timestamp
    _cache['last_update'] = current_time
    
    # Return current cached values
    return {
        'cpu': _cache['cpu'],
        'cpu_per_core': _cache['cpu_per_core'],
        'mem': _cache['mem'],
        'disk': _cache['disk'],
        'net': _cache['net'],
        'gpu': _cache['gpu']
    }


class SystemMonitorApp:
    """Main application class that coordinates metrics collection and UI updates."""
    
    def __init__(self) -> None:
        """Initialize the system monitor application."""
        from ui_modern import ModernMetricsWidget
        self.widget: Optional[ModernMetricsWidget] = None
        self.running = False
        self.update_thread: Optional[threading.Thread] = None
        
    def get_current_metrics(self):
        """Get current system metrics using MetricsCollector."""
        return _metrics_collector.collect_all_metrics()
    
    def _update_loop(self) -> None:
        """Background thread that updates metrics using configured interval."""
        settings_manager = get_settings_manager()
        
        while self.running and self.widget and self.widget.is_alive():
            try:
                # Collect metrics
                metrics = self.get_current_metrics()
                
                # Update UI on main thread
                if self.widget and self.widget.is_alive():
                    self.widget.get_root().after(0, lambda m=metrics: self.widget.update_display(m))
                
                # Wait for next update using configured interval
                update_interval_ms = settings_manager.settings.update_interval_ms
                time.sleep(update_interval_ms / 1000.0)
                
            except Exception as e:
                print(f"Error in update loop: {e}")
                time.sleep(1.0)  # Continue even on error
    
    def start(self) -> None:
        """Start the system monitor widget."""
        try:
            from ui_modern import ModernMetricsWidget
            
            # Create the modern UI widget
            self.widget = ModernMetricsWidget(self.get_current_metrics)
            
            # Start the update thread
            self.running = True
            self.update_thread = threading.Thread(target=self._update_loop, daemon=True)
            self.update_thread.start()
            
            # Initial metrics update
            initial_metrics = self.get_current_metrics()
            self.widget.update_display(initial_metrics)
            
            # Start the Tkinter main loop
            print("Modern System Monitor Widget started. Close window to exit.")
            self.widget.get_root().mainloop()
            
        except Exception as e:
            print(f"Error starting modern application: {e}")
        finally:
            self.stop()
    
    def stop(self) -> None:
        """Stop the system monitor widget."""
        self.running = False
        
        if self.update_thread and self.update_thread.is_alive():
            self.update_thread.join(timeout=2.0)
        
        print("System Monitor Widget stopped.")


def demo_update_metrics():
    """Demonstrate the update_metrics() function."""
    print("=== update_metrics() Function Demo ===")
    print("\nFunction returns a dictionary with:")
    print("  'cpu': CPU usage percentage (float)")
    print("  'mem': Memory usage percentage (float)")
    print("  'disk': System drive usage percentage (float)")
    print("  'net': Network speeds tuple (upload_mbps, download_mbps)")
    print("  'gpu': GPU usage percentage (float) or None")
    
    print("\n📊 Sample metrics:")
    
    # Test the function a few times
    for i in range(3):
        try:
            metrics = update_metrics()
            print(f"\nCall {i+1}:")
            print(f"  CPU: {metrics['cpu']:5.1f}%")
            print(f"  MEM: {metrics['mem']:5.1f}%")
            print(f"  DISK: {metrics['disk']:4.1f}%")
            print(f"  NET: ↑{metrics['net'][0]:6.3f} ↓{metrics['net'][1]:6.3f} MB/s")
            print(f"  GPU: {metrics['gpu']:5.1f}%" if metrics['gpu'] is not None else "  GPU:   N/A")
            
            if i < 2:  # Don't sleep after last iteration
                time.sleep(1)
                
        except Exception as e:
            print(f"  Error: {e}")


def main() -> None:
    """Main entry point for the application."""
    print("Starting Modern Windows System Monitor Widget...")
    print("Features: Card-based UI, modern colors, improved typography")
    print("Requirements: psutil, GPUtil or pynvml for GPU monitoring")
    print("Using module-level NetSampler singleton and update_metrics() function")
    
    try:
        # Uncomment to test update_metrics() function first
        # demo_update_metrics()
        # return
        
        app = SystemMonitorApp()
        app.start()
    except KeyboardInterrupt:
        print("\nShutdown requested by user...")
    except Exception as e:
        print(f"Unexpected error: {e}")
    finally:
        print("Goodbye!")


if __name__ == "__main__":
    main()