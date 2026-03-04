from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
import anthropic
import base64
import json
import os
import uuid
import csv
import io
import re
import tempfile
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

app = FastAPI(title="FM24 Tactical Assistant API v2")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
analyses_db = []


def extract_odt(content: bytes) -> str:
    try:
        import zipfile
        with zipfile.ZipFile(io.BytesIO(content)) as z:
            with z.open("content.xml") as f:
                xml = f.read().decode("utf-8")
        text = re.sub(r'<[^>]+>', ' ', xml)
        return re.sub(r'\s+', ' ', text).strip()[:8000]
    except Exception:
        return ""


def extract_csv(content: bytes) -> str:
    try:
        text = content.decode("utf-8", errors="replace")
        rows = [" | ".join(row) for row in csv.reader(io.StringIO(text))]
        return "\n".join(rows[:300])
    except Exception:
        return content.decode("utf-8", errors="replace")[:8000]


def extract_html(content: bytes) -> str:
    try:
        text = content.decode("utf-8", errors="replace")
        text = re.sub(r'<style[^>]*>.*?</style>', '', text, flags=re.DOTALL)
        text = re.sub(r'<script[^>]*>.*?</script>', '', text, flags=re.DOTALL)
        text = re.sub(r'<[^>]+>', ' ', text)
        return re.sub(r'\s+', ' ', text).strip()[:8000]
    except Exception:
        return ""


def file_to_block(filename: str, content: bytes, media_type: str):
    ext = (filename or "").lower().split(".")[-1]
    if media_type and media_type.startswith("image/"):
        return {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": base64.standard_b64encode(content).decode()}}
    if ext == "pdf" or (media_type or "").startswith("application/pdf"):
        return {"type": "document", "source": {"type": "base64", "media_type": "application/pdf", "data": base64.standard_b64encode(content).decode()}}
    if ext == "odt":
        return {"type": "text", "text": f"[ODT: {filename}]\n{extract_odt(content)}"}
    if ext == "csv":
        return {"type": "text", "text": f"[CSV: {filename}]\n{extract_csv(content)}"}
    if ext in ("html", "htm"):
        return {"type": "text", "text": f"[HTML: {filename}]\n{extract_html(content)}"}
    try:
        return {"type": "text", "text": f"[{filename}]\n{content.decode('utf-8', errors='replace')[:8000]}"}
    except Exception:
        return {"type": "text", "text": f"[Archivo no legible: {filename}]"}


PROMPT = """Eres el mejor analista táctico de Football Manager 2024.

Tienes acceso a:
1. La plantilla del equipo
2. Documentos tácticos de referencia del usuario (su filosofía y sistema preferido)

Usa los documentos como GUÍA táctica obligatoria. Adapta el análisis a la filosofía del usuario.

Responde SOLO con este JSON, sin texto extra:

{
  "team_name": "nombre del equipo",
  "formation": "formación (ej: 4-3-3)",
  "mentality": "Attack/Positive/Balanced/Cautious/Defensive",
  "style_summary": "descripción del estilo en 2-3 frases",
  "starting_eleven": [
    {
      "name": "nombre",
      "position": "GK/CB/LB/RB/DM/CM/AM/LW/RW/ST",
      "role": "rol exacto FM24",
      "duty": "Attack/Support/Defend",
      "key_instructions": ["instrucción 1", "instrucción 2"],
      "rating": 80
    }
  ],
  "team_instructions": {
    "in_possession": ["instrucción 1", "instrucción 2", "instrucción 3"],
    "out_of_possession": ["instrucción 1", "instrucción 2"],
    "transitions": ["instrucción 1", "instrucción 2"]
  },
  "training_plan": {
    "focus": "foco principal",
    "sessions": [
      {"day": "Lunes", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripción"},
      {"day": "Martes", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripción"},
      {"day": "Miércoles", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripción"},
      {"day": "Jueves", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripción"},
      {"day": "Viernes", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripción"},
      {"day": "Sábado", "type": "Partido/Recuperación", "intensity": "Baja", "focus": "descripción"}
    ]
  },
  "signings": [
    {
      "priority": "Alta/Media/Baja",
      "position": "posición",
      "role": "rol FM24",
      "reason": "motivo",
      "profile": "perfil buscado",
      "budget_estimate": "X M€"
    }
  ],
  "strengths": ["fortaleza 1", "fortaleza 2", "fortaleza 3"],
  "weaknesses": ["debilidad 1", "debilidad 2", "debilidad 3"],
  "overall_rating": 75,
  "analysis_notes": "notas adicionales en 3-4 frases"
}"""


@app.get("/")
def root():
    return {"status": "FM24 v2 running"}


@app.post("/api/analyze")
async def analyze(
    squad_file: UploadFile = File(...),
    doc_files: list[UploadFile] = File(default=[]),
    analysis_name: str = Form(default="")
):
    try:
        squad_content = await squad_file.read()
        squad_block = file_to_block(squad_file.filename, squad_content, squad_file.content_type or "")

        msg_content = []
        doc_blocks = []
        for doc in doc_files:
            if doc.filename:
                c = await doc.read()
                doc_blocks.append(file_to_block(doc.filename, c, doc.content_type or ""))

        if doc_blocks:
            msg_content.append({"type": "text", "text": "DOCUMENTOS TÁCTICOS DE REFERENCIA:"})
            msg_content.extend(doc_blocks)
            msg_content.append({"type": "text", "text": "PLANTILLA DEL EQUIPO:"})

        msg_content.append(squad_block)
        msg_content.append({"type": "text", "text": PROMPT})

        response = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=4000,
            messages=[{"role": "user", "content": msg_content}]
        )

        text = response.content[0].text.strip()
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()

        data = json.loads(text)
        record = {
            "id": str(uuid.uuid4()),
            "name": analysis_name or f"Análisis {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            "squad_filename": squad_file.filename,
            "doc_filenames": [d.filename for d in doc_files if d.filename],
            "created_at": datetime.now().isoformat(),
            "analysis": data
        }
        analyses_db.append(record)
        return JSONResponse(content={"success": True, "data": record})

    except json.JSONDecodeError as e:
        raise HTTPException(status_code=500, detail=f"Error JSON: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/history")
