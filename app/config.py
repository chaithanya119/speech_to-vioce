import os
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv(
    "DATABASE_URL", "postgresql+psycopg2://postgres:postgres@localhost:5432/speech_db"
)

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgres://"):]
elif DATABASE_URL.startswith("postgresql://"):
    DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len("postgresql://"):]

WHISPER_MODEL = os.getenv("WHISPER_MODEL", "small")
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
PRELOAD_MODEL = os.getenv("PRELOAD_MODEL", "true").lower() == "true"

# Hint that nudges Whisper toward Hindi+English code-mixed output
INITIAL_PROMPT = os.getenv(
    "WHISPER_INITIAL_PROMPT",
    "Hello, aap kaise hain? Main theek hoon. आज मौसम बहुत अच्छा है, let's start the meeting.",
)

SAMPLE_RATE = 16000
SILENCE_RMS = float(os.getenv("SILENCE_RMS", "0.012"))
SILENCE_SECONDS = float(os.getenv("SILENCE_SECONDS", "0.9"))
PARTIAL_EVERY_SECONDS = float(os.getenv("PARTIAL_EVERY_SECONDS", "1.5"))
MAX_UTTERANCE_SECONDS = float(os.getenv("MAX_UTTERANCE_SECONDS", "25"))
