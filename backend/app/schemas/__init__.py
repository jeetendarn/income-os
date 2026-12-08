import uuid
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class SourceIn(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str | None = None
    is_active: bool = True


class SourceOut(SourceIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID


class TxIn(BaseModel):
    income_source_id: uuid.UUID
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)
    transaction_date: date
    description: str = Field(min_length=1, max_length=300)
    notes: str | None = None


class TxOut(TxIn):
    model_config = ConfigDict(from_attributes=True)
    id: uuid.UUID
