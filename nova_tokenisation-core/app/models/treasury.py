from sqlalchemy import (
    Column, String, Numeric, DateTime, ForeignKey, UniqueConstraint, CheckConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.sql import func
from app.database import Base
import uuid

class TreasuryCase(Base):
    __tablename__ = "treasury_cases"

    correlation_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    case_type = Column(String(32), nullable=False)
    status = Column(String(32), nullable=False, default="PENDING")
    currency = Column(String(8), nullable=False)
    notional_amount = Column(Numeric(18, 6), nullable=False)
    token_amount = Column(Numeric(18, 6), nullable=False)
    isin_code = Column(String(12), nullable=True)
    evidence_hash = Column(String(64), nullable=True)
    anchor_tx_hash = Column(String(66), nullable=True)
    settlement_tx_hash = Column(String(66), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class TreasuryCheckpoint(Base):
    __tablename__ = "treasury_checkpoints"
    __table_args__ = (
        UniqueConstraint("source_system", "external_ref", name="uq_checkpoint_source_ref"),
        Index("idx_checkpoints_correlation", "correlation_id"),
    )

    checkpoint_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    correlation_id = Column(UUID(as_uuid=True), ForeignKey("treasury_cases.correlation_id"), nullable=False)
    source_system = Column(String(32), nullable=False)
    checkpoint_type = Column(String(32), nullable=False)
    external_ref = Column(String(128), nullable=False)
    observed_value = Column(Numeric(18, 6), nullable=True)
    payload_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class TreasuryJournalEntry(Base):
    __tablename__ = "treasury_journal_entries"
    __table_args__ = (
        UniqueConstraint("source_system", "external_ref", name="uq_journal_source_ref"),
        CheckConstraint("entry_type IN ('DEBIT','CREDIT')", name="ck_entry_type"),
        Index("idx_journal_correlation", "correlation_id"),
    )

    entry_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    correlation_id = Column(UUID(as_uuid=True), ForeignKey("treasury_cases.correlation_id"), nullable=False)
    entry_type = Column(String(16), nullable=False)
    account = Column(String(64), nullable=False)
    amount = Column(Numeric(18, 6), nullable=False)
    currency = Column(String(8), nullable=False)
    external_ref = Column(String(128), nullable=False)
    source_system = Column(String(32), nullable=False)
    payload_hash = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class TreasuryException(Base):
    __tablename__ = "treasury_exceptions"
    __table_args__ = (Index("idx_exceptions_correlation", "correlation_id"),)

    exception_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    correlation_id = Column(UUID(as_uuid=True), ForeignKey("treasury_cases.correlation_id"), nullable=False)
    rule_code = Column(String(32), nullable=False)
    severity = Column(String(16), nullable=False, default="CRITICAL")
    details = Column(JSONB, nullable=False, default=dict)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
