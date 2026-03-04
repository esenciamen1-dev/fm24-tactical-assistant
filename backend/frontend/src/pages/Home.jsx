import React, { useState, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

const ALLOWED_SQUAD = ['image/png','image/jpeg','image/jpg','image/webp','application/pdf','text/csv','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'];
const ALLOWED_DOCS = [...ALLOWED_SQUAD, 'text/html', 'application/vnd.oasis.opendocument.text'];

export default function Home() {
  const [squadFile, setSquadFile] = useState(null);
  const [docFiles, setDocFiles] = useState([]);
  const [name, setName] = useState('');
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');
  const [dragSquad, setDragSquad] = useState(false);
  const [dragDoc, setDragDoc] = useState(false);
  const squadRef = useRef();
  const docRef = useRef();
  const navigate = useNavigate();

  const isAllowed = (file, types) => types.some(t => file.type.includes(t.split('/')[1])) ||
    file.name.match(/\.(png|jpg|jpeg|webp|pdf|csv|xlsx|odt|html|htm)$/i);

  const handleSquad = (f) => {
    if (!f) return;
    if (!isAllowed(f, ALLOWED_SQUAD)) { setError('Formato no válido para plantilla.'); return; }
    setSquadFile(f); setError('');
  };

  const handleDocs = (files) => {
    const valid = Array.from(files).filter(f => isAllowed(f, ALLOWED_DOCS));
    setDocFiles(prev => {
      const names = prev.map(f => f.name);
      return [...prev, ...valid.filter(f => !names.includes(f.name))];
    });
  };

  const removeDoc = (i) => setDocFiles(prev => prev.filter((_, idx) => idx !== i));

  const handleSubmit = async () => {
    if (!squadFile) { setError('Selecciona la plantilla primero.'); return; }
    setLoading(true); setError('');
    const form = new FormData();
    form.append('squad_file', squadFile);
    docFiles.forEach(f => form.append('doc_files', f));
    form.append('analysis_name', name);
    try {
      const res = await axios.post('/api/analyze', form, { headers: { 'Content-Type': 'multipart/form-data' } });
      navigate(`/result/${res.data.data.id}`, { state: { analysis: res.data.data } });
    } catch (e) {
      setError(e.response?.data?.detail || 'Error al analizar. Verifica tu API Key.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="home-page">
      <div className="hero-section">
        <div className="hero-badge">FOOTBALL MANAGER 2024</div>
        <h1 className="hero-title">ASISTENTE<br/><span>TÁCTICO</span></h1>
        <p className="hero-sub">Sube tu plantilla y tus documentos tácticos.<br/>La IA analizará y te devolverá el once ideal, roles, instrucciones, entrenamientos y fichajes.</p>
      </div>

      <div className="upload-section">
        {/* Squad File */}
        <div className="upload-card">
          <div className="upload-label">1. PLANTILLA DEL EQUIPO <span className="required">*</span></div>
          <div
            className={`drop-zone ${dragSquad ? 'dragging' : ''} ${squadFile ? 'has-file' : ''}`}
            onDragOver={e => { e.preventDefault(); setDragSquad(true); }}
            onDragLeave={() => setDragSquad(false)}
            onDrop={e => { e.preventDefault(); setDragSquad(false); handleSquad(e.dataTransfer.files[0]); }}
            onClick={() => squadRef.current.click()}
          >
            <input ref={squadRef} type="file" accept=".png,.jpg,.jpeg,.webp,.pdf,.csv,.xlsx" hidden onChange={e => handleSquad(e.target.files[0])} />
            {squadFile ? (
              <div className="file-selected">
                <span className="file-icon">✅</span>
                <span className="file-name">{squadFile.name}</span>
                <button className="remove-file" onClick={e => { e.stopPropagation(); setSquadFile(null); }}>✕</button>
              </div>
            ) : (
              <>
                <div className="drop-icon">👥</div>
                <p className="drop-text">Arrastra la plantilla aquí</p>
                <p className="drop-sub">Captura de pantalla, PDF o exportación CSV de FM24</p>
                <div className="format-pills">
                  {['PNG','JPG','PDF','CSV','XLSX'].map(f => <span key={f} className="pill">{f}</span>)}
                </div>
              </>
            )}
          </div>
        </div>

        {/* Tactical Docs */}
        <div className="upload-card">
          <div className="upload-label">2. DOCUMENTOS TÁCTICOS <span className="optional">(opcional pero recomendado)</span></div>
          <div
            className={`drop-zone doc-zone ${dragDoc ? 'dragging' : ''}`}
            onDragOver={e => { e.preventDefault(); setDragDoc(true); }}
            onDragLeave={() => setDragDoc(false)}
            onDrop={e => { e.preventDefault(); setDragDoc(false); handleDocs(e.dataTransfer.files); }}
            onClick={() => docRef.current.click()}
          >
            <input ref={docRef} type="file" accept=".png,.jpg,.jpeg,.webp,.pdf,.csv,.xlsx,.odt,.html,.htm" multiple hidden onChange={e => handleDocs(e.target.files)} />
            <div className="drop-icon">📄</div>
            <p className="drop-text">Tu filosofía, sistemas preferidos, guías tácticas</p>
            <p className="drop-sub">Puedes subir varios archivos a la vez</p>
            <div className="format-pills">
              {['PDF','ODT','HTML','CSV'].map(f => <span key={f} className="pill">{f}</span>)}
            </div>
          </div>
          {docFiles.length > 0 && (
            <div className="doc-list">
              {docFiles.map((f, i) => (
                <div key={i} className="doc-item">
                  <span className="doc-icon">📎</span>
                  <span className="doc-name">{f.name}</span>
                  <button onClick={() => removeDoc(i)} className="remove-file">✕</button>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Name */}
        <div className="upload-card">
          <div className="name-field">
            <label>3. NOMBRE DEL ANÁLISIS (OPCIONAL)</label>
            <input type="text" value={name} onChange={e => setName(e.target.value)}
              placeholder="Ej: Temporada 2024/25 – Pretemporada" />
          </div>
        </div>

        {error && <div className="error-msg">⚠️ {error}</div>}

        <button className="analyze-btn" onClick={handleSubmit} disabled={loading || !squadFile}>
          {loading ? (
            <><span className="spinner" /> ANALIZANDO CON IA... ESPERA UN MOMENTO</>
          ) : (
            '⚡ ANALIZAR PLANTILLA →'
          )}
        </button>
      </div>
    </div>
  );
}
