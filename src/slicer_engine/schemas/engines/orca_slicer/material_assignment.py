from pydantic import BaseModel, ConfigDict, Field

__all__ = ["OrcaMaterialAssignment"]


class OrcaMaterialAssignment(BaseModel):
    model_config = ConfigDict(extra="forbid")

    object_index: int = Field(ge=0, le=2147483647)
    part_index: int | None = Field(default=None, ge=0, le=2147483647)
    filament_slot: int = Field(ge=1, le=2147483647)
