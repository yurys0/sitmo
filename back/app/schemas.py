from pydantic import BaseModel, HttpUrl
from datetime import datetime
from typing import Optional, List


class LinkCreate(BaseModel):
    original_url: str
    require_auth: Optional[bool] = False
    allowed_isu_ids: Optional[List[str]] = None


class LinkResponse(BaseModel):
    id: int
    original_url: str
    short_code: str
    short_url: str  # Полный URL короткой ссылки
    clicks: int
    created_at: datetime
    require_auth: bool
    allowed_isu_ids: Optional[List[str]] = None

    class Config:
        from_attributes = True


class ClickResponse(BaseModel):
    id: int
    link_id: int
    clicked_at: datetime
    ip_address: Optional[str] = None
    isu_id: Optional[str] = None

    class Config:
        from_attributes = True


class LinkWithDetailsResponse(LinkResponse):
    click_details: List[ClickResponse] = []

    class Config:
        from_attributes = True
        # Наследуем конфигурацию от LinkResponse


class ExportToGoogleSheetsRequest(BaseModel):
    link_id: int
    # Параметры выгрузки будут добавлены позже

