# CrossMachine Control

A KVM-style application that allows you to control both your Mac and PC from a single Mac, with screens acting as extensions of each other.

## Features

- **Shared Mouse & Keyboard**: Use one Mac's mouse and keyboard to control both machines
- **Screen Extension**: Screens act as dual monitors - move mouse between them seamlessly
- **Cross-Platform**: Works on both macOS and Windows
- **Real-time**: Low-latency screen sharing and input forwarding (~30 FPS)

## Architecture

- **Controller**: Runs on the machine you're physically using (Mac)
- **Target**: Runs on the machine you want to control (PC or second Mac)
- **Network**: Uses TCP sockets for reliable communication

## Setup

### Prerequisites

```bash
pip install -r requirements.txt
```

**Note**: On macOS, you may need to grant accessibility permissions for the controller to capture mouse/keyboard input:
- System Settings → Privacy & Security → Accessibility → Add Python/Terminal

### Running

1. **On the Target Machine** (PC or second Mac):
   ```bash
   python target.py
   ```
   Note the IP address shown in the console (e.g., `192.168.1.100`).

2. **On the Controller Machine** (your main Mac):
   ```bash
   python controller.py <TARGET_IP>
   ```
   Replace `<TARGET_IP>` with the IP address from step 1.
   
   Example:
   ```bash
   python controller.py 192.168.1.100
   ```

## Usage

- **Switching Screens**: Move your mouse to the right edge of your Mac screen to switch control to the PC. Move to the left edge of the PC window to switch back to Mac.
- **Keyboard Input**: Keyboard input follows the mouse cursor - it goes to whichever screen the mouse is on.
- **Disconnect**: Close the target screen window or press `Ctrl+Alt+Q` to disconnect.

## How It Works

1. **Target Machine** captures its screen and sends compressed JPEG images over the network (~30 FPS)
2. **Controller Machine** displays the target screen in a window positioned to the right of your Mac screen (like a second monitor)
3. Mouse and keyboard input are forwarded to the target when your cursor is in the target window
4. The system detects when you move between screens by monitoring cursor position at screen edges

## Troubleshooting

- **Connection refused**: Make sure both machines are on the same network and firewall allows port 8888
- **Mouse/keyboard not working**: Check accessibility permissions on macOS
- **Screen not updating**: Check network connection and ensure target.py is still running
- **High latency**: Reduce image quality in `target.py` (line ~165) or increase delay between frames

## Security

⚠️ **Warning**: This application has no built-in encryption. Only use on trusted networks or add encryption before production use.

## Future Improvements

- [ ] Add encryption (TLS/SSL)
- [ ] Support multiple target machines
- [ ] Clipboard sharing
- [ ] File transfer
- [ ] Better key mapping for special characters
- [ ] Configuration file for custom settings
