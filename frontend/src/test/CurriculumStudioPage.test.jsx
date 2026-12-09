import { fireEvent, render, screen } from '@testing-library/react';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { ToastProvider } from '../context/ToastContext';
import { api } from '../services/api';
import { CurriculumStudioPage } from '../pages/CurriculumStudioPage';

vi.mock('../services/api', () => ({
  api: {
    get: vi.fn(),
    post: vi.fn(),
    put: vi.fn(),
    download: vi.fn(),
  },
}));

describe('CurriculumStudioPage', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    api.get.mockImplementation((path) => {
      if (path === '/curricula') {
        return Promise.resolve({ curricula: [{ id: 7, title: 'Test Curriculum' }] });
      }
      if (path.endsWith('/coverage')) {
        return Promise.resolve({ score: 0, rows: [] });
      }
      return Promise.resolve({ findings: [], reviews: [] });
    });
  });

  it('keeps the accreditation report visible after generation', async () => {
    api.post.mockResolvedValue({
      report: {
        framework: 'NAAC',
        score: 75,
        items: [
          {
            criterion: 'Program outcomes are defined',
            status: 'met',
            note: 'Supported by the curriculum.',
          },
        ],
        disclaimer: 'Faculty review required.',
      },
    });

    render(
      <ToastProvider>
        <CurriculumStudioPage />
      </ToastProvider>
    );

    await screen.findByRole('option', { name: 'Test Curriculum' });
    fireEvent.click(screen.getByRole('button', { name: /Accreditation/i }));
    fireEvent.change(screen.getByLabelText('Framework'), {
      target: { value: 'NAAC' },
    });
    fireEvent.click(screen.getByRole('button', { name: /Generate report/i }));

    expect(await screen.findByLabelText('NAAC accreditation report')).toBeInTheDocument();
    expect(screen.getByText('NAAC compliance readiness')).toBeInTheDocument();
    expect(screen.getByText('75%')).toBeInTheDocument();
    expect(screen.getByText(/Program outcomes are defined/)).toBeInTheDocument();
  });

  it('clears stale coverage data before loading quality checks', async () => {
    render(
      <ToastProvider>
        <CurriculumStudioPage />
      </ToastProvider>
    );

    expect(await screen.findByText('Outcome Coverage')).toBeInTheDocument();
    fireEvent.click(screen.getByRole('button', { name: /Quality Checks/i }));

    expect(await screen.findByText('No structural issues detected.')).toBeInTheDocument();
  });
});
