from datetime import datetime
from enum import Enum
from typing import List, Optional, Dict
from dataclasses import dataclass
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Float,
    DateTime,
    Boolean,
    ForeignKey,
    Enum as SQLEnum,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, Session

Base = declarative_base()


class UserRole(Enum):
    VOLUNTEER = "volunteer"
    ORGANIZER = "organizer"
    ADMIN = "admin"


class EventStatus(Enum):
    PLANNED = "planned"
    ACTIVE = "active"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class ParticipationStatus(Enum):
    REGISTERED = "registered"
    CONFIRMED = "confirmed"
    ATTENDED = "attended"
    CANCELLED = "cancelled"
    WAITLISTED = "waitlisted"
    NO_SHOW = "no_show"


class EventType(Enum):
    EDUCATIONAL = "educational"
    SOCIAL = "social"
    ENVIRONMENTAL = "environmental"
    SPORTS = "sports"
    CULTURAL = "cultural"
    OTHER = "other"


class ReportType(Enum):
    EVENT_SUMMARY = "event_summary"
    VOLUNTEER_STATISTICS = "volunteer_statistics"
    MONTHLY_REPORT = "monthly_report"


class NotificationType(Enum):
    REGISTRATION = "registration"
    CONFIRMATION = "confirmation"
    REMINDER = "reminder"
    CANCEL = "cancel"
    SYSTEM = "system"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    password_hash = Column(String, nullable=False)
    first_name = Column(String, nullable=False)
    last_name = Column(String, nullable=False)
    role = Column(SQLEnum(UserRole), default=UserRole.VOLUNTEER)
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    notifications = relationship("Notification", back_populates="user")

    def get_full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"

    def update_profile(self, data: Dict) -> None:
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)


class Volunteer(Base):
    __tablename__ = "volunteers"

    id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    student_id = Column(String, unique=True, nullable=False)
    faculty = Column(String)
    course = Column(Integer)
    phone = Column(String)
    total_hours = Column(Float, default=0.0)
    rating = Column(Float, default=5.0)
    skills = Column(String)

    participations = relationship("Participation", back_populates="volunteer")

    def register_for_event(self, event_id: int, session: Session) -> bool:
        event = session.query(Event).get(event_id)
        if not event or not event.is_available():
            return False

        participation = Participation(
            volunteer_id=self.id,
            event_id=event_id,
            status=ParticipationStatus.REGISTERED,
        )
        session.add(participation)
        event.current_participants += 1
        session.commit()
        return True

    def get_upcoming_events(self, session: Session) -> List["Event"]:
        current_time = datetime.utcnow()
        return (
            session.query(Event)
            .join(Participation)
            .filter(
                Participation.volunteer_id == self.id,
                Event.start_date > current_time,
                Event.status != EventStatus.CANCELLED,
            )
            .all()
        )


class Organizer(Base):
    __tablename__ = "organizers"

    id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    department = Column(String)
    position = Column(String)
    contact_phone = Column(String)

    def create_event(self, event_data: Dict, session: Session) -> "Event":
        event = Event(**event_data)
        event.organizer_id = self.id
        event.status = EventStatus.PLANNED
        session.add(event)
        session.commit()
        return event

    def confirm_participation(self, participation_id: int, session: Session) -> bool:
        participation = session.query(Participation).get(participation_id)
        if participation:
            participation.status = ParticipationStatus.CONFIRMED
            session.commit()
            return True
        return False


class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, ForeignKey("users.id"), primary_key=True)
    admin_level = Column(Integer, default=1)

    def manage_users(self, session: Session) -> List[User]:
        return session.query(User).all()

    def generate_system_report(self, session: Session) -> Dict:
        total_users = session.query(User).count()
        total_events = session.query(Event).count()
        total_hours = session.query(func.sum(Volunteer.total_hours)).scalar()

        return {
            "total_users": total_users,
            "total_events": total_events,
            "total_volunteer_hours": total_hours,
            "generated_at": datetime.utcnow(),
        }


class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(String)
    event_type = Column(SQLEnum(EventType))
    organizer_id = Column(Integer, ForeignKey("organizers.id"))
    start_date = Column(DateTime, nullable=False)
    end_date = Column(DateTime, nullable=False)
    location = Column(String)
    max_participants = Column(Integer)
    current_participants = Column(Integer, default=0)
    status = Column(SQLEnum(EventStatus), default=EventStatus.PLANNED)
    hours_awarded = Column(Float, default=0.0)
    requires_confirmation = Column(Boolean, default=True)

    organizer = relationship("Organizer")
    participations = relationship("Participation", back_populates="event")

    def is_available(self) -> bool:
        return (
            self.status == EventStatus.PLANNED
            and self.current_participants < self.max_participants
            and self.start_date > datetime.utcnow()
        )

    def get_participants(self, session: Session) -> List[Volunteer]:
        return (
            session.query(Volunteer)
            .join(Participation)
            .filter(
                Participation.event_id == self.id,
                Participation.status.in_(
                    [ParticipationStatus.CONFIRMED, ParticipationStatus.ATTENDED]
                ),
            )
            .all()
        )

    def update_status(self, new_status: EventStatus) -> None:
        self.status = new_status


class Participation(Base):
    __tablename__ = "participations"

    id = Column(Integer, primary_key=True)
    volunteer_id = Column(Integer, ForeignKey("volunteers.id"), nullable=False)
    event_id = Column(Integer, ForeignKey("events.id"), nullable=False)
    registration_date = Column(DateTime, default=datetime.utcnow)
    status = Column(
        SQLEnum(ParticipationStatus), default=ParticipationStatus.REGISTERED
    )
    hours_earned = Column(Float, default=0.0)
    feedback = Column(String)

    volunteer = relationship("Volunteer", back_populates="participations")
    event = relationship("Event", back_populates="participations")

    def confirm(self) -> None:
        self.status = ParticipationStatus.CONFIRMED

    def cancel(self) -> None:
        self.status = ParticipationStatus.CANCELLED
        self.event.current_participants -= 1

    def submit_feedback(self, feedback: str) -> None:
        self.feedback = feedback


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    message = Column(String)
    type = Column(SQLEnum(NotificationType))
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User", back_populates="notifications")

    def mark_as_read(self) -> None:
        self.is_read = True
