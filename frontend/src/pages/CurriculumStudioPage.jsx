import { useCallback, useEffect, useRef, useState } from 'react';
import {
  CheckCircle2,
  ClipboardCheck,
  Download,
  Network,
  ShieldCheck,
  Users,
  AlertTriangle,
  CalendarDays,
  Wand2,
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingSpinner } from '../components/LoadingSpinner';

const TABS = [
  { id: 'coverage', label: 'Coverage Matrix', icon: Network },
  { id: 'accreditation', label: 'Accreditation', icon: ShieldCheck },
  { id: 'quality', label: 'Quality Checks', icon: AlertTriangle },
  { id: 'review', label: 'Collaborative Review', icon: Users },
  { id: 'integration', label: 'LMS & Calendar', icon: CalendarDays },
];

export function CurriculumStudioPage() {
  const [curricula, setCurricula] = useState([]);
  const [curriculumId, setCurriculumId] = useState('');
  const [tab, setTab] = useState('coverage');
  const [data, setData] = useState(null);
  const featureRequestId = useRef(0);
  const [accreditationReport, setAccreditationReport] = useState(null);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [framework, setFramework] = useState('ABET');
  const [review, setReview] = useState({
    reviewer_name: '',
    reviewer_email: '',
    status: 'pending',
    section: 'General',
    comment: '',
  });
  const toast = useToast();

  const loadCurricula = useCallback(async () => {
    try {
      const result = await api.get('/curricula');
      setCurricula(result.curricula || []);
      if (!curriculumId && result.curricula?.length) {
        setCurriculumId(String(result.curricula[0].id));
      }
    } catch (err) {
      toast.error(err.message || 'Could not load curricula');
    } finally {
      setLoading(false);
    }
  }, [curriculumId, toast]);

  useEffect(() => {
    loadCurricula();
  }, [loadCurricula]);

  const loadFeature = useCallback(async (featureTab = tab) => {
    const requestId = ++featureRequestId.current;
    if (!curriculumId) {
      setData(null);
      setBusy(false);
      return;
    }
    setData(null);
    setBusy(true);
    try {
      let result = null;
      if (featureTab === 'coverage') {
        result = await api.get(`/features/${curriculumId}/coverage`);
      } else if (featureTab === 'quality') {
        result = await api.get(`/features/${curriculumId}/quality`);
      } else if (featureTab === 'review') {
        result = await api.get(`/features/${curriculumId}/reviews`);
      }
      if (requestId === featureRequestId.current) setData(result);
    } catch (err) {
      if (requestId === featureRequestId.current) {
        toast.error(err.message || 'Could not load feature data');
      }
    } finally {
      if (requestId === featureRequestId.current) setBusy(false);
    }
  }, [curriculumId, tab, toast]);

  useEffect(() => {
    loadFeature(tab);
  }, [curriculumId, tab, loadFeature]);

  const generateAccreditation = async () => {
    setBusy(true);
    try {
      const result = await api.post(`/features/${curriculumId}/accreditation`, { framework });
      const report = result?.report || result;
      if (!report || !Array.isArray(report.items)) {
        throw new Error('The server response did not include an accreditation report.');
      }
      setAccreditationReport(report);
      toast.success(`${framework} report generated`);
    } catch (err) {
      toast.error(err.message || 'Accreditation report failed');
    } finally {
      setBusy(false);
    }
  };

  const submitReview = async (e) => {
    e.preventDefault();
    setBusy(true);
    try {
      await api.post(`/features/${curriculumId}/reviews`, review);
      setReview({ reviewer_name: '', reviewer_email: '', status: 'pending', section: 'General', comment: '' });
      await loadFeature('review');
      toast.success('Review assigned');
    } catch (err) {
      toast.error(err.message || 'Could not create review');
    } finally {
      setBusy(false);
    }
  };

  const updateReviewStatus = async (reviewId, status) => {
    const item = data.reviews.find((r) => r.id === reviewId);
    if (!item) return;
    try {
      await api.put(`/features/${curriculumId}/reviews/${reviewId}`, { ...item, status });
      await loadFeature('review');
      toast.success('Review status updated');
    } catch (err) {
      toast.error(err.message || 'Could not update review');
    }
  };

  if (loading) return <LoadingSpinner label="Loading curriculum studio..." />;

  return (
    <div className="space-y-6">
      <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
        <div>
          <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1 text-xs font-medium text-purple-300 mb-2">
            <ClipboardCheck className="h-3.5 w-3.5" />
            Accreditation & Review Studio
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white">Curriculum Quality Studio</h1>
        </div>
        <select
          aria-label="Selected curriculum"
          value={curriculumId}
          onChange={(e) => {
            featureRequestId.current += 1;
            setAccreditationReport(null);
            setData(null);
            setCurriculumId(e.target.value);
          }}
          className="rounded-xl border border-slate-700 bg-navy-950 px-4 py-2.5 text-sm text-white purple-ring"
        >
          {curricula.map((curriculum) => (
            <option key={curriculum.id} value={curriculum.id}>{curriculum.title}</option>
          ))}
        </select>
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-800 pb-3">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              featureRequestId.current += 1;
              setData(null);
              setTab(id);
            }}
            className={`inline-flex items-center gap-2 rounded-xl px-3 py-2 text-xs font-semibold ${tab === id ? 'bg-purple-600/20 text-purple-200 border border-purple-500/40' : 'text-slate-400 hover:text-white border border-transparent'}`}
          >
            <Icon className="h-4 w-4" /> {label}
          </button>
        ))}
      </div>

      {busy && <p className="text-xs text-purple-300">Working...</p>}

      {tab === 'coverage' && data && (
        <div className="glass-panel rounded-2xl p-5 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-white">Outcome Coverage</h2>
            <span className="text-2xl font-bold text-purple-300">{data.score}%</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-slate-400"><tr><th className="p-2">Outcome</th><th className="p-2">Bloom</th><th className="p-2">Modules</th><th className="p-2">Assessments</th></tr></thead>
              <tbody>
                {data.rows.map((row) => (
                  <tr key={row.code} className="border-t border-slate-800">
                    <td className="p-2"><b className="text-purple-300">{row.code}</b><p className="text-slate-300 text-xs">{row.statement}</p></td>
                    <td className="p-2 text-slate-300">{row.bloom_level}</td>
                    <td className="p-2 text-slate-300">{row.modules.join(', ') || '—'}</td>
                    <td className="p-2 text-slate-300">{row.assessments.join(', ') || '—'}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {tab === 'accreditation' && (
        <div className="glass-panel rounded-2xl p-5 space-y-4">
          <div className="flex flex-wrap items-end gap-3">
            <div>
              <label htmlFor="accreditation-framework" className="block text-xs text-slate-400 mb-1">Framework</label>
              <select id="accreditation-framework" value={framework} onChange={(e) => {
                setFramework(e.target.value);
                setAccreditationReport(null);
              }} className="rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white">
                <option>ABET</option><option>NAAC</option><option>QAA</option><option>CUSTOM</option>
              </select>
            </div>
            <button type="button" onClick={generateAccreditation} className="rounded-xl bg-purple-600 px-4 py-2 text-sm font-semibold text-white"><Wand2 className="inline h-4 w-4 mr-2" />Generate report</button>
          </div>
          {accreditationReport && (
            <section aria-label={`${accreditationReport.framework} accreditation report`} className="space-y-3 border-t border-slate-800 pt-4">
              <div className="flex justify-between"><b className="text-white">{accreditationReport.framework} compliance readiness</b><b className="text-purple-300">{accreditationReport.score}%</b></div>
              {accreditationReport.items.map((item) => (
                <div key={item.criterion} className="rounded-xl border border-slate-800 p-3">
                  <p className={item.status === 'met' ? 'text-emerald-300' : 'text-amber-300'}>{item.status === 'met' ? 'Met' : 'Gap'} — {item.criterion}</p>
                  <p className="text-xs text-slate-400 mt-1">{item.note}</p>
                </div>
              ))}
              <p className="text-xs text-slate-500">{accreditationReport.disclaimer}</p>
            </section>
          )}
        </div>
      )}

      {tab === 'quality' && data && (
        <div className="glass-panel rounded-2xl p-5 space-y-4">
          <div className="flex justify-between"><h2 className="font-semibold text-white">Curriculum Health</h2><span className="text-2xl font-bold text-purple-300">{data.score}%</span></div>
          {data.findings.length === 0 ? (
            <p className="text-emerald-300 flex items-center gap-2"><CheckCircle2 className="h-4 w-4" />No structural issues detected.</p>
          ) : data.findings.map((finding) => (
            <div key={finding.code} className="rounded-xl border border-slate-800 p-3">
              <b className={finding.severity === 'critical' ? 'text-rose-300' : finding.severity === 'warning' ? 'text-amber-300' : 'text-sky-300'}>{finding.code}</b>
              <p className="text-sm text-slate-300 mt-1">{finding.message}</p>
            </div>
          ))}
        </div>
      )}

      {tab === 'review' && data && (
        <div className="grid lg:grid-cols-2 gap-6">
          <form onSubmit={submitReview} className="glass-panel rounded-2xl p-5 space-y-3">
            <h2 className="font-semibold text-white">Add Reviewer / Comment</h2>
            {[
              ['reviewer_name', 'Reviewer name'],
              ['reviewer_email', 'Reviewer email'],
            ].map(([key, label]) => (
              <div key={key}>
                <label className="block text-xs text-slate-400 mb-1">{label}</label>
                <input value={review[key]} onChange={(e) => setReview((p) => ({ ...p, [key]: e.target.value }))} required className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white" />
              </div>
            ))}
            <select value={review.status} onChange={(e) => setReview((p) => ({ ...p, status: e.target.value }))} className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white">
              <option value="pending">Pending</option><option value="in_review">In review</option><option value="approved">Approved</option><option value="changes_requested">Changes requested</option>
            </select>
            <textarea value={review.comment} onChange={(e) => setReview((p) => ({ ...p, comment: e.target.value }))} placeholder="Review comment..." rows={3} className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white" />
            <button type="submit" className="rounded-xl bg-purple-600 px-4 py-2 text-sm font-semibold text-white">Save review</button>
          </form>
          <div className="glass-panel rounded-2xl p-5 space-y-3">
            <h2 className="font-semibold text-white">Review Activity</h2>
            {data.reviews?.length ? data.reviews.map((item) => (
              <div key={item.id} className="rounded-xl border border-slate-800 p-3 space-y-2">
                <div className="flex justify-between gap-3"><b className="text-white">{item.reviewer_name}</b><span className="text-xs text-purple-300">{item.status}</span></div>
                <p className="text-xs text-slate-400">{item.reviewer_email} · {item.section}</p>
                {item.comment && <p className="text-sm text-slate-300">{item.comment}</p>}
                <select aria-label={`Status for ${item.reviewer_name}`} value={item.status} onChange={(e) => updateReviewStatus(item.id, e.target.value)} className="rounded-lg border border-slate-700 bg-navy-950 px-2 py-1 text-xs text-white">
                  <option value="pending">Pending</option><option value="in_review">In review</option><option value="approved">Approved</option><option value="changes_requested">Changes requested</option>
                </select>
              </div>
            )) : <p className="text-sm text-slate-500">No reviewers or comments yet.</p>}
          </div>
        </div>
      )}

      {tab === 'integration' && curriculumId && (
        <div className="glass-panel rounded-2xl p-5">
          <h2 className="font-semibold text-white mb-4">Export for external tools</h2>
          <div className="grid sm:grid-cols-2 gap-3">
            <button type="button" onClick={() => api.download(`/features/${curriculumId}/export/calendar`, 'curriculum.ics')} className="rounded-xl border border-slate-700 p-4 text-left hover:border-purple-500/50">
              <Download className="h-5 w-5 text-purple-400 mb-2" /><b className="block text-white">Calendar (.ics)</b><span className="text-xs text-slate-400">Import scheduled sessions into Outlook or Google Calendar.</span>
            </button>
            <button type="button" onClick={() => api.download(`/features/${curriculumId}/export/canvas`, 'curriculum-canvas.csv')} className="rounded-xl border border-slate-700 p-4 text-left hover:border-purple-500/50">
              <Download className="h-5 w-5 text-purple-400 mb-2" /><b className="block text-white">Canvas Module CSV</b><span className="text-xs text-slate-400">Use the module/topic structure for LMS course setup.</span>
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
