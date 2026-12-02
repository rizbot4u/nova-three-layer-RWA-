import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.database import get_db, AsyncSessionLocal
from app.models.escrow import EscrowOrder
from app.schemas.escrow import EscrowCreateRequest, EscrowActionResponse, EscrowDetail
from app.services.settlement_service import settlement_service
from dvp_v2_client import NovaDvPV2Client
from app.services.deposit_verifier import DepositVerifier

router = APIRouter(prefix="/api/v1/escrow", tags=["Layer 3: Payments & Escrow"])

async def _log(db: AsyncSession, order_id, event_type, payload):
    print(f"[ESCROW AUDIT] {event_type} for {order_id}: {payload}")

@router.post("/create", response_model=EscrowActionResponse, status_code=status.HTTP_201_CREATED)
async def create_escrow_order(payload: EscrowCreateRequest, db: AsyncSession = Depends(get_db)):
    order = EscrowOrder(
        direction=payload.direction,
        investor_wallet=payload.investor_wallet.lower(),
        asset_contract=payload.asset_contract,
        currency_contract=payload.currency_contract,
        share_amount=payload.share_amount,
        price_dkhyr=payload.price_dkhyr,
        total_dkhyr=payload.share_amount * payload.price_dkhyr,
        state="pending",
        audit_status="PENDING"
    )
    db.add(order)
    await db.commit()
    await db.refresh(order)
    
    return EscrowActionResponse(
        order_id=str(order.id),
        state=order.state,
        message=f"Escrow order created for {payload.direction}",
        updated_at=order.updated_at
    )

@router.post("/{order_id}/fund", response_model=EscrowActionResponse)
async def fund_escrow_order(order_id: str, deposit_tx_hash: str, db: AsyncSession = Depends(get_db)):
    order = await db.get(EscrowOrder, uuid.UUID(order_id))
    
    if not order:
        raise HTTPException(404, "Escrow order not found")
    if order.state != "pending":
        raise HTTPException(400, f"Cannot fund order in state '{order.state}'")

    if order.direction == "buy":
        expected_from = order.investor_wallet
        expected_to = settlement_service.treasury
        expected_amount = float(order.total_dkhyr)
        token_to_check = order.currency_contract
    else:
        expected_from = order.investor_wallet
        expected_to = settlement_service.treasury
        expected_amount = float(order.share_amount)
        token_to_check = order.asset_contract

    ok, reason = DepositVerifier().verify_transfer(
        tx_hash=deposit_tx_hash,
        token_contract=token_to_check,
        expected_from=expected_from,
        expected_to=expected_to,
        expected_amount_whole=expected_amount,
    )

    if not ok:
        await _log(db, order.id, "ORDER_FUND_VERIFICATION_FAILED", {"reason": reason, "tx_hash": deposit_tx_hash})
        raise HTTPException(400, f"Deposit verification failed: {reason}")

    order.state = "funded"
    order.deposit_tx_hash = deposit_tx_hash
    await db.commit()
    await db.refresh(order)

    return EscrowActionResponse(
        order_id=str(order.id),
        state=order.state,
        message="Deposit verified. Escrow funded.",
        updated_at=order.updated_at
    )

@router.post("/{order_id}/settle", response_model=EscrowActionResponse)
async def settle_escrow_order(order_id: str, db: AsyncSession = Depends(get_db)):
    order = await db.get(EscrowOrder, uuid.UUID(order_id))
    
    if not order:
        raise HTTPException(404, "Escrow order not found")
    if order.state != "funded":
        raise HTTPException(400, f"Order must be 'funded' to settle (currently '{order.state}')")

    # Extract data before closing session
    order_id_str = str(order.id)
    direction = order.direction
    total_dkhyr = float(order.total_dkhyr)
    share_amount = float(order.share_amount)
    investor_wallet = order.investor_wallet

    # Close DB session before blockchain call
    await db.commit()
    await db.close()

    try:
        client = NovaDvPV2Client()
        
        if direction == "buy":
            # Buy: Treasury pays DKHYR (buyer), Investor gives NVP-1 (seller)
            buyer = settlement_service.treasury
            seller = investor_wallet
        else:
            # Sell: Treasury pays DKHYR (buyer), Investor gives NVP-1 (seller)
            buyer = settlement_service.treasury
            seller = investor_wallet

        dkhyr_wei = int(total_dkhyr * 10**18)
        share_wei = int(share_amount * 10**18)
        
        receipt = client.settle(
            order_id=order_id_str,
            buyer=buyer,
            seller=seller,
            dkhyr_amount_wei=dkhyr_wei,
            share_amount_wei=share_wei
        )
        
        # Re-open session to save the result
        async with AsyncSessionLocal() as fresh_db:
            fresh_order = await fresh_db.get(EscrowOrder, uuid.UUID(order_id_str))
            fresh_order.state = "settled"
            fresh_order.settlement_tx_hash = receipt["tx_hash"]
            await fresh_db.commit()
            await fresh_db.refresh(fresh_order)

        return EscrowActionResponse(
            order_id=order_id_str,
            state="settled",
            message=f"{direction.upper()} settled on Base Mainnet.",
            settlement_tx_hash=receipt["tx_hash"],
            updated_at=fresh_order.updated_at
        )
    except Exception as e:
        # Re-open session to log the error
        async with AsyncSessionLocal() as fresh_db:
            await _log(fresh_db, order_id_str, "ORDER_SETTLE_FAILED", {"error": str(e)})
        raise HTTPException(500, f"Settlement failed: {str(e)}")

@router.get("/{order_id}", response_model=EscrowDetail)
async def get_escrow_order(order_id: str, db: AsyncSession = Depends(get_db)):
    order = await db.get(EscrowOrder, uuid.UUID(order_id))
    if not order:
        raise HTTPException(404, "Escrow order not found")
    
    return EscrowDetail(
        order_id=str(order.id),
        direction=order.direction,
        investor_wallet=order.investor_wallet,
        asset_contract=order.asset_contract,
        currency_contract=order.currency_contract,
        share_amount=order.share_amount,
        price_dkhyr=order.price_dkhyr,
        total_dkhyr=order.total_dkhyr,
        state=order.state,
        deposit_tx_hash=order.deposit_tx_hash,
        settlement_tx_hash=order.settlement_tx_hash,
        created_at=order.created_at,
        updated_at=order.updated_at
    )

@router.get("/", response_model=list[EscrowDetail])
async def list_escrow_orders(db: AsyncSession = Depends(get_db)):
    result = await db.execute(EscrowOrder.__table__.select().order_by(EscrowOrder.created_at.desc()))
    rows = result.fetchall()
    
    orders = []
    for row in rows:
        row_dict = dict(row._mapping)
        row_dict["order_id"] = str(row_dict.pop("id"))
        orders.append(row_dict)
    return orders
