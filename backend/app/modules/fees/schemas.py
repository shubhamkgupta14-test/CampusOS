import uuid
from decimal import Decimal
from typing import Annotated, Literal
from pydantic import BaseModel, Field, model_validator

PositiveMoney = Annotated[
    Decimal, Field(gt=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
]
NonnegativeMoney = Annotated[
    Decimal, Field(ge=0, max_digits=12, decimal_places=2, allow_inf_nan=False)
]


class ComponentInput(BaseModel):
    academic_session_id: uuid.UUID
    class_id: uuid.UUID
    name: str = Field(min_length=1, max_length=100)
    kind: Literal["MONTHLY", "OTHER"]
    amount: PositiveMoney


class OtherAllocation(BaseModel):
    component_id: uuid.UUID
    amount: PositiveMoney


class CollectionInput(BaseModel):
    request_id: uuid.UUID
    enrollment_id: uuid.UUID
    opening_amount: NonnegativeMoney = Decimal("0")
    tuition_amount: NonnegativeMoney = Decimal("0")
    other: list[OtherAllocation] = Field(default_factory=list, max_length=50)
    discount_amount: NonnegativeMoney = Decimal("0")
    discount_reason: str = Field(default="", max_length=300)
    mode: Literal["CASH", "UPI_MANUAL", "BANK_TRANSFER", "CHEQUE"] = "CASH"
    reference_no: str | None = Field(default=None, max_length=120)

    @model_validator(mode="after")
    def valid_total(self):
        if (
            self.opening_amount + self.tuition_amount
            + sum((item.amount for item in self.other), Decimal("0"))
            <= 0
        ):
            raise ValueError("Enter a positive payment amount")
        if len({item.component_id for item in self.other}) != len(self.other):
            raise ValueError("Select each Other component only once")
        if self.opening_amount + self.tuition_amount + sum(
            (item.amount for item in self.other), Decimal("0")
        ) >= Decimal("10000000000"):
            raise ValueError("Payment total exceeds the supported amount")
        total = self.opening_amount + self.tuition_amount + sum(
            (item.amount for item in self.other), Decimal("0")
        )
        if self.discount_amount > total:
            raise ValueError("Discount cannot exceed the selected fees")
        self.discount_reason = self.discount_reason.strip()
        if self.discount_amount > 0 and len(self.discount_reason) < 3:
            raise ValueError(
                "Provide a reason for the discount (at least 3 characters)"
            )
        return self
