from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from analyzer.ingest import ingest_from_github, ingest_from_zip
from analyzer.parser import parse_file
from analyzer.graph import build_graph, analyze_graph, export_graph
from analyzer.cluster import detect_modules, module_map, module_summary
from analyzer.risk import compute_risk
from analyzer.impact import compute_blast_radius
from analyzer.summarize import generate_summary
from analyzer.ai import explain_file
import shutil
import os
parsed_files_global = []
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
class GithubRequest(BaseModel):
    url: str

@app.get("/")
def home():
    return {"status": "Codebase Time Machine running"}

@app.post("/analyze/github")
def analyze_github(req: GithubRequest):
    files = ingest_from_github(req.url)

    parsed = []
    for f in files:
        p = parse_file(f)
        if p:
            parsed.append(p)

    G = build_graph(parsed)
    insights = analyze_graph(G)

    global parsed_files_global
    parsed_files_global = parsed

    modules = detect_modules(G)
    module_info = module_summary(modules, G)

    # IMPORTANT: build module map BEFORE using it
    file_modules = module_map(module_info)

    risk = compute_risk(G, parsed)
    blast = compute_blast_radius(G)

    summary = generate_summary(insights, module_info, risk, blast)

    graph_data = {
        "nodes": [],
        "edges": []
    }

    for node in G.nodes():
        graph_data["nodes"].append({
            "id": node,
            "module": file_modules.get(node, 0)
        })

    for u, v in G.edges():
        graph_data["edges"].append({
            "source": u,
            "target": v
        })

    return {
        "total_files": len(files),
        "parsed_files": len(parsed),
        "architecture": insights,
        "modules": module_info,
        "risk_hotspots": risk,
        "blast_radius": blast,
        "summary": summary,
        "sample": parsed[:5],
        "graph": graph_data
    }

@app.post("/file-detail")
def file_detail(data: dict):
    path = data.get("path")

    for f in parsed_files_global:  # store parsed files globally after analyze
        if f["path"].replace("\\", "/") == path:
            return f

    return {"error": "File not found"}

@app.post("/ai-explain")
def ai_explain(data: dict):
    path = data.get("path")

    for f in parsed_files_global:
        if f["path"].replace("\\", "/") == path:
            explanation = explain_file(f)
            return {"explanation": explanation}

    return {"error": "File not found"}

@app.post("/analyze/zip")
def analyze_zip(file: UploadFile = File(...)):
    os.makedirs("uploads", exist_ok=True)
    path = f"uploads/{file.filename}"

    with open(path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    files = ingest_from_zip(path)

    return {
        "total_files": len(files),
        "sample": files[:5]
    }