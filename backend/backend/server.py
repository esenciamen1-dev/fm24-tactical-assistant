from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
import google.generativeai as genai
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

genai.configure(api_key=os.getenv("GEMINI_API_KEY"))
gemini = genai.GenerativeModel("gemini-1.5-flash")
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


def file_to_gemini_part(filename: str, content: bytes, media_type: str):
    """Convert file to Gemini content part"""
    ext = (filename or "").lower().split(".")[-1]

    # Images
    if media_type and media_type.startswith("image/"):
        return {"mime_type": media_type, "data": base64.standard_b64encode(content).decode()}

    # PDF
    if ext == "pdf" or (media_type or "").startswith("application/pdf"):
        return {"mime_type": "application/pdf", "data": base64.standard_b64encode(content).decode()}

    # ODT
    if ext == "odt":
        return extract_odt(content)

    # CSV
    if ext == "csv":
        return f"[CSV: {filename}]\n{extract_csv(content)}"

    # HTML
    if ext in ("html", "htm"):
        return f"[HTML: {filename}]\n{extract_html(content)}"

    # TXT or anything else
    try:
        return f"[{filename}]\n{content.decode('utf-8', errors='replace')[:8000]}"
    except Exception:
        return f"[Archivo no legible: {filename}]"


PROMPT = """Eres el mejor analista tactico de Football Manager 2024.

Tienes acceso a:
1. La plantilla del equipo
2. Documentos tacticos de referencia del usuario (su filosofia y sistema preferido)

Usa los documentos como GUIA tactica obligatoria. Adapta el analisis a la filosofia del usuario.
Los jugadores con ESTADO=CEDIDO o ESTADO=PRUEBA NO pueden estar en el once inicial.

Responde SOLO con este JSON, sin texto extra ni bloques de codigo:

{
  "team_name": "nombre del equipo",
  "formation": "formacion (ej: 4-3-3)",
  "mentality": "Attack/Positive/Balanced/Cautious/Defensive",
  "style_summary": "descripcion del estilo en 2-3 frases",
  "starting_eleven": [
    {
      "name": "nombre",
      "position": "GK/CB/LB/RB/DM/CM/AM/LW/RW/ST",
      "role": "rol exacto FM24",
      "duty": "Attack/Support/Defend",
      "key_instructions": ["instruccion 1", "instruccion 2"],
      "rating": 80
    }
  ],
  "team_instructions": {
    "in_possession": ["instruccion 1", "instruccion 2", "instruccion 3"],
    "out_of_possession": ["instruccion 1", "instruccion 2"],
    "transitions": ["instruccion 1", "instruccion 2"]
  },
  "training_plan": {
    "focus": "foco principal",
    "sessions": [
      {"day": "Lunes", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripcion"},
      {"day": "Martes", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripcion"},
      {"day": "Miercoles", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripcion"},
      {"day": "Jueves", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripcion"},
      {"day": "Viernes", "type": "tipo", "intensity": "Alta/Media/Baja", "focus": "descripcion"},
      {"day": "Sabado", "type": "Partido/Recuperacion", "intensity": "Baja", "focus": "descripcion"}
    ]
  },
  "signings": [
    {
      "priority": "Alta/Media/Baja",
      "position": "posicion",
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
    return {"status": "FM24 v2 Gemini running"}


@app.post("/api/analyze")
async def analyze(
    squad_file: UploadFile = File(...),
    doc_files: list[UploadFile] = File(default=[]),
    analysis_name: str = Form(default="")
):
    try:
        squad_content = await squad_file.read()
        squad_part = file_to_gemini_part(squad_file.filename, squad_content, squad_file.content_type or "")

        parts = []

        # Add reference docs
        doc_names = []
        for doc in doc_files:
            if doc.filename:
                c = await doc.read()
                part = file_to_gemini_part(doc.filename, c, doc.content_type or "")
                doc_names.append(doc.filename)
                if isinstance(part, str):
                    parts.append(part)
                else:
                    parts.append({"inline_data": part})

        if doc_names:
            parts.insert(0, "DOCUMENTOS TACTICOS DE REFERENCIA DEL USUARIO:")
            parts.append("PLANTILLA DEL EQUIPO A ANALIZAR:")

        # Add squad
        if isinstance(squad_part, str):
            parts.append(squad_part)
        else:
            parts.append({"inline_data": squad_part})

        parts.append(PROMPT)

        response = gemini.generate_content(parts)
        text = response.text.strip()

        # Clean JSON
        if "```" in text:
            text = text.split("```")[1]
            if text.startswith("json"):
                text = text[4:]
        text = text.strip()

        data = json.loads(text)
        record = {
            "id": str(uuid.uuid4()),
            "name": analysis_name or f"Analisis {datetime.now().strftime('%d/%m/%Y %H:%M')}",
            "squad_filename": squad_file.filename,
            "doc_filenames": doc_names,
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
        els.append(Paragraph("FM24 TACTICAL ASSISTANT", ParagraphStyle("T", parent=styles["Title"], fontSize=26, textColor=accent, fontName="Helvetica-Bold", alignment=TA_CENTER)))
        els.append(Paragraph(record["name"], ParagraphStyle("S", parent=styles["Normal"], fontSize=14, textColor=colors.white, alignment=TA_CENTER, fontName="Helvetica-Bold")))
        els.append(Paragraph(datetime.now().strftime('%d/%m/%Y %H:%M'), ParagraphStyle("D", parent=styles["Normal"], fontSize=9, textColor=colors.HexColor("#64748b"), alignment=TA_CENTER)))
        els.append(Spacer(1, 0.4*cm))

        els.append(h("FORMACION Y ESTILO"))
        els.append(b(f"<b>Formacion:</b> {a.get('formation','?')} | <b>Mentalidad:</b> {a.get('mentality','?')} | <b>Rating:</b> {a.get('overall_rating','?')}/100"))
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
        els.append(b("<b>Con balon:</b> " + " · ".join(ti.get("in_possession", []))))
        els.append(b("<b>Sin balon:</b> " + " · ".join(ti.get("out_of_possession", []))))
        els.append(b("<b>Transiciones:</b> " + " · ".join(ti.get("transitions", []))))

        els.append(h("PLAN DE ENTRENAMIENTOS"))
        tp = a.get("training_plan", {})
        els.append(b(f"<b>Foco:</b> {tp.get('focus','')}"))
        tr = [["Dia", "Tipo", "Intensidad", "Descripcion"]]
        for s in tp.get("sessions", []):
            tr.append([s.get("day",""), s.get("type",""), s.get("intensity",""), s.get("focus","")])
        els.append(tbl(tr, [2.2*cm, 3.5*cm, 2.3*cm, 8.6*cm]))

        els.append(h("FICHAJES RECOMENDADOS"))
        for s in a.get("signings", []):
            els.append(b(f"<b>[{s.get('priority','')}] {s.get('position','')} - {s.get('role','')}:</b> {s.get('reason','')} | {s.get('profile','')} | {s.get('budget_estimate','')}"))

        els.append(h("FORTALEZAS Y DEBILIDADES"))
        st = a.get("strengths", [])
        wk = a.get("weaknesses", [])
        sw = [["FORTALEZAS", "DEBILIDADES"]]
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

        els.append(h("NOTAS DEL ANALISIS"))
        els.append(b(a.get("analysis_notes", "")))

        doc.build(els)
        tmp.close()
        return FileResponse(tmp.name, media_type="application/pdf", filename=f"fm24-{record['name'][:30]}.pdf")
    except ImportError:
        raise HTTPException(status_code=500, detail="Ejecuta: py -3.11 -m pip install reportlab")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
