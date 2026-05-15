from collections.abc import Iterable

from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.department import Department
from app.repositories.departments import DepartmentRepository
from app.repositories.employees import EmployeeRepository
from app.schemas.department import DepartmentCreate, DepartmentTree, DepartmentUpdate


class DepartmentService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.departments = DepartmentRepository(db)
        self.employees = EmployeeRepository(db)

    def create_department(self, payload: DepartmentCreate) -> Department:
        if payload.parent_id is not None and not self.departments.exists(payload.parent_id):
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent department not found")
        self._ensure_unique_name(payload.name, payload.parent_id)
        try:
            department = self.departments.create(payload.name, payload.parent_id)
            self.db.commit()
            return department
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Department name must be unique within one parent",
            ) from exc

    def get_department_tree(
        self, department_id: int, depth: int = 1, include_employees: bool = True
    ) -> DepartmentTree:
        department = self.departments.get(department_id)
        if department is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")
        return self._build_tree(department, depth=depth, include_employees=include_employees)

    def update_department(self, department_id: int, payload: DepartmentUpdate) -> Department:
        department = self.departments.get(department_id)
        if department is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

        new_name = payload.name if payload.name is not None else department.name
        new_parent_id = (
            payload.parent_id if "parent_id" in payload.model_fields_set else department.parent_id
        )

        if new_parent_id == department_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Department cannot be its own parent",
            )
        if new_parent_id is not None:
            parent = self.departments.get(new_parent_id)
            if parent is None:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Parent department not found")
            if self._is_descendant(candidate_id=new_parent_id, root_id=department_id):
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Cannot move department inside its own subtree",
                )

        self._ensure_unique_name(new_name, new_parent_id, exclude_id=department_id)
        try:
            updated = self.departments.update(department, new_name, new_parent_id)
            self.db.commit()
            return updated
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Department name must be unique within one parent",
            ) from exc

    def delete_department(
        self, department_id: int, mode: str, reassign_to_department_id: int | None = None
    ) -> None:
        department = self.departments.get(department_id)
        if department is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Department not found")

        if mode == "cascade":
            self.departments.delete(department)
            self.db.commit()
            return

        if mode != "reassign":
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unsupported delete mode")
        if reassign_to_department_id is None:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="reassign_to_department_id is required for reassign mode",
            )
        if reassign_to_department_id == department_id:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot reassign employees to deleted department",
            )
        if not self.departments.exists(reassign_to_department_id):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Target department for reassignment not found",
            )

        try:
            self.employees.reassign_department(department_id, reassign_to_department_id)
            for child in self.departments.list_children(department_id):
                child.parent_id = department.parent_id
            self.db.flush()
            self.departments.delete(department)
            self.db.commit()
        except IntegrityError as exc:
            self.db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Cannot reassign child departments because of name conflicts",
            ) from exc

    def _ensure_unique_name(
        self, name: str, parent_id: int | None, exclude_id: int | None = None
    ) -> None:
        if self.departments.name_exists_in_parent(name, parent_id, exclude_id=exclude_id):
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Department name must be unique within one parent",
            )

    def _is_descendant(self, candidate_id: int, root_id: int) -> bool:
        current = self.departments.get(candidate_id)
        while current is not None:
            if current.parent_id == root_id:
                return True
            current = self.departments.get(current.parent_id) if current.parent_id is not None else None
        return False

    def _build_tree(self, department: Department, depth: int, include_employees: bool) -> DepartmentTree:
        employees = self.employees.list_by_department(department.id) if include_employees else []
        children: Iterable[Department] = []
        if depth > 0:
            children = self.departments.list_children(department.id)
        return DepartmentTree.model_validate(
            {
                "id": department.id,
                "name": department.name,
                "parent_id": department.parent_id,
                "created_at": department.created_at,
                "employees": employees,
                "children": [
                    self._build_tree(child, depth=depth - 1, include_employees=include_employees)
                    for child in children
                ],
            }
        )
