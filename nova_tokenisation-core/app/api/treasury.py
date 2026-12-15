from dotenv import load_dotenv
load_dotenv()
import hashlib
import json
import uuid
from decimal import Decimal
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.treasury import (
    TreasuryCase,
    TreasuryCheckpoint,
    TreasuryJournalEntry,
    TreasuryException,
)

router = APIRouter(prefix="/api/v1/treasury", tags=["Treasury Ledger"])

REQUIRED_CHECKPOINTS = {
    "SUB_APPROVED",
    "PAYMENT_SETTLED",
    "ISIN_DELIVERED",
    "ID_VERIFIED",
    "TOKEN_MINTED",
}


class CaseIn(BaseModel):
    case_type: str = "subscription"
    currency: str = "EUR"
    notional_amount: Decimal
    token_amount: Decimal
    isin_code: Optional[str] = None


class CheckpointIn(BaseModel):
    source_system: str
    checkpoint_type: str
    external_ref: str
    observed_value: Optional[Decimal] = None
    raw_payload: dict = {}


class JournalIn(BaseModel):
    entry_type: str  # DEBIT | CREDIT
    account: str
    amount: Decimal
    currency: str
    external_ref: str
    source_system: str
    payload: dict = {}


@router.post("/cases")
async def create_case(body: CaseIn, db: AsyncSession = Depends(get_db)):
    case = TreasuryCase(
        correlation_id=uuid.uuid4(),
        case_type=body.case_type,
        status="PENDING",
        currency=body.currency,
        notional_amount=body.notional_amount,
        token_amount=body.token_amount,
        isin_code=body.isin_code,
    )
    db.add(case)
    await db.commit()
    await db.refresh(case)
    return {"correlation_id": str(case.correlation_id), "status": case.status}


@router.post("/cases/{correlation_id}/checkpoints")
async def add_checkpoint(
    correlation_id: str,
    body: CheckpointIn,
    db: AsyncSession = Depends(get_db),
):
    case = await db.get(TreasuryCase, uuid.UUID(correlation_id))
    if not case:
        raise HTTPException(404, "Case not found")
    if case.status in ("RECONCILED", "EXCEPTION_HALT"):
        raise HTTPException(409, f"Case is terminal ({case.status})")
    if body.checkpoint_type not in REQUIRED_CHECKPOINTS:
        raise HTTPException(400, f"Invalid checkpoint_type: {body.checkpoint_type}")

    payload_hash = hashlib.sha256(
        json.dumps(body.raw_payload, sort_keys=True).encode()
    ).hexdigest()

    cp = TreasuryCheckpoint(
        checkpoint_id=uuid.uuid4(),
        correlation_id=uuid.UUID(correlation_id),
        source_system=body.source_system,
        checkpoint_type=body.checkpoint_type,
        external_ref=body.external_ref,
        observed_value=body.observed_value,
        payload_hash=payload_hash,
    )
    db.add(cp)

    try:
        await db.flush()
    except IntegrityError:
        await db.rollback()
        db.add(TreasuryException(
            exception_id=uuid.uuid4(),
            correlation_id=uuid.UUID(correlation_id),
            rule_code="DUPLICATE_REF_REPLAY",
            severity="CRITICAL",
            details={"source": body.source_system, "external_ref": body.external_ref},
        ))
        case = await db.get(TreasuryCase, uuid.UUID(correlation_id))
        case.status = "EXCEPTION_HALT"
        await db.commit()
        raise HTTPException(409, "Duplicate external_ref detected; case halted.")

    # Amount checks
    if body.checkpoint_type in ("PAYMENT_SETTLED", "ISIN_DELIVERED"):
        if body.observed_value != case.notional_amount:
            db.add(TreasuryException(
                exception_id=uuid.uuid4(),
                correlation_id=uuid.UUID(correlation_id),
                rule_code="AMOUNT_MISMATCH",
                severity="CRITICAL",
                details={
                    "checkpoint": body.checkpoint_type,
                    "expected": str(case.notional_amount),
                    "observed": str(body.observed_value),
                },
            ))
            case.status = "EXCEPTION_HALT"
            await db.commit()
            return {"status": "EXCEPTION_HALT", "evidence_hash": None}

    if body.checkpoint_type == "TOKEN_MINTED":
        if body.observed_value != case.token_amount:
            db.add(TreasuryException(
                exception_id=uuid.uuid4(),
                correlation_id=uuid.UUID(correlation_id),
                rule_code="TOKEN_UNIT_MISMATCH",
                severity="CRITICAL",
                details={
                    "expected": str(case.token_amount),
                    "observed": str(body.observed_value),
                },
            ))
            case.status = "EXCEPTION_HALT"
            await db.commit()
            return {"status": "EXCEPTION_HALT", "evidence_hash": None}

    # Check completeness
    rows = (await db.execute(
        select(TreasuryCheckpoint).where(
            TreasuryCheckpoint.correlation_id == uuid.UUID(correlation_id)
        )
    )).scalars().all()
    seen = {c.checkpoint_type for c in rows}

    if REQUIRED_CHECKPOINTS.issubset(seen):
        hashes = sorted(c.payload_hash for c in rows)
        case.evidence_hash = hashlib.sha256("|".join(hashes).encode()).hexdigest()
        case.status = "RECONCILED"

    await db.commit()
    return {
        "correlation_id": correlation_id,
        "status": case.status,
        "evidence_hash": case.evidence_hash,
    }


