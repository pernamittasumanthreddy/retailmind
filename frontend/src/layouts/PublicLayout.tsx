import React, { useState } from 'react';
import { Link, NavLink, Outlet } from 'react-router-dom';
import { Menu, X, Sprout } from 'lucide-react';
import { Button } from '../components/ui/Primitives';
import { useAuth } from '../contexts/AuthContext';

export function PublicLayout() {
  const { user } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);

  const navLinkClass = ({ isActive }: { isActive: boolean }) =>
    `text-sm font-medium transition-colors ${
      isActive ? 'text-forest-700' : 'text-charcoal-800 hover:text-forest-700'
    }`;

  return (
    <div className="flex min-h-screen flex-col bg-sand-50 text-charcoal-900">
      <header className="sticky top-0 z-40 border-b border-sand-200 bg-sand-50/95 backdrop-blur-sm">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3.5 sm:px-6 lg:px-8">
          <Link to="/" className="flex items-center gap-2.5">
            <span className="flex h-9 w-9 items-center justify-center rounded-md bg-forest-700 text-white">
              <Sprout className="h-5 w-5" />
            </span>
            <div>
              <span className="font-display text-lg font-bold tracking-tight text-charcoal-900">RetailMind</span>
              <span className="hidden text-[11px] uppercase tracking-widest text-charcoal-700 sm:block">
                Demand &amp; Profit Intelligence
              </span>
            </div>
          </Link>

          <nav className="hidden items-center gap-7 md:flex">
            <NavLink to="/" end className={navLinkClass}>
              Home
            </NavLink>
            <NavLink to="/features" className={navLinkClass}>
              Platform
            </NavLink>
            <NavLink to="/about" className={navLinkClass}>
              About
            </NavLink>
          </nav>

          <div className="hidden items-center gap-3 md:flex">
            {user ? (
              <Link to="/app">
                <Button variant="primary">Open Workspace</Button>
              </Link>
            ) : (
              <>
                <Link to="/login">
                  <Button variant="ghost">Sign In</Button>
                </Link>
                <Link to="/register">
                  <Button variant="primary">Get Started</Button>
                </Link>
              </>
            )}
          </div>

          <button
            onClick={() => setMobileOpen(!mobileOpen)}
            className="rounded-md p-2 text-charcoal-800 hover:bg-sand-100 md:hidden"
            aria-label="Toggle navigation menu"
          >
            {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </button>
        </div>

        {mobileOpen && (
          <div className="border-t border-sand-200 bg-white px-4 py-4 md:hidden">
            <div className="flex flex-col gap-3">
              <Link to="/" onClick={() => setMobileOpen(false)} className="text-sm font-medium">
                Home
              </Link>
              <Link to="/features" onClick={() => setMobileOpen(false)} className="text-sm font-medium">
                Platform
              </Link>
              <Link to="/about" onClick={() => setMobileOpen(false)} className="text-sm font-medium">
                About
              </Link>
              <div className="mt-2 flex gap-2 border-t border-sand-200 pt-3">
                <Link to="/login" onClick={() => setMobileOpen(false)} className="flex-1">
                  <Button variant="secondary" className="w-full">
                    Sign In
                  </Button>
                </Link>
                <Link to="/register" onClick={() => setMobileOpen(false)} className="flex-1">
                  <Button variant="primary" className="w-full">
                    Get Started
                  </Button>
                </Link>
              </div>
            </div>
          </div>
        )}
      </header>

      <main className="flex-1">
        <Outlet />
      </main>

      <footer className="border-t border-sand-200 bg-forest-900 text-sand-100">
        <div className="mx-auto grid max-w-7xl gap-10 px-4 py-12 sm:px-6 md:grid-cols-4 lg:px-8">
          <div className="md:col-span-2">
            <div className="flex items-center gap-2.5">
              <span className="flex h-8 w-8 items-center justify-center rounded-md bg-terracotta-600 text-white">
                <Sprout className="h-4 w-4" />
              </span>
              <span className="font-display text-lg font-bold text-white">RetailMind</span>
            </div>
            <p className="mt-3 max-w-md text-sm leading-relaxed text-sand-200/80">
              Self-hosted retail intelligence built for independent grocers, specialty markets, and multi-store
              operators. Local Scikit-learn forecasting, gross profit analytics, and disciplined stock replenishment.
            </p>
          </div>
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-sand-300">Platform</h4>
            <ul className="mt-3 space-y-2 text-sm text-sand-200/90">
              <li>
                <Link to="/features" className="hover:text-white">
                  Capabilities &amp; ML Pipeline
                </Link>
              </li>
              <li>
                <Link to="/about" className="hover:text-white">
                  Architecture &amp; Principles
                </Link>
              </li>
              <li>
                <Link to="/login?demo=1" className="hover:text-white">
                  Interactive Demo Access
                </Link>
              </li>
              <li>
                <Link to="/register" className="hover:text-white">
                  Create Store Account
                </Link>
              </li>
            </ul>
          </div>
          <div>
            <h4 className="text-xs font-semibold uppercase tracking-wider text-sand-300">Operations Desk</h4>
            <ul className="mt-3 space-y-2 text-sm text-sand-200/90">
              <li>support@retailmind.local</li>
              <li>418 Mercer Street, Suite 200</li>
              <li>Portland, OR 97204</li>
              <li className="text-xs text-sand-300">100% Local &amp; Offline-Capable</li>
            </ul>
          </div>
        </div>
        <div className="border-t border-forest-800 px-4 py-4 text-center text-xs text-sand-300">
          RetailMind Retail Intelligence Platform &bull; Local Machine Learning &amp; Inventory Control
        </div>
      </footer>
    </div>
  );
}
