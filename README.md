# Windows System Monitor Widget

A modern system monitoring widget for Windows with a card-based UI.

## Core Files

- `main.py` - Main application entry point
- `metrics.py` - System metrics collection (CPU, Memory, Disk, Network, GPU)
- `ui_modern.py` - Modern UI implementation with card-based design
- `settings.py` - Settings management
- `settings.json` - Configuration file
- `requirements.txt` - Python dependencies

## Features

- Real-time system monitoring
- Modern card-based UI with dark theme
- Color-coded thresholds (green < 50%, amber 50-80%, red > 80%)
- Separate network upload/download cards
- Draggable window
- GPU monitoring support (NVIDIA)
- Configurable update intervals

## Requirements

Install dependencies:
```
pip install -r requirements.txt
```

## Usage

Run the application:
```
python main.py
```

Close the window to exit.
