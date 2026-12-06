from typing import Literal, Optional

from pydantic import BaseModel, Field, model_validator


class ProcessRequest(BaseModel):
    file_id: Optional[str] = None
    chunk_size: int = Field(default=100, gt=0)
    overlap_size: int = Field(default=20, ge=0)
    do_reset: Literal[0, 1] = 0

    @model_validator(mode="after")
    def check_overlap_size(self):
        if self.overlap_size > self.chunk_size:
            raise ValueError("overlap_size must not be greater than chunk_size")

        return self
