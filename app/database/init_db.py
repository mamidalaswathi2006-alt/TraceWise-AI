
from app.database.connection import Base, engine

# Import every model so SQLAlchemy registers all tables.
from app.models.service import Service
from app.models.incident import Incident
from app.models.metric import ServiceMetric
from app.models.dependency import ServiceDependency
from app.models.ai_investigation import AIInvestigation
from app.models.user import User
from app.models.order import Order


def init_db():
    Base.metadata.create_all(bind=engine)
    print("TraceWise database tables created successfully!")


if __name__ == "__main__":
    init_db()
