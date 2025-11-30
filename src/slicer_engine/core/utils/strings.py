import re
from datetime import timedelta

from slicer_engine.core.consts.prusa_slicer import PRUSA_SLICER_NONE

__all__ = [
    "convert_empty_string_to_none",
    "convert_list_of_values_to_list_of_float",
    "convert_procents_to_float",
    "convert_ps_time_to_timedelta",
    "convert_string_to_float_tuple",
]


def convert_procents_to_float(value: str | float) -> float:
    if isinstance(value, str):
        if value.endswith("%"):
            return float(value.removesuffix("%"))
        return float(value)
    return value


def convert_list_of_values_to_list_of_float(value: str) -> list[float]:
    if "," in value:
        return [float(x) for x in value.split(",")]
    elif value == "0" or value == PRUSA_SLICER_NONE:
        return []
    raise ValueError(f'Not found "," in value: {value}')


def convert_string_to_float_tuple(
    value: str | tuple[float, float],
) -> tuple[float, float]:
    if isinstance(value, str):
        if "," in value:
            first, second = value.split(",")
            return (float(first), float(second))
        elif "x" in value:
            first, second = value.split("x")
            return (float(first), float(second))
        raise ValueError(f'Not found "," or "x" in value: {value}')
    return value


def convert_empty_string_to_none(value: str | None) -> str | None:
    if isinstance(value, str) and value:
        return value
    return None


def convert_ps_time_to_timedelta(ps_time: str) -> timedelta:
    result_1 = re.findall(r"^(\d*)h (\d*)m (\d*)s$", ps_time)
    result_2 = re.findall(r"^(\d*)m (\d*)s$", ps_time)
    result_3 = re.findall(r"^(\d*)d (\d*)h (\d*)m (\d*)s$", ps_time)
    result_4 = re.findall(r"^(\d*)s$", ps_time)
    if result_1:
        h = result_1[0][0]
        m = result_1[0][1]
        s = result_1[0][2]
        return timedelta(hours=int(h), minutes=int(m), seconds=int(s))
    elif result_2:
        m = result_2[0][0]
        s = result_2[0][1]
        return timedelta(minutes=int(m), seconds=int(s))
    elif result_3:
        d = result_3[0][0]
        h = result_3[0][1]
        m = result_3[0][2]
        s = result_3[0][3]
        return timedelta(
            days=int(d), hours=int(h), minutes=int(m), seconds=int(s)
        )
    elif result_4:
        s = result_4[0]
        return timedelta(seconds=int(s))
    return timedelta()
