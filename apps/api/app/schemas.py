from typing import Annotated, Literal, Self
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator


class Allocation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    beneficiary_id: Annotated[str, Field(min_length=1, max_length=64)]
    bps: Annotated[int, Field(strict=True, ge=1, le=10000)]


class Activation(BaseModel):
    model_config = ConfigDict(extra="forbid")

    expected_revision: Annotated[int, Field(strict=True, ge=1, le=2147483647)]
    allocations: Annotated[list[Allocation], Field(min_length=1, max_length=100)]
    expected_plan_id: UUID

    @model_validator(mode="after")
    def validate_allocations(self) -> Self:
        if len({item.beneficiary_id for item in self.allocations}) != len(self.allocations):
            raise ValueError("beneficiary_id duplicado")
        if sum(item.bps for item in self.allocations) != 10000:
            raise ValueError("A soma deve ser de 10.000 bps")
        return self


class Beneficiary(BaseModel):
    id: str
    name: str


class Position(BaseModel):
    label: str
    custodian_location: str
    units: int


class Version(BaseModel):
    number: int
    status: Literal["ACTIVE", "SUPERSEDED"]
    allocations: list[Allocation]


class PlanSnapshot(BaseModel):
    holder_name: str
    position: Position
    beneficiaries: list[Beneficiary]
    versions: list[Version]
    revision: int


class Plan(PlanSnapshot):
    plan_id: UUID


class ErrorResponse(BaseModel):
    code: str
    message: str
    details: dict[str, int | str]
    correlation_id: str
