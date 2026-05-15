from sqlalchemy import Select, select
from sqlalchemy.orm import Session, selectinload

from app.models.department import Department


class DepartmentRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get(self, department_id: int) -> Department | None:
        return self.db.get(Department, department_id)

    def get_with_relations(self, department_id: int) -> Department | None:
        statement: Select[tuple[Department]] = (
            select(Department)
            .where(Department.id == department_id)
            .options(selectinload(Department.employees), selectinload(Department.children))
        )
        return self.db.execute(statement).scalar_one_or_none()

    def exists(self, department_id: int) -> bool:
        return self.db.get(Department, department_id) is not None

    def name_exists_in_parent(
        self, name: str, parent_id: int | None, exclude_id: int | None = None
    ) -> bool:
        statement = select(Department.id).where(Department.name == name)
        if parent_id is None:
            statement = statement.where(Department.parent_id.is_(None))
        else:
            statement = statement.where(Department.parent_id == parent_id)
        if exclude_id is not None:
            statement = statement.where(Department.id != exclude_id)
        return self.db.execute(statement).first() is not None

    def list_children(self, parent_id: int) -> list[Department]:
        statement = select(Department).where(Department.parent_id == parent_id).order_by(Department.name)
        return list(self.db.scalars(statement).all())

    def create(self, name: str, parent_id: int | None) -> Department:
        department = Department(name=name, parent_id=parent_id)
        self.db.add(department)
        self.db.flush()
        self.db.refresh(department)
        return department

    def update(self, department: Department, name: str | None, parent_id: int | None) -> Department:
        if name is not None:
            department.name = name
        department.parent_id = parent_id
        self.db.flush()
        self.db.refresh(department)
        return department

    def delete(self, department: Department) -> None:
        self.db.delete(department)
        self.db.flush()
