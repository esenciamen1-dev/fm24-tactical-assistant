import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';

export default function History() {
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    axios.get('/api/history').then(r => {
      setHistory(r.data.data);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const handleDelete = async (id, e) => {
    e.stopPropagation();
    await axios.delete(`/api/history/${id}`);
    setHistory(h => h.filter(x => x.id !== id));
  };

  if (loading) return <div className="loading-screen">Cargando historial...</div>;

  return (
    <div className="history-page">
      <h2 className="history-title">HISTORIAL DE ANÁLISIS</h2>
      {history.length === 0 ? (
        <div className="empty-history">
          <div className="empty-icon">📋</div>
          <p>No hay análisis guardados todavía.</p>
          <button onClick={() => navigate('/')}>Hacer primer análisis</button>
        </div>
      ) : (
        <div className="history-list">
          {history.map(item => (
            <div key={item.id} className="history-item" onClick={() => navigate(`/result/${item.id}`, { state: { analysis: item } })}>
              <div className="history-rating">{item.analysis?.overall_rating || '?'}</div>
              <div className="history-info">
                <div className="history-name">{item.name}</div>
                <div className="history-meta">{item.filename} · {new Date(item.created_at).toLocaleString('es-ES')}</div>
                <div className="history-formation">{item.analysis?.formation} · {item.analysis?.style}</div>
              </div>
              <button className="delete-btn" onClick={e => handleDelete(item.id, e)}>🗑</button>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
