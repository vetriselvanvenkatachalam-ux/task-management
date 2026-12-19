from datetime import datetime
from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.models.base import utcnow
from app.models.base import Base, TimestampMixin
class User(TimestampMixin, Base):
    __tablename__="users"
    id: Mapped[int]=mapped_column(primary_key=True)
    email: Mapped[str]=mapped_column(String(255),unique=True,index=True)
    full_name: Mapped[str]=mapped_column(String(160))
    password_hash: Mapped[str]=mapped_column(String(255))
    is_active: Mapped[bool]=mapped_column(Boolean,default=True,nullable=False)
class Project(TimestampMixin, Base):
    __tablename__="projects"
    id: Mapped[int]=mapped_column(primary_key=True)
    name: Mapped[str]=mapped_column(String(160),nullable=False)
    description: Mapped[str|None]=mapped_column(Text)
    is_archived: Mapped[bool]=mapped_column(Boolean, default=False, nullable=False)
    owner_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="RESTRICT"),index=True)
    members: Mapped[list["ProjectMember"]]=relationship(back_populates="project",cascade="all, delete-orphan")
class ProjectMember(TimestampMixin, Base):
    __tablename__="project_members"
    __table_args__=(UniqueConstraint("project_id","user_id",name="uq_project_member"),)
    id: Mapped[int]=mapped_column(primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id",ondelete="CASCADE"),index=True)
    user_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="CASCADE"),index=True)
    role: Mapped[str]=mapped_column(String(32),default="MEMBER")
    project: Mapped[Project]=relationship(back_populates="members")
class Task(TimestampMixin, Base):
    __tablename__="tasks"
    __table_args__=(Index("ix_tasks_project_status","project_id","status"),)
    id: Mapped[int]=mapped_column(primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id",ondelete="CASCADE"),index=True)
    title: Mapped[str]=mapped_column(String(240),nullable=False)
    description: Mapped[str|None]=mapped_column(Text)
    status: Mapped[str]=mapped_column(String(32),default="TODO",nullable=False)
    priority: Mapped[str]=mapped_column(String(16),default="MEDIUM",nullable=False)
    creator_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="RESTRICT"))
    assignee_id: Mapped[int|None]=mapped_column(ForeignKey("users.id",ondelete="SET NULL"),index=True)
    due_at: Mapped[str|None]=mapped_column(String(40))
    version: Mapped[int]=mapped_column(Integer,default=1,nullable=False)
class Comment(TimestampMixin, Base):
    __tablename__="comments"
    id: Mapped[int]=mapped_column(primary_key=True)
    task_id: Mapped[int]=mapped_column(ForeignKey("tasks.id",ondelete="CASCADE"),index=True)
    author_id: Mapped[int]=mapped_column(ForeignKey("users.id",ondelete="RESTRICT"))
    body: Mapped[str]=mapped_column(Text,nullable=False)
class Label(TimestampMixin, Base):
    __tablename__="labels"
    __table_args__=(UniqueConstraint("project_id","name",name="uq_label_project_name"),)
    id: Mapped[int]=mapped_column(primary_key=True)
    project_id: Mapped[int]=mapped_column(ForeignKey("projects.id",ondelete="CASCADE"),index=True)
    name: Mapped[str]=mapped_column(String(64),nullable=False)
    color: Mapped[str]=mapped_column(String(16),default="#64748b")
class TaskLabel(Base):
    __tablename__="task_labels"
    task_id: Mapped[int]=mapped_column(ForeignKey("tasks.id",ondelete="CASCADE"),primary_key=True)
    label_id: Mapped[int]=mapped_column(ForeignKey("labels.id",ondelete="CASCADE"),primary_key=True)
class OutboxEvent(TimestampMixin, Base):
    __tablename__="outbox_events"
    id: Mapped[int]=mapped_column(primary_key=True)
    event_id: Mapped[str]=mapped_column(String(64),unique=True,index=True)
    aggregate_type: Mapped[str]=mapped_column(String(64))
    aggregate_id: Mapped[int]=mapped_column(Integer)
    event_type: Mapped[str]=mapped_column(String(100))
    payload: Mapped[str]=mapped_column(Text)
    processed_at: Mapped[str|None]=mapped_column(String(40))
    attempts: Mapped[int]=mapped_column(Integer,default=0)


class UserSession(Base):
    __tablename__ = "user_sessions"
    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    refresh_token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, nullable=False)
