import React from 'react';
import { Link, useLocation } from 'react-router-dom';

interface MainLayoutProps {
  children: React.ReactNode;
}

export const MainLayout: React.FC<MainLayoutProps> = ({ children }) => {
  const location = useLocation();

  const isActive = (path: string) => (location.pathname === path ? 'active' : '');

  return (
    <div>
      <header>
        <div className="header-container">
          <div className="header-title">
            <h1>SmartMaterial Search</h1>
            <p>Plataforma Inteligente de Búsqueda Semántica de Materiales Técnicos • NLP v2.0</p>
          </div>
          <nav className="nav-links">
            <Link to="/" className={isActive('/')}>Inicio</Link>
            <Link to="/catalogo" className={isActive('/catalogo') || location.pathname.includes('/material') ? 'active' : ''}>Catálogo</Link>
            <Link to="/bom" className={isActive('/bom')}>Carga Masiva (BOM)</Link>
          </nav>
        </div>
      </header>

      <main>{children}</main>

      <footer>
        &copy; {new Date().getFullYear()} SmartMaterial Search. Sistema Integrado de Estandarización de Datos Industriales.
      </footer>
    </div>
  );
};