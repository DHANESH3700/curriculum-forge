import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  BookOpen,
  CheckCircle2,
  FileEdit,
  Sparkles,
  Plus,
  ArrowUpRight,
  Clock,
  Database,
  Activity,
} from 'lucide-react';
import { api } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';
import { Badge } from '../components/Badge';

export function DashboardPage() {
  const { user } = useAuth();
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const res = await api.get('/dashboard/stats');
        if (active) setData(res);
      } catch (err) {
        if (active) setError(err.message || 'Failed to load dashboard data');
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <LoadingSpinner label="Loading workspace telemetry..." />;
  }

  const stats = data?.stats || {
    total_curricula: 0,
    published_curricula: 0,
    draft_curricula: 0,
    total_ai_generations: 0,
    total_documents: 0,
  };
  const recentCurricula = data?.recent_curricula || [];
  const recentActivities = data?.recent_activities || [];

  const statCards = [
    {
      label: 'Total Curricula',
      value: stats.total_curricula,
      icon: BookOpen,
      accent: 'text-purple-400 bg-purple-500/15 border-purple-500/30',
    },
    {
      label: 'Published',
      value: stats.published_curricula,
      icon: CheckCircle2,
      accent: 'text-emerald-400 bg-emerald-500/15 border-emerald-500/30',
    },
    {
      label: 'Drafts',
      value: stats.draft_curricula,
      icon: FileEdit,
      accent: 'text-amber-400 bg-amber-500/15 border-amber-500/30',
    },
    {
      label: 'AI Generations',
      value: stats.total_ai_generations,
      icon: Sparkles,
      accent: 'text-sky-400 bg-sky-500/15 border-sky-500/30',
    },
  ];

  return (
    <div className="space-y-8">
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Welcome back, {user?.full_name?.split(' ')[0] || 'Educator'}
          </h1>
          <p className="mt-1 text-sm text-slate-400">
            Design, align, and export industry-ready academic curricula from your AI workspace.
          </p>
        </div>

        <div className="flex items-center gap-3">
          <Link
            to="/knowledge"
            className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-navy-900 hover:bg-navy-800 px-4 py-2.5 text-sm font-medium text-slate-200 transition-colors"
          >
            <Database className="h-4 w-4 text-purple-400" />
            {stats.total_documents} RAG Docs
          </Link>
          <Link
            to="/generate"
            className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-4 py-2.5 text-sm font-semibold text-white shadow-glow transition-all"
          >
            <Plus className="h-4 w-4" />
            New Curriculum
          </Link>
        </div>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200"
        >
          {error}
        </div>
      )}

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {statCards.map(({ label, value, icon: Icon, accent }) => (
          <div key={label} className="glass-panel rounded-2xl p-5">
            <div className="flex items-center justify-between">
              <span className="text-sm font-medium text-slate-400">{label}</span>
              <div
                className={`h-9 w-9 rounded-xl border flex items-center justify-center ${accent}`}
              >
                <Icon className="h-4 w-4" />
              </div>
            </div>
            <p className="mt-3 text-3xl font-bold text-white">{value}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">Recently Created Curricula</h2>
            <Link
              to="/curricula"
              className="text-sm font-medium text-purple-400 hover:text-purple-300 inline-flex items-center gap-1"
            >
              View all <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>

          {recentCurricula.length === 0 ? (
            <EmptyState
              icon={Sparkles}
              title="No curricula designed yet"
              description="Provide your course requirements and let Groq + RAG generate a complete, structured curriculum."
              action={
                <Link
                  to="/generate"
                  className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-5 py-2.5 text-sm font-semibold text-white shadow-glow"
                >
                  <Plus className="h-4 w-4" />
                  Generate First Curriculum
                </Link>
              }
            />
          ) : (
            <div className="space-y-3">
              {recentCurricula.map((item) => (
                <Link
                  key={item.id}
                  to={`/curricula/${item.id}`}
                  className="block glass-panel rounded-2xl p-5 hover:border-purple-500/40 transition-all"
                >
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <div className="flex items-center gap-2.5">
                        <h3 className="text-base font-semibold text-white">
                          {item.title}
                        </h3>
                        <Badge
                          variant={item.status === 'published' ? 'emerald' : 'amber'}
                        >
                          {item.status}
                        </Badge>
                      </div>
                      <p className="mt-1 text-sm text-slate-400">
                        {item.discipline} • {item.educational_level} • {item.semesters_count || item.num_semesters} Semesters
                      </p>
                    </div>
                    <span className="text-xs text-slate-500 flex items-center gap-1">
                      <Clock className="h-3.5 w-3.5" />
                      v{item.current_version || 1}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>

        <div className="space-y-4">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <Activity className="h-4 w-4 text-purple-400" />
            Recent Activity
          </h2>
          <div className="glass-panel rounded-2xl p-5">
            {recentActivities.length === 0 ? (
              <p className="text-sm text-slate-400 py-4 text-center">
                No recent activity recorded yet.
              </p>
            ) : (
              <ul className="space-y-4">
                {recentActivities.map((act, idx) => (
                  <li
                    key={`${act.id || idx}`}
                    className="flex items-start gap-3 border-b border-slate-800/80 last:border-0 pb-3 last:pb-0"
                  >
                    <span className="mt-1.5 h-2 w-2 rounded-full bg-purple-400 shrink-0" />
                    <div className="min-w-0">
                      <p className="text-sm text-slate-200 leading-snug">
                        {act.description}
                      </p>
                      <p className="mt-0.5 text-xs text-slate-500">
                        {act.timestamp ? new Date(act.timestamp).toLocaleString() : ''}
                      </p>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}
