class EventService:
    def __init__(self, session: Session):
        self.session = session

    def get_available_events(self) -> List[Event]:
        return (
            self.session.query(Event)
            .filter(
                Event.status == EventStatus.PLANNED,
                Event.start_date > datetime.utcnow(),
            )
            .all()
        )

    def register_volunteer(self, volunteer: Volunteer, event_id: int) -> Dict:
        event = self.session.query(Event).get(event_id)
        if not event:
            return {"success": False, "message": "Мероприятие не найдено"}

        if not event.is_available():
            return {"success": False, "message": "Нет доступных мест"}

        existing = (
            self.session.query(Participation)
            .filter(
                Participation.volunteer_id == volunteer.id,
                Participation.event_id == event_id,
            )
            .first()
        )

        if existing:
            return {"success": False, "message": "Вы уже зарегистрированы"}

        participation = Participation(volunteer_id=volunteer.id, event_id=event_id)

        self.session.add(participation)
        event.current_participants += 1

        notification = Notification(
            user_id=volunteer.id,
            message=f"Вы зарегистрированы на мероприятие: {event.title}",
            type=NotificationType.REGISTRATION,
        )
        self.session.add(notification)

        self.session.commit()
        return {"success": True, "message": "Регистрация успешна"}
