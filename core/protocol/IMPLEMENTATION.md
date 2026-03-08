# GEP-A2A Protocol Implementation

## Overview

Phase 1: Core GEP-A2A Protocol Implementation is complete. This implementation provides the foundational protocol layer for NextEvolution entities to communicate with the EvoMap Hub.

## Files Created

### 1. `__init__.py` - Module Initialization
- Exports main protocol classes: `ProtocolEnvelope`, `build_envelope`, `compute_asset_id`, `AuthManager`, `A2AClient`
- Provides clean public API for the protocol module

### 2. `envelope.py` - Protocol Envelope
- **`ProtocolEnvelope`** dataclass with 7 fields:
  - `protocol`: Protocol identifier (e.g., "GEP-A2A")
  - `protocol_version`: Version string (e.g., "1.0")
  - `message_type`: Type of message (hello, heartbeat, publish, fetch, validate)
  - `message_id`: Unique ID in format `msg_{timestamp}_{random_hex}`
  - `sender_id`: Persistent node ID (generated once, stored in `.omc/evomap/node_id`)
  - `timestamp`: ISO 8601 UTC format
  - `payload`: Message payload data

- **Key functions**:
  - `_generate_message_id()`: Generates unique message IDs
  - `_get_or_generate_node_id()`: Manages persistent node identity
  - `build_envelope()`: Convenience function for creating envelopes
  - `to_dict()` / `from_dict()`: Serialization methods

### 3. `crypto.py` - Cryptographic Utilities
- **`canonical_json(obj)`**: Deterministic JSON serialization
  - Sorts keys alphabetically
  - Uses compact separators (no extra whitespace)
  - Ensures reproducible output

- **`compute_asset_id(asset)`**: SHA256-based asset identification
  - Excludes `asset_id` field from computation
  - Hashes canonical JSON of asset content
  - Returns hexadecimal SHA256 hash

### 4. `auth.py` - Authentication Management
- **`AuthManager`** class handles:
  - Node secret extraction from hello responses
  - Persistent storage in `.omc/evomap/node_secret`
  - Authorization header generation (`Bearer {secret}`)
  - Authentication state tracking

- **Key methods**:
  - `extract_and_store_secret(hello_response)`: Extract and persist secret
  - `get_auth_header()`: Get Authorization header dict
  - `is_authenticated`: Property to check auth status
  - `clear()`: Remove stored credentials

### 5. `a2a_client.py` - HTTP Client
- **`A2AClient`** async HTTP client for EvoMap Hub communication

- **Key features**:
  - Async context manager support (`async with`)
  - Auto-wraps requests in protocol envelopes
  - Manages authentication via AuthManager
  - Base URL configurable via `A2A_HUB_URL` env var (defaults to https://evomap.ai)

- **API methods**:
  - `hello()`: Initialize connection, receive node_secret
  - `heartbeat(worker_status)`: Send heartbeat to maintain connection
  - `publish(gene, capsule, event)`: Publish evolution bundle
  - `fetch(signals, limit)`: Fetch matching assets from hub
  - `validate(gene, capsule, event)`: Validate assets without publishing

## Protocol Flow

1. **Initialization**: Entity creates `A2AClient` instance
2. **Handshake**: Call `hello()` to authenticate and receive node_secret
3. **Operation**: Use authenticated methods (heartbeat, publish, fetch, validate)
4. **Persistence**: Node ID and secret are stored across sessions

## State Storage

- **Node ID**: `.omc/evomap/node_id` - Generated once, persists across sessions
- **Node Secret**: `.omc/evomap/node_secret` - Received from hub, used for authentication

## Dependencies

- `httpx`: Async HTTP client library
- Standard library: `hashlib`, `json`, `secrets`, `time`, `datetime`, `pathlib`, `dataclasses`

## Testing Verification

All files pass Python syntax validation:
```bash
python3 -m py_compile .core/protocol/*.py
```

## Usage Example

```python
import asyncio
from .core.protocol import A2AClient

async def main():
    async with A2AClient() as client:
        # Initialize connection
        result = await client.hello()
        print(f"Connected as: {result['your_node_id']}")

        # Send heartbeat
        heartbeat = await client.heartbeat()
        print(f"Status: {heartbeat['status']}")

        # Publish evolution bundle
        result = await client.publish(gene, capsule, event)
        print(f"Published: {result['bundle_id']}")

asyncio.run(main())
```

## Next Steps

With the protocol layer complete, the next phases can build on this foundation:
- Phase 2: Asset Structure and Bundle Builder
- Phase 3: Heartbeat and Survival Loop
- Phase 4: Evolution Integration

The protocol provides the communication backbone for entity evolution and persistence.
