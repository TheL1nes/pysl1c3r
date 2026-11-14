from typing import Self

from pydantic import Field

from pysl1c3r.schemas.engines.estimate import PrintEstimate

from .input import PrintOptions
from .output import Result

__all__ = ["PrusaEstimateResult"]


class PrusaEstimateResult(PrintEstimate):
    settings: PrintOptions
    calculation_time: float = Field(
        ge=0, description="Calculation time in seconds."
    )

    @classmethod
    def from_result(cls, result: Result) -> Self:
        return cls(
            **result.estimate.model_dump(exclude={"filaments"}),
            settings=PrintOptions.model_validate_json(result.settings_json),
            calculation_time=result.calculation_time,
        )
