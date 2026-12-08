import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { ToastProvider } from '../context/ToastContext';
import { AuthProvider } from '../context/AuthContext';
import { LandingPage } from '../pages/LandingPage';
import { LoginPage } from '../pages/LoginPage';
import { RegisterPage } from '../pages/RegisterPage';
import { GeneratorPage } from '../pages/GeneratorPage';
import { api } from '../services/api';

afterEach(() => {
  vi.restoreAllMocks();
});

function renderWithProviders(ui) {
  return render(
    <ToastProvider>
      <AuthProvider>
        <MemoryRouter>{ui}</MemoryRouter>
      </AuthProvider>
    </ToastProvider>
  );
}

describe('CurricuForge Frontend', () => {
  it('renders landing page hero and features', () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getAllByText(/CurricuForge/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Academic Curricula/i)).toBeInTheDocument();
    expect(screen.getByText(/Dual-Vector RAG Knowledge Base/i)).toBeInTheDocument();
  });

  it('validates login form when submitted empty', async () => {
    renderWithProviders(<LoginPage />);
    fireEvent.click(screen.getByRole('button', { name: /sign in/i }));
    expect(
      await screen.findByText(/please enter both your email and password/i)
    ).toBeInTheDocument();
  });

  it('validates password length on registration form', async () => {
    renderWithProviders(<RegisterPage />);
    fireEvent.change(screen.getByLabelText(/full name/i), {
      target: { value: 'Dr. Ada Lovelace' },
    });
    fireEvent.change(screen.getByLabelText(/email address/i), {
      target: { value: 'ada@uni.edu' },
    });
    fireEvent.change(screen.getByLabelText(/^password$/i), {
      target: { value: 'short' },
    });
    fireEvent.change(screen.getByLabelText(/confirm password/i), {
      target: { value: 'short' },
    });
    fireEvent.click(screen.getByRole('button', { name: /create account/i }));
    expect(
      await screen.findByText(/password must be at least 8 characters long/i)
    ).toBeInTheDocument();
  });

  it('renders generator inputs and loads discipline choices from the catalog', async () => {
    vi.spyOn(api, 'get').mockResolvedValue({
      institution: 'Prasad V. Potluri Siddhartha Institute of Technology',
      source_url: 'https://www.pvpsiddhartha.ac.in/curriculumsyllabus_n.html',
      checked_at: '2026-12-08',
      disciplines: ['Computer Science and Engineering', 'Mechanical Engineering'],
    });
    renderWithProviders(<GeneratorPage />);
    expect(screen.getByLabelText(/1\. course name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/2\. academic discipline/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/15\. additional instructions/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/vector search engine/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Duration per Semester \(weeks\)/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/First Semester Start Date/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Public Holiday Calendar/i)).toHaveValue('IN');
    expect(screen.getByRole('checkbox', { name: /Class day Monday/i })).toBeChecked();
    expect(await screen.findByRole('option', { name: 'Mechanical Engineering' })).toBeInTheDocument();
    expect(await screen.findByRole('link', { name: /view official course list/i })).toHaveAttribute(
      'href',
      'https://www.pvpsiddhartha.ac.in/curriculumsyllabus_n.html'
    );
  });
});
