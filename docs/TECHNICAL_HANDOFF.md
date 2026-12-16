# Nova Tokenisation Core × Treasury Ledger — Technical Handoff v1

**From:** Rizwan Ali, Nova Global Keys  
**To:** Marko, IC DAO / EU Development Lead  
**Network:** Base Mainnet (Chain ID 8453)  
**Core Service:** Nova Tokenisation Core v0.3.0 (FastAPI + PostgreSQL)

---

## 1. Shared Correlation Key & Hashing Rules

Every transaction lifecycle event is linked by a single `correlation_id`.

### Off-chain identifier
- Lowercase UUIDv4 (e.g., `15359ec0-ca8d-4402-93d7-68548c8c6b90`)

### On-chain `bytes32` key
```python
bytes32_key = keccak256(utf8Bytes(correlation_id))
```

Hyphens are preserved, lowercase, encoded as UTF-8.

Individual checkpoint payload_hash

```python
import hashlib, json
payload_hash = hashlib.sha256(
    json.dumps(raw_payload, sort_keys=True).encode("utf-8")
).hexdigest()
```

Combined bundle evidence_hash

```python
sorted_hashes = sorted(h.strip().lower() for h in payload_hashes if h)
evidence_hash = hashlib.sha256(
    "|".join(sorted_hashes).encode("utf-8")
).hexdigest()
```

Zero-PII policy

Only bytes32_key, evidence_hash, and settlement events go on-chain. All investor data stays off-chain in PostgreSQL.

---

2. Base Mainnet Contract Addresses & Interfaces

Component Address Notes
EvidenceAnchor 0xE4646e013fBa05619B4E4b53a645f65270dFbaDB anchorEvidence(bytes32, string), getEvidence(bytes32)
NovaDvPSettlementV2 0xB850729c96e7eC7e38bf188a6392F44602C96e4F settleDvP(...), isSettled(bytes32)
DKHYR (ERC-20) 0x9991bE994829601F90328CCF9cee4D1A55ADae70 18 decimals
NVP-1 (ERC-20) 0x11b229E0F4a0DAee8B8Bf20BdED941b7ba4E8C4c 18 decimals, whitelist-gated
Nova Treasury 0xA4eE963F223C193261d8545e4c4681ED3837af25 Deployer, relayer, owner

Event topics (for EVM listener)

```
EvidenceAnchored(bytes32 indexed correlationId, string evidenceHash, uint256 timestamp)
  topic0 = 0x3c6a68fed3959cfc1fbd353b10384eedbeb764512ff0a47dbf70cb9b7c2cb988

DvPSettled(bytes32 indexed orderId, bytes32 indexed settlementId, address indexed buyer, address seller, uint256 dkhyrAmount, uint256 shareAmount, uint256 timestamp)
  topic0 = 0x2e3b2ab3cd55398dabd5a564fbb000d57bb6c8ee2b7a5fa73bb701be32d1088f

Transfer(address indexed from, address indexed to, uint256 value)
  topic0 = 0xddf252ad1be2c89b69c2b068fc378daa952ba7f163c4a11628f55a4df523b3ef
```

---

3. Treasury Ledger API Endpoints

Base path: /api/v1/treasury

A. Create Case

```
POST /api/v1/treasury/cases
{
  "case_type": "subscription",
  "currency": "EUR",
  "notional_amount": 100,
  "token_amount": 10,
  "isin_code": "LU2800001237"
}
```

Response: {"correlation_id": "uuid", "status": "PENDING"}

B. Ingest Checkpoint

```
POST /api/v1/treasury/cases/{correlation_id}/checkpoints
{
  "source_system": "SIX_SIS_CUSTODY",
  "checkpoint_type": "PAYMENT_SETTLED",
  "external_ref": "PAY-E459-001",
  "observed_value": 100,
  "raw_payload": { "tx_hash": "0x...", "amount": 100 }
}
```

Required checkpoint types:

1. SUB_APPROVED
2. PAYMENT_SETTLED
3. ISIN_DELIVERED
4. ID_VERIFIED
5. TOKEN_MINTED

C. Journal Entry

