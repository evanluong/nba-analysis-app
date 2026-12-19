"""Dev entrypoint: starts Uvicorn on the port configured in .env."""
import uvicorn

from app.config import settings

if __name__ == "__main__":
    uvicorn.run("app.main:app", host="127.0.0.1", port=settings.backend_port, reload=True)