def get_history():
    return JSONResponse(content={"success": True, "data": list(reversed(analyses_db))})


@app.delete("/api/history/{aid}")
def delete_analysis(aid: str):
    global analyses_db
    analyses_db = [a for a in analyses_db if a["id"] != aid]
    return JSONResponse(content={"success": True})


@app.get("/api/export-pdf/{aid}")
def export_pdf(aid: str):
    record = next((a for a in analyses_db if a["id"] == aid), None)
    if not record:
        raise HTTPException(status_code=404, detail="No encontrado")
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
        from reportlab.lib.units import cm
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
        from reportlab.lib.enums import TA_CENTER

        a = record["analysis"]
        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
        doc = SimpleDocTemplate(tmp.name, pagesize=A4, rightMargin=2*cm, leftMargin=2*cm, topMargin=2*cm, bottomMargin=2*cm)
        styles = getSampleStyleSheet()
        accent = colors.HexColor("#00d4ff")

        def h(text): return Paragraph(text, ParagraphStyle("h", parent=styles["Heading2"], fontSize=13, textColor=accent, spaceBefore=14, spaceAfter=6, fontName="Helvetica-Bold"))
        def b(text): return Paragraph(text, ParagraphStyle("b", parent=styles["Normal"], fontSize=10, textColor=colors.HexColor("#e2e8f0"), spaceAfter=4))
        def tbl(data, widths): 
            t = Table(data, colWidths=widths)
            t.setStyle(TableStyle([
                ("BACKGROUND", (0,0), (-1,0), colors.HexColor("#1a2030")),
                ("TEXTCOLOR", (0,0), (-1,0), accent),
                ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
                ("FONTSIZE", (0,0), (-1,-1), 9),
                ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.HexColor("#111722"), colors.HexColor("#0a0e14")]),
                ("TEXTCOLOR", (0,1), (-1,-1), colors.HexColor("#e2e8f0")),
                ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#2a3548")),
                ("PADDING", (0,0), (-1,-1), 5),
            ]))
            return t

        els = []
        els.append(Paragraph("⚽ FM24 TACTICAL ASSISTANT", ParagraphStyle("T", parent=styles["Title"], fontSize=26, textColor=accent, fontName="Helvetica-Bold", alignment=TA_CENTER)))
        els.append(Paragraph(record["name"], ParagraphStyle("S", parent=styles["Normal"], fontSize=14, textColor=colors.white, alignment=TA_CENTER, fontName="Helvetica-Bold")))
        els.append(Paragraph(datetime.now().strftime('%d/%m/%Y %H:%M'), ParagraphStyle("D", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#64748b"), alignment=TA_CENTER)))
        els.append(Spacer(1, 0.4*cm))

        els.append(h("FORMACIÓN Y ESTILO"))
        els.append(b(f"<b>Formación:</b> {a.get('formation','?')} | <b>Mentalidad:</b> {a.get('mentality','?')} | <b>Rating:</b> {a.get('overall_rating','?')}/100"))
        els.append(b(a.get("style_summary", "")))

        els.append(h("ONCE IDEAL"))
        xi = [["#", "Jugador", "Pos", "Rol FM24", "Duty", "Rating"]]
        for i, p in enumerate(a.get("starting_eleven", []), 1):
            xi.append([str(i), p.get("name",""), p.get("position",""), p.get("role",""), p.get("duty",""), str(p.get("rating",""))])
        els.append(tbl(xi, [0.7*cm, 4.3*cm, 1.8*cm, 5*cm, 2.2*cm, 1.6*cm]))

        els.append(h("INSTRUCCIONES POR JUGADOR"))
        for p in a.get("starting_eleven", []):
            els.append(b(f"<b>{p.get('name','')} ({p.get('role','')}):</b> {', '.join(p.get('key_instructions', []))}"))

        els.append(h("INSTRUCCIONES DE EQUIPO"))
        ti = a.get("team_instructions", {})
        els.append(b("<b>Con balón:</b> " + " · ".join(ti.get("in_possession", []))))
        els.append(b("<b>Sin balón:</b> " + " · ".join(ti.get("out_of_possession", []))))
        els.append(b("<b>Transiciones:</b> " + " · ".join(ti.get("transitions", []))))

        els.append(h("PLAN DE ENTRENAMIENTOS"))
        tp = a.get("training_plan", {})
        els.append(b(f"<b>Foco:</b> {tp.get('focus','')}"))
        tr = [["Día", "Tipo", "Intensidad", "Descripción"]]
        for s in tp.get("sessions", []):
            tr.append([s.get("day",""), s.get("type",""), s.get("intensity",""), s.get("focus","")])
        els.append(tbl(tr, [2.2*cm, 3.5*cm, 2.3*cm, 8.6*cm]))

        els.append(h("FICHAJES RECOMENDADOS"))
        for s in a.get("signings", []):
            els.append(b(f"<b>[{s.get('priority','')}] {s.get('position','')} — {s.get('role','')}:</b> {s.get('reason','')} | {s.get('profile','')} | {s.get('budget_estimate','')}"))

        els.append(h("FORTALEZAS Y DEBILIDADES"))
        st = a.get("strengths", [])
        wk = a.get("weaknesses", [])
        sw = [["✓ FORTALEZAS", "✗ DEBILIDADES"]]
        for i in range(max(len(st), len(wk))):
            sw.append([st[i] if i < len(st) else "", wk[i] if i < len(wk) else ""])
        sw_t = Table(sw, colWidths=[8.3*cm, 8.3*cm])
        sw_t.setStyle(TableStyle([
            ("BACKGROUND", (0,0), (0,0), colors.HexColor("#166534")),
            ("BACKGROUND", (1,0), (1,0), colors.HexColor("#7f1d1d")),
            ("TEXTCOLOR", (0,0), (-1,0), colors.white),
            ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
            ("FONTSIZE", (0,0), (-1,-1), 9),
            ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.HexColor("#111722"), colors.HexColor("#0a0e14")]),
            ("TEXTCOLOR", (0,1), (-1,-1), colors.HexColor("#e2e8f0")),
            ("GRID", (0,0), (-1,-1), 0.3, colors.HexColor("#2a3548")),
            ("PADDING", (0,0), (-1,-1), 6),
        ]))
        els.append(sw_t)

        els.append(h("NOTAS DEL ANÁLISIS"))
        els.append(b(a.get("analysis_notes", "")))

        doc.build(els)
        tmp.close()
        return FileResponse(tmp.name, media_type="application/pdf", filename=f"fm24-{record['name'][:30]}.pdf")
    except ImportError:
        raise HTTPException(status_code=500, detail="Ejecuta: py -3.11 -m pip install reportlab")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