@router.get("/cases/{correlation_id}")
async def get_case(correlation_id: str, db: AsyncSession = Depends(get_db)):
    case = await db.get(TreasuryCase, uuid.UUID(correlation_id))
    if not case:
        raise HTTPException(404, "Case not found")

    cps = (await db.execute(
        select(TreasuryCheckpoint).where(
            TreasuryCheckpoint.correlation_id == uuid.UUID(correlation_id)
        )
    )).scalars().all()
    excs = (await db.execute(
        select(TreasuryException).where(
            TreasuryException.correlation_id == uuid.UUID(correlation_id)
        )
    )).scalars().all()
    journal = (await db.execute(
        select(TreasuryJournalEntry).where(
            TreasuryJournalEntry.correlation_id == uuid.UUID(correlation_id)
        )
    )).scalars().all()

    return {
        "correlation_id": str(case.correlation_id),
        "case_type": case.case_type,
        "status": case.status,
        "currency": case.currency,
        "notional_amount": str(case.notional_amount),
        "token_amount": str(case.token_amount),
        "isin_code": case.isin_code,
        "evidence_hash": case.evidence_hash,
        "checkpoints": [
            {
                "type": c.checkpoint_type,
                "source": c.source_system,
                "external_ref": c.external_ref,
                "observed_value": str(c.observed_value) if c.observed_value else None,
                "payload_hash": c.payload_hash,
            }
            for c in cps
        ],
        "journal": [
            {
                "entry_id": str(j.entry_id),
                "entry_type": j.entry_type,
                "account": j.account,
                "amount": str(j.amount),
                "currency": j.currency,
                "external_ref": j.external_ref,
                "source_system": j.source_system,
                "payload_hash": j.payload_hash,
            }
            for j in journal
        ],
        "exceptions": [
            {
                "rule_code": e.rule_code,
                "severity": e.severity,
                "details": e.details,
            }
            for e in excs
        ],
    }


@router.post("/cases/{correlation_id}/journal")
async def add_journal_entry(
    correlation_id: str,
    body: JournalIn,
    db: AsyncSession = Depends(get_db),
):
    case = await db.get(TreasuryCase, uuid.UUID(correlation_id))
    if not case:
        raise HTTPException(404, "Case not found")
    if body.entry_type not in ("DEBIT", "CREDIT"):
        raise HTTPException(400, "entry_type must be DEBIT or CREDIT")

    payload_hash = hashlib.sha256(
        json.dumps(body.payload, sort_keys=True).encode()
    ).hexdigest()

    entry = TreasuryJournalEntry(
        entry_id=uuid.uuid4(),
        correlation_id=uuid.UUID(correlation_id),
        entry_type=body.entry_type,
        account=body.account,
        amount=body.amount,
        currency=body.currency,
        external_ref=body.external_ref,
        source_system=body.source_system,
        payload_hash=payload_hash,
    )
    db.add(entry)
    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Duplicate journal external_ref")
    return {"entry_id": str(entry.entry_id), "status": "recorded"}


# ============================================================
# ON-CHAIN ANCHOR + ATOMIC DvP SETTLEMENT
# ============================================================

