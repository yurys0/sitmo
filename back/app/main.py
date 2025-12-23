from fastapi import FastAPI, HTTPException, Depends, Request, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import RedirectResponse, JSONResponse
from sqlalchemy.orm import Session
from typing import List, Optional
import os
from dotenv import load_dotenv

from app.database import get_db, engine, Base
from app.models import Link, Click
from app.schemas import (
    LinkCreate, LinkResponse, ClickResponse, 
    LinkWithDetailsResponse, ExportToGoogleSheetsRequest
)
from app.utils import generate_short_code
from app.middleware import LoggingMiddleware

load_dotenv()

# Создаем таблицы (в продакшене используйте миграции)
Base.metadata.create_all(bind=engine)

# Получаем базовый URL для коротких ссылок
BASE_URL = os.getenv("BASE_URL", "http://localhost:8000").rstrip("/")

def get_short_url(short_code: str) -> str:
    """Генерирует полный URL короткой ссылки"""
    return f"{BASE_URL}/{short_code}"

app = FastAPI(
    title="URL Shortener API",
    description="API для сокращения ссылок ИТМО",
    version="1.0.0"
)

# CORS middleware
cors_origins = os.getenv("CORS_ORIGINS", "*")
if cors_origins == "*":
    # Для разрешения всех доменов нельзя использовать allow_credentials=True
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )
else:
    app.add_middleware(
        CORSMiddleware,
        allow_origins=cors_origins.split(","),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

# Logging middleware
app.add_middleware(LoggingMiddleware)


@app.get("/")
async def root():
    return {"message": "URL Shortener API", "version": "1.0.0"}


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


@app.post("/api/links", response_model=LinkResponse)
async def create_link(link: LinkCreate, db: Session = Depends(get_db)):
    """Создать короткую ссылку"""
    # Проверяем, не существует ли уже такая ссылка с теми же параметрами
    existing_link = db.query(Link).filter(
        Link.original_url == link.original_url,
        Link.require_auth == link.require_auth
    ).first()
    
    if existing_link:
        # Проверяем, совпадают ли списки ИСУ
        if link.require_auth and link.allowed_isu_ids:
            if set(existing_link.allowed_isu_ids or []) == set(link.allowed_isu_ids):
                return LinkResponse(
                    id=existing_link.id,
                    original_url=existing_link.original_url,
                    short_code=existing_link.short_code,
                    short_url=get_short_url(existing_link.short_code),
                    clicks=existing_link.clicks,
                    created_at=existing_link.created_at,
                    require_auth=existing_link.require_auth,
                    allowed_isu_ids=existing_link.allowed_isu_ids
                )
        elif not link.require_auth:
            return LinkResponse(
                id=existing_link.id,
                original_url=existing_link.original_url,
                short_code=existing_link.short_code,
                short_url=get_short_url(existing_link.short_code),
                clicks=existing_link.clicks,
                created_at=existing_link.created_at,
                require_auth=existing_link.require_auth,
                allowed_isu_ids=existing_link.allowed_isu_ids
            )
    
    # Генерируем уникальный код
    short_code = generate_short_code()
    
    # Проверяем уникальность
    while db.query(Link).filter(Link.short_code == short_code).first():
        short_code = generate_short_code()
    
    # Валидация: если require_auth=True, должен быть список allowed_isu_ids
    if link.require_auth:
        if not link.allowed_isu_ids or len(link.allowed_isu_ids) == 0:
            raise HTTPException(
                status_code=400, 
                detail="Если требуется авторизация, необходимо указать список разрешенных ИСУ"
            )
        # Валидация формата ИСУ (должны быть непустыми строками)
        for isu_id in link.allowed_isu_ids:
            if not isu_id or not isu_id.strip():
                raise HTTPException(
                    status_code=400,
                    detail="ИСУ не может быть пустым"
                )
    
    # Создаем новую ссылку
    db_link = Link(
        original_url=link.original_url,
        short_code=short_code,
        require_auth=link.require_auth or False,
        allowed_isu_ids=link.allowed_isu_ids if link.require_auth else None
    )
    
    db.add(db_link)
    db.commit()
    db.refresh(db_link)
    
    return LinkResponse(
        id=db_link.id,
        original_url=db_link.original_url,
        short_code=db_link.short_code,
        short_url=get_short_url(db_link.short_code),
        clicks=db_link.clicks,
        created_at=db_link.created_at,
        require_auth=db_link.require_auth,
        allowed_isu_ids=db_link.allowed_isu_ids
    )


@app.get("/api/links", response_model=List[LinkResponse])
async def get_links(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Получить все ссылки (пока без авторизации показываем все)"""
    links = db.query(Link).order_by(Link.created_at.desc()).offset(skip).limit(limit).all()
    return [
        LinkResponse(
            id=link.id,
            original_url=link.original_url,
            short_code=link.short_code,
            short_url=get_short_url(link.short_code),
            clicks=link.clicks,
            created_at=link.created_at,
            require_auth=link.require_auth,
            allowed_isu_ids=link.allowed_isu_ids
        )
        for link in links
    ]


@app.get("/api/links/{short_code}", response_model=LinkResponse)
async def get_link(short_code: str, db: Session = Depends(get_db)):
    """Получить информацию о ссылке по короткому коду"""
    link = db.query(Link).filter(Link.short_code == short_code).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    return LinkResponse(
        id=link.id,
        original_url=link.original_url,
        short_code=link.short_code,
        short_url=get_short_url(link.short_code),
        clicks=link.clicks,
        created_at=link.created_at,
        require_auth=link.require_auth,
        allowed_isu_ids=link.allowed_isu_ids
    )


@app.get("/api/links/{link_id}/details", response_model=LinkWithDetailsResponse)
async def get_link_details(link_id: int, db: Session = Depends(get_db)):
    """Получить детальную информацию о ссылке с историей переходов"""
    link = db.query(Link).filter(Link.id == link_id).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    
    clicks = db.query(Click).filter(Click.link_id == link_id).order_by(Click.clicked_at.desc()).all()
    
    return LinkWithDetailsResponse(
        id=link.id,
        original_url=link.original_url,
        short_code=link.short_code,
        short_url=get_short_url(link.short_code),
        clicks=link.clicks,
        created_at=link.created_at,
        require_auth=link.require_auth,
        allowed_isu_ids=link.allowed_isu_ids,
        click_details=[
            ClickResponse(
                id=click.id,
                link_id=click.link_id,
                clicked_at=click.clicked_at,
                ip_address=click.ip_address,
                isu_id=click.isu_id
            )
            for click in clicks
        ]
    )


@app.get("/api/links/{link_id}/clicks", response_model=List[ClickResponse])
async def get_link_clicks(link_id: int, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    """Получить историю переходов по ссылке"""
    link = db.query(Link).filter(Link.id == link_id).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    
    clicks = db.query(Click).filter(Click.link_id == link_id)\
        .order_by(Click.clicked_at.desc())\
        .offset(skip)\
        .limit(limit)\
        .all()
    
    return [
        ClickResponse(
            id=click.id,
            link_id=click.link_id,
            clicked_at=click.clicked_at,
            ip_address=click.ip_address,
            isu_id=click.isu_id
        )
        for click in clicks
    ]


@app.post("/api/links/{link_id}/export")
async def export_to_google_sheets(
    link_id: int,
    request: ExportToGoogleSheetsRequest,
    db: Session = Depends(get_db)
):
    """Экспорт данных ссылки в Google Таблицу (заглушка для будущей реализации)"""
    link = db.query(Link).filter(Link.id == link_id).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    
    # TODO: Реализовать логику экспорта в Google Таблицу
    # Пока возвращаем успешный ответ
    return JSONResponse(
        status_code=202,
        content={
            "message": "Запрос на экспорт принят. Обработка будет выполнена позже.",
            "link_id": link_id,
            "status": "pending"
        }
    )


@app.get("/{short_code}")
async def redirect_link(
    short_code: str,
    request: Request,
    db: Session = Depends(get_db),
    authorization: Optional[str] = Header(None)
):
    """Редирект по короткой ссылке"""
    link = db.query(Link).filter(Link.short_code == short_code).first()
    if not link:
        raise HTTPException(status_code=404, detail="Link not found")
    
    # Получаем IP адрес
    ip_address = request.client.host
    if request.headers.get("X-Forwarded-For"):
        ip_address = request.headers.get("X-Forwarded-For").split(",")[0].strip()
    
    # Проверяем требование авторизации
    isu_id = None
    if link.require_auth:
        # TODO: Реализовать проверку авторизации через OIDC
        # Пока проверяем заголовок Authorization (в будущем будет OIDC токен)
        if not authorization:
            raise HTTPException(
                status_code=401,
                detail="Для доступа к этой ссылке требуется авторизация"
            )
        
        # TODO: Валидация OIDC токена и извлечение ИСУ
        # Пока используем заголовок как заглушку
        isu_id = authorization  # Временная заглушка
        
        # Проверяем, есть ли ИСУ в списке разрешенных
        if link.allowed_isu_ids and isu_id not in link.allowed_isu_ids:
            raise HTTPException(
                status_code=403,
                detail="У вас нет доступа к этой ссылке"
            )
    
    # Создаем запись о клике
    click = Click(
        link_id=link.id,
        ip_address=ip_address,
        isu_id=isu_id
    )
    
    # Увеличиваем счетчик кликов
    link.clicks += 1
    
    db.add(click)
    db.commit()
    
    return RedirectResponse(url=link.original_url, status_code=302)

