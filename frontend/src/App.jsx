import { useState, useEffect } from 'react';
import Home from './pages/Home';
import SessionList from './pages/SessionList';
import ChatInterface from './pages/ChatInterface';
import ConfigView from './pages/ConfigView';
import './styles.css';

export default function App() {
  const [currentPage, setCurrentPage] = useState('home');
  const [selectedSession, setSelectedSession] = useState(null);

  const navigate = (page, session = null) => {
    setCurrentPage(page);
    if (session) setSelectedSession(session);
  };

  return (
    <div className="app">
      <nav className="navbar">
        <div className="nav-brand" onClick={() => navigate('home')}>
          <span className="nav-icon">🧠</span>
          <span>Web RAG Assistant</span>
        </div>
        <div className="nav-links">
          <button
            className={currentPage === 'home' ? 'active' : ''}
            onClick={() => navigate('home')}
          >
            Home
          </button>
          <button
            className={currentPage === 'sessions' ? 'active' : ''}
            onClick={() => navigate('sessions')}
          >
            Sessions
          </button>
          <button
            className={currentPage === 'config' ? 'active' : ''}
            onClick={() => navigate('config')}
          >
            Config
          </button>
        </div>
      </nav>

      <main className="main-content">
        {currentPage === 'home' && <Home onNavigate={navigate} />}
        {currentPage === 'sessions' && (
          <SessionList onNavigate={navigate} />
        )}
        {currentPage === 'chat' && selectedSession && (
          <ChatInterface
            session={selectedSession}
            onNavigate={navigate}
          />
        )}
        {currentPage === 'config' && <ConfigView />}
      </main>
    </div>
  );
}
