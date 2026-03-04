# ⚽ FM24 Tactical Assistant

Analiza plantillas de Football Manager 2024 con IA y obtén análisis táctico completo, formación ideal, instrucciones de juego y recomendaciones de mercado.

## 🚀 Instalación

### Requisitos previos
- Python 3.10+
- Node.js 18+
- API Key de Anthropic (gratis en [console.anthropic.com](https://console.anthropic.com))

---

### 1. Clonar el repositorio
```bash
git clone https://github.com/esenciamen1-dev/fm24-tactical-assistant.git
cd fm24-tactical-assistant
```

### 2. Configurar el Backend
```bash
cd backend
pip install -r requirements.txt
cp .env.example .env
```
Edita el archivo `.env` y pon tu API Key de Anthropic:
```
ANTHROPIC_API_KEY=sk-ant-TU_CLAVE_AQUI
```

Arranca el backend:
```bash
uvicorn server:app --reload --port 8000
```

### 3. Configurar el Frontend (en otra terminal)
```bash
cd frontend
npm install
npm start
```

La app abrirá en [http://localhost:3000](http://localhost:3000) 🎉

---

## 📁 Estructura del proyecto
```
fm24-tactical-assistant/
├── backend/
│   ├── server.py          ← API con FastAPI + Claude AI
│   ├── requirements.txt   ← Dependencias Python
│   └── .env.example       ← Plantilla de variables de entorno
└── frontend/
    ├── src/
    │   ├── App.js
    │   ├── index.css
    │   ├── pages/
    │   │   ├── Home.jsx
    │   │   ├── AnalysisResult.jsx
    │   │   └── History.jsx
    │   └── components/
    │       ├── Layout.jsx
    │       ├── TacticalPitch.jsx
    │       └── AttributeBadge.jsx
    └── package.json
```

## 🔑 Obtener API Key gratuita
1. Ve a [console.anthropic.com](https://console.anthropic.com)
2. Crea una cuenta gratuita
3. Ve a "API Keys" y crea una nueva
4. Pégala en el archivo `backend/.env`

---

Hecho con ❤️ y Claude AI
