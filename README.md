# Nova Three-Layer RWA Settlement Architecture

**Live on Base Mainnet (Chain ID: 8453)**

This repository contains the full stack for the Nova Global Keys institutional RWA platform.

## Architecture
- **Layer 1 (Identity & Compliance):** FastAPI + PostgreSQL + Telegram Bot
- **Layer 2 (Tokenization):** Permissioned ERC-20 (NVP-1) with on-chain whitelisting
- **Layer 3 (Atomic Settlement):** Single-transaction DvP Settlement Engine

## Live Proof
- **Atomic Settlement Tx:** [0x7017224fb1fcfe285844aed13dcfe0dc50d7226f3303df2f268fa77700143ede](https://basescan.org/tx/0x7017224fb1fcfe285844aed13dcfe0dc50d7226f3303df2f268fa77700143ede)
- **Settlement Contract:** [0xB850729c96e7eC7e38bf188a6392F44602C96e4F](https://basescan.org/address/0xB850729c96e7eC7e38bf188a6392F44602C96e4F)
- ​1. Whitelist update
https://basescan.org/tx/0xa11dea0e70bed4c4a1b65aebe6191e1c2d7f4a2ebba16ef157d37d6b2866a107 (0xa11dea0e70bed4c4a1b65aebe6191e1c2d7f4a2ebba16ef157d37d6b2866a107, Block 61330175): Calls Whitelist directly on the NVP-1 contract (0x11b229E0F4a0DAee8B8Bf20BdED941b7ba4E8C4c) from 0xA4eE963F...D3837af25.
​2. Atomic DvP settlement (0x7017224fb1fcfe285844aed13dcfe0dc50d7226f3303df2f268fa77700143ede, Block 61808944): Executes Settle Dv P on 0xB850729c96e7eC7e38bf188a6392F44602C96e4F, swapping 5,000 DKHYR and 1 NVP-1 between 0xA4eE963F...D3837af25 and 0x66e9a79a...f6E4c6767 in a single atomic receipt (Logs (3)).
​Because compliance is checked at execution rather than trusted from an earlier off-chain state, any whitelist revocation or freeze before settlement causes the atomic call to revert cleanly—preventing one-sided exposure.

https://app.firepan.com/audits/repo-114?scan=scan_3cdfc35e8869_1795700142

A regulated property-share token lets an administrator approve wallets, freeze a holder's tokens until a date, and create or destroy tokens. A separate settlement contract lets a trusted operator move cash and shares between a buyer and a seller in one step, recording each trade so it cannot happen twice. A fee setting exists but is never charged.


### 3. ERC-721 Asset Identity (NovaAssetNFT)
- **Contract Address:** `0x24d70d09bf25F090b4029E879eA847674768D085` (Base Mainnet)
- **Mint Proof Tx:** `0x0f9318208ffdedc50862388c96862774fc825071e3de37ba024ca7e4ead57e96`
- **Purpose:** Unique asset identity (e.g., property deed / SPV legal document hash). Complements ERC-20 divisible shares.

## 4. ERC-721 Asset Identity (NovaAssetNFT)
- **Contract Address:** `0x24d70d09bf25F090b4029E879eA847674768D085` (Verified on BaseScan)
- **Mint Proof Tx (Token ID 3):** `0xfe6d09007e517bdaf118c295c1f59f577083ebf76d357ccbca4e007a5a52ca83`
- **IPFS Metadata:** `ipfs://QmQu9sH78kbwAsDMFYXi49nub7dTM7SkudovgGs5zBG7wC`
- **Purpose:** Unique asset identity (e.g., property deed / SPV legal document hash). Complements ERC-20 divisible shares.

## 5. Source Code Verification
The `NovaAssetNFT` contract is fully verified on BaseScan. View the exact Solidity source code, ABI, and constructor arguments directly on the block explorer:
- [View Verified Contract on BaseScan](https://basescan.org/address/0x24d70d09bf25F090b4029E879eA847674768D085#code)

### Final Verified Asset (Token ID 4)
- **Token ID:** 4
- **Metadata IPFS:** `ipfs://QmUo2WeWuT4BsXuQeXofRm2RymDLyr4wPC2orAbE1yMyU7`
- **Status:** Includes full image URL, SPV Reference, and external BaseScan link.

## Treasury Ledger (PostgreSQL + FastAPI)

A double-entry reconciliation and settlement ledger that links off-chain accounting with Base Mainnet.

### Database Schema
- `treasury_cases` — master correlation record (status, evidence_hash, anchor_tx_hash, settlement_tx_hash)
- `treasury_checkpoints` — 5 settlement checkpoints (unique external_ref prevents replay)
- `treasury_journal_entries` — append-only DEBIT / CREDIT rows (18-decimal precision)
- `treasury_exceptions` — fail-closed exception log (DUPLICATE_REF_REPLAY, AMOUNT_MISMATCH)

### API Endpoints
- `POST /api/v1/treasury/cases` — create a case with a correlation_id
- `POST /api/v1/treasury/cases/{id}/checkpoints` — ingest 5 checkpoints (sub_approved, payment_settled, isin_delivered, id_verified, token_minted)
- `GET /api/v1/treasury/cases/{id}` — full case + checkpoints + journal + exceptions
- `POST /api/v1/treasury/cases/{id}/journal` — add DEBIT/CREDIT entry
- `POST /api/v1/treasury/cases/{id}/anchor` — anchor evidence_hash on Base Mainnet via EvidenceAnchor.sol
- `POST /api/v1/treasury/cases/{id}/settle` — execute atomic DvP via NovaDvPSettlementV2

### Reconciled Cases (Verified)

| Case | Status | Evidence Hash | Payment tx |
| :--- | :--- | :--- | :--- |
| `6bdf05e2-5fef-4819-96cc-0010c299a213` | RECONCILED | `b7e119af70e695b9ddad4587c269f74e3f663e6c65e3a50be80423dc0d4fb6b9` | synthetic |
| `e458e3bf-c895-46de-9b1c-4929d7ad485a` | RECONCILED | `20094a624d56e457658e14ac...` | `0x5e7dd7b226727afebfe714dff8fe9a91bf59c693da0b91deee9d2bac94fabde5` |
| `15359ec0-ca8d-4402-93d7-68548c8c6b90` | RECONCILED | `77e3271adbbc332f99bca9bc683039624d6594e5949d1a93c51d01022d3fac9d` | `0x5e7dd7b2...` (100 DKHYR) |

### Fail-Closed Cases
- `e458e3bf-...` duplicate `PAYMENT_SETTLED` → `EXCEPTION_HALT` (replay rejected)

### Base Mainnet Transactions
- **Investor → Treasury DKHYR (100):** `0x5e7dd7b226727afebfe714dff8fe9a91bf59c693da0b91deee9d2bac94fabde5` (block 70,767,230)
- **Treasury → Investor NVP-1 (10):** `0x6c3cfbd289478c0d25342da46a3f9d9fe5b6c36247b021be55398b2de9d7b61a`
- **EvidenceAnchor (verified):** `0xE4646e013fBa05619B4E4b53a645f65270dFbaDB`
- **NovaDvPSettlementV2 (verified):** `0xB850729c96e7eC7e38bf188a6392F44602C96e4F`
- **NVP-1:** `0x11b229E0F4a0DAee8B8Bf20BdED941b7ba4E8C4c`
- **DKHYR:** `0x9991bE994829601F90328CCF9cee4D1A55ADae70`

### Known Limitations
- Treasury wallet currently holds ~0.0000003 ETH — enough for one small transfer but not for `anchor` / `settle` (need ~0.00001 ETH).
- Anchor and settle for `15359ec0-...` pending ETH top-up.
- All current evidence uses test wallets (Treasury `0xA4eE...`, Investor `0x66e9...`).
- No independent audit yet.

## License & IP Notice

Copyright (c) 2026 Nova Global Keys. All rights reserved.

This repository is **source-available for review**, not open-source. See [LICENSE](LICENSE) for details.

**Public on-chain contracts** (base bytecode readable via BaseScan):
- EvidenceAnchor: `0xE4646e013fBa05619B4E4b53a645f65270dFbaDB`
- NovaDvPSettlementV2: `0xB850729c96e7eC7e38bf188a6392F44602C96e4F`
- PermissionedNVP: `0x11b229E0F4a0DAee8B8Bf20BdED941b7ba4E8C4c`
- DKHYR: `0x9991bE994829601F90328CCF9cee4D1A55ADae70`
- NovaAssetNFT: `0x24d70d09bf25F090b4029E879eA847674768D085`

**Private / trade secret** (not in this repository):
- `.env` configuration and signing keys
- PostgreSQL database content (investor records, KYC, PII)
- Commercial agreements (IC DAO teaming, client NDAs)
- Bybit broker credentials and OAuth client secrets
- Internal test data and operational runbooks
