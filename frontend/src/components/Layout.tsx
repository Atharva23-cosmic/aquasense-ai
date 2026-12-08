import React, { useState } from 'react';
import { NavLink } from 'react-router-dom';
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Cpu,
  Droplets,
  FlaskConical,
  History,
  MapPin,
  Menu,
  X,
} from 'lucide-react';

const NAV_ITEMS = [
  { to: '/', label: 'Overview Dashboard', icon: Activity },
  { to: '/predict', label: 'Water Quality Prediction', icon: FlaskConical },
  { to: '/pune-monitoring', label: 'Pune Monitoring', icon: MapPin },
  { to: '/history', label: 'Sample History', icon: History },
  { to: '/sensors', label: 'Sensor Information', icon: Cpu },
  { to: '/alerts', label: 'Alerts & Notifications', icon: AlertTriangle },
  { to: '/model-performance', label: 'Model Performance', icon: BarChart3 },
];

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [mobileOpen, setMobileOpen] = useState(false);

  const navContent = (
    <div className="flex h-full flex-col bg-navy-900 text-slate-100">
      <div className="flex items-center gap-3 border-b border-navy-700/70 px-5 py-5">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-teal-600 text-white shadow-sm">
          <Droplets className="h-5 w-5" />
        </div>
        <div>
          <div className="text-base font-bold tracking-tight text-white">AquaSense AI</div>
          <div className="text-[11px] leading-tight text-slate-300">
            Smart Water Quality Monitoring & Risk Assessment
          </div>
        </div>
      </div>

      <nav className="flex-1 space-y-1 px-3 py-4">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-teal-600/20 text-teal-100 ring-1 ring-teal-500/40'
                  : 'text-slate-300 hover:bg-navy-800 hover:text-white'
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-navy-700/70 p-4 text-xs text-slate-300">
        <div className="font-semibold text-white">Phase 1 Software Prototype</div>
        <div className="mt-1 text-slate-400">Pilot Region: Pune, Maharashtra</div>
        <div className="mt-2 inline-flex items-center gap-1.5 rounded bg-navy-800 px-2 py-1 text-[11px] text-amber-300">
          <span className="h-1.5 w-1.5 rounded-full bg-amber-400" />
          Hardware Integration Pending
        </div>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-slate-50">
      {/* Desktop Sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{navContent}</aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{navContent}</div>
          <div className="flex-1 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
        </div>
      )}

      {/* Main Content */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen((v) => !v)}
              className="rounded-md p-1.5 text-slate-600 hover:bg-slate-100 lg:hidden"
              aria-label="Toggle navigation"
            >
              {mobileOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
            <div>
              <h1 className="text-sm font-semibold text-navy-900 sm:text-base">
                Environmental Water Quality Analytics Platform
              </h1>
              <p className="text-xs text-slate-500">
                Pilot Region: Pune, Maharashtra, India · Standards: BIS IS 10500:2012 & WHO GDWQ
              </p>
            </div>
          </div>

          <div className="hidden items-center gap-2 sm:flex">
            <span className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700">
              Sensors: Not Connected
            </span>
            <span className="rounded-full border border-teal-200 bg-teal-50 px-3 py-1 text-xs font-medium text-teal-800">
              Advisory Screening Only
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 p-4 sm:p-6">{children}</main>
      </div>
    </div>
  );
};
