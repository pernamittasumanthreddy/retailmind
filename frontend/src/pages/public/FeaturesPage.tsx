import React from 'react';
import { Link } from 'react-router-dom';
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
  Database,
  Sliders,
} from 'lucide-react';
import { RevealSection, StaggerCard } from '../../animations/MotionPrimitives';
import { Button } from '../../components/ui/Primitives';

const MODULES = [
  {
    icon: <LayoutDashboard className="h-5 w-5" />,
    title: 'Business Overview',
    desc: 'Database-driven KPIs across Today, 7d, 30d, 90d, or custom ranges with multi-store comparison.',
  },
  {
    icon: <Package className="h-5 w-5" />,
    title: 'Product Management',
    desc: 'SKU catalog with bulk updates, CSV import/export, expiry dates, threshold tracking, and edit history.',
  },
  {
    icon: <ShoppingCart className="h-5 w-5" />,
    title: 'Sales & Invoices',
    desc: 'Multi-item checkout, discounts, tax calculation, atomic stock deduction, and downloadable PDF invoices.',
  },
  {
    icon: <Boxes className="h-5 w-5" />,
    title: 'Inventory Ledger',
    desc: 'Permanent stock-in, stock-out, adjustment, and physical cycle-count reconciliation history.',
  },
  {
    icon: <TrendingUp className="h-5 w-5" />,
    title: 'ML Demand Forecasting',
    desc: 'Four local Scikit-learn regressors with time-aware split, MAE/RMSE/R²/WAPE, and 7d/30d predictions.',
  },
  {
    icon: <DollarSign className="h-5 w-5" />,
    title: 'Profit Intelligence',
    desc: 'Product & category gross profit, margin tiers, loss detection, and ML-backed velocity classification.',
  },
  {
    icon: <ClipboardCheck className="h-5 w-5" />,
    title: 'Smart Reorder Engine',
    desc: 'Automated reorder points, safety stock, pending PO deductions, and reorder policy simulation.',
  },
  {
    icon: <Sliders className="h-5 w-5" />,
    title: 'What-If Business Lab',
    desc: 'Test pricing, promotional discounts, and cost changes against elasticity without touching real data.',
  },
  {
    icon: <Truck className="h-5 w-5" />,
    title: 'Supplier & PO Tracking',
    desc: 'Local supplier directory, SKU cost mapping, purchase order receiving, and lead-time evaluation.',
  },
  {
    icon: <Database className="h-5 w-5" />,
    title: 'Dataset Validation',
    desc: 'Interactive CSV mapping, missing value & duplicate reports, preview tables, and synthetic demo generator.',
  },
  {
    icon: <FileBarChart className="h-5 w-5" />,
    title: 'Reports & Exports',
    desc: 'Eight operational reports exportable in CSV, styled Excel (XLSX), and tabular PDF formats.',
  },
  {
    icon: <Bell className="h-5 w-5" />,
    title: 'Internal Alert Center',
    desc: 'Database alerts for low stock, stockouts, overstock, low margin, declining sales, and upcoming expiry.',
  },
];

export function FeaturesPage() {
  return (
    <div className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
      <RevealSection className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Full Module Suite</p>
        <h1 className="mt-2 font-display text-4xl font-bold text-charcoal-900">
          Twelve integrated retail operations modules.
        </h1>
        <p className="mt-3 text-base text-charcoal-700">
          Every workflow runs on local infrastructure with zero external API dependencies.
        </p>
      </RevealSection>

      <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
        {MODULES.map((mod, idx) => (
          <StaggerCard
            key={mod.title}
            index={idx}
            className="rounded-lg border border-sand-200 bg-white p-6 shadow-sm"
          >
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-forest-50 text-forest-700">
              {mod.icon}
            </div>
            <h2 className="mt-4 text-base font-semibold text-charcoal-900">{mod.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-charcoal-700">{mod.desc}</p>
          </StaggerCard>
        ))}
      </div>

      <div className="mt-12 flex justify-center gap-3">
        <Link to="/register">
          <Button variant="primary" size="lg">
            Create Store Account
          </Button>
        </Link>
        <Link to="/login?demo=1">
          <Button variant="secondary" size="lg">
            Explore Seeded Demo
          </Button>
        </Link>
      </div>
    </div>
  );
}
