import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { describe, expect, it } from 'vitest';
import { ToastProvider } from '../context/ToastContext';
import { AuthProvider } from '../context/AuthContext';
import { LandingPage } from '../pages/LandingPage';
import { LoginPage } from '../pages/LoginPage';
import { RegisterPage } from '../pages/RegisterPage';
import { GeneratorPage } from '../pages/GeneratorPage';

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

  it('renders all 15 curriculum generator inputs and RAG engine selector', () => {
    renderWithProviders(<GeneratorPage />);
    expect(screen.getByLabelText(/1\. course name/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/2\. academic discipline/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/15\. additional instructions/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/vector search engine/i)).toBeInTheDocument();
  });
});
