import os
import urllib.parse
from dotenv import load_dotenv

load_dotenv()

DB_USER     = os.environ["DB_USER"]
DB_PASSWORD = urllib.parse.quote(os.environ["DB_PASSWORD"], safe="")
DB_HOST     = os.environ.get("DB_HOST", "localhost")
DB_PORT     = os.environ.get("DB_PORT", "5432")
DB_NAME     = os.environ.get("DB_NAME", "postgres")


class Config:
    SQLALCHEMY_DATABASE_URI = (
        f"postgresql+psycopg2://{DB_USER}:{DB_PASSWORD}"
        f"@{DB_HOST}:{DB_PORT}/{DB_NAME}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    MARKETPLACE_API_KEY  = os.environ["MARKETPLACE_API_KEY"]
    MARKETPLACE_BASE_URL = "https://marketplace.api.healthcare.gov/api/v1"

    ANTHROPIC_API_KEY = os.environ["ANTHROPIC_API_KEY"]
