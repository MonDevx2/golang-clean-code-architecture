from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class ResponseModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class ErrorResponse(BaseModel):
    trace_id: str
    message: str


class MonitorResponse(ResponseModel):
    name: str
    version: str


class UserRegisterRequest(BaseModel):
    email: str
    password: str
    first_name: str = ""
    last_name: str = ""


class UserLoginRequest(BaseModel):
    email: str
    password: str


class UserRefreshTokenRequest(BaseModel):
    refresh_token: str


class UserResponse(ResponseModel):
    id: int
    email: str
    first_name: str
    last_name: str
    created_at: datetime
    updated_at: datetime


class TokenResponse(ResponseModel):
    access: str
    refresh: str


class UserLoginResponse(ResponseModel):
    user: UserResponse
    token: TokenResponse


class DataResponse(ResponseModel):
    data: dict[str, Any]
    data_schema: dict[str, Any]


class DataListResponse(ResponseModel):
    data: list[dict[str, Any]]
    page: int
    page_size: int
    total_page: int
    total_data: int
    data_schema: dict[str, Any]