```
POST /api/v1/treasury/cases/{correlation_id}/journal
{
  "entry_type": "DEBIT",
  "account": "cash",
  "amount": 100000,
  "currency": "EUR",
  "external_ref": "JRN-T-001",
  "source_system": "ESTATING_OMS",
  "payload": { "note": "Subscription cash leg" }
}
```

D. Get Case

```
GET /api/v1/treasury/cases/{correlation_id}
```

Returns full case, checkpoints, journal, exceptions, evidence_hash.

E. Anchor

```
POST /api/v1/treasury/cases/{correlation_id}/anchor
```

Calls EvidenceAnchor.anchorEvidence(bytes32, string).

F. Settle

```
POST /api/v1/treasury/cases/{correlation_id}/settle
```

Calls NovaDvPSettlementV2.settleDvP(...).

---

4. State Transitions & Fail-Closed Rules

State Trigger
PENDING Case created, waiting for checkpoints
RECONCILED 5 checkpoints ingested and amounts match; evidence_hash computed
EXCEPTION_HALT Duplicate ref, amount mismatch, missing delivery

· Terminal states (RECONCILED / EXCEPTION_HALT) reject further checkpoints (HTTP 409).
· Journal is append-only; corrections are new offsetting entries, never updates/deletes.

---

5. DvP Direction (pending patch)

Case type Buyer Seller
subscription Investor Treasury
redemption Treasury Investor

---

6. Status: Built vs Open

Built & verified:

· FastAPI modules (Identity, Compliance, Property, Shares, Escrow, Settlement V2, Reporting, Evidence, Treasury)
· PostgreSQL schema: treasury_cases, treasury_checkpoints, treasury_journal_entries, treasury_exceptions
· PENDING → RECONCILED transition with evidence_hash
· Base Mainnet contracts deployed and source-verified
· DKHYR transfer: 0x5e7dd7b2...
· NVP-1 transfer: 0x6c3cfbd2...

Open / next:

· /anchor and /settle wired to Base Mainnet signer (500 error — Treasury ETH too low)
· Backend-to-anchor canonical hash verification
· Journal amount parity (SUM DEBIT == SUM CREDIT)
· EU-side VPS + reconciliation worker (Marko's track)

```

---

` | Source verified |
| DKHYR (ERC-20) | `0x9991bE994829601F90328CCF9cee4D1A55ADae70` | Active |
| NVP-1 (ERC-20) | `0x11b229E0F4a0DAee8B8Bf20BdED941b7ba4E8C4c` | Active |

## Correlation ID derivation

```

bytes32_key = keccak256(utf8Bytes(correlation_id))

```

Example: `15359ec0-ca8d-4402-93d7-68548c8c6b90`

## API Endpoints

Base path: `/api/v1/treasury`

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| POST | `/cases` | Create case with correlation_id |
| POST | `/cases/{correlation_id}/checkpoints` | Ingest one of 5 checkpoints |
| POST | `/cases/{correlation_id}/journal` | Append DEBIT / CREDIT entry |
| GET | `/cases/{correlation_id}` | Retrieve case state |
| POST | `/cases/{correlation_id}/anchor` | Anchor evidence_hash on Base |
| POST | `/cases/{correlation_id}/settle` | Execute atomic DvP |

## State Machine

- **PENDING** → waiting for 5 checkpoints
- **RECONCILED** → 5 checkpoints received, evidence_hash computed
- **EXCEPTION_HALT** → duplicate, mismatch, or missing delivery

Terminal states reject further checkpoints (HTTP 409).
```

---

What You Were Pasting Before (Why It Broke)

You had the shell commands inside the file:

```
cat << 'EOF' > docs/TECHNICAL_HANDOFF.md
...
EOF
Then create `docs/README.md`:
cat << 'EOF' > docs/README.md
...
```

That is why the file on GitHub had EOF and cat << 'EOF' mixed into the Markdown. The shell command (cat << 'EOF' > ...) is what writes the file locally — it should never be inside the file.

The clean content above is only the Markdown. Copy that into GitHub's edit box.

After you paste both files and commit, the two GitHub pages will render cleanly:

· https://github.com/rizbot4u/nova-three-layer-RWA-/blob/main/docs/TECHNICAL_HANDOFF.md
· https://github.com/rizbot4u/nova-three-layer-RWA-/blob/main/docs/README.md

Then 