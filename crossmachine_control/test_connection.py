#!/usr/bin/env python3
"""
Test connectivity between two machines
Run this on both machines to verify they can communicate
"""

import socket
import sys

def test_server(port=8888):
    """Run as server - listens for connections"""
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('0.0.0.0', port))
    sock.listen(1)
    
    print(f"Server listening on port {port}...")
    print("Waiting for connection...")
    
    try:
        conn, addr = sock.accept()
        print(f"✓ Connection received from {addr}")
        conn.send(b"Hello from server!")
        data = conn.recv(1024)
        print(f"✓ Received: {data.decode()}")
        conn.close()
        print("✓ Test successful!")
    except Exception as e:
        print(f"✗ Error: {e}")

def test_client(target_ip, port=8888):
    """Run as client - connects to server"""
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(5)
        print(f"Connecting to {target_ip}:{port}...")
        sock.connect((target_ip, port))
        print("✓ Connected!")
        
        data = sock.recv(1024)
        print(f"✓ Received: {data.decode()}")
        sock.send(b"Hello from client!")
        print("✓ Test successful!")
        sock.close()
    except socket.timeout:
        print("✗ Connection timeout - check firewall/network")
    except ConnectionRefusedError:
        print("✗ Connection refused - is server running?")
    except Exception as e:
        print(f"✗ Error: {e}")

def main():
    """Entry point for the test connection CLI"""
    if len(sys.argv) < 2:
        print("Usage:")
        print("  Server: crossmachine-test server [port]")
        print("  Client: crossmachine-test client <IP> [port]")
        print("\nExample:")
        print("  On PC:  crossmachine-test server")
        print("  On Mac: crossmachine-test client 192.168.1.100")
        sys.exit(1)
    
    mode = sys.argv[1].lower()
    port = int(sys.argv[3]) if len(sys.argv) > 3 else 8888
    
    if mode == "server":
        test_server(port)
    elif mode == "client":
        if len(sys.argv) < 3:
            print("Error: Client mode requires target IP")
            sys.exit(1)
        target_ip = sys.argv[2]
        test_client(target_ip, port)
    else:
        print("Error: Mode must be 'server' or 'client'")
        sys.exit(1)


if __name__ == "__main__":
    main()

