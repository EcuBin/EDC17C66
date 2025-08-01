#!/usr/bin/env python3
"""
Test client for ZenZeFi Mercedes Proxy
Demonstrates basic ECU communication through the proxy
"""

import socket
import time
import struct
import sys

class MercedesTestClient:
    """Test client for Mercedes ECU communication"""
    
    def __init__(self, proxy_host="localhost", proxy_port=8080):
        self.proxy_host = proxy_host
        self.proxy_port = proxy_port
        self.socket = None
        
    def connect(self):
        """Connect to the proxy server"""
        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.socket.connect((self.proxy_host, self.proxy_port))
            print(f"Connected to ZenZeFi proxy at {self.proxy_host}:{self.proxy_port}")
            return True
        except Exception as e:
            print(f"Failed to connect to proxy: {e}")
            return False
            
    def disconnect(self):
        """Disconnect from proxy"""
        if self.socket:
            self.socket.close()
            self.socket = None
            print("Disconnected from proxy")
            
    def send_diagnostic_request(self, service_id, data=b''):
        """Send a diagnostic request through the proxy"""
        if not self.socket:
            print("Not connected to proxy")
            return None
            
        try:
            # Create UDS frame
            request = bytes([service_id]) + data
            print(f"Sending request: Service 0x{service_id:02X}, Data: {data.hex()}")
            
            self.socket.send(request)
            
            # Wait for response
            response = self.socket.recv(4096)
            print(f"Received response: {response.hex()}")
            
            return response
            
        except Exception as e:
            print(f"Error sending request: {e}")
            return None
            
    def test_diagnostic_session(self):
        """Test diagnostic session control"""
        print("\n=== Testing Diagnostic Session Control ===")
        
        # Start diagnostic session (Service 0x10)
        response = self.send_diagnostic_request(0x10, b'\x01')  # Default session
        if response:
            print("Diagnostic session started successfully")
        else:
            print("Failed to start diagnostic session")
            
    def test_read_data_by_identifier(self):
        """Test reading data by identifier"""
        print("\n=== Testing Read Data By Identifier ===")
        
        # Read VIN (Vehicle Identification Number) - DID 0xF190
        response = self.send_diagnostic_request(0x22, b'\xF1\x90')
        if response:
            print(f"VIN response received: {response.hex()}")
        
        # Read ECU Software Number - DID 0xF194
        response = self.send_diagnostic_request(0x22, b'\xF1\x94')
        if response:
            print(f"Software number response: {response.hex()}")
            
    def test_ecu_identification(self):
        """Test ECU identification"""
        print("\n=== Testing ECU Identification ===")
        
        # Read ECU Serial Number - DID 0xF18C
        response = self.send_diagnostic_request(0x22, b'\xF1\x8C')
        if response:
            print(f"ECU Serial Number: {response.hex()}")
            
        # Read ECU Hardware Number - DID 0xF191
        response = self.send_diagnostic_request(0x22, b'\xF1\x91')
        if response:
            print(f"ECU Hardware Number: {response.hex()}")
            
    def run_full_test(self):
        """Run complete test suite"""
        print("Starting ZenZeFi Mercedes Proxy Test")
        print("=" * 50)
        
        if not self.connect():
            return False
            
        try:
            # Run test sequence
            self.test_diagnostic_session()
            time.sleep(1)
            
            self.test_ecu_identification()
            time.sleep(1)
            
            self.test_read_data_by_identifier()
            
            print("\n=== Test completed successfully ===")
            return True
            
        except KeyboardInterrupt:
            print("\nTest interrupted by user")
            return False
        except Exception as e:
            print(f"Test failed: {e}")
            return False
        finally:
            self.disconnect()

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ZenZeFi Mercedes Proxy Test Client')
    parser.add_argument('--host', default='localhost',
                       help='Proxy host (default: localhost)')
    parser.add_argument('--port', type=int, default=8080,
                       help='Proxy port (default: 8080)')
    parser.add_argument('--service', type=str,
                       help='Single service to test (hex format, e.g., 0x10)')
    parser.add_argument('--data', type=str, default='',
                       help='Data to send with service (hex format)')
    
    args = parser.parse_args()
    
    client = MercedesTestClient(args.host, args.port)
    
    if args.service:
        # Single service test
        if not client.connect():
            sys.exit(1)
            
        try:
            service_id = int(args.service, 16)
            data = bytes.fromhex(args.data) if args.data else b''
            
            print(f"Testing single service: 0x{service_id:02X}")
            response = client.send_diagnostic_request(service_id, data)
            
            if response:
                print(f"Success: {response.hex()}")
            else:
                print("Failed")
                
        except ValueError:
            print("Invalid service ID or data format")
        finally:
            client.disconnect()
    else:
        # Full test suite
        success = client.run_full_test()
        sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()