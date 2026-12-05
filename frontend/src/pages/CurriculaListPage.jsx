import { useCallback, useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Search,
  Plus,
  Copy,
  Trash2,
  BookOpen,
  FileDown,
  Filter,
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';
import { Badge } from '../components/Badge';
import { Modal } from '../components/Modal';

export function CurriculaListPage() {
  const [curricula, setCurricula] = useState([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [deleteTarget, setDeleteTarget] = useState(null);

  const toast = useToast();

  const fetchCurricula = useCallback(async () => {
    setLoading(true);
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set('search', search.trim());
      if (statusFilter) params.set('status', statusFilter);
      const query = params.toString() ? `?${params.toString()}` : '';
      const data = await api.get(`/curricula${query}`);
      setCurricula(data.curricula || []);
    } catch (err) {
      toast.error(err.message || 'Failed to load curricula');
    } finally {
      setLoading(false);
    }
  }, [search, statusFilter, toast]);

  useEffect(() => {
    const timer = setTimeout(fetchCurricula, 200);
    return () => clearTimeout(timer);
  }, [fetchCurricula]);

  const handleDuplicate = async (id) => {
    try {
      await api.post(`/curricula/${id}/duplicate`, {});
      toast.success('Curriculum duplicated');
      fetchCurricula();
    } catch (err) {
      toast.error(err.message || 'Could not duplicate curriculum');
    }
  };

  const handleDelete = async () => {
    if (!deleteTarget) return;
    try {
      await api.delete(`/curricula/${deleteTarget.id}`);
      toast.success('Curriculum deleted');
      setDeleteTarget(null);
      fetchCurricula();
    } catch (err) {
      toast.error(err.message || 'Could not delete curriculum');
    }
  };

  const handleExport = async (id, format, title) => {
    try {
      const safe = (title || 'curriculum').toLowerCase().replace(/[^a-z0-9]+/g, '-');
      await api.download(`/export/${id}/${format}`, `${safe}.${format}`);
      toast.success(`Exported ${format.toUpperCase()} document`);
    } catch (err) {
      toast.error(err.message || 'Export failed');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Curricula Library
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Search, filter, duplicate, version, and export your saved curricula.
          </p>
        </div>

        <Link
          to="/generate"
          className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-4 py-2.5 text-sm font-semibold text-white shadow-glow transition-all"
        >
          <Plus className="h-4 w-4" />
          Generate Curriculum
        </Link>
      </div>

      <div className="glass-panel rounded-2xl p-4 flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="h-4 w-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="search"
            aria-label="Search curricula"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by course title, discipline, or industry domain..."
            className="w-full rounded-xl border border-slate-700 bg-navy-950 pl-10 pr-4 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring"
          />
        </div>

        <div className="flex items-center gap-2">
          <Filter className="h-4 w-4 text-slate-400 shrink-0" />
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-slate-700 bg-navy-950 px-3.5 py-2.5 text-sm text-slate-200 purple-ring"
          >
            <option value="">All Statuses</option>
            <option value="draft">Draft</option>
            <option value="published">Published</option>
          </select>
        </div>
      </div>

      {loading ? (
        <LoadingSpinner label="Loading curricula..." />
      ) : curricula.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No matching curricula found"
          description="Try clearing your filters or generate a new AI-powered curriculum."
          action={
            <Link
              to="/generate"
              className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-5 py-2.5 text-sm font-semibold text-white"
            >
              <Plus className="h-4 w-4" />
              Create Curriculum
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {curricula.map((item) => (
            <div
              key={item.id}
              className="glass-panel rounded-2xl p-5 flex flex-col justify-between gap-4 hover:border-purple-500/40 transition-all"
            >
              <div>
                <div className="flex items-start justify-between gap-2">
                  <Link
                    to={`/curricula/${item.id}`}
                    className="text-lg font-semibold text-white hover:text-purple-300 transition-colors"
                  >
                    {item.title}
                  </Link>
                  <Badge variant={item.status === 'published' ? 'emerald' : 'amber'}>
                    {item.status}
                  </Badge>
                </div>
                <p className="mt-1 text-sm text-slate-400">
                  {item.discipline} • {item.educational_level}
                </p>
                {item.description && (
                  <p className="mt-2.5 text-sm text-slate-300 line-clamp-2">
                    {item.description}
                  </p>
                )}
              </div>

              <div className="flex flex-wrap items-center justify-between gap-2 pt-3 border-t border-slate-800/80">
                <div className="flex items-center gap-2 text-xs text-slate-400">
                  <Badge variant="purple">v{item.current_version || 1}</Badge>
                  <span>{item.total_credits} Credits</span>
                  <span>•</span>
                  <span>{item.num_semesters} Semesters</span>
                </div>

                <div className="flex items-center gap-1.5">
                  <button
                    type="button"
                    onClick={() => handleExport(item.id, 'pdf', item.title)}
                    title="Export PDF"
                    className="rounded-lg border border-slate-700 bg-navy-950 p-2 text-slate-300 hover:text-white hover:border-purple-500/50 transition-colors"
                  >
                    <FileDown className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => handleDuplicate(item.id)}
                    title="Duplicate curriculum"
                    className="rounded-lg border border-slate-700 bg-navy-950 p-2 text-slate-300 hover:text-white hover:border-purple-500/50 transition-colors"
                  >
                    <Copy className="h-4 w-4" />
                  </button>
                  <button
                    type="button"
                    onClick={() => setDeleteTarget(item)}
                    title="Delete curriculum"
                    className="rounded-lg border border-slate-700 bg-navy-950 p-2 text-rose-400 hover:bg-rose-500/10 hover:border-rose-500/40 transition-colors"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Delete Curriculum"
      >
        <p className="text-sm text-slate-300">
          Are you sure you want to permanently delete{' '}
          <strong className="text-white">{deleteTarget?.title}</strong>? All semesters,
          learning outcomes, assessments, and version history will be removed.
        </p>
        <div className="mt-6 flex justify-end gap-3">
          <button
            type="button"
            onClick={() => setDeleteTarget(null)}
            className="rounded-xl border border-slate-700 px-4 py-2 text-sm font-medium text-slate-300 hover:bg-slate-800"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={handleDelete}
            className="rounded-xl bg-rose-600 hover:bg-rose-500 px-4 py-2 text-sm font-semibold text-white"
          >
            Delete Permanently
          </button>
        </div>
      </Modal>
    </div>
  );
}
