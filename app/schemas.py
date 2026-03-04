from typing import Any, Literal

from pydantic import BaseModel, Field


class CreateRowRequest(BaseModel):
    data: dict[str, Any] = Field(default_factory=dict)


class UpdateRowRequest(BaseModel):
    pk: dict[str, Any] = Field(default_factory=dict)
    data: dict[str, Any] = Field(default_factory=dict)


class DeleteRowRequest(BaseModel):
    pk: dict[str, Any] = Field(default_factory=dict)


class FilterCondition(BaseModel):
    field: str
    op: Literal["eq", "ne", "gt", "gte", "lt", "lte", "contains", "startswith", "endswith", "between", "in"] = "eq"
    value: Any = None
    value_to: Any = None


class FilterRowsRequest(BaseModel):
    filters: list[FilterCondition] = Field(default_factory=list)
    order_by: str | None = None
    order_dir: Literal["asc", "desc"] = "asc"
    limit: int = Field(default=100, ge=1, le=1000)
    offset: int = Field(default=0, ge=0)


class ExecuteQueryRequest(BaseModel):
    sql: str
    params: list[Any] = Field(default_factory=list)


class ExportQueryRequest(BaseModel):
    sql: str
    params: list[Any] = Field(default_factory=list)
    format: Literal["xlsx", "csv", "json"] = "xlsx"
    filename_prefix: str = "query_result"


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str


class SpecialQueryCreateRequest(BaseModel):
    title: str
    sql: str
