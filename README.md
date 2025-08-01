# ZenZeFi Mercedes Proxy

A professional proxy server for Mercedes ECU communication, specifically designed for EDC17C66 and similar engine control units.

## Overview

This proxy enables secure and monitored communication between diagnostic tools and Mercedes ECUs. It provides protocol handling, logging, and filtering capabilities for automotive diagnostic sessions.

### Supported ECU
- **Model**: EDC17C66
- **ECU ID**: 10SW034933P695FKS1
- **Hardware PN**: 6519012802
- **Software**: CR41NFZ-651-FKS1-447A_LL-140kW-3OSL2S_D-EU6I_OPS-ME17

## Features

- ✅ **UDS Protocol Support** - Full Unified Diagnostic Services implementation
- ✅ **Multi-client Support** - Handle multiple diagnostic connections simultaneously  
- ✅ **Real-time Logging** - Comprehensive logging with hex data visualization
- ✅ **Mercedes-specific Protocol** - Optimized for Mercedes ECU communication
- ✅ **Security Filtering** - Service-based access control
- ✅ **Configuration Management** - JSON-based configuration system
- ✅ **Daemon Mode** - Background operation support

## Quick Start

### 1. Start the Proxy Server

```bash
# Basic usage
./start_proxy.sh

# With custom settings
./start_proxy.sh -p 8081 -h 192.168.1.100 -l DEBUG

# Run as daemon
./start_proxy.sh --daemon

# Check status
./start_proxy.sh --status

# Stop proxy
./start_proxy.sh --kill
```

### 2. Test Communication

```bash
# Run full test suite
python3 test_client.py

# Test specific service
python3 test_client.py --service 0x22 --data F190

# Connect to remote proxy
python3 test_client.py --host 192.168.1.10 --port 8080
```

### 3. Direct Python Usage

```python
from zenzefi_mercedes_proxy import ZenZeFiMercedesProxy

# Create and start proxy
proxy = ZenZeFiMercedesProxy(
    listen_port=8080,
    target_host="192.168.1.1", 
    target_port=502
)

proxy.start()
```

## Configuration

Edit `config.json` to customize proxy behavior:

```json
{
    "proxy": {
        "listen_port": 8080,
        "target_host": "192.168.1.1",
        "target_port": 502,
        "log_level": "INFO"
    },
    "mercedes_ecu": {
        "ecu_id": "10SW034933P695FKS1",
        "protocol_version": "UDS"
    },
    "security": {
        "allowed_services": ["0x10", "0x22", "0x23"],
        "require_authentication": false
    }
}
```

## Supported Services

| Service ID | Description | Example Usage |
|------------|-------------|---------------|
| 0x10 | Diagnostic Session Control | Start/change diagnostic session |
| 0x22 | Read Data By Identifier | Read VIN, software version, etc. |
| 0x23 | Read Memory By Address | Direct memory access |
| 0x2E | Write Data By Identifier | Write configuration data |
| 0x31 | Routine Control | Execute diagnostic routines |

## Network Architecture

```
[Diagnostic Tool] ←→ [ZenZeFi Proxy:8080] ←→ [Mercedes ECU:502]
                            ↓
                     [Logging & Filtering]
```

## Security Features

- **Service Filtering**: Only allow specified diagnostic services
- **Connection Logging**: Track all client connections and data transfers
- **Protocol Validation**: Ensure proper UDS frame formatting
- **Access Control**: Optional authentication and authorization

## Logging

All communication is logged with detailed information:

```
2024-01-15 10:30:15 - INFO - New client connected: 192.168.1.50:54321
2024-01-15 10:30:16 - INFO - Mercedes request frame detected: 1001F190
2024-01-15 10:30:16 - INFO - Valid ECU response - Service ID: 0x62
```

Log files:
- `zenzefi_mercedes_proxy.log` - Main application log
- `zenzefi_proxy.out` - Daemon mode output

## Troubleshooting

### Common Issues

1. **Connection Refused**
   ```bash
   # Check ECU connectivity
   ping 192.168.1.1
   telnet 192.168.1.1 502
   ```

2. **Permission Denied**
   ```bash
   # Make scripts executable
   chmod +x *.py *.sh
   ```

3. **Port Already in Use**
   ```bash
   # Use different port
   ./start_proxy.sh -p 8081
   ```

### Debug Mode

Enable detailed logging:
```bash
./start_proxy.sh -l DEBUG
```

## Development

### Project Structure
```
├── zenzefi_mercedes_proxy.py    # Main proxy implementation
├── test_client.py              # Test client for validation
├── start_proxy.sh              # Startup script
├── config.json                 # Configuration file
├── requirements.txt            # Python dependencies
└── README.md                   # This documentation
```

### Testing

```bash
# Install development dependencies
pip install pytest pytest-cov

# Run tests
pytest test_client.py -v

# Run with coverage
pytest --cov=zenzefi_mercedes_proxy test_client.py
```

## License

This project is for educational and development purposes. Ensure compliance with local automotive regulations and ECU manufacturer guidelines.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review log files for error details
3. Test with the provided test client
4. Verify network connectivity to target ECU

---

**⚠️ Warning**: This tool is for authorized diagnostic use only. Unauthorized access to vehicle ECUs may be illegal and can cause vehicle damage.