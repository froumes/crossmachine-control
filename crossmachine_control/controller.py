#!/usr/bin/env python3
"""
Controller Client
Runs on the machine you're physically using (Mac)
Sends input commands and receives screen captures
"""

import socket
import struct
import threading
import tkinter as tk
from PIL import Image, ImageTk
import io
import pyautogui
from pynput import mouse, keyboard
import sys

class ControllerClient:
    def __init__(self, target_ip, target_port=8888):
        self.target_ip = target_ip
        self.target_port = target_port
        self.sock = None
        self.running = False
        self.root = None
        self.canvas = None
        self.screen_label = None
        
        # Screen dimensions
        self.mac_screen_width = pyautogui.size().width
        self.mac_screen_height = pyautogui.size().height
        self.target_screen_width = 1920  # Will be updated from received images
        self.target_screen_height = 1080
        
        # Mouse position tracking
        self.current_screen = 'mac'  # 'mac' or 'target'
        self.target_mouse_x = 0
        self.target_mouse_y = 0
        
        # Input listeners
        self.mouse_listener = None
        self.keyboard_listener = None
        
    def connect(self):
        """Connect to target server"""
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.sock.connect((self.target_ip, self.target_port))
            print(f"Connected to target at {self.target_ip}:{self.target_port}")
            return True
        except Exception as e:
            print(f"Failed to connect: {e}")
            return False
    
    def start(self):
        """Start the controller"""
        if not self.connect():
            return
        
        self.running = True
        
        # Create GUI window for target screen
        self.root = tk.Tk()
        self.root.title("CrossMachine Control - Target Screen")
        self.root.attributes('-topmost', True)
        
        # Position window to the right of Mac screen (like a second monitor)
        self.root.geometry(f"+{self.mac_screen_width}+0")
        self.root.attributes('-fullscreen', False)
        self.root.resizable(True, True)
        
        self.canvas = tk.Canvas(self.root, bg='black')
        self.canvas.pack(fill=tk.BOTH, expand=True)
        
        self.screen_label = tk.Label(self.root, bg='black')
        self.screen_label.pack(fill=tk.BOTH, expand=True)
        
        # Start receiving screen updates
        screen_thread = threading.Thread(target=self.receive_screen, daemon=True)
        screen_thread.start()
        
        # Start input listeners
        self.start_input_listeners()
        
        # Handle window close
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        
        # Start GUI main loop
        self.root.mainloop()
    
    def receive_screen(self):
        """Receive and display screen captures from target"""
        while self.running:
            try:
                # Receive image size
                size_data = self.sock.recv(4)
                if not size_data or len(size_data) != 4:
                    break
                
                img_size = struct.unpack('!I', size_data)[0]
                
                # Receive image data
                img_data = b''
                while len(img_data) < img_size:
                    chunk = self.sock.recv(min(4096, img_size - len(img_data)))
                    if not chunk:
                        break
                    img_data += chunk
                
                if len(img_data) == img_size:
                    # Update target screen dimensions
                    img = Image.open(io.BytesIO(img_data))
                    self.target_screen_width, self.target_screen_height = img.size
                    
                    # Update window size (maintain aspect ratio, fit to screen)
                    # Scale down if target screen is larger than Mac screen
                    max_width = self.mac_screen_width
                    max_height = self.mac_screen_height
                    
                    scale = min(max_width / self.target_screen_width, max_height / self.target_screen_height, 1.0)
                    display_width = int(self.target_screen_width * scale)
                    display_height = int(self.target_screen_height * scale)
                    
                    self.root.geometry(f"{display_width}x{display_height}+{self.mac_screen_width}+0")
                    
                    # Display image
                    photo = ImageTk.PhotoImage(img)
                    self.screen_label.config(image=photo)
                    self.screen_label.image = photo  # Keep a reference
                
            except Exception as e:
                print(f"Error receiving screen: {e}")
                break
        
        self.stop()
    
    def send_mouse_move(self, x, y):
        """Send mouse move command to target"""
        if self.sock:
            try:
                cmd = struct.pack('!Bii', 1, x, y)  # 1 = mouse move
                self.sock.sendall(cmd)
            except:
                pass
    
    def send_mouse_click(self, button):
        """Send mouse click command to target"""
        if self.sock:
            try:
                # 0=left, 1=right, 2=middle
                btn_code = {'left': 0, 'right': 1, 'middle': 2}.get(button, 0)
                cmd = struct.pack('!BB', 2, btn_code)  # 2 = mouse click
                self.sock.sendall(cmd)
            except:
                pass
    
    def send_mouse_scroll(self, dx, dy):
        """Send mouse scroll command to target"""
        if self.sock:
            try:
                cmd = struct.pack('!Bhh', 3, int(dx), int(dy))  # 3 = mouse scroll
                self.sock.sendall(cmd)
            except:
                pass
    
    def send_key_press(self, key_code, is_press=True):
        """Send key press command to target"""
        if self.sock:
            try:
                cmd = struct.pack('!BBB', 4, key_code, 1 if is_press else 0)  # 4 = key press
                self.sock.sendall(cmd)
            except:
                pass
    
    def on_mouse_move(self, x, y):
        """Handle mouse movement"""
        # Check if mouse is at right edge of Mac screen (switching to target)
        if x >= self.mac_screen_width - 5 and self.current_screen == 'mac':
            # Mouse at right edge - switch to target
            self.current_screen = 'target'
            # Map Y coordinate proportionally
            scale_y = self.target_screen_height / self.mac_screen_height if self.mac_screen_height > 0 else 1
            self.target_mouse_x = 0
            self.target_mouse_y = int(y * scale_y)
            self.send_mouse_move(self.target_mouse_x, self.target_mouse_y)
            # Move Mac mouse to edge to prevent it from going off-screen
            pyautogui.moveTo(self.mac_screen_width - 1, y)
        
        # Check if mouse is at left edge of target window (switching back to Mac)
        elif self.current_screen == 'target' and self.root:
            target_window_x = x - self.mac_screen_width
            if target_window_x <= 5:
                # Mouse at left edge of target window - switch back to Mac
                self.current_screen = 'mac'
                # Map Y coordinate back
                scale_y = self.mac_screen_height / self.target_screen_height if self.target_screen_height > 0 else 1
                mac_y = int(self.target_mouse_y * scale_y)
                pyautogui.moveTo(self.mac_screen_width - 1, mac_y)
        
        # Mouse is on target screen - map coordinates
        elif self.current_screen == 'target' and self.root:
            target_window_x = x - self.mac_screen_width
            if 0 <= target_window_x < self.root.winfo_width():
                # Scale mouse position to target screen
                scale_x = self.target_screen_width / self.root.winfo_width() if self.root.winfo_width() > 0 else 1
                scale_y = self.target_screen_height / self.root.winfo_height() if self.root.winfo_height() > 0 else 1
                
                self.target_mouse_x = int(target_window_x * scale_x)
                self.target_mouse_y = int(y * scale_y)
                # Clamp to target screen bounds
                self.target_mouse_x = max(0, min(self.target_screen_width - 1, self.target_mouse_x))
                self.target_mouse_y = max(0, min(self.target_screen_height - 1, self.target_mouse_y))
                self.send_mouse_move(self.target_mouse_x, self.target_mouse_y)
    
    def on_mouse_click(self, x, y, button, pressed):
        """Handle mouse clicks"""
        if self.current_screen == 'target' and pressed:
            self.send_mouse_click(button.name)
    
    def on_mouse_scroll(self, x, y, dx, dy):
        """Handle mouse scroll"""
        if self.current_screen == 'target':
            self.send_mouse_scroll(dx, dy)
    
    def on_key_press(self, key):
        """Handle key presses"""
        if self.current_screen == 'target':
            try:
                # Map pynput keys to key codes
                if hasattr(key, 'char') and key.char:
                    key_code = ord(key.char)
                    self.send_key_press(key_code, True)
                elif hasattr(key, 'value'):
                    # Extended special keys mapping
                    special_keys = {
                        keyboard.Key.enter: 13,
                        keyboard.Key.backspace: 8,
                        keyboard.Key.tab: 9,
                        keyboard.Key.esc: 27,
                        keyboard.Key.space: 32,
                        keyboard.Key.shift: 16,
                        keyboard.Key.shift_l: 16,
                        keyboard.Key.shift_r: 16,
                        keyboard.Key.ctrl: 17,
                        keyboard.Key.ctrl_l: 17,
                        keyboard.Key.ctrl_r: 17,
                        keyboard.Key.alt: 18,
                        keyboard.Key.alt_l: 18,
                        keyboard.Key.alt_r: 18,
                        keyboard.Key.cmd: 91,
                        keyboard.Key.cmd_l: 91,
                        keyboard.Key.cmd_r: 91,
                        keyboard.Key.caps_lock: 20,
                        keyboard.Key.insert: 45,
                        keyboard.Key.delete: 46,
                        keyboard.Key.end: 35,
                        keyboard.Key.home: 36,
                        keyboard.Key.page_up: 33,
                        keyboard.Key.page_down: 34,
                        keyboard.Key.left: 37,
                        keyboard.Key.up: 38,
                        keyboard.Key.right: 39,
                        keyboard.Key.down: 40,
                    }
                    if key in special_keys:
                        self.send_key_press(special_keys[key], True)
            except Exception as e:
                pass
    
    def start_input_listeners(self):
        """Start listening to mouse and keyboard input"""
        def on_move(x, y):
            self.on_mouse_move(x, y)
        
        def on_click(x, y, button, pressed):
            self.on_mouse_click(x, y, button, pressed)
        
        def on_scroll(x, y, dx, dy):
            self.on_mouse_scroll(x, y, dx, dy)
        
        def on_key(key):
            self.on_key_press(key)
            # Disconnect on Ctrl+Alt+Q
            if key == keyboard.KeyCode.from_char('q'):
                modifiers = keyboard.Listener._modifiers
                if keyboard.Key.ctrl in modifiers and keyboard.Key.alt in modifiers:
                    self.stop()
        
        self.mouse_listener = mouse.Listener(
            on_move=on_move,
            on_click=on_click,
            on_scroll=on_scroll
        )
        self.mouse_listener.start()
        
        self.keyboard_listener = keyboard.Listener(on_press=on_key)
        self.keyboard_listener.start()
    
    def on_closing(self):
        """Handle window close"""
        self.stop()
    
    def stop(self):
        """Stop the controller"""
        self.running = False
        if self.mouse_listener:
            self.mouse_listener.stop()
        if self.keyboard_listener:
            self.keyboard_listener.stop()
        if self.sock:
            try:
                # Send disconnect command
                self.sock.sendall(struct.pack('!B', 5))  # 5 = disconnect
                self.sock.close()
            except:
                pass
        if self.root:
            self.root.quit()
        print("Controller stopped")


def main():
    """Entry point for the controller CLI"""
    if len(sys.argv) < 2:
        print("Usage: crossmachine-controller <TARGET_IP> [port]")
        print("Example: crossmachine-controller 192.168.1.100")
        print("Example: crossmachine-controller 192.168.1.100 9999")
        sys.exit(1)
    
    target_ip = sys.argv[1]
    target_port = int(sys.argv[2]) if len(sys.argv) > 2 else 8888
    
    client = ControllerClient(target_ip, target_port)
    try:
        client.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
        client.stop()


if __name__ == "__main__":
    main()

