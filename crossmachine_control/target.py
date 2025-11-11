#!/usr/bin/env python3
"""
Target Machine Server
Runs on the machine you want to control (PC or second Mac)
Receives input commands and sends screen captures
"""

import socket
import threading
import struct
import pyautogui
import mss
import io
from PIL import Image
import sys

# Disable pyautogui failsafe for remote control
pyautogui.FAILSAFE = False

class TargetServer:
    def __init__(self, host='0.0.0.0', port=8888):
        self.host = host
        self.port = port
        self.sock = None
        self.client_sock = None
        self.client_addr = None
        self.running = False
        self.screen_capture = mss.mss()
        
    def get_local_ip(self):
        """Get the local IP address of this machine"""
        try:
            # Connect to a remote address to determine local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except Exception:
            return "127.0.0.1"
    
    def start(self):
        """Start the server and wait for connections"""
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind((self.host, self.port))
        self.sock.listen(1)
        
        local_ip = self.get_local_ip()
        print(f"Target server started on {local_ip}:{self.port}")
        print(f"Waiting for controller to connect...")
        print(f"Share this IP with the controller: {local_ip}")
        
        self.client_sock, self.client_addr = self.sock.accept()
        print(f"Controller connected from {self.client_addr}")
        
        self.running = True
        
        # Start threads for handling input and sending screen
        input_thread = threading.Thread(target=self.handle_input, daemon=True)
        screen_thread = threading.Thread(target=self.send_screen, daemon=True)
        
        input_thread.start()
        screen_thread.start()
        
        try:
            input_thread.join()
            screen_thread.join()
        except KeyboardInterrupt:
            print("\nShutting down...")
            self.stop()
    
    def handle_input(self):
        """Handle input commands from controller"""
        while self.running:
            try:
                # Receive command type (1 byte)
                cmd_type = self.client_sock.recv(1)
                if not cmd_type:
                    break
                
                cmd_type = cmd_type[0]
                
                if cmd_type == 1:  # Mouse move
                    data = self.client_sock.recv(8)
                    if len(data) == 8:
                        x, y = struct.unpack('!ii', data)
                        pyautogui.moveTo(x, y)
                
                elif cmd_type == 2:  # Mouse click
                    data = self.client_sock.recv(1)
                    if len(data) == 1:
                        button = data[0]  # 0=left, 1=right, 2=middle
                        pyautogui.click(button=('left', 'right', 'middle')[button])
                
                elif cmd_type == 3:  # Mouse scroll
                    data = self.client_sock.recv(4)
                    if len(data) == 4:
                        dx, dy = struct.unpack('!hh', data)
                        pyautogui.scroll(dy)
                
                elif cmd_type == 4:  # Key press
                    data = self.client_sock.recv(2)
                    if len(data) == 2:
                        key_code, is_press = struct.unpack('!BB', data)
                        # Map key codes to pyautogui keys
                        if is_press:
                            try:
                                key_name = self.map_key_code(key_code)
                                if key_name:
                                    pyautogui.press(key_name)
                                elif 32 <= key_code <= 126:  # Printable ASCII
                                    # Type the character directly
                                    pyautogui.write(chr(key_code), interval=0)
                            except Exception as e:
                                print(f"Key press error: {e}")
                
                elif cmd_type == 5:  # Disconnect
                    print("Controller requested disconnect")
                    break
                    
            except Exception as e:
                print(f"Error handling input: {e}")
                break
        
        self.stop()
    
    def map_key_code(self, code):
        """Map key codes to pyautogui key names"""
        # Extended key mapping
        key_map = {
            13: 'enter',
            8: 'backspace',
            9: 'tab',
            27: 'esc',
            32: 'space',
            16: 'shift',
            17: 'ctrl',
            18: 'alt',
            91: 'cmd',  # Windows key / Cmd
            20: 'capslock',
            45: 'insert',
            46: 'delete',
            35: 'end',
            36: 'home',
            33: 'pageup',
            34: 'pagedown',
            37: 'left',
            38: 'up',
            39: 'right',
            40: 'down',
        }
        return key_map.get(code, '')
    
    def send_screen(self):
        """Continuously send screen captures to controller"""
        while self.running:
            try:
                # Capture screen
                screenshot = self.screen_capture.grab(self.screen_capture.monitors[1])
                img = Image.frombytes("RGB", screenshot.size, screenshot.bgra, "raw", "BGRX")
                
                # Compress image
                img_bytes = io.BytesIO()
                img.save(img_bytes, format='JPEG', quality=70, optimize=True)
                img_data = img_bytes.getvalue()
                
                # Send size and data
                size = struct.pack('!I', len(img_data))
                self.client_sock.sendall(size)
                self.client_sock.sendall(img_data)
                
                # Small delay to control frame rate (adjust for performance)
                import time
                time.sleep(0.033)  # ~30 FPS
                
            except Exception as e:
                print(f"Error sending screen: {e}")
                break
        
        self.stop()
    
    def stop(self):
        """Stop the server"""
        self.running = False
        if self.client_sock:
            self.client_sock.close()
        if self.sock:
            self.sock.close()
        print("Target server stopped")


def main():
    """Entry point for the target CLI"""
    port = 8888
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            print("Usage: crossmachine-target [port]")
            print("Default port: 8888")
            sys.exit(1)
    
    server = TargetServer(port=port)
    try:
        server.start()
    except KeyboardInterrupt:
        print("\nShutting down...")
        server.stop()


if __name__ == "__main__":
    main()

