"""
Schemas Pydantic para validação de dados da API.
"""

from pydantic import BaseModel, HttpUrl, field_validator
from typing import Optional, List
from datetime import datetime


class TeamBase(BaseModel):
    """Schema base para Team."""
    id: str
    name: Optional[str] = None
    link: Optional[HttpUrl] = None
    escudo: Optional[HttpUrl] = None
    slug: Optional[str] = None


class PostBase(BaseModel):
    """Schema base para Post."""
    id: str
    link: Optional[HttpUrl] = None
    title: Optional[str] = None
    resume: Optional[str] = None
    media: Optional[str] = None


class ScrapingResult(BaseModel):
    """Schema para resultado do scraping."""
    team_slug: str
    total_found: int
    new_posts: int
    existing_posts: int
    posts: List[PostBase] = []


class TeamPostStats(BaseModel):
    """Schema para estatísticas de time e posts."""
    team_id: str
    team_name: Optional[str] = None
    total_posts: int
    latest_post_date: Optional[datetime] = None


class DatabaseStats(BaseModel):
    """Schema para estatísticas gerais do banco."""
    total_teams: int
    total_posts: int
    total_associations: int
    teams_with_posts: int
    posts_without_teams: int
