import React, { useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { motion, useReducedMotion, useScroll, useTransform } from 'framer-motion';
import {
  ArrowRight,
  BarChart3,
  Boxes,
  Check,
  ChevronDown,
  Cpu,
  Database,
  DollarSign,
  Layers,
  ShieldCheck,
  TrendingUp,
} from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import heroDesktopWebp from '../../assets/hero-retail.webp';
import heroDesktopJpg from '../../assets/hero-retail.jpg';
import heroMobileWebp from '../../assets/hero-retail-mobile.webp';
import { RevealSection, StaggerCard } from '../../animations/MotionPrimitives';
import { Badge, Button } from '../../components/ui/Primitives';

const DEMO_FORECAST_7D = [
  { day: 'Mon', actual: 118, forecast: 121, low: 110, high: 132 },
  { day: 'Tue', actual: 112, forecast: 115, low: 105, high: 126 },
  { day: 'Wed', actual: 126, forecast: 124, low: 113, high: 135 },
  { day: 'Thu', actual: 134, forecast: 138, low: 125, high: 150 },
  { day: 'Fri', actual: 162, forecast: 159, low: 145, high: 173 },
  { day: 'Sat', actual: 184, forecast: 181, low: 166, high: 196 },
  { day: 'Sun', actual: 151, forecast: 154, low: 140, high: 168 },
];

const DEMO_FORECAST_14D = [
  ...DEMO_FORECAST_7D,
  { day: 'Mon +7', actual: null, forecast: 126, low: 112, high: 140 },
  { day: 'Tue +8', actual: null, forecast: 120, low: 106, high: 134 },
  { day: 'Wed +9', actual: null, forecast: 131, low: 116, high: 146 },
  { day: 'Thu +10', actual: null, forecast: 142, low: 126, high: 158 },
  { day: 'Fri +11', actual: null, forecast: 168, low: 150, high: 186 },
  { day: 'Sat +12', actual: null, forecast: 190, low: 171, high: 209 },
  { day: 'Sun +13', actual: null, forecast: 158, low: 141, high: 175 },
];

const DEMO_CATEGORY_MARGIN = [
  { category: 'Pantry & Oils', margin: 46.2 },
  { category: 'Bakery', margin: 64.5 },
  { category: 'Beverages', margin: 51.8 },
  { category: 'Fresh Produce', margin: 53.0 },
  { category: 'Dairy', margin: 49.4 },
];

const FAQS = [
  {
    q: 'Does RetailMind require any external cloud AI or paid API keys?',
    a: 'No. Every forecasting model (Linear Regression, Random Forest, Gradient Boosting, HistGradientBoosting, and Random Forest Classifier) trains and executes locally inside your Python environment using Scikit-learn and Joblib.',
  },
  {
    q: 'How does RetailMind prevent time-series data leakage when training?',
    a: 'All lag and rolling-window features are strictly shifted by at least one day, and model evaluation uses chronological time-aware splits with TimeSeriesSplit cross-validation—never random shuffling.',
  },
  {
    q: 'How are suggested reorder quantities computed?',
    a: 'Reorder Point equals Expected Lead-Time Demand plus Safety Stock. Suggested Reorder Quantity equals Target Stock minus Available Stock minus Pending Purchase Order Quantities, clamped to zero so negative quantities are never suggested.',
  },
  {
    q: 'Can we test price changes and discounts without altering real records?',
    a: 'Yes. The What-If Business Simulator runs non-destructive elasticity calculations against your real catalog and sales baseline, comparing projected revenue and gross profit side-by-side.',
  },
];

export function LandingPage() {
  const heroRef = useRef<HTMLDivElement>(null);
  const reduceMotion = useReducedMotion();
  const { scrollYProgress } = useScroll({ target: heroRef, offset: ['start start', 'end start'] });
  const bgY = useTransform(scrollYProgress, [0, 1], ['0%', '14%']);

  const [horizonTab, setHorizonTab] = useState<'7d' | '14d'>('14d');
  const [previewTab, setPreviewTab] = useState<'overview' | 'forecast' | 'reorder'>('overview');
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="bg-sand-50 text-charcoal-900">
      {/* 1. HERO SECTION WITH FULL-WIDTH COMMERCIAL RETAIL PHOTOGRAPHY */}
      <section ref={heroRef} className="relative min-h-[620px] overflow-hidden bg-forest-900 lg:min-h-[680px]">
        <motion.div
          style={reduceMotion ? undefined : { y: bgY }}
          className="absolute inset-0 h-[112%] w-full"
        >
          <picture>
            <source media="(max-width: 767px)" srcSet={heroMobileWebp} type="image/webp" />
            <source srcSet={heroDesktopWebp} type="image/webp" />
            <img
              src={heroDesktopJpg}
              alt="Modern specialty grocery store shelves stocked with olive oil, artisan goods, and fresh produce in natural daylight"
              className="h-full w-full object-cover object-center"
            />
          </picture>
          <div className="absolute inset-0 bg-gradient-to-r from-[#0B1F17]/90 via-[#122D21]/78 to-[#0B1F17]/45" />
        </motion.div>

        <div className="relative mx-auto flex min-h-[620px] max-w-7xl items-center px-4 py-20 sm:px-6 lg:min-h-[680px] lg:px-8">
          <motion.div
            initial={reduceMotion ? false : { opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
            className="max-w-2xl"
          >
            <span className="inline-flex items-center gap-2 rounded border border-sand-200/30 bg-forest-900/65 px-3 py-1 text-xs font-medium uppercase tracking-widest text-sand-100">
              Self-Hosted Retail Intelligence
            </span>
            <h1 className="mt-5 font-display text-4xl font-bold leading-[1.12] tracking-tight text-white sm:text-5xl lg:text-[54px]">
              Know What Sells. Stock Smarter. Grow Better.
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-sand-100/90 sm:text-lg">
              Turn your retail sales data into smarter inventory decisions, accurate demand forecasts, and better
              business profitability.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <a href="#capabilities">
                <Button variant="accent" size="lg">
                  Explore Platform
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </a>
              <Link to="/register">
                <Button variant="secondary" size="lg" className="border-white bg-white text-forest-900 hover:bg-sand-100">
                  Get Started
                </Button>
              </Link>
              <Link to="/login?demo=1">
                <Button
                  variant="ghost"
                  size="lg"
                  className="border border-sand-200/50 text-white hover:bg-white/10"
                >
                  View Demo
                </Button>
              </Link>
            </div>
          </motion.div>
        </div>
      </section>

      {/* 2. TRUSTED RETAIL OPERATIONS INTRODUCTION */}
      <section className="border-b border-sand-200 bg-white py-14">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <RevealSection className="grid items-center gap-8 md:grid-cols-12">
            <div className="md:col-span-5">
              <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">
                Built for Real Store Operations
              </p>
              <h2 className="mt-2 font-display text-2xl font-bold text-charcoal-900 sm:text-3xl">
                Disciplined forecasting and margin clarity without cloud lock-in.
              </h2>
            </div>
            <div className="grid gap-4 sm:grid-cols-3 md:col-span-7">
              <div className="rounded-md border border-sand-200 bg-sand-50 p-4">
                <p className="font-mono text-xl font-bold text-forest-700">4 Models</p>
                <p className="mt-1 text-xs text-charcoal-700">
                  Linear, Random Forest, Gradient Boosting &amp; HistGradientBoosting evaluated chronologically
                </p>
              </div>
              <div className="rounded-md border border-sand-200 bg-sand-50 p-4">
                <p className="font-mono text-xl font-bold text-forest-700">100% Local</p>
                <p className="mt-1 text-xs text-charcoal-700">
                  Zero external AI APIs; runs offline with PostgreSQL or SQLite and Joblib persistence
                </p>
              </div>
              <div className="rounded-md border border-sand-200 bg-sand-50 p-4">
                <p className="font-mono text-xl font-bold text-forest-700">4 Roles</p>
                <p className="mt-1 text-xs text-charcoal-700">
                  Scoped store access for Owners, Inventory Managers, Sales Analysts &amp; Super Admins
                </p>
              </div>
            </div>
          </RevealSection>
        </div>
      </section>

      {/* 3. PLATFORM CAPABILITIES */}
      <section id="capabilities" className="py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <RevealSection className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Platform Capabilities</p>
            <h2 className="mt-2 font-display text-3xl font-bold text-charcoal-900">
              Every module connected to one transactional ledger.
            </h2>
            <p className="mt-3 text-sm leading-relaxed text-charcoal-700">
              From POS invoice checkout and cycle-count reconciliation to local ML demand training and supplier purchase
              orders, every calculation reads directly from verified database records.
            </p>
          </RevealSection>

          <div className="mt-10 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {[
              {
                icon: <TrendingUp className="h-5 w-5 text-forest-700" />,
                title: 'Local Demand Forecasting',
                desc: 'Time-aware feature engineering (lags, rolling means, seasonal sine/cosine, promotions) with MAE, RMSE, R², and WAPE model selection.',
              },
              {
                icon: <Boxes className="h-5 w-5 text-forest-700" />,
                title: 'Smart Reorder Engine',
                desc: 'Calculates reorder points from lead-time demand and safety stock, factoring in open purchase orders so you never over-order.',
              },
              {
                icon: <DollarSign className="h-5 w-5 text-forest-700" />,
                title: 'Gross Profit Intelligence',
                desc: 'Tracks exact COGS, gross profit, and margin per SKU and category—detecting low-margin and loss-making items early.',
              },
              {
                icon: <Database className="h-5 w-5 text-forest-700" />,
                title: 'CSV Dataset Ingestion',
                desc: 'Upload historical sales with column mapping, duplicate detection, missing-value reports, and instant validation previews.',
              },
              {
                icon: <BarChart3 className="h-5 w-5 text-forest-700" />,
                title: 'What-If Scenario Lab',
                desc: 'Model price changes, discount campaigns, and supplier cost shifts non-destructively before updating store shelf prices.',
              },
              {
                icon: <ShieldCheck className="h-5 w-5 text-forest-700" />,
                title: 'RBAC & Audit Trails',
                desc: 'Store-scoped permissions, atomic inventory locks preventing negative stock, login logs, and CSV/Excel/PDF reporting.',
              },
            ].map((cap, idx) => (
              <StaggerCard
                key={cap.title}
                index={idx}
                className="rounded-lg border border-sand-200 bg-white p-6 shadow-sm"
              >
                <div className="flex h-10 w-10 items-center justify-center rounded-md bg-forest-50">
                  {cap.icon}
                </div>
                <h3 className="mt-4 text-base font-semibold text-charcoal-900">{cap.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-charcoal-700">{cap.desc}</p>
              </StaggerCard>
            ))}
          </div>
        </div>
      </section>

      {/* 4. DEMAND FORECASTING DEMONSTRATION */}
      <section className="border-y border-sand-200 bg-white py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid items-center gap-10 lg:grid-cols-12">
            <RevealSection className="lg:col-span-5">
              <Badge tone="terracotta">Interactive Pipeline Illustration</Badge>
              <h2 className="mt-3 font-display text-3xl font-bold text-charcoal-900">
                Chronological forecasting with empirical uncertainty bands.
              </h2>
              <p className="mt-3 text-sm leading-relaxed text-charcoal-700">
                RetailMind splits historical sales strictly by calendar date, tunes hyperparameters using{' '}
                <code className="rounded bg-sand-100 px-1 py-0.5 text-xs">TimeSeriesSplit</code>, and derives lower and
                upper prediction bounds from actual out-of-sample residual quantiles—never fabricated confidence scores.
              </p>
              <div className="mt-6 flex gap-2">
                <Button
                  variant={horizonTab === '7d' ? 'primary' : 'secondary'}
                  size="sm"
                  onClick={() => setHorizonTab('7d')}
                >
                  7-Day View
                </Button>
                <Button
                  variant={horizonTab === '14d' ? 'primary' : 'secondary'}
                  size="sm"
                  onClick={() => setHorizonTab('14d')}
                >
                  14-Day Horizon
                </Button>
              </div>
              <p className="mt-3 text-xs text-charcoal-700">
                Illustrative sample curve. Sign into the demo workspace to train and inspect live store forecasts.
              </p>
            </RevealSection>

            <RevealSection delay={0.1} className="rounded-lg border border-sand-200 bg-sand-50 p-5 lg:col-span-7">
              <div className="mb-4 flex items-center justify-between">
                <span className="text-xs font-semibold uppercase tracking-wider text-charcoal-700">
                  Actual vs. Forecasted Daily Units (Empirical Q10–Q90 Band)
                </span>
                <Badge tone="forest">HistGradientBoosting</Badge>
              </div>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={horizonTab === '7d' ? DEMO_FORECAST_7D : DEMO_FORECAST_14D}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                    <XAxis dataKey="day" tick={{ fontSize: 11, fill: '#49524D' }} />
                    <YAxis tick={{ fontSize: 11, fill: '#49524D' }} />
                    <Tooltip />
                    <Area
                      type="monotone"
                      dataKey="high"
                      stroke="none"
                      fill="#B8D3C3"
                      fillOpacity={0.35}
                      name="Upper Residual Bound"
                    />
                    <Area
                      type="monotone"
                      dataKey="forecast"
                      stroke="#1B4332"
                      strokeWidth={2.2}
                      fill="#1B4332"
                      fillOpacity={0.12}
                      name="Predicted Units"
                    />
                    <Area
                      type="monotone"
                      dataKey="actual"
                      stroke="#C86432"
                      strokeWidth={2}
                      fill="none"
                      name="Actual Sales"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            </RevealSection>
          </div>
        </div>
      </section>

      {/* 5 & 6. INVENTORY OPTIMIZATION + PROFIT INTELLIGENCE */}
      <section className="py-20">
        <div className="mx-auto grid max-w-7xl gap-8 px-4 sm:px-6 lg:grid-cols-2 lg:px-8">
          <RevealSection className="rounded-lg border border-sand-200 bg-white p-7 shadow-sm">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-terracotta-600">
              <Layers className="h-4 w-4" />
              Inventory Optimization
            </div>
            <h3 className="mt-2 font-display text-2xl font-bold text-charcoal-900">
              Zero guesswork on reorder points and safety buffers.
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-charcoal-700">
              Every replenishment alert explains the exact math behind the recommendation, factoring in supplier lead
              time and open purchase orders already in transit.
            </p>
            <div className="mt-5 space-y-3 rounded-md bg-sand-50 p-4 font-mono text-xs text-charcoal-900">
              <p>Reorder Point = Expected Lead-Time Demand + Safety Stock</p>
              <p>Suggested Reorder = max(0, Target Stock - On Hand - Pending PO Qty)</p>
            </div>
            <ul className="mt-5 space-y-2 text-sm text-charcoal-800">
              {[
                'Potential stockout & excess inventory warnings',
                'Expiration date monitoring for perishables',
                'Atomic stock ledger preventing negative stock errors',
              ].map((line) => (
                <li key={line} className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-forest-700" />
                  {line}
                </li>
              ))}
            </ul>
          </RevealSection>

          <RevealSection delay={0.1} className="rounded-lg border border-sand-200 bg-white p-7 shadow-sm">
            <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-terracotta-600">
              <DollarSign className="h-4 w-4" />
              Profit Intelligence
            </div>
            <h3 className="mt-2 font-display text-2xl font-bold text-charcoal-900">
              Clean gross profit visibility across every aisle.
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-charcoal-700">
              RetailMind keeps gross profit strictly separated from net profit unless operating overhead is provided,
              helping owners identify top-earning SKUs and margin leaks immediately.
            </p>
            <div className="mt-5 h-44 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={DEMO_CATEGORY_MARGIN}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E6DEC9" />
                  <XAxis dataKey="category" tick={{ fontSize: 11, fill: '#49524D' }} />
                  <YAxis tick={{ fontSize: 11, fill: '#49524D' }} unit="%" />
                  <Tooltip />
                  <Bar dataKey="margin" fill="#1B4332" radius={[4, 4, 0, 0]} name="Gross Margin %" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </RevealSection>
        </div>
      </section>

      {/* 7. HOW RETAILMIND WORKS */}
      <section className="border-y border-sand-200 bg-sand-100/70 py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <RevealSection className="text-center">
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Workflow</p>
            <h2 className="mt-2 font-display text-3xl font-bold text-charcoal-900">How RetailMind Works</h2>
          </RevealSection>

          <div className="mt-12 grid gap-6 md:grid-cols-4">
            {[
              {
                step: '01',
                title: 'Ingest Sales & Catalog',
                body: 'Record live POS sales or upload historical CSV exports with automated column mapping and deduplication.',
              },
              {
                step: '02',
                title: 'Train Local ML Models',
                body: 'Run Scikit-learn regressors and movement classifiers locally on engineered lag and seasonal features.',
              },
              {
                step: '03',
                title: 'Review Reorder & Margin',
                body: 'Inspect 7-day and 30-day SKU demand, gross profit rankings, and explainable reorder quantities.',
              },
              {
                step: '04',
                title: 'Execute & Export',
                body: 'Issue supplier purchase orders, receive stock into the ledger, and download CSV, Excel, or PDF reports.',
              },
            ].map((item, i) => (
              <StaggerCard key={item.step} index={i} className="rounded-lg border border-sand-200 bg-white p-6">
                <span className="font-mono text-sm font-bold text-terracotta-600">{item.step}</span>
                <h3 className="mt-2 text-base font-semibold text-charcoal-900">{item.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-charcoal-700">{item.body}</p>
              </StaggerCard>
            ))}
          </div>
        </div>
      </section>

      {/* 8. PRODUCT WORKSPACE PREVIEW */}
      <section className="py-20">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <RevealSection className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">
                Inside the Application
              </p>
              <h2 className="mt-2 font-display text-3xl font-bold text-charcoal-900">
                Designed for clarity during busy store hours.
              </h2>
            </div>
            <div className="flex gap-2">
              {(['overview', 'forecast', 'reorder'] as const).map((tab) => (
                <Button
                  key={tab}
                  size="sm"
                  variant={previewTab === tab ? 'primary' : 'secondary'}
                  onClick={() => setPreviewTab(tab)}
                >
                  {tab === 'overview' ? 'Business Overview' : tab === 'forecast' ? 'ML Forecast Studio' : 'Reorder Planner'}
                </Button>
              ))}
            </div>
          </RevealSection>

          <div className="mt-8 overflow-hidden rounded-lg border border-sand-300 bg-white shadow-editorial">
            <div className="flex items-center justify-between border-b border-sand-200 bg-forest-900 px-5 py-3 text-xs text-sand-200">
              <span className="font-medium">RetailMind Workspace &bull; Verdant Market (RM-MAIN)</span>
              <Link to="/login?demo=1" className="text-terracotta-100 underline hover:text-white">
                Launch Live Demo &rarr;
              </Link>
            </div>
            <div className="p-6">
              {previewTab === 'overview' && (
                <div className="grid gap-4 sm:grid-cols-4">
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <p className="text-xs text-charcoal-700">Dashboard Filter</p>
                    <p className="mt-1 text-base font-semibold text-charcoal-900">Today / 7d / 30d / 90d / Custom</p>
                  </div>
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <p className="text-xs text-charcoal-700">Financial KPIs</p>
                    <p className="mt-1 text-base font-semibold text-charcoal-900">Revenue, COGS, Gross Profit</p>
                  </div>
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <p className="text-xs text-charcoal-700">Stock Health</p>
                    <p className="mt-1 text-base font-semibold text-charcoal-900">Low-Stock &amp; Stockout Counters</p>
                  </div>
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <p className="text-xs text-charcoal-700">Velocity Breakdown</p>
                    <p className="mt-1 text-base font-semibold text-charcoal-900">Best Sellers vs. Slow Movers</p>
                  </div>
                </div>
              )}
              {previewTab === 'forecast' && (
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <Cpu className="h-5 w-5 text-forest-700" />
                    <p className="mt-2 text-sm font-semibold">4-Model Benchmark Table</p>
                    <p className="mt-1 text-xs text-charcoal-700">
                      Side-by-side MAE, RMSE, R², and WAPE comparison with one-click Joblib activation.
                    </p>
                  </div>
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <TrendingUp className="h-5 w-5 text-forest-700" />
                    <p className="mt-2 text-sm font-semibold">7-Day &amp; 30-Day Product Curves</p>
                    <p className="mt-1 text-xs text-charcoal-700">
                      Filter projections by SKU or category with empirical residual intervals.
                    </p>
                  </div>
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <BarChart3 className="h-5 w-5 text-forest-700" />
                    <p className="mt-2 text-sm font-semibold">Seasonal &amp; Weekday Indices</p>
                    <p className="mt-1 text-xs text-charcoal-700">
                      Quantifies Friday–Sunday demand uplift and monthly seasonal swings.
                    </p>
                  </div>
                </div>
              )}
              {previewTab === 'reorder' && (
                <div className="grid gap-4 sm:grid-cols-3">
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <p className="text-sm font-semibold text-charcoal-900">Explainable Recommendations</p>
                    <p className="mt-1 text-xs text-charcoal-700">
                      Every SKU lists Reorder Now, Stockout Warning, Excess, or Maintain with full formula reasoning.
                    </p>
                  </div>
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <p className="text-sm font-semibold text-charcoal-900">Pending PO Deduction</p>
                    <p className="mt-1 text-xs text-charcoal-700">
                      Automatically subtracts open purchase orders from suggested reorder volume.
                    </p>
                  </div>
                  <div className="rounded border border-sand-200 bg-sand-50 p-4">
                    <p className="text-sm font-semibold text-charcoal-900">Policy Simulation</p>
                    <p className="mt-1 text-xs text-charcoal-700">
                      Test 7-day vs. 21-day coverage targets and lead-time shifts before ordering.
                    </p>
                  </div>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* 9. BUSINESS BENEFITS */}
      <section className="border-t border-sand-200 bg-forest-900 py-16 text-white">
        <div className="mx-auto grid max-w-7xl gap-8 px-4 sm:px-6 md:grid-cols-3 lg:px-8">
          <div>
            <h3 className="font-display text-xl font-bold">Prevent Lost Sales</h3>
            <p className="mt-2 text-sm text-sand-200/85">
              Catch fast-moving items before shelves empty by combining supplier lead times with predicted demand.
            </p>
          </div>
          <div>
            <h3 className="font-display text-xl font-bold">Free Trapped Working Capital</h3>
            <p className="mt-2 text-sm text-sand-200/85">
              Identify slow-moving and overstocked SKUs so cash stays available for high-margin categories.
            </p>
          </div>
          <div>
            <h3 className="font-display text-xl font-bold">Own Your Store Data</h3>
            <p className="mt-2 text-sm text-sand-200/85">
              Run completely offline or on your own server with PostgreSQL, Django, and Scikit-learn.
            </p>
          </div>
        </div>
      </section>

      {/* 10. FAQ */}
      <section className="py-20">
        <div className="mx-auto max-w-3xl px-4 sm:px-6 lg:px-8">
          <RevealSection className="text-center">
            <p className="text-xs font-semibold uppercase tracking-widest text-terracotta-600">Questions</p>
            <h2 className="mt-2 font-display text-3xl font-bold text-charcoal-900">Frequently Asked Questions</h2>
          </RevealSection>

          <div className="mt-10 divide-y divide-sand-200 rounded-lg border border-sand-200 bg-white">
            {FAQS.map((item, idx) => {
              const isOpen = openFaq === idx;
              return (
                <div key={item.q} className="p-5">
                  <button
                    onClick={() => setOpenFaq(isOpen ? null : idx)}
                    className="flex w-full items-center justify-between gap-4 text-left"
                  >
                    <span className="text-sm font-semibold text-charcoal-900">{item.q}</span>
                    <ChevronDown
                      className={`h-4 w-4 shrink-0 text-charcoal-700 transition-transform ${
                        isOpen ? 'rotate-180' : ''
                      }`}
                    />
                  </button>
                  {isOpen && <p className="mt-3 text-sm leading-relaxed text-charcoal-700">{item.a}</p>}
                </div>
              );
            })}
          </div>
        </div>
      </section>
    </div>
  );
}
