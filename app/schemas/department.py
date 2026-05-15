from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class DepartmentBase(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)

    @field_validator("name")
    @classmethod
    def trim_name(cls, value: str | None) -> str | None:
        if value is None:
            return value
        stripped = value.strip()
        if not stripped:
            raise ValueError("Department name must not be empty")
        return stripped


class DepartmentCreate(DepartmentBase):
    name: str = Field(min_length=1, max_length=200)
    parent_id: int | None = None


class DepartmentUpdate(DepartmentBase):
    parent_id: int | None = None


class DepartmentRead(BaseModel):
    id: int
    name: str
    parent_id: int | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DepartmentTree(DepartmentRead):
    employees: list["EmployeeRead"] = Field(default_factory=list)
    children: list["DepartmentTree"] = Field(default_factory=list)


from app.schemas.employee import EmployeeRead  # noqa: E402

DepartmentTree.model_rebuild()
