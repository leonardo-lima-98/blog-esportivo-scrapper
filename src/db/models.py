"""
Modelos SQLAlchemy para o banco de dados.
"""

from sqlalchemy import String, Text, DateTime, Table, Column, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from datetime import datetime
from typing import Optional, List
from src.db.database import Base


# Tabela de associação many-to-many entre Team e Post
team_post_association = Table(
    'team_posts',
    Base.metadata,
    Column('team_id', String(100), ForeignKey('teams.id'), primary_key=True),
    Column('post_id', String(100), ForeignKey('posts.id'), primary_key=True),
    Column('created_at', DateTime(timezone=True), server_default=func.now())
)


class Team(Base):
    """Modelo para Times."""
    __tablename__ = 'teams'
    
    # Campos principais
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    link: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    slug: Mapped[Optional[str]] = mapped_column(String(100), nullable=True, unique=True)
    escudo: Mapped[Optional[str]] = mapped_column(Text, nullable=True, unique=True)
    
    # Metadados
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    
    # Relacionamentos
    posts: Mapped[List["Post"]] = relationship(
        "Post",
        secondary=team_post_association,
        back_populates="teams",
        lazy="selectin"
    )
    
    def __repr__(self) -> str:
        return f"<Team(id='{self.id}', name='{self.name}', slug='{self.slug}')>"


class Post(Base):
    """Modelo para Posts/Matérias."""
    __tablename__ = 'posts'
    
    # Campos principais
    id: Mapped[str] = mapped_column(String(100), primary_key=True)
    link: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    title: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    resume: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    media: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Metadados
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    # Relacionamentos
    teams: Mapped[List[Team]] = relationship(
        Team,
        secondary=team_post_association,
        back_populates="posts",
        lazy="selectin"
    )
    
    def __repr__(self) -> str:
        title_preview = self.title[:50] + "..." if self.title and len(self.title) > 50 else self.title
        return f"<Post(id='{self.id}', title='{title_preview}')>"
    
    def to_dict(self) -> dict:
        """Converte para dicionário."""
        return {
            "id": self.id,
            "link": self.link,
            "title": self.title,
            "resume": self.resume,
            "media": self.media,
            "created_at": self.created_at.isoformat() if self.created_at else None
        }


def create_team_from_dict(data: dict) -> Team:
    """Cria um Team a partir de um dicionário."""
    return Team(**data)


def create_post_from_dict(data: dict) -> Post:
    """Cria um Post a partir de um dicionário."""
    return Post(**data)