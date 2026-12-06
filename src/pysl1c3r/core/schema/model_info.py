from pydantic import BaseModel, Field, FilePath

__all__ = ["BaseModelInfomation"]


class BaseModelInfomation(BaseModel):
    filename: str
    file_path: FilePath
    volume: float = Field(ge=0)
