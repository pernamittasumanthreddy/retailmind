import React, { useEffect, useState } from 'react';
import { Link, NavLink, Outlet, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard,
  Package,
  ShoppingCart,
  Boxes,
  TrendingUp,
  DollarSign,
  ClipboardCheck,
  Truck,
  FileBarChart,
  Bell,
  Settings,
  Users,
  Database,
  LogOut,
  Menu,
  X,
  Sprout,
  Store as StoreIcon,
  ChevronDown,
} from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';
import { api } from '../services/api';
import { Badge } from '../components/ui/Primitives';

interface NavItem {
  to: string;
  label: string;
  icon: React.ReactNode;
  roles?: string[];
  end?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { to: '/app', label: 'Business Overview', icon: <LayoutDashboard className="h-4 w-4" />, end: true },
  { to: '/app/products', label: 'Products & Catalog', icon: <Package className="h-4 w-4" /> },
  { to: '/app/sales', label: 'Sales & Invoices', icon: <ShoppingCart className="h-4 w-4" /> },
  { to: '/app/inventory', label: 'Inventory Ledger', icon: <Boxes className="h-4 w-4" /> },
  { to: '/app/forecasting', label: 'Demand Forecasting', icon: <TrendingUp className="h-4 w-4" /> },
  { to: '/app/profit', label: 'Profit & What-If', icon: <DollarSign className="h-4 w-4" /> },
  { to: '/app/recommendations', label: 'Reorder Planner', icon: <ClipboardCheck className="h-4 w-4" /> },
  { to: '/app/suppliers', label: 'Suppliers & POs', icon: <Truck className="h-4 w-4" /> },
  { to: '/app/datasets', label: 'CSV Datasets', icon: <Database className="h-4 w-4" /> },
  { to: '/app/reports', label: 'Reports & Exports', icon: <FileBarChart className="h-4 w-4" /> },
  { to: '/app/notifications', label: 'Alert Center', icon: <Bell className="h-4 w-4" /> },
  {
    to: '/app/users',
    label: 'Users & Audit',
    icon: <Users className="h-4 w-4" />,
    roles: ['super_admin', 'store_owner'],
  },
  { to: '/app/settings', label: 'Store Settings', icon: <Settings className="h-4 w-4" /> },
];

export function AppLayout() {
  const { user, activeStore, stores, switchStore, logout } = useAuth();
  const navigate = useNavigate();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let mounted = true;
    const fetchUnread = async () => {
      try {
        const res = await api.get('/notifications/', { params: { is_read: 'false' } });
        if (!mounted) return;
        const count = typeof res.data.count === 'number' ? res.data.count : (res.data.results || res.data).length;
        setUnreadCount(count);
      } catch {
        // Ignore transient badge error
      }
    };
    fetchUnread();
    const timer = setInterval(fetchUnread, 30000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, [activeStore?.id]);

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  const filteredNav = NAV_ITEMS.filter(
    (item) => !item.roles || (user && (item.roles.includes(user.role_code) || user.role_code === 'super_admin')),
  );

  const navContent = (
    <div className="flex h-full flex-col bg-forest-900 text-sand-100">
      <div className="flex items-center justify-between border-b border-forest-800 px-5 py-4">
        <Link to="/" className="flex items-center gap-2.5">
          <span className="flex h-8 w-8 items-center justify-center rounded-md bg-terracotta-600 text-white">
            <Sprout className="h-4 w-4" />
          </span>
          <div>
            <span className="font-display text-base font-bold text-white">RetailMind</span>
            <span className="block text-[10px] uppercase tracking-widest text-sand-300">Operations Suite</span>
          </div>
        </Link>
        <button
          onClick={() => setSidebarOpen(false)}
          className="rounded p-1 text-sand-200 hover:bg-forest-800 lg:hidden"
          aria-label="Close sidebar"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-4">
        {filteredNav.map((item) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.end}
            onClick={() => setSidebarOpen(false)}
            className={({ isActive }) =>
              `flex items-center justify-between rounded-md px-3 py-2 text-sm font-medium transition-colors ${
                isActive
                  ? 'bg-forest-700 text-white'
                  : 'text-sand-200/85 hover:bg-forest-800 hover:text-white'
              }`
            }
          >
            <span className="flex items-center gap-2.5">
              {item.icon}
              <span>{item.label}</span>
            </span>
            {item.to === '/app/notifications' && unreadCount > 0 && (
              <span className="rounded-full bg-terracotta-600 px-1.5 py-0.5 text-[10px] font-semibold text-white">
                {unreadCount}
              </span>
            )}
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-forest-800 p-4">
        <div className="mb-3 rounded-md bg-forest-800/80 px-3 py-2.5">
          <p className="truncate text-xs font-semibold text-white">
            {user?.first_name} {user?.last_name}
          </p>
          <p className="truncate text-[11px] text-sand-300">{user?.email}</p>
          <span className="mt-1.5 inline-block rounded bg-forest-700 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide text-sand-100">
            {user?.role_name || user?.role_code}
          </span>
        </div>
        <button
          onClick={handleLogout}
          className="flex w-full items-center justify-center gap-2 rounded-md border border-forest-700 px-3 py-2 text-xs font-medium text-sand-100 hover:bg-forest-800"
        >
          <LogOut className="h-3.5 w-3.5" />
          Sign Out
        </button>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-sand-50">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{navContent}</aside>

      {/* Mobile drawer */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{navContent}</div>
          <div className="flex-1 bg-charcoal-900/50" onClick={() => setSidebarOpen(false)} />
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-4 border-b border-sand-200 bg-white px-4 py-3 sm:px-6">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setSidebarOpen(true)}
              className="rounded-md p-1.5 text-charcoal-800 hover:bg-sand-100 lg:hidden"
              aria-label="Open menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="flex items-center gap-2">
              <StoreIcon className="h-4 w-4 text-forest-700" />
              <div className="relative">
                <select
                  aria-label="Active retail store"
                  value={activeStore?.id || ''}
                  onChange={(e) => switchStore(Number(e.target.value))}
                  className="appearance-none rounded-md border border-sand-300 bg-sand-50 py-1.5 pl-3 pr-8 text-sm font-medium text-charcoal-900 focus:border-forest-700 focus:outline-none"
                >
                  {stores.map((s) => (
                    <option key={s.id} value={s.id}>
                      {s.name} ({s.code})
                    </option>
                  ))}
                </select>
                <ChevronDown className="pointer-events-none absolute right-2.5 top-2.5 h-3.5 w-3.5 text-charcoal-700" />
              </div>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <Badge tone="forest" className="hidden sm:inline-flex">
              Local ML Active
            </Badge>
            <Link
              to="/app/notifications"
              className="relative rounded-md border border-sand-200 p-2 text-charcoal-800 hover:bg-sand-100"
              aria-label="Notifications"
            >
              <Bell className="h-4 w-4" />
              {unreadCount > 0 && (
                <span className="absolute -right-1 -top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-terracotta-600 px-1 text-[10px] font-bold text-white">
                  {unreadCount}
                </span>
              )}
            </Link>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
