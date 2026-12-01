
## NovaAssetNFT — Base Mainnet (Chain ID: 8453)
- **Contract Address:** `0x24d70d09bf25F090b4029E879eA847674768D085`
- **Deployer / Owner:** `0xA4eE963F223C193261d8545e4c4681ED3837af25`
- **BaseScan Verification GUID:** `cegv3hufuzdcb4fajkaye2wxtsp64t6dai8fkdlmgfyz9qpzst`
- **Token ID 4 Mint Tx:** `0xee2c4d38768a27606829098cb767b9bd4778d92993fab0def7597aa2b0ddd8a0` (Block `64458401`)
- **Token ID 4 URI:** `ipfs://QmUo2WeWuT4BsXuQeXofRm2RymDLyr4wPC2orAbE1yMyU7`
- **Metadata File:** `nova_tokenisation-core/nft_metadata_v3.json`

### Definitive Metadata Deployment (Token ID 6)
- **Token ID:** 6
- **Mint Tx:** `0x...` (Fill in the hash from the successful mint)
- **IPFS Metadata:** `ipfs://QmbYWzccnMqLz5Mo6x4DXhYQzpq2sCFVXvvsx4s5DjZb9o`
- **Status:** Corrected metadata for MTN Pilot Property (Token ID 4 in JSON attributes).

### Roadmap: NovaAssetNFTV2 (Metadata Upgradability)
- **Current State (V1):** Immutable `tokenURI`. Excellent for fixed cryptographic deeds, but cannot handle post-issuance legal/SPV updates.
- **Target State (V2):** Introduces `updateTokenURI(tokenId, newUri)` with `onlyOwner` access control and an `AssetNFTURIUpdated` audit event. This allows the issuer to synchronize on-chain metadata with off-chain SPV changes.

### Token #8 - Final Production Asset (Metadata Verified)
- **Token ID:** 8
- **Mint Tx:** `0x1b1f61288ef3a16aa0762ab4e52ae10bd42cd9a8703d9c36960e966eec61c3d8`
- **IPFS Hash:** `ipfs://QmTHPEQ51RJ1qGsLYeGFSagrXLYpAXSgKrnwdxurq7JM5E`
- **Audit Note:** Our reconciliation engine caught multiple metadata mismatches during the pilot phase (Token #5, #6, #7). Token #8 is the definitive production asset with 1:1 on-chain/off-chain metadata alignment.

### Definitive Production Asset: Token #8 (Reconciled)
- **Token ID:** 8
- **Token Owner:** `0x66e9a79aDb97Bae948E97c09F1eE555f6E4c6767`
- **Token URI:** `ipfs://QmTHPEQ51RJ1qGsLYeGFSagrXLYpAXSgKrnwdxurq7JM5E`
- **Mint Status:** SUCCESS
- **Reconciliation Status:** Verified via custom `reconcile_nft.js` script. On-chain metadata resolution confirmed.
