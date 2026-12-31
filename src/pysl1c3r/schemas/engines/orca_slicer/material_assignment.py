from typing import ClassVar

from pydantic import BaseModel, ConfigDict, Field

__all__ = ["OrcaMaterialAssignment"]


class OrcaMaterialAssignment(BaseModel):
    model_config: ClassVar[ConfigDict] = ConfigDict(
        extra="forbid", validate_assignment=True, validate_default=True
    )

    object_index: int = Field(ge=0, le=2147483647)
    part_index: int | None = Field(default=None, ge=0, le=2147483647)
    filament_slot: int = Field(ge=1, le=2147483647)
