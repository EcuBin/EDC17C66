#!/usr/bin/env python3
"""
ZenZeFi Mercedes Proxy
Proxy server for Mercedes ECU communication via ZenZeFi protocol
"""

import socket
import threading
import logging
import time
import struct
from typing import Dict, Optional, Tuple
import json

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('zenzefi_mercedes_proxy.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class MercedesECUProtocol:
    """Mercedes ECU protocol handler for EDC17C66 and similar units"""
    
    # Mercedes specific protocol constants
    MERCEDES_HEADER = b'\x00\x00\x07\xD0'
    ECU_RESPONSE_HEADER = b'\x00\x00\x07\xD8'
    
    # Service IDs for Mercedes ECU
    SERVICE_DIAGNOSTIC_SESSION = 0x10
    SERVICE_ECU_RESET = 0x11
    SERVICE_READ_DATA = 0x22
    SERVICE_READ_MEMORY = 0x23
    SERVICE_WRITE_DATA = 0x2E
    SERVICE_ROUTINE_CONTROL = 0x31
    
    def __init__(self):
        self.session_active = False
        self.security_access_level = 0
        
    def create_request_frame(self, service_id: int, data: bytes = b'') -> bytes:
        """Create a properly formatted request frame"""
        payload = bytes([service_id]) + data
        length = len(payload)
        frame = self.MERCEDES_HEADER + struct.pack('>H', length) + payload
        return frame
    
    def parse_response_frame(self, frame: bytes) -> Tuple[bool, int, bytes]:
        """Parse ECU response frame"""
        if len(frame) < 6:
            return False, 0, b''
            
        if frame[:4] != self.ECU_RESPONSE_HEADER:
            return False, 0, b''
            
        length = struct.unpack('>H', frame[4:6])[0]
        if len(frame) < 6 + length:
            return False, 0, b''
            
        service_id = frame[6]
        data = frame[7:6+length]
        
        return True, service_id, data

class ZenZeFiMercedesProxy:
    """Main proxy class for Mercedes ECU communication"""
    
    def __init__(self, listen_port: int = 8080, target_host: str = "192.168.1.1", target_port: int = 502):
        self.listen_port = listen_port
        self.target_host = target_host
        self.target_port = target_port
        self.running = False
        self.clients: Dict[str, socket.socket] = {}
        self.ecu_protocol = MercedesECUProtocol()
        
        # Mercedes specific configuration
        self.mercedes_config = {
            "ecu_id": "10SW034933P695FKS1",
            "hw_pn": "6519012802",
            "boot_pn": "6519041400",
            "prog_pn": "6519022703",
            "calibration_pn": "6519035053",
            "model": "CR41NFZ-651-FKS1-447A_LL-140kW-3OSL2S_D-EU6I_OPS-ME17",
            "device": "45/1/EDC17C66/1/P695//P_695_FKS1__CV180500///"
        }
        
    def start(self):
        """Start the proxy server"""
        self.running = True
        server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        
        try:
            server_socket.bind(('0.0.0.0', self.listen_port))
            server_socket.listen(5)
            logger.info(f"ZenZeFi Mercedes Proxy started on port {self.listen_port}")
            logger.info(f"Target ECU: {self.target_host}:{self.target_port}")
            logger.info(f"ECU Model: {self.mercedes_config['model']}")
            
            while self.running:
                try:
                    client_socket, address = server_socket.accept()
                    client_id = f"{address[0]}:{address[1]}"
                    logger.info(f"New client connected: {client_id}")
                    
                    # Start client handler thread
                    client_thread = threading.Thread(
                        target=self.handle_client,
                        args=(client_socket, client_id)
                    )
                    client_thread.daemon = True
                    client_thread.start()
                    
                except socket.error as e:
                    if self.running:
                        logger.error(f"Socket error: {e}")
                        
        except Exception as e:
            logger.error(f"Failed to start proxy server: {e}")
        finally:
            server_socket.close()
            
    def handle_client(self, client_socket: socket.socket, client_id: str):
        """Handle individual client connections"""
        self.clients[client_id] = client_socket
        target_socket = None
        
        try:
            # Connect to target ECU
            target_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            target_socket.settimeout(10)
            target_socket.connect((self.target_host, self.target_port))
            logger.info(f"Connected to target ECU for client {client_id}")
            
            # Start bidirectional data forwarding
            client_to_target_thread = threading.Thread(
                target=self.forward_data,
                args=(client_socket, target_socket, f"{client_id}->ECU")
            )
            target_to_client_thread = threading.Thread(
                target=self.forward_data,
                args=(target_socket, client_socket, f"ECU->{client_id}")
            )
            
            client_to_target_thread.daemon = True
            target_to_client_thread.daemon = True
            
            client_to_target_thread.start()
            target_to_client_thread.start()
            
            # Wait for threads to complete
            client_to_target_thread.join()
            target_to_client_thread.join()
            
        except socket.timeout:
            logger.error(f"Connection timeout to ECU for client {client_id}")
        except ConnectionRefusedError:
            logger.error(f"ECU connection refused for client {client_id}")
        except Exception as e:
            logger.error(f"Error handling client {client_id}: {e}")
        finally:
            if client_id in self.clients:
                del self.clients[client_id]
            if target_socket:
                target_socket.close()
            client_socket.close()
            logger.info(f"Client {client_id} disconnected")
            
    def forward_data(self, source: socket.socket, destination: socket.socket, direction: str):
        """Forward data between client and ECU with protocol processing"""
        buffer_size = 4096
        
        try:
            while self.running:
                data = source.recv(buffer_size)
                if not data:
                    break
                    
                # Log and process the data
                self.log_data_transfer(direction, data)
                processed_data = self.process_data(data, direction)
                
                if processed_data:
                    destination.send(processed_data)
                    
        except socket.error as e:
            logger.debug(f"Socket error in {direction}: {e}")
        except Exception as e:
            logger.error(f"Error forwarding data {direction}: {e}")
            
    def process_data(self, data: bytes, direction: str) -> bytes:
        """Process and modify data based on Mercedes protocol"""
        try:
            # Process outgoing requests (client to ECU)
            if "->ECU" in direction:
                return self.process_ecu_request(data)
            # Process incoming responses (ECU to client)
            else:
                return self.process_ecu_response(data)
                
        except Exception as e:
            logger.error(f"Error processing data: {e}")
            return data  # Return original data if processing fails
            
    def process_ecu_request(self, data: bytes) -> bytes:
        """Process requests going to the ECU"""
        # Add Mercedes-specific headers or modifications if needed
        logger.debug(f"Processing ECU request: {data.hex()}")
        
        # Check if this is a diagnostic session request
        if len(data) >= 1 and data[0] == self.ecu_protocol.SERVICE_DIAGNOSTIC_SESSION:
            logger.info("Diagnostic session request detected")
            
        return data
        
    def process_ecu_response(self, data: bytes) -> bytes:
        """Process responses coming from the ECU"""
        logger.debug(f"Processing ECU response: {data.hex()}")
        
        # Parse the response using Mercedes protocol
        valid, service_id, payload = self.ecu_protocol.parse_response_frame(data)
        
        if valid:
            logger.info(f"Valid ECU response - Service ID: 0x{service_id:02X}")
            
        return data
        
    def log_data_transfer(self, direction: str, data: bytes):
        """Log data transfers with hex representation"""
        hex_data = data.hex().upper()
        logger.debug(f"{direction}: {len(data)} bytes - {hex_data}")
        
        # Log specific Mercedes ECU frames
        if len(data) >= 4:
            header = data[:4]
            if header == self.ecu_protocol.MERCEDES_HEADER:
                logger.info(f"Mercedes request frame detected: {hex_data}")
            elif header == self.ecu_protocol.ECU_RESPONSE_HEADER:
                logger.info(f"Mercedes response frame detected: {hex_data}")
                
    def stop(self):
        """Stop the proxy server"""
        logger.info("Stopping ZenZeFi Mercedes Proxy...")
        self.running = False
        
        # Close all client connections
        for client_id, client_socket in self.clients.items():
            try:
                client_socket.close()
            except:
                pass
                
        logger.info("ZenZeFi Mercedes Proxy stopped")
        
    def get_status(self) -> Dict:
        """Get current proxy status"""
        return {
            "running": self.running,
            "connected_clients": len(self.clients),
            "target_host": self.target_host,
            "target_port": self.target_port,
            "listen_port": self.listen_port,
            "mercedes_config": self.mercedes_config
        }

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description='ZenZeFi Mercedes ECU Proxy')
    parser.add_argument('--listen-port', type=int, default=8080,
                       help='Port to listen on (default: 8080)')
    parser.add_argument('--target-host', default='192.168.1.1',
                       help='Target ECU host (default: 192.168.1.1)')
    parser.add_argument('--target-port', type=int, default=502,
                       help='Target ECU port (default: 502)')
    parser.add_argument('--log-level', choices=['DEBUG', 'INFO', 'WARNING', 'ERROR'],
                       default='INFO', help='Log level (default: INFO)')
    
    args = parser.parse_args()
    
    # Set log level
    logging.getLogger().setLevel(getattr(logging, args.log_level))
    
    # Create and start proxy
    proxy = ZenZeFiMercedesProxy(
        listen_port=args.listen_port,
        target_host=args.target_host,
        target_port=args.target_port
    )
    
    try:
        proxy.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        proxy.stop()

if __name__ == "__main__":
    main()