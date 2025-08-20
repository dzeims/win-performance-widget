"""
Modern Tkinter UI module for the system metrics widget.
"""
import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional
from metrics import SystemMetrics
from settings import get_settings_manager


class ModernMetricsWidget:
    """Modern system metrics widget with card-based design."""

    def __init__(self, update_callback: Callable[[], SystemMetrics]) -> None:
        """Initialize the modern metrics widget UI."""
        self.update_callback = update_callback
        self.settings_manager = get_settings_manager()
        self._last_metrics: Optional[SystemMetrics] = None
        self._is_dragging = False
        self.drag_data = {"x": 0, "y": 0}
        
        # Initialize colors first
        self.colors = {
            'bg_primary': '#0f0f0f',        # Darker primary background
            'bg_secondary': '#1a1a1a',      # Secondary background
            'bg_card': '#2a2a2a',           # Card background
            'bg_card_hover': '#333333',     # Card hover state
            'bg_card_shadow': '#000000',    # Card shadow
            'text_primary': '#ffffff',       # Primary text
            'text_secondary': '#b0b0b0',    # Secondary text
            'text_muted': '#808080',        # Muted text
            'accent_blue': '#0078d4',       # Microsoft blue
            'accent_purple': '#6264a7',     # Modern purple
            'accent_teal': '#00b7c3',       # Teal accent
            'success': '#00ff88',           # Success green
            'warning': '#ffb900',           # Warning amber
            'danger': '#d13438',            # Danger red
            'border': '#404040',            # Border color
            'gradient_start': '#2a2a2a',    # Gradient start
            'gradient_end': '#1a1a1a'       # Gradient end
        }
        
        self._setup_window()
        self._setup_styles()
        self._create_widgets()
        

    def _setup_window(self) -> None:
        """Configure the modern window properties with enhanced styling."""
        self.root = tk.Tk()
        self.root.title("Modern System Monitor")
        self.root.resizable(False, False)
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        
        # Enhanced modern background with darker theme
        self.root.configure(bg=self.colors['bg_primary'])
        
        # Get position from settings
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x, y = self.settings_manager.get_window_position(screen_width, screen_height)
        
        # Enhanced window size for better card display with 10 cards
        self.root.geometry(f"420x720+{x}+{y}")
        
        # Handle start minimized
        if self.settings_manager.get_start_minimized():
            self.root.withdraw()
            self.root.after(100, self._show_minimized)
            
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)
        self.root.bind("<Configure>", self._on_window_configure)

    def _setup_styles(self) -> None:
        """Configure modern styles with enhanced visual effects."""
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # Configure enhanced frame styles
        self.style.configure('Modern.TFrame', 
                           background=self.colors['bg_primary'],
                           relief='flat',
                           borderwidth=0)
        
        self.style.configure('Card.TFrame', 
                           background=self.colors['bg_card'],
                           relief='flat',
                           borderwidth=0)
        
        self.style.configure('CardShadow.TFrame', 
                           background=self.colors['bg_card_shadow'],
                           relief='flat',
                           borderwidth=0)
        
        # Enhanced label styles
        self.style.configure('ModernTitle.TLabel',
                           background=self.colors['bg_primary'],
                           foreground=self.colors['text_primary'],
                           font=('Segoe UI', 16, 'bold'),
                           anchor='w')
        
        self.style.configure('ModernClose.TLabel',
                           background=self.colors['bg_primary'],
                           foreground=self.colors['danger'],
                           font=('Segoe UI', 14, 'bold'),
                           cursor='hand2')
        
        self.style.configure('CardIcon.TLabel',
                           background=self.colors['bg_card'],
                           foreground=self.colors['accent_blue'],
                           font=('Segoe UI', 18))
        
        self.style.configure('CardLabel.TLabel',
                           background=self.colors['bg_card'],
                           foreground=self.colors['text_secondary'],
                           font=('Segoe UI', 10))
        
        self.style.configure('CardValue.TLabel',
                           background=self.colors['bg_card'],
                           foreground=self.colors['text_primary'],
                           font=('Segoe UI', 12, 'bold'))
        
        # Status-specific styles
        self.style.configure('Success.TLabel',
                           background=self.colors['bg_card'],
                           foreground=self.colors['success'],
                           font=('Segoe UI', 12, 'bold'))
        
        self.style.configure('Warning.TLabel',
                           background=self.colors['bg_card'],
                           foreground=self.colors['warning'],
                           font=('Segoe UI', 12, 'bold'))
        
        self.style.configure('Danger.TLabel',
                           background=self.colors['bg_card'],
                           foreground=self.colors['danger'],
                           font=('Segoe UI', 12, 'bold'))

    def _create_widgets(self) -> None:
        """Create widgets."""
        main_container = ttk.Frame(self.root, style='Modern.TFrame')
        main_container.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)
        
        # Dragging bindings
        main_container.bind("<Button-1>", self._start_drag)
        main_container.bind("<B1-Motion>", self._on_drag)
        main_container.bind("<ButtonRelease-1>", self._end_drag)
        
        # Header
        header_frame = ttk.Frame(main_container, style='Modern.TFrame')
        header_frame.pack(fill=tk.X, pady=(0, 12))
        
        header_frame.bind("<Button-1>", self._start_drag)
        header_frame.bind("<B1-Motion>", self._on_drag)
        header_frame.bind("<ButtonRelease-1>", self._end_drag)
        
        title_label = ttk.Label(header_frame, text="SYSTEM METRICS", style='ModernTitle.TLabel')
        title_label.pack(side=tk.LEFT)
        title_label.bind("<Button-1>", self._start_drag)
        title_label.bind("<B1-Motion>", self._on_drag)
        title_label.bind("<ButtonRelease-1>", self._end_drag)
        
        close_label = ttk.Label(header_frame, text="✕", style='ModernClose.TLabel', cursor="hand2")
        close_label.pack(side=tk.RIGHT)
        close_label.bind("<Button-1>", lambda e: self._on_closing())
        
        # Metrics frame
        metrics_frame = ttk.Frame(main_container, style='Modern.TFrame')
        metrics_frame.pack(fill=tk.BOTH, expand=True)
        
        # Create cards
        self.cpu_card = self._create_card(metrics_frame, "🖥️", "CPU", 0)
        self.cpu_cores_card = self._create_card(metrics_frame, "⬛", "Cores", 1)
        self.memory_card = self._create_card(metrics_frame, "🧠", "Memory", 2)
        self.disk_card = self._create_card(metrics_frame, "💾", "Storage", 3)
        self.disk_active_card = self._create_card(metrics_frame, "⏱️", "Disk Active", 4)
        self.disk_read_card = self._create_card(metrics_frame, "📖", "Read Speed", 5)
        self.disk_write_card = self._create_card(metrics_frame, "✏️", "Write Speed", 6)
        
        # Separate network cards
        self.network_upload_card = self._create_card(metrics_frame, "📤", "Net Upload", 7)
        self.network_download_card = self._create_card(metrics_frame, "📥", "Net Download", 8)
        
        self.gpu_card = self._create_card(metrics_frame, "🎮", "Graphics", 9)

    def _create_card(self, parent, icon: str, label: str, row: int) -> dict:
        """Create an enhanced modern metric card with visual effects."""
        # Enhanced shadow frame with larger offset for depth
        shadow_frame = ttk.Frame(parent, style='CardShadow.TFrame', width=300, height=60)
        shadow_frame.grid(row=row, column=0, sticky="ew", padx=(4, 0), pady=(4, 0))
        
        # Main card frame with enhanced styling
        card_frame = ttk.Frame(parent, style='Card.TFrame', width=300, height=60)
        card_frame.grid(row=row, column=0, sticky="ew", padx=(0, 4), pady=(0, 4))
        
        # Configure grid weights for responsive design
        parent.columnconfigure(0, weight=1)
        
        # Inner frame with enhanced padding
        inner_frame = ttk.Frame(card_frame, style='Card.TFrame')
        inner_frame.pack(fill=tk.BOTH, expand=True, padx=16, pady=10)
        
        # Left section with icon and label
        left_frame = ttk.Frame(inner_frame, style='Card.TFrame')
        left_frame.pack(side=tk.LEFT, fill=tk.Y)
        
        # Enhanced icon with larger size and better styling
        icon_label = ttk.Label(left_frame, text=icon, style='CardIcon.TLabel')
        icon_label.pack(side=tk.LEFT, padx=(0, 12))
        
        # Enhanced label with better typography
        name_label = ttk.Label(left_frame, text=label, style='CardLabel.TLabel')
        name_label.pack(side=tk.LEFT, anchor=tk.W)
        
        # Enhanced value display with right alignment
        value_label = ttk.Label(inner_frame, text="---%", style='CardValue.TLabel', anchor='e')
        value_label.pack(side=tk.RIGHT, anchor=tk.E)
        
        # Add hover effects by binding mouse events
        widgets_for_hover = [shadow_frame, card_frame, inner_frame, left_frame, icon_label, name_label, value_label]
        
        def on_enter(event):
            """Handle mouse enter for hover effect."""
            card_frame.configure(style='Card.TFrame')  # Could be enhanced further
            
        def on_leave(event):
            """Handle mouse leave for hover effect."""
            card_frame.configure(style='Card.TFrame')
        
        # Bind hover effects
        for widget in widgets_for_hover:
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
        
        # Enhanced dragging bindings
        for widget in widgets_for_hover:
            widget.bind("<Button-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._on_drag)
            widget.bind("<ButtonRelease-1>", self._end_drag)
        
        return {
            'frame': card_frame,
            'shadow_frame': shadow_frame,
            'icon': icon_label,
            'label': name_label,
            'value': value_label
        }
        for widget in [shadow_frame, card_frame, inner_frame, left_frame, icon_label, name_label, value_label]:
            widget.bind("<Button-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._on_drag)
            widget.bind("<ButtonRelease-1>", self._end_drag)
        
        return {
            'frame': card_frame,
            'shadow_frame': shadow_frame,
            'icon': icon_label,
            'label': name_label,
            'value': value_label
        }

    def update_display(self, metrics: SystemMetrics) -> None:
        """Update the display with enhanced color-coded metrics."""
        try:
            self._last_metrics = metrics
            
            # Helper function for threshold-based styling
            def get_threshold_style(percentage: float) -> str:
                if percentage < 50:
                    return 'Success.TLabel'
                elif percentage < 80:
                    return 'Warning.TLabel'
                else:
                    return 'Danger.TLabel'
            
            # Update CPU with color coding
            cpu_style = get_threshold_style(metrics.cpu_percent)
            self.cpu_card['value'].config(text=f"{metrics.cpu_percent:4.1f}%")
            self.cpu_card['value'].config(style=cpu_style)
            
            # Update CPU cores with enhanced visualization
            cores_bar = self._create_cores_bar(metrics.cpu_per_core)
            self.cpu_cores_card['value'].config(text=cores_bar)
            self.cpu_cores_card['value'].config(style='CardValue.TLabel')
            
            # Update Memory with color coding
            mem_style = get_threshold_style(metrics.memory_percent)
            self.memory_card['value'].config(text=f"{metrics.memory_percent:4.1f}%")
            self.memory_card['value'].config(style=mem_style)
            
            # Update Disk with color coding
            disk_style = get_threshold_style(metrics.disk_percent)
            self.disk_card['value'].config(text=f"{metrics.disk_percent:4.1f}%")
            self.disk_card['value'].config(style=disk_style)
            
            # Update disk I/O with enhanced color coding
            if hasattr(metrics, 'disk_active_time') and metrics.disk_active_time is not None:
                active_style = get_threshold_style(metrics.disk_active_time)
                self.disk_active_card['value'].config(text=f"{metrics.disk_active_time:4.1f}%")
                self.disk_active_card['value'].config(style=active_style)
            else:
                self.disk_active_card['value'].config(text="Measuring...")
                self.disk_active_card['value'].config(style='CardValue.TLabel')
                
            if hasattr(metrics, 'disk_read_speed') and metrics.disk_read_speed is not None:
                read_text = f"{metrics.disk_read_speed:4.1f} MB/s" if metrics.disk_read_speed < 10 else f"{metrics.disk_read_speed:4.0f} MB/s"
                # Color code based on speed: green for high speed, blue for medium, gray for low
                read_style = 'Success.TLabel' if metrics.disk_read_speed > 100 else 'Warning.TLabel' if metrics.disk_read_speed > 10 else 'CardValue.TLabel'
                self.disk_read_card['value'].config(text=read_text, style=read_style)
            else:
                self.disk_read_card['value'].config(text="Measuring...", style='CardValue.TLabel')
                
            if hasattr(metrics, 'disk_write_speed') and metrics.disk_write_speed is not None:
                write_text = f"{metrics.disk_write_speed:4.1f} MB/s" if metrics.disk_write_speed < 10 else f"{metrics.disk_write_speed:4.0f} MB/s"
                # Color code based on speed: green for high speed, blue for medium, gray for low
                write_style = 'Success.TLabel' if metrics.disk_write_speed > 100 else 'Warning.TLabel' if metrics.disk_write_speed > 10 else 'CardValue.TLabel'
                self.disk_write_card['value'].config(text=write_text, style=write_style)
            else:
                self.disk_write_card['value'].config(text="Measuring...", style='CardValue.TLabel')
            
            # Update network upload with enhanced color coding
            upload_text = f"{metrics.network_up_mbps:4.1f} MB/s" if metrics.network_up_mbps < 10 else f"{metrics.network_up_mbps:4.0f} MB/s"
            upload_style = 'Success.TLabel' if metrics.network_up_mbps > 50 else 'Warning.TLabel' if metrics.network_up_mbps > 10 else 'CardValue.TLabel'
            self.network_upload_card['value'].config(text=upload_text, style=upload_style)
            
            # Update network download with enhanced color coding
            download_text = f"{metrics.network_down_mbps:4.1f} MB/s" if metrics.network_down_mbps < 10 else f"{metrics.network_down_mbps:4.0f} MB/s"
            download_style = 'Success.TLabel' if metrics.network_down_mbps > 50 else 'Warning.TLabel' if metrics.network_down_mbps > 10 else 'CardValue.TLabel'
            self.network_download_card['value'].config(text=download_text, style=download_style)
            
            # Update GPU with color coding
            if metrics.gpu_percent is not None:
                gpu_style = get_threshold_style(metrics.gpu_percent)
                self.gpu_card['value'].config(text=f"{metrics.gpu_percent:4.1f}%", style=gpu_style)
            else:
                self.gpu_card['value'].config(text="N/A", style='CardValue.TLabel')
                
        except Exception as e:
            print(f"Error updating modern display: {e}")

    def _create_cores_bar(self, core_percentages):
        """Create CPU cores visualization."""
        if not core_percentages:
            return "N/A"
        blocks = ['░', '▒', '▓', '█']
        bar_parts = []
        for percentage in core_percentages:
            if percentage < 25:
                bar_parts.append(blocks[0])
            elif percentage < 50:
                bar_parts.append(blocks[1])
            elif percentage < 75:
                bar_parts.append(blocks[2])
            else:
                bar_parts.append(blocks[3])
        return ''.join(bar_parts)

    def _start_drag(self, event):
        """Start dragging."""
        self._is_dragging = True
        self.drag_data["x"] = event.x_root - self.root.winfo_x()
        self.drag_data["y"] = event.y_root - self.root.winfo_y()

    def _on_drag(self, event):
        """Handle dragging."""
        if not self._is_dragging:
            return
        new_x = event.x_root - self.drag_data["x"]
        new_y = event.y_root - self.drag_data["y"]
        snapped_x, snapped_y = self._apply_edge_snapping(new_x, new_y)
        self.root.geometry(f"+{snapped_x}+{snapped_y}")
        
    def _end_drag(self, event):
        """End dragging."""
        self._is_dragging = False

    def _apply_edge_snapping(self, x: int, y: int):
        """Apply edge snapping."""
        snap_enabled, snap_threshold = self.settings_manager.get_snap_settings()
        if not snap_enabled:
            return x, y
            
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        window_width = self.root.winfo_width()
        window_height = self.root.winfo_height()
        
        if x <= snap_threshold:
            x = 0
        elif x + window_width >= screen_width - snap_threshold:
            x = screen_width - window_width
        
        if y <= snap_threshold:
            y = 0
        elif y + window_height >= screen_height - snap_threshold:
            y = screen_height - window_height
        
        return x, y

    def _show_minimized(self):
        """Show minimized."""
        self.root.deiconify()
        self.root.iconify()

    def _on_window_configure(self, event):
        """Handle window configure."""
        if event.widget == self.root and not self._is_dragging:
            if hasattr(self, '_save_position_after_id') and self._save_position_after_id:
                self.root.after_cancel(self._save_position_after_id)
            self._save_position_after_id = self.root.after(500, self._save_current_position)

    def _save_current_position(self):
        """Save current position."""
        try:
            x = self.root.winfo_x()
            y = self.root.winfo_y()
            self.settings_manager.save_window_position(x, y)
        except tk.TclError:
            pass

    def _on_closing(self):
        """Handle closing."""
        self._save_current_position()
        self.root.quit()
        self.root.destroy()

    def get_root(self):
        """Get root window."""
        return self.root

    def is_alive(self):
        """Check if alive."""
        try:
            return self.root.winfo_exists()
        except tk.TclError:
            return False


# Compatibility alias
MetricsWidget = ModernMetricsWidget
