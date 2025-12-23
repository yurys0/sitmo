from sqlalchemy import Column, Integer, String, DateTime, BigInteger, Boolean, ForeignKey, Text, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base


class Link(Base):
    __tablename__ = "links"

    id = Column(Integer, primary_key=True, index=True)
    original_url = Column(String, nullable=False, index=True)
    short_code = Column(String, unique=True, nullable=False, index=True)
    clicks = Column(BigInteger, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    
    # Для будущей авторизации создателя
    user_id = Column(String, nullable=True, index=True)
    
    # Требования авторизации для перехода
    require_auth = Column(Boolean, default=False, nullable=False)
    allowed_isu_ids = Column(JSON, nullable=True)  # Список разрешенных ИСУ
    
    # Связь с кликами
    click_details = relationship("Click", back_populates="link", cascade="all, delete-orphan")


class Click(Base):
    __tablename__ = "clicks"

    id = Column(Integer, primary_key=True, index=True)
    link_id = Column(Integer, ForeignKey("links.id"), nullable=False, index=True)
    clicked_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    ip_address = Column(String, nullable=True)
    isu_id = Column(String, nullable=True, index=True)  # ИСУ пользователя, если была авторизация
    
    # Связь со ссылкой
    link = relationship("Link", back_populates="click_details")

