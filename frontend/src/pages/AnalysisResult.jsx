import React, { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import TacticalPitch from '../components/TacticalPitch';

export default function AnalysisResult() {
  const { state } = useLocation();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState('once');
  const [exporting, setExporting] = useState(false);

  if (!state?.analysis) { navigate('/'); return null; }

  const { name, created_at, id, analysis: a, doc_filenames } = state.analysis;

  const handleExportPDF = async () => {
    setExporting(true);
    try {
      const res = await fetch(`/api/export-pdf/${id}`);
      if (!res.ok) {
        const err = await res.json();
        alert('Error: ' + err.detail);
        return;
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = `fm24-${name.slice(0,30)}.pdf`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      alert('Error exportando PDF');
    } finally {
      setExporting(false);
    }
  };

  const tabs = [
    { id: 'once', label: '⚽ ONCE IDEAL' },
    { id: 'instrucciones', label: '🎯 INSTRUCCIONES' },
    { id: 'entrenamiento', label: '🏋️ ENTRENAMIENTOS' },
    { id: 'fichajes', label: '💰 FICHAJES' },
  ];

  return (
    <div className="result-page">
      {/* Header */}
      <div className="result-header">
        <button className="back-btn" onClick={() => navigate('/')}>← Nuevo</button>
        <div className="result-title-block">
          <h2>{name}</h2>
          <span className="result-meta">
            {new Date(created_at).toLocaleString('es-ES')}
            {doc_filenames?.length > 0 && <> · 📄 {doc_filenames.length} doc{doc_filenames.length > 1 ? 's' : ''} tácticos</>}
          </span>
        </div>
        <div className="header-right">
          <div className="overall-badge">
            <span className="overall-num">{a.overall_rating}</span>
            <span className="overall-label">RATING</span>
          </div>
          <button className="pdf-btn" onClick={handleExportPDF} disabled={exporting}>
            {exporting ? '⏳ Generando...' : '⬇ PDF'}
          </button>
        </div>
      </div>

      {/* Summary strip */}
      <div className="summary-strip">
        <div className="strip-item">
          <span className="strip-label">FORMACIÓN</span>
          <span className="strip-val accent">{a.formation}</span>
        </div>
        <div className="strip-item">
          <span className="strip-label">MENTALIDAD</span>
          <span className="strip-val">{a.mentality}</span>
        </div>
        <div className="strip-item">
          <span className="strip-label">EQUIPO</span>
          <span className="strip-val">{a.team_name || '—'}</span>
        </div>
        <div className="strip-item summary-text-item">
          <span className="strip-label">ESTILO</span>
          <span className="strip-val small">{a.style_summary}</span>
        </div>
      </div>

      {/* Tabs */}
      <div className="tabs">
        {tabs.map(t => (
          <button key={t.id} className={`tab-btn ${activeTab === t.id ? 'active' : ''}`} onClick={() => setActiveTab(t.id)}>
            {t.label}
          </button>
        ))}
      </div>

      {/* Tab: Once Ideal */}
      {activeTab === 'once' && (
        <div className="tab-content">
          <div className="once-grid">
            <div className="pitch-side">
              <TacticalPitch formation={a.formation} players={a.starting_eleven} />
            </div>
            <div className="players-side">
              {a.starting_eleven?.map((p, i) => (
                <div key={i} className="player-row">
                  <div className="player-num">{i + 1}</div>
                  <div className="player-rating-badge">{p.rating}</div>
                  <div className="player-main">
                    <div className="player-name">{p.name}</div>
                    <div className="player-role">{p.role} · <span className="duty-tag duty-{p.duty?.toLowerCase()}">{p.duty}</span></div>
                  </div>
                  <div className="player-pos-tag">{p.position}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Instrucciones */}
      {activeTab === 'instrucciones' && (
        <div className="tab-content">
          <div className="instructions-layout">
            {/* Team Instructions */}
            <div className="result-card">
              <div className="card-title">INSTRUCCIONES DE EQUIPO</div>
              <div className="instr-group">
                <div className="instr-section-title">🟢 CON BALÓN</div>
                {a.team_instructions?.in_possession?.map((i, idx) => <div key={idx} className="instr-line">· {i}</div>)}
              </div>
              <div className="instr-group">
                <div className="instr-section-title">🔴 SIN BALÓN</div>
                {a.team_instructions?.out_of_possession?.map((i, idx) => <div key={idx} className="instr-line">· {i}</div>)}
              </div>
              <div className="instr-group">
                <div className="instr-section-title">⚡ TRANSICIONES</div>
                {a.team_instructions?.transitions?.map((i, idx) => <div key={idx} className="instr-line">· {i}</div>)}
              </div>
            </div>

            {/* Player Instructions */}
            <div className="result-card">
              <div className="card-title">INSTRUCCIONES POR JUGADOR</div>
              <div className="player-instrs">
                {a.starting_eleven?.map((p, i) => (
                  <div key={i} className="player-instr-row">
                    <div className="pi-header">
                      <span className="pi-name">{p.name}</span>
                      <span className="pi-role">{p.role} ({p.duty})</span>
                    </div>
                    <div className="pi-tags">
                      {p.key_instructions?.map((instr, j) => <span key={j} className="pi-tag">{instr}</span>)}
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Strengths / Weaknesses */}
          <div className="sw-row">
            <div className="result-card">
              <div className="card-title green">✓ FORTALEZAS</div>
              <ul className="sw-list">{a.strengths?.map((s,i) => <li key={i}>{s}</li>)}</ul>
            </div>
            <div className="result-card">
              <div className="card-title red">✗ DEBILIDADES</div>
              <ul className="sw-list">{a.weaknesses?.map((w,i) => <li key={i}>{w}</li>)}</ul>
            </div>
          </div>

          <div className="result-card notes-card">
            <div className="card-title">📝 NOTAS DEL ANÁLISIS</div>
            <p>{a.analysis_notes}</p>
          </div>
        </div>
      )}

      {/* Tab: Entrenamientos */}
      {activeTab === 'entrenamiento' && (
        <div className="tab-content">
          <div className="result-card">
            <div className="card-title">PLAN SEMANAL DE ENTRENAMIENTOS</div>
            <div className="training-focus">Foco principal: <strong>{a.training_plan?.focus}</strong></div>
            <div className="training-grid">
              {a.training_plan?.sessions?.map((s, i) => (
                <div key={i} className={`training-card intensity-${s.intensity?.toLowerCase()}`}>
                  <div className="training-day">{s.day}</div>
                  <div className="training-type">{s.type}</div>
                  <div className={`training-intensity int-${s.intensity?.toLowerCase()}`}>{s.intensity}</div>
                  <div className="training-desc">{s.focus}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Tab: Fichajes */}
      {activeTab === 'fichajes' && (
        <div className="tab-content">
          <div className="result-card">
            <div className="card-title">RECOMENDACIONES DE FICHAJES</div>
            <div className="signings-list">
              {a.signings?.map((s, i) => (
                <div key={i} className={`signing-card priority-${s.priority?.toLowerCase()}`}>
                  <div className="signing-header">
                    <span className={`priority-badge p-${s.priority?.toLowerCase()}`}>{s.priority}</span>
                    <span className="signing-pos">{s.position}</span>
                    <span className="signing-role">{s.role}</span>
                    <span className="signing-budget">{s.budget_estimate}</span>
                  </div>
                  <div className="signing-reason">{s.reason}</div>
                  <div className="signing-profile">🔍 Perfil: {s.profile}</div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
