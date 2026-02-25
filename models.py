from sqlalchemy import Column, Integer, String, Text
from database import Base

class Lead(Base):
    __tablename__ = "leads"

    id = Column(Integer, primary_key=True, index=True)

    name = Column(String)
    phone = Column(String)
    parent_phone = Column(String)
    class_name = Column(String)
    school = Column(String)
    source = Column(String)

    counsellor = Column(String)
    temperature = Column(String)
    remarks = Column(Text)

    followup_date = Column(String)
    status = Column(String, default="New")

    created_date = Column(String)