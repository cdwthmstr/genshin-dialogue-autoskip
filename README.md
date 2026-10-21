# Genshin Impact - Dialogue Auto-Skip

> **⚠️ DISCLAIMER**: Using third-party software with Genshin Impact is against the game's Terms of Service. Use this tool at your own risk. The developers of this script are not responsible for any consequences, including potential account bans.

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Requirements](#requirements)
- [Installation](#installation)
- [Usage](#usage)
- [Configuration](#configuration)
- [Controls](#controls)
- [How It Works](#how-it-works)
- [Security and Account Risk](#security-and-account-risk)
- [Troubleshooting](#troubleshooting)
- [Gamepad Support](#gamepad-support)
- [Contributing](#contributing)
- [License](#license)

## 🎮 Overview

An automated dialogue skipper for Genshin Impact that intelligently detects and advances through story dialogue. This version uses keyboard and mouse control to simulate the F key press, automatically selecting the bottom dialogue option when choices appear.

The script includes human-like behavior patterns with randomized timing and occasional breaks to appear more natural.

## ✨ Features

- **Automatic Dialogue Detection**: Uses pixel detection to identify when dialogue is active
- **Smart Option Selection**: Automatically chooses the bottom dialogue option
- **Multi-Resolution Support**: Auto-detects and adapts to your screen resolution (HD to 4K+)
- **Human-like Behavior**:
  - Randomized key press intervals (0.12-0.2 seconds)
  - Occasional breaks (3-8 seconds) for natural behavior
  - Intelligent timing variations
- **Easy Controls**: Simple F-key controls for starting, pausing, and stopping
- **Safe Operation**: Only activates when Genshin Impact is the active window
- **Loading Screen Detection**: Prevents actions during loading screens
- **Isolated Setup**: Project-local Python virtual environment

## 📦 Requirements

### System Requirements
- **OS**: Windows (with win32api support)
- **Python**: 3.11 or higher
- **Display**: Primary monitor (multi-monitor setups should have game on primary display)
- **Privileges**: Standard user account; administrator access is not requested

### Software Requirements
- Python 3.11+
- [uv](https://docs.astral.sh/uv/) package manager, installed separately
- Genshin Impact installed and running

### In-Game Settings
**IMPORTANT**: Navigate to **Settings > Other** and set **Auto-Play Story** to **Off**

## 🚀 Installation

### Recommended Setup

1. Install Python 3.11 or later and install `uv` using its official installation instructions. Verify its source before installing it; `run.bat` does not install tools.

2. Clone this repository and enter its directory:
   ```bash
   git clone https://github.com/cdwthmstr/genshin-dialogue-autoskip.git
   cd genshin-dialogue-autoskip
   ```

3. Create the project virtual environment and install the locked dependencies:
   ```bash
   uv sync --locked
   ```
   `uv` creates `.venv` in the project directory. The lockfile records artifact hashes; review dependency changes before syncing.

4. Start the tool with `run.bat` or `uv run --locked autoskip_dialogue.py`. Neither command elevates privileges.

## 📖 Usage

### Quick Start

1. **Launch Genshin Impact** and ensure it's running on your primary display

2. **Run the script**:
   - Run `run.bat`, or
   - Run `uv run --locked autoskip_dialogue.py`

3. **Verify Resolution**:
   - On first run, the script will auto-detect your screen resolution
   - If needed, check or correct `WIDTH` and `HEIGHT` in the ignored project-local `.env` file

4. **Start Auto-Skip**:
   - Press **F8** to activate auto-skip
   - The script will now automatically advance dialogue when detected

5. **Play the Game**:
   - Continue playing normally
   - Dialogue will be automatically skipped when Genshin Impact is the active window

### Controls

| Key | Action | Description |
|-----|--------|-------------|
| **F8** | Start | Activates auto-skip functionality |
| **F9** | Pause | Temporarily pauses auto-skip |
| **F12** | Exit | Closes the application |

### Status Indicators

The console will display the current status:
- **RUNNING**: Auto-skip is active
- **PAUSED**: Auto-skip is temporarily disabled
- **Taking a break**: Simulating natural pause (3-8 seconds)

## ⚙️ Configuration

### Environment Variables

The script stores configuration in a project-local `.env` file, which is ignored by Git. It creates or updates the file on first launch. To set it up manually, copy `.env.example` to `.env` and use your display resolution:

```env
WIDTH=1920
HEIGHT=1080
CONFIRM_BUTTON=f
DEVICE=mnk
```

- **WIDTH**: Screen width in pixels (auto-detected)
- **HEIGHT**: Screen height in pixels (auto-detected)
- **CONFIRM_BUTTON**: One-character in-game interaction key
- **DEVICE**: `mnk` (mouse and keyboard; only supported option in this version)

You can edit `.env` if the auto-detected resolution is incorrect. Do not put secrets in this configuration file.

### Supported Resolutions

The script automatically adapts to various resolutions including:
- **1920x1080** (Full HD)
- **2560x1440** (2K)
- **3840x2160** (4K)
- Custom resolutions and ultrawide monitors

## 🔧 How It Works

### Detection System

The script uses pixel-based detection to identify dialogue states:

1. **Autoplay Button Detection**: Monitors a specific pixel for the characteristic color of the autoplay indicator
2. **Dialogue Option Detection**: Checks for the white speech bubble indicator in dialogue options
3. **Loading Screen Protection**: Verifies the game isn't loading before taking action

### Behavior Patterns

To mimic human interaction:

- **Randomized Timing**: Each F key press has a variable interval (0.12-0.2 seconds)
- **Occasional Breaks**: 4% chance every 30 seconds to take a 3-8 second break
- **Window Checking**: Only acts when Genshin Impact is the active window

### Safety Features

- **Setup Isolation**: Uses dependencies from the project virtual environment
- **Configuration Validation**: Checks resolution, input key, and supported device before starting
- **Error Handling**: Gracefully handles errors with informative messages

## Security and Account Risk

The application does not intentionally make network requests, collect credentials, or modify game files. While running, it listens for global hotkeys and reads screen pixels; it sends keypresses only when the foreground window title exactly matches `Genshin Impact`. Review the source and dependencies before installing. Static inspection and tests cannot guarantee that the application or third-party packages are risk-free.

Third-party automation may violate Genshin Impact's Terms of Service and could lead to account penalties, including a ban. This account-policy risk is separate from computer security.

## 🐛 Troubleshooting

### Common Issues

#### Script won't start
- **Solution**: Run `uv sync --locked` from the project directory, then try `run.bat` again

#### "Python is not installed" error
- **Solution**: Install Python 3.11+ from [python.org](https://www.python.org/downloads/)
- Make sure to check "Add Python to PATH" during installation

#### Dialogue not being skipped
- **Verify**:
  - Genshin Impact is the active window
  - Auto-skip is enabled (press F8)
  - In-game "Auto-Play Story" is set to **Off**
  - Game is running on primary monitor

#### Wrong resolution detected
- **Solution**: Manually edit `.env` file with correct dimensions:
  ```env
  WIDTH=your_width
  HEIGHT=your_height
  ```

#### Key presses not working
- **Check**:
   - The project virtual environment is set up
  - No other programs are intercepting keyboard input
  - Genshin Impact has focus

### Error Messages

| Error | Meaning | Solution |
|-------|---------|----------|
| "The project virtual environment was not found" | Dependencies are not set up | Run `uv sync --locked` from the project directory |
| "Project dependencies are missing" | A required package is unavailable | Run `uv sync --locked`, then launch again |
| "WIDTH and HEIGHT must be positive whole numbers" | Invalid display configuration | Correct the values in `.env` or remove them to re-detect |

### Getting Help

If you encounter issues:

1. Check the console output for error messages
2. Verify all requirements are met
3. Open an issue on GitHub with:
   - Error message
   - Python version
   - Screen resolution
   - Windows version

## 🎮 Gamepad Support

This branch (`main`) is optimized for **keyboard and mouse** controls.

If you play Genshin Impact with a **gamepad/controller**, switch to the [gamepad_only](https://github.com/1hubert/genshin-dialogue-autoskip/tree/gamepad_only) branch for gamepad-optimized detection and controls.

## 🤝 Contributing

Contributions are welcome! Here's how you can help:

### Development Setup

1. Fork and clone the repository
2. Install development dependencies:
   ```bash
   uv sync
   ```

3. Run linters and type checkers:
   ```bash
   uvx ruff check .
   uvx ruff format .
   uvx --with types-pywin32 --with types-PyAutoGUI mypy autoskip_dialogue.py
   ```

### Pull Request Guidelines

- Write clear, descriptive commit messages
- Follow the existing code style (enforced by ruff)
- Add type hints for new functions
- Test on multiple resolutions if possible
- Update documentation for new features

## 📄 License

This project is provided as-is for educational purposes.

**Remember**: Using automation tools with Genshin Impact violates the game's Terms of Service and may result in account penalties including permanent bans. Use at your own risk.

---

**Made with ❤️ by the community** | **Not affiliated with HoYoverse/miHoYo**
