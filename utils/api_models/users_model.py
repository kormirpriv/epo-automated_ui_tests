from typing import Optional
from typing import List
from pydantic import BaseModel


class User(BaseModel):
    first_name: str
    last_name: str
    email: str
    phone_number: str
    phone_ext: str
    tenant_uuid: str
    roles: List[str]
    id: str
    tenant_name: str


class Users(BaseModel):
    current_page: int
    page_size: int
    data: List[User]
    total_count: int
