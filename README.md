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
