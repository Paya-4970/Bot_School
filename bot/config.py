import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
BASE_URL  = "https://tapi.bale.ai/bot"
PDF_DIR   = "pdfs"
