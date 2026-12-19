from pymongo import MongoClient
from app.core.config import settings

mongo_client = MongoClient(settings.mongodb_url, serverSelectionTimeoutMS=2000)
mongo_database = mongo_client[settings.mongodb_database]

def get_mongo():
    return mongo_database
