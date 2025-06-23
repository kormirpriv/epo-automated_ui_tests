from typing import Optional

from pydantic import BaseModel


class Job(BaseModel):

    bct_filename: str
    status: str
    created_by: str
    updated_by: str
    pk: int
    start_date_time: Optional[str] = None
    created_date_time: str
    updated_date_time: str
    end_date_time: Optional[str] = None
    notes: str
    name: str
    possible_restart: bool


class JobsResponse(BaseModel):
    current_page: int
    page_size: int
    data: list[Job]
    total_count: int
