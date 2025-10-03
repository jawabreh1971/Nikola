import os
from dotenv import load_dotenv
import uvicorn

# Load .env if present (works on Windows/Mac/Linux)
load_dotenv()

port = int(os.getenv("APP_PORT", "8000"))
uvicorn.run("app:app", host="0.0.0.0", port=port, reload=False)
