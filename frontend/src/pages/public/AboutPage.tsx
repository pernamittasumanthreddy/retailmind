import React from 'react';
import { Link } from 'react-router-dom';
import { Shield, Cpu, Database, Layers } from 'lucide-react';
import { RevealSection } from '../../animations/MotionPrimitives';
import { Button } from '../../components/ui/Primitives';

export function AboutPage() {
  return (
    <div className="mx-auto max-w-5xl px-4 py-16 sm:px-6 lg:px-8">
      <RevealSection>
        <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">About RetailMind</p>
        <h1 className="mt-2 font-display text-4xl font-bold text-charcoal-900">
          Practical retail intelligence built without black-box hype.
        </h1>
        <p className="mt-4 text-base leading-relaxed text-charcoal-700">
          RetailMind was engineered for store owners, inventory planners, and retail analysts who need transparent
          numbers they can verify on the sales floor. Rather than sending proprietary sales history to third-party
          cloud APIs, RetailMind runs all machine learning pipelines, accounting formulas, and inventory controls locally
          on your own database.
        </p>
      </RevealSection>

      <div className="mt-12 grid gap-6 md:grid-cols-2">
        {[
          {
            icon: <Cpu className="h-5 w-5 text-forest-700" />,
            title: 'Local Scikit-Learn Pipeline',
            body: 'Trains Linear Regression, Random Forest, Gradient Boosting, and HistGradientBoosting with strict chronological validation and Joblib artifact versioning.',
          },
          {
            icon: <Database className="h-5 w-5 text-forest-700" />,
            title: 'PostgreSQL & SQLite Ready',
            body: 'Normalized relational schema covering stores, SKUs, atomic inventory movements, purchase orders, historical sales, and audit logs.',
          },
          {
            icon: <Layers className="h-5 w-5 text-forest-700" />,
            title: 'Accounting Integrity',
            body: 'Keeps Gross Profit strictly separated from Net Profit unless operating expense data is explicitly modeled, preventing misleading financial claims.',
          },
          {
            icon: <Shield className="h-5 w-5 text-forest-700" />,
            title: 'Role-Based Store Isolation',
            body: 'Super Admins, Store Owners, Inventory Managers, and Sales Analysts only access the stores and actions permitted by their role.',
          },
        ].map((card) => (
          <div key={card.title} className="rounded-lg border border-sand-200 bg-white p-6 shadow-sm">
            <div className="flex h-10 w-10 items-center justify-center rounded-md bg-forest-50">{card.icon}</div>
            <h2 className="mt-4 text-lg font-semibold text-charcoal-900">{card.title}</h2>
            <p className="mt-2 text-sm leading-relaxed text-charcoal-700">{card.body}</p>
          </div>
        ))}
      </div>

      <div className="mt-12 flex flex-wrap gap-3 rounded-lg border border-sand-200 bg-sand-100 p-6">
        <div className="flex-1">
          <h3 className="text-base font-semibold text-charcoal-900">Ready to inspect live store forecasts?</h3>
          <p className="mt-1 text-sm text-charcoal-700">
            Launch the pre-seeded demo stores or register your own retail storefront.
          </p>
        </div>
        <div className="flex items-center gap-3">
          <Link to="/login?demo=1">
            <Button variant="primary">View Demo</Button>
          </Link>
          <Link to="/register">
            <Button variant="secondary">Get Started</Button>
          </Link>
        </div>
      </div>
    </div>
  );
}
