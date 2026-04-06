from fastapi import FastAPI, UploadFile, File, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import shutil
import os

from agent import create_agent

app = FastAPI()

# Templates
templates = Jinja2Templates(directory="templates")

# Folders
UPLOAD_FOLDER = "data"
GRAPH_FOLDER = "graph"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(GRAPH_FOLDER, exist_ok=True)

app.mount("/graph", StaticFiles(directory=GRAPH_FOLDER), name="graph")

agent = None
last_uploaded_file = None   #important

# ---------------- HOME ----------------
@app.get("/", response_class=HTMLResponse)
def home(request: Request):
    return templates.TemplateResponse("index.html", {
        "request": request,
        "filename": last_uploaded_file
    })


# ---------------- UPLOAD ----------------
@app.post("/upload", response_class=HTMLResponse)
async def upload(request: Request, file: UploadFile = File(...)):
    global agent, last_uploaded_file

    if not file.filename.endswith(".csv"):
        return templates.TemplateResponse("index.html", {
            "request": request,
            "msg": "❌ Only CSV file allowed",
            "filename": last_uploaded_file
        })

    file_path = os.path.join(UPLOAD_FOLDER, file.filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    agent = create_agent(file_path)
    last_uploaded_file = file.filename   # 👈 SAVE

    return templates.TemplateResponse("index.html", {
        "request": request,
        "msg": f"✅ {file.filename} uploaded successfully!",
        "filename": last_uploaded_file
    })


# ---------------- ASK ----------------
@app.get("/ask", response_class=HTMLResponse)
def ask(request: Request, q: str):
    global agent, last_uploaded_file

    if agent is None:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "result": "⚠️ Upload CSV first!",
            "filename": last_uploaded_file
        })

    try:
        result = agent(q)

        image_path = None

        if isinstance(result, str) and result.startswith("graph/"):
            image_path = result
            result = "📊 Graph generated!"

        return templates.TemplateResponse("index.html", {
            "request": request,
            "result": result,
            "image": image_path,
            "filename": last_uploaded_file
        })

    except Exception as e:
        return templates.TemplateResponse("index.html", {
            "request": request,
            "result": str(e),
            "filename": last_uploaded_file
        })