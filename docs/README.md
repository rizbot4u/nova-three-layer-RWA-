# Nova Technical Handoff Package

This folder contains the technical specifications shared with IC DAO (Marko) for the EU Treasury Ledger and reconciliation worker integration.

## Documents

- **`Nova_Technical_Handoff_v1.docx`** — Full technical handoff package covering:
  - Shared correlation key (`correlation_id` UUIDv4 → `keccak256` bytes32)
  - SHA-256 checkpoint and bundle hashing rules
  - Base Mainnet contract addresses and interfaces
  - Treasury Ledger API endpoints and payload shapes
  - State transitions (PENDING / RECONCILED / EXCEPTION_HALT)
  - Status matrix: already built vs still open

## Live Contracts (Base Mainnet, Chain ID 8453)

| Contract | Address | Status |
| :--- | :--- | :--- |
| EvidenceAnchor | `0xE4646e013fBa05619B4E4b53a645f65270dFbaDB` | Source verified |
| NovaDvPSettlementV2 | `0xB850729c96e7eC7e38bf188a6392F44602C96e4F` | Source verified |
| DKHYR (ERC-20) | `0x9991bE994829601F90328CCF9cee4D1A55ADae70` | Active |
| NVP-1 (ERC-20) | `0x11b229E0F4a0DAee8B8Bf20BdED941b7ba4E8C4c` | Active |

## Correlation ID derivation

bytes32_key = keccak256(utf8Bytes(correlation_id))

```

Example (`15359ec0-ca8d-4402-93d7-68548c8c6b90`):

```python
from web3 import Web3
Web3.keccak(text="15359ec0-ca8d-4402-93d7-68548c8c6b90")
```

API Endpoints

Base path: /api/v1/treasury

Method Endpoint Purpose
POST /cases Create case with correlation_id
POST /cases/{correlation_id}/checkpoints Ingest one of 5 checkpoints
POST /cases/{correlation_id}/journal Append DEBIT / CREDIT entry
GET /cases/{correlation_id} Retrieve case state
POST /cases/{correlation_id}/anchor Anchor evidence_hash on Base
POST /cases/{correlation_id}/settle Execute atomic DvP

State Machine

· PENDING → waiting for 5 checkpoints
· RECONCILED → 5 checkpoints received, evidence_hash computed
· EXCEPTION_HALT → duplicate, mismatch, or missing delivery

Terminal states reject further checkpoints (HTTP 409).