from web3 import Web3
from eth_account import Account
import os


DVP_V2 = Web3.to_checksum_address("0xB850729c96e7eC7e38bf188a6392F44602C96e4F")
ANCHOR = Web3.to_checksum_address(
    os.getenv("EVIDENCE_ANCHOR_ADDRESS", "0xE4646e013fBa05619B4E4b53a645f65270dFbaDB")
)
TREASURY_ADDR = Web3.to_checksum_address("0xA4eE963F223C193261d8545e4c4681ED3837af25")
INVESTOR_ADDR = Web3.to_checksum_address("0x66e9a79aDb97Bae948E97c09F1eE555f6E4c6767")


@router.post("/cases/{correlation_id}/anchor")
async def anchor_case(correlation_id: str, db: AsyncSession = Depends(get_db)):
    case = await db.get(TreasuryCase, uuid.UUID(correlation_id))
    if not case or not case.evidence_hash:
        raise HTTPException(400, "Case not RECONCILED")

    w3 = Web3(Web3.HTTPProvider(os.getenv("BASE_RPC_URL")))
    acct = Account.from_key(os.getenv("TREASURY_PRIVATE_KEY").strip())
    c = w3.eth.contract(address=ANCHOR, abi=[{
        "inputs": [
            {"type": "bytes32", "name": "correlationId"},
            {"type": "string", "name": "evidenceHash"},
        ],
        "name": "anchorEvidence",
        "outputs": [],
        "stateMutability": "nonpayable",
        "type": "function",
    }])

    cid_b32 = Web3.keccak(text=correlation_id)
    tx = c.functions.anchorEvidence(cid_b32, case.evidence_hash).build_transaction({
        "chainId": 8453,
        "gas": 100000,
        "gasPrice": w3.eth.gas_price,
        "nonce": w3.eth.get_transaction_count(acct.address),
    })

    signed = w3.eth.account.sign_transaction(
        tx, private_key=os.getenv("TREASURY_PRIVATE_KEY").strip()
    )
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    case.anchor_tx_hash = w3.to_hex(tx_hash)
    await db.commit()

    return {
        "anchor_tx": case.anchor_tx_hash,
        "basescan": f"https://basescan.org/tx/{case.anchor_tx_hash}",
    }


@router.post("/cases/{correlation_id}/settle")
async def settle_case(correlation_id: str, db: AsyncSession = Depends(get_db)):
    case = await db.get(TreasuryCase, uuid.UUID(correlation_id))
    if not case or case.status != "RECONCILED":
        raise HTTPException(400, "Case not RECONCILED")

    w3 = Web3(Web3.HTTPProvider(os.getenv("BASE_RPC_URL")))
    acct = Account.from_key(os.getenv("TREASURY_PRIVATE_KEY").strip())
    c = w3.eth.contract(address=DVP_V2, abi=[{
        "inputs": [
            {"type": "bytes32", "name": "orderId"},
            {"type": "address", "name": "buyer"},
            {"type": "address", "name": "seller"},
            {"type": "uint256", "name": "dkhyrAmount"},
            {"type": "uint256", "name": "shareAmount"},
        ],
        "name": "settleDvP",
        "outputs": [{"type": "bytes32", "name": "settlementId"}],
        "stateMutability": "nonpayable",
        "type": "function",
    }])

    order_b32 = Web3.keccak(text=correlation_id)
    tx = c.functions.settleDvP(
        order_b32,
        TREASURY_ADDR,
        INVESTOR_ADDR,
        int(case.notional_amount * 10**18),
        int(case.token_amount * 10**18),
    ).build_transaction({
        "chainId": 8453,
        "gas": 300000,
        "gasPrice": w3.eth.gas_price,
        "nonce": w3.eth.get_transaction_count(acct.address),
    })

    signed = w3.eth.account.sign_transaction(
        tx, private_key=os.getenv("TREASURY_PRIVATE_KEY").strip()
    )
    tx_hash = w3.eth.send_raw_transaction(signed.raw_transaction)
    case.settlement_tx_hash = w3.to_hex(tx_hash)
    await db.commit()

    return {
        "settlement_tx": case.settlement_tx_hash,
        "basescan": f"https://basescan.org/tx/{case.settlement_tx_hash}",
    }
