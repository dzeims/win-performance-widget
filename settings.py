"""
Settings management for the System Monitor Widget.
Handles persistent window position and application preferences.
"""

import json
import os
from typing import Dict, Any, Tuple
from dataclasses import dataclass, asdict


@dataclass
class WindowSettings:
    """Window positioning and behavior settings."""
    x: int = -1  # -1 means use default positioning
    y: int = -1  # -1 means use default positioning
    start_minimized: bool = False
    always_on_top: bool = True
    snap_to_edges: bool = True
    snap_threshold: int = 20


@dataclass
class AppSettings:
    """Complete application settings."""
    window: WindowSettings
    update_interval_ms: int = 1000
    show_cpu_cores: bool = True
    show_network_speed: bool = True
    color_thresholds: bool = True


class SettingsManager:
    """Manages loading and saving application settings."""
    
    def __init__(self, settings_file: str = "settings.json"):
        """Initialize settings manager.
        
        Args:
            settings_file: Path to settings JSON file (relative to app directory)
        """
        # Get the directory where this script is located
        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        self.settings_path = os.path.join(self.app_dir, settings_file)
        self.settings = self._load_settings()
    
    def _load_settings(self) -> AppSettings:
        """Load settings from JSON file or create defaults."""
        if os.path.exists(self.settings_path):
            try:
                with open(self.settings_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                
                # Create settings objects from loaded data
                window_data = data.get('window', {})
                window_settings = WindowSettings(**window_data)
                
                app_data = {
                    'window': window_settings,
                    'update_interval_ms': data.get('update_interval_ms', 1000),
                    'show_cpu_cores': data.get('show_cpu_cores', True),
                    'show_network_speed': data.get('show_network_speed', True),
                    'color_thresholds': data.get('color_thresholds', True)
                }
                
                return AppSettings(**app_data)
                
            except (json.JSONDecodeError, TypeError, KeyError) as e:
                print(f"Warning: Failed to load settings from {self.settings_path}: {e}")
                print("Using default settings.")
        
        # Return default settings
        return AppSettings(window=WindowSettings())
    
    def save_settings(self) -> None:
        """Save current settings to JSON file."""
        try:
            # Convert settings to dictionary
            settings_dict = {
                'window': asdict(self.settings.window),
                'update_interval_ms': self.settings.update_interval_ms,
                'show_cpu_cores': self.settings.show_cpu_cores,
                'show_network_speed': self.settings.show_network_speed,
                'color_thresholds': self.settings.color_thresholds
            }
            
            # Write to file with nice formatting
            with open(self.settings_path, 'w', encoding='utf-8') as f:
                json.dump(settings_dict, f, indent=2, ensure_ascii=False)
                
        except Exception as e:
            print(f"Warning: Failed to save settings to {self.settings_path}: {e}")
    
    def get_window_position(self, screen_width: int, screen_height: int) -> Tuple[int, int]:
        """Get window position, using defaults if not set.
        
        Args:
            screen_width: Current screen width
            screen_height: Current screen height
            
        Returns:
            Tuple of (x, y) coordinates
        """
        window = self.settings.window
        
        # Use saved position if valid
        if window.x >= 0 and window.y >= 0:
            # Ensure position is still on screen
            if window.x < screen_width - 50 and window.y < screen_height - 50:
                return window.x, window.y
        
        # Default to top-right corner
        return screen_width - 300, 20
    
    def save_window_position(self, x: int, y: int) -> None:
        """Save current window position.
        
        Args:
            x: Window x coordinate
            y: Window y coordinate
        """
        self.settings.window.x = x
        self.settings.window.y = y
        self.save_settings()
    
    def get_start_minimized(self) -> bool:
        """Check if app should start minimized."""
        return self.settings.window.start_minimized
    
    def set_start_minimized(self, minimized: bool) -> None:
        """Set start minimized preference.
        
        Args:
            minimized: True to start minimized
        """
        self.settings.window.start_minimized = minimized
        self.save_settings()
    
    def get_snap_settings(self) -> Tuple[bool, int]:
        """Get edge snapping settings.
        
        Returns:
            Tuple of (snap_enabled, snap_threshold)
        """
        window = self.settings.window
        return window.snap_to_edges, window.snap_threshold


# Global settings instance
_settings_manager = None


def get_settings_manager() -> SettingsManager:
    """Get the global settings manager instance."""
    global _settings_manager
    if _settings_manager is None:
        _settings_manager = SettingsManager()
    return _settings_manager
