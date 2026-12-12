from fastapi import FastAPI, HTTPException, Query

from app.db import TicketDB
from app.schemas import Ticket, TicketCreate, TicketUpdate


def create_app(db_path: str = "tickets.db") -> FastAPI:
    app = FastAPI(title="Mini Ticket Tracker")
    db = TicketDB(db_path)

    @app.get("/health")
    def health() -> dict:
        return {"status": "ok"}

    @app.post("/tickets", response_model=Ticket, status_code=201)
    def create_ticket(payload: TicketCreate) -> dict:
        return db.create_ticket(payload.title.strip(), payload.description.strip(), payload.priority.value)

    @app.get("/tickets", response_model=list[Ticket])
    def list_tickets(
        priority: str | None = Query(default=None),
        status: str | None = Query(default=None),
    ) -> list[dict]:
        tickets = db.list_tickets()
        if priority:
            tickets = [ticket for ticket in tickets if ticket["priority"] == priority]
        if status:
            tickets = [ticket for ticket in tickets if ticket["status"] == status]
        return tickets

    @app.patch("/tickets/{ticket_id}", response_model=Ticket)
    def update_ticket(ticket_id: int, payload: TicketUpdate) -> dict:
        status = payload.status.value if payload.status else None
        priority = payload.priority.value if payload.priority else None
        updated = db.update_ticket(ticket_id, status=status, priority=priority)
        if updated is None:
            raise HTTPException(status_code=404, detail="Ticket not found")
        return updated

    return app


app = create_app()
