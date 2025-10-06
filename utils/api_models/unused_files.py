from typing import Optional
from typing import List

from pydantic import BaseModel


class Versions(BaseModel):
    pk: int
    version_id: str
    address_count: int


class UnusedFile(BaseModel):
    pk: int
    versions: List[Versions]
    file_name: str
    updated_date_time: str
