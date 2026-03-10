from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


class Household(db.Model):
    __tablename__ = "households"

    id                    = db.Column(db.Integer, primary_key=True)
    income                = db.Column(db.Float, nullable=False)
    has_married_couple    = db.Column(db.Boolean, default=False)
    effective_date        = db.Column(db.String(10), nullable=True)
    unemployment_received = db.Column(db.String(20), nullable=True)
    state                 = db.Column(db.String(2), nullable=False)
    zipcode               = db.Column(db.String(5), nullable=False)
    market                = db.Column(db.String(20), default="Individual")
    year                  = db.Column(db.Integer, nullable=False)
    created_at            = db.Column(db.DateTime, default=datetime.utcnow)

    persons = db.relationship("Person", back_populates="household",
                              cascade="all, delete-orphan")


class Person(db.Model):
    __tablename__ = "persons"

    id                = db.Column(db.Integer, primary_key=True)
    household_id      = db.Column(db.Integer, db.ForeignKey("households.id"), nullable=False)
    age               = db.Column(db.Integer, nullable=True)
    dob               = db.Column(db.String(10), nullable=True)
    gender            = db.Column(db.String(10), nullable=False)
    relationship      = db.Column(db.String(20), nullable=False)
    uses_tobacco      = db.Column(db.Boolean, default=False)
    is_pregnant       = db.Column(db.Boolean, default=False)
    has_mec           = db.Column(db.Boolean, default=False)
    is_parent         = db.Column(db.Boolean, default=False)
    utilization_level = db.Column(db.String(10), default="Medium")

    household = db.relationship("Household", back_populates="persons")
