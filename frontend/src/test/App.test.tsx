import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { ToastProvider } from '../contexts/ToastContext';
import { AuthProvider } from '../contexts/AuthContext';
import { LandingPage } from '../pages/public/LandingPage';
import { LoginPage } from '../pages/public/LoginPage';
import { formatCurrency, formatPercent } from '../utils/format';

describe('RetailMind formatting utilities', () => {
  it('formats currency and percentages accurately', () => {
    expect(formatCurrency(1234.5)).toBe('$1,234.50');
    expect(formatCurrency(-42.1)).toBe('-$42.10');
    expect(formatPercent(34.56)).toBe('34.6%');
  });
});

describe('RetailMind public views', () => {
  it('renders the hero heading, subtitle, and CTAs on the landing page', () => {
    render(
      <MemoryRouter>
        <LandingPage />
      </MemoryRouter>,
    );
    expect(screen.getByText('Know What Sells. Stock Smarter. Grow Better.')).toBeInTheDocument();
    expect(screen.getByText(/Turn your retail sales data into smarter inventory decisions/i)).toBeInTheDocument();
    expect(screen.getByText('Explore Platform')).toBeInTheDocument();
    expect(screen.getByText('Get Started')).toBeInTheDocument();
    expect(screen.getByText('View Demo')).toBeInTheDocument();
  });

  it('renders login form and demo role buttons', () => {
    render(
      <MemoryRouter>
        <ToastProvider>
          <AuthProvider>
            <LoginPage />
          </AuthProvider>
        </ToastProvider>
      </MemoryRouter>,
    );
    expect(screen.getByText('Sign in to your store')).toBeInTheDocument();
    expect(screen.getByText('Store Owner')).toBeInTheDocument();
    expect(screen.getByText('Inventory Manager')).toBeInTheDocument();
    expect(screen.getByText('Sales Analyst')).toBeInTheDocument();
  });
});
