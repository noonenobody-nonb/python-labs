from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from labs.lab03.config import HTML_PATH, STATIC_DIR
from labs.lab03.routers.categories import router as categories_router
from labs.lab03.routers.records import router as records_router
from shared.student import GROUP_NAME, STUDENT_NAME, VARIANT_NUMBER

app = FastAPI(
    title="Облік подій поштової безпеки",
    description="API для лабораторної роботи №3 (Варіант 6)",
    version="1.0.0",
)
app.include_router(records_router)
app.include_router(categories_router)
if STATIC_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


@app.get("/ping")
def ping():
    return {"status": "ok"}


@app.get("/student")
def student():
    return {
        "name": f"{STUDENT_NAME}",
        "group": f"{GROUP_NAME}",
        "variant": f"{VARIANT_NUMBER}",
    }


@app.get("/", include_in_schema=False)
async def serve_index():
    if not HTML_PATH.is_file():
        raise HTTPException(status_code=404, detail="Головна сторінка недоступна")
    return FileResponse(HTML_PATH)
