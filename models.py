"""
Database models for Library Management System
"""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, Float, ForeignKey, Enum
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
import enum

class UserRole(str, enum.Enum):
    ADMIN = "admin"
    USER = "user"

class MembershipStatus(str, enum.Enum):
    ACTIVE = "active"
    CANCELLED = "cancelled"
    EXPIRED = "expired"

class TransactionStatus(str, enum.Enum):
    ISSUED = "issued"
    RETURNED = "returned"
    OVERDUE = "overdue"

class ItemType(str, enum.Enum):
    BOOK = "book"
    MOVIE = "movie"

class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password_hash = Column(String, nullable=False)
    name = Column(String, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.USER)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    memberships = relationship("Membership", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")

class Membership(Base):
    __tablename__ = "memberships"
    
    id = Column(Integer, primary_key=True, index=True)
    membership_number = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"))
    start_date = Column(DateTime(timezone=True), server_default=func.now())
    end_date = Column(DateTime(timezone=True), nullable=False)
    duration_months = Column(Integer, nullable=False)
    status = Column(Enum(MembershipStatus), default=MembershipStatus.ACTIVE)
    
    # Relationships
    user = relationship("User", back_populates="memberships")

class Book(Base):
    __tablename__ = "books"
    
    id = Column(Integer, primary_key=True, index=True)
    item_type = Column(Enum(ItemType), default=ItemType.BOOK)
    title = Column(String, index=True, nullable=False)
    author = Column(String, nullable=False)
    isbn = Column(String, unique=True, index=True)
    publisher = Column(String)
    publication_year = Column(Integer)
    category = Column(String)
    quantity = Column(Integer, default=1)
    available_quantity = Column(Integer, default=1)
    location = Column(String)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    transactions = relationship("Transaction", back_populates="book")

class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_number = Column(String, unique=True, index=True, nullable=False)
    book_id = Column(Integer, ForeignKey("books.id"))
    user_id = Column(Integer, ForeignKey("users.id"))
    serial_number = Column(String, index=True)  # Individual copy serial number
    issue_date = Column(DateTime(timezone=True), nullable=False)
    due_date = Column(DateTime(timezone=True), nullable=False)
    return_date = Column(DateTime(timezone=True))
    status = Column(Enum(TransactionStatus), default=TransactionStatus.ISSUED)
    remarks = Column(String)
    
    # Relationships
    book = relationship("Book", back_populates="transactions")
    user = relationship("User", back_populates="transactions")
    fine = relationship("Fine", back_populates="transaction", uselist=False)

class Fine(Base):
    __tablename__ = "fines"
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), unique=True)
    amount = Column(Float, default=0.0)
    is_paid = Column(Boolean, default=False)
    paid_date = Column(DateTime(timezone=True))
    remarks = Column(String)
    
    # Relationships
    transaction = relationship("Transaction", back_populates="fine")