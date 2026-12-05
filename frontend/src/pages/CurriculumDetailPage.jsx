import { useCallback, useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import {
  ArrowLeft,
  Save,
  FileDown,
  Sparkles,
  History,
  CheckCircle2,
  BookOpen,
  Target,
  Briefcase,
  ClipboardCheck,
  Loader2,
  RotateCcw,
  Plus,
  Trash2,
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { Badge } from '../components/Badge';

const TABS = [
  { id: 'overview', label: 'Overview & Structure', icon: BookOpen },
  { id: 'outcomes', label: 'Learning Outcomes', icon: Target },
  { id: 'industry', label: 'Industry Alignment', icon: Briefcase },
  { id: 'assessments', label: 'Assessments & Rubrics', icon: ClipboardCheck },
  { id: 'versions', label: 'Versions & Sources', icon: History },
];

export function CurriculumDetailPage() {
  const { id } = useParams();
  const [curriculum, setCurriculum] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState('overview');
  const [aiBusy, setAiBusy] = useState('');
  const [assessmentForm, setAssessmentForm] = useState({
    difficulty: 'Intermediate',
    assessment_type: 'Mixed (MCQ, Short/Long Answer, Labs & Capstone)',
  });

  const toast = useToast();

  const loadCurriculum = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.get(`/curricula/${id}`);
      setCurriculum(data.curriculum);
    } catch (err) {
      toast.error(err.message || 'Failed to load curriculum');
    } finally {
      setLoading(false);
    }
  }, [id, toast]);

  useEffect(() => {
    loadCurriculum();
  }, [loadCurriculum]);

  const handleSave = async (createVersion = false) => {
    if (!curriculum) return;
    setSaving(true);
    try {
      const payload = {
        ...curriculum,
        create_version: createVersion,
        version_note: createVersion ? 'Manual snapshot from Curriculum Editor' : undefined,
      };
      const data = await api.put(`/curricula/${id}`, payload);
      setCurriculum(data.curriculum);
      toast.success(
        createVersion
          ? `Saved as version v${data.curriculum.current_version}`
          : 'Curriculum changes saved'
      );
    } catch (err) {
      toast.error(err.message || 'Failed to save changes');
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async (format) => {
    try {
      const safe = (curriculum?.title || 'curriculum')
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-');
      await api.download(`/export/${id}/${format}`, `${safe}.${format}`);
      toast.success(`Downloaded ${format.toUpperCase()} document`);
    } catch (err) {
      toast.error(err.message || `Export ${format.toUpperCase()} failed`);
    }
  };

  const regenerateOutcomes = async () => {
    setAiBusy('outcomes');
    try {
      const data = await api.post('/ai/generate-outcomes', { curriculum_id: Number(id) });
      setCurriculum(data.curriculum);
      toast.success('Learning outcomes regenerated with Bloom’s taxonomy');
    } catch (err) {
      toast.error(err.message || 'Failed to generate outcomes');
    } finally {
      setAiBusy('');
    }
  };

  const regenerateAlignment = async () => {
    setAiBusy('industry');
    try {
      const data = await api.post('/ai/industry-alignment', { curriculum_id: Number(id) });
      setCurriculum(data.curriculum);
      toast.success('Industry alignment updated');
    } catch (err) {
      toast.error(err.message || 'Failed to generate industry alignment');
    } finally {
      setAiBusy('');
    }
  };

  const generateAssessments = async () => {
    setAiBusy('assessments');
    try {
      const data = await api.post('/ai/generate-assessments', {
        curriculum_id: Number(id),
        difficulty: assessmentForm.difficulty,
        assessment_type: assessmentForm.assessment_type,
      });
      setCurriculum(data.curriculum);
      toast.success('Assessments and rubrics generated');
    } catch (err) {
      toast.error(err.message || 'Failed to generate assessments');
    } finally {
      setAiBusy('');
    }
  };

  const restoreVersion = async (versionId) => {
    try {
      const data = await api.post(`/curricula/${id}/versions/${versionId}/restore`, {});
      setCurriculum(data.curriculum);
      toast.success('Restored curriculum version');
    } catch (err) {
      toast.error(err.message || 'Could not restore version');
    }
  };

  const updateSemesterModuleTitle = (semIdx, modIdx, newTitle) => {
    setCurriculum((prev) => {
      const next = structuredClone(prev);
      next.semesters[semIdx].modules[modIdx].title = newTitle;
      return next;
    });
  };

  const addOutcome = () => {
    setCurriculum((prev) => ({
      ...prev,
      learning_outcomes: [
        ...(prev.learning_outcomes || []),
        {
          code: `CLO-${(prev.learning_outcomes?.length || 0) + 1}`,
          outcome_type: 'CLO',
          bloom_level: 'Apply',
          category: 'Skill-based',
          statement: 'Apply core course principles to design and validate practical solutions.',
        },
      ],
    }));
  };

  const removeOutcome = (idx) => {
    setCurriculum((prev) => ({
      ...prev,
      learning_outcomes: prev.learning_outcomes.filter((_, i) => i !== idx),
    }));
  };

  if (loading) {
    return <LoadingSpinner label="Loading curriculum workspace..." />;
  }

  if (!curriculum) {
    return (
      <div className="text-center py-16">
        <p className="text-slate-400">Curriculum not found.</p>
        <Link to="/curricula" className="text-purple-400 hover:underline mt-2 inline-block">
          Return to library
        </Link>
      </div>
    );
  }

  const industry = curriculum.industry_alignment || {};

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <Link
            to="/curricula"
            className="inline-flex items-center gap-1.5 text-xs font-medium text-slate-400 hover:text-purple-300 mb-2"
          >
            <ArrowLeft className="h-3.5 w-3.5" />
            Back to Curricula Library
          </Link>
          <div className="flex flex-wrap items-center gap-3">
            <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
              {curriculum.title}
            </h1>
            <Badge variant={curriculum.status === 'published' ? 'emerald' : 'amber'}>
              {curriculum.status}
            </Badge>
            <Badge variant="purple">v{curriculum.current_version || 1}</Badge>
          </div>
          <p className="mt-1 text-sm text-slate-400">
            {curriculum.discipline} • {curriculum.educational_level} • {curriculum.degree_program} • {curriculum.total_credits} Credits
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            aria-label="Curriculum status"
            value={curriculum.status}
            onChange={(e) =>
              setCurriculum((prev) => ({ ...prev, status: e.target.value }))
            }
            className="rounded-xl border border-slate-700 bg-navy-900 px-3 py-2 text-sm text-slate-200 purple-ring"
          >
            <option value="draft">Draft</option>
            <option value="published">Published</option>
          </select>

          <button
            type="button"
            onClick={() => handleExport('pdf')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-navy-900 hover:bg-navy-800 px-3.5 py-2 text-sm font-medium text-slate-200 transition-colors"
          >
            <FileDown className="h-4 w-4 text-purple-400" />
            PDF
          </button>

          <button
            type="button"
            onClick={() => handleExport('docx')}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-navy-900 hover:bg-navy-800 px-3.5 py-2 text-sm font-medium text-slate-200 transition-colors"
          >
            <FileDown className="h-4 w-4 text-sky-400" />
            DOCX
          </button>

          <button
            type="button"
            disabled={saving}
            onClick={() => handleSave(false)}
            className="inline-flex items-center gap-1.5 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-4 py-2 text-sm font-semibold text-white shadow-glow transition-all"
          >
            {saving ? <Loader2 className="h-4 w-4 animate-spin" /> : <Save className="h-4 w-4" />}
            Save
          </button>

          <button
            type="button"
            disabled={saving}
            onClick={() => handleSave(true)}
            className="inline-flex items-center gap-1.5 rounded-xl border border-purple-500/40 bg-purple-600/15 hover:bg-purple-600/25 px-3.5 py-2 text-sm font-medium text-purple-200 transition-colors"
          >
            <CheckCircle2 className="h-4 w-4" />
            Save Snapshot
          </button>
        </div>
      </div>

      {/* Tabs */}
      <div className="flex overflow-x-auto gap-2 border-b border-slate-800 pb-2">
        {TABS.map(({ id: tabId, label, icon: Icon }) => (
          <button
            key={tabId}
            type="button"
            onClick={() => setActiveTab(tabId)}
            className={`inline-flex items-center gap-2 rounded-xl px-4 py-2 text-sm font-medium whitespace-nowrap transition-all ${
              activeTab === tabId
                ? 'bg-purple-600/20 text-purple-200 border border-purple-500/40'
                : 'text-slate-400 hover:text-white hover:bg-navy-900'
            }`}
          >
            <Icon className="h-4 w-4" />
            {label}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <div className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="text-lg font-semibold text-white">Course Overview &amp; Objectives</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">
                  Course Title
                </label>
                <input
                  type="text"
                  value={curriculum.title || ''}
                  onChange={(e) =>
                    setCurriculum((prev) => ({ ...prev, title: e.target.value }))
                  }
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3.5 py-2 text-sm text-white purple-ring"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">
                  Evaluation Strategy
                </label>
                <input
                  type="text"
                  value={curriculum.evaluation_strategy || ''}
                  onChange={(e) =>
                    setCurriculum((prev) => ({
                      ...prev,
                      evaluation_strategy: e.target.value,
                    }))
                  }
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3.5 py-2 text-sm text-white purple-ring"
                />
              </div>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">
                Course Description
              </label>
              <textarea
                rows={3}
                value={curriculum.description || ''}
                onChange={(e) =>
                  setCurriculum((prev) => ({ ...prev, description: e.target.value }))
                }
                className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3.5 py-2 text-sm text-white purple-ring"
              />
            </div>

            {curriculum.course_objectives?.length > 0 && (
              <div>
                <h3 className="text-sm font-semibold text-slate-200 mb-2">
                  Course Objectives
                </h3>
                <ul className="list-disc pl-5 space-y-1 text-sm text-slate-300">
                  {curriculum.course_objectives.map((obj, idx) => (
                    <li key={idx}>{obj}</li>
                  ))}
                </ul>
              </div>
            )}
          </div>

          <div className="space-y-4">
            <h2 className="text-lg font-semibold text-white">
              Semester-Wise Curriculum Structure
            </h2>
            {(curriculum.semesters || []).map((sem, sIdx) => (
              <div key={sem.id || sIdx} className="glass-panel rounded-2xl p-6 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 pb-3">
                  <div>
                    <h3 className="text-base font-bold text-white">
                      Semester {sem.semester_number}: {sem.title}
                    </h3>
                    {sem.summary && (
                      <p className="text-xs text-slate-400 mt-0.5">{sem.summary}</p>
                    )}
                  </div>
                  <Badge variant="purple">{sem.total_hours || 0} Teaching Hours</Badge>
                </div>

                <div className="space-y-4">
                  {(sem.modules || []).map((mod, mIdx) => (
                    <div
                      key={mod.id || mIdx}
                      className="rounded-xl border border-slate-800 bg-navy-950/70 p-4 space-y-3"
                    >
                      <div className="flex flex-wrap items-center justify-between gap-3">
                        <input
                          type="text"
                          aria-label={`Module ${mIdx + 1} title`}
                          value={mod.title}
                          onChange={(e) =>
                            updateSemesterModuleTitle(sIdx, mIdx, e.target.value)
                          }
                          className="flex-1 min-w-[220px] rounded-lg border border-slate-800 bg-navy-900 px-3 py-1.5 text-sm font-semibold text-purple-200 purple-ring"
                        />
                        <span className="text-xs text-slate-400">
                          {mod.suggested_hours || 0} hrs
                        </span>
                      </div>

                      {mod.description && (
                        <p className="text-xs text-slate-400">{mod.description}</p>
                      )}

                      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                        {(mod.topics || []).map((topic, tIdx) => (
                          <div
                            key={topic.id || tIdx}
                            className="rounded-lg border border-slate-800/80 bg-navy-900/60 p-3 space-y-1.5"
                          >
                            <div className="flex items-center justify-between gap-2">
                              <span className="text-xs font-semibold text-white">
                                {topic.unit_name ? `${topic.unit_name}: ` : ''}
                                {topic.title}
                              </span>
                              <span className="text-[11px] text-slate-400">
                                {topic.teaching_hours || 0}h
                              </span>
                            </div>
                            {topic.subtopics?.length > 0 && (
                              <p className="text-xs text-slate-400">
                                Subtopics: {topic.subtopics.join(', ')}
                              </p>
                            )}
                            {topic.practical_activities?.length > 0 && (
                              <p className="text-xs text-emerald-300/90">
                                Labs/Practice: {topic.practical_activities.join('; ')}
                              </p>
                            )}
                            {topic.learning_resources?.length > 0 && (
                              <p className="text-xs text-sky-300/90">
                                Resources: {topic.learning_resources.join('; ')}
                              </p>
                            )}
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'outcomes' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-white">
                Course &amp; Program Learning Outcomes (Bloom&apos;s Taxonomy)
              </h2>
              <p className="text-xs text-slate-400">
                Measurable CLOs and PLOs categorized by knowledge, skill, and application domains.
              </p>
            </div>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={addOutcome}
                className="inline-flex items-center gap-1.5 rounded-xl border border-slate-700 bg-navy-900 px-3.5 py-2 text-xs font-medium text-slate-200 hover:bg-navy-800"
              >
                <Plus className="h-3.5 w-3.5" />
                Add Outcome
              </button>
              <button
                type="button"
                disabled={aiBusy === 'outcomes'}
                onClick={regenerateOutcomes}
                className="inline-flex items-center gap-1.5 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-4 py-2 text-xs font-semibold text-white shadow-glow"
              >
                {aiBusy === 'outcomes' ? (
                  <Loader2 className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <Sparkles className="h-3.5 w-3.5" />
                )}
                Regenerate with Groq AI
              </button>
            </div>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {(curriculum.learning_outcomes || []).map((lo, idx) => (
              <div key={lo.id || idx} className="glass-panel rounded-2xl p-5 space-y-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <Badge variant="purple">{lo.code || `LO-${idx + 1}`}</Badge>
                    <Badge variant={lo.outcome_type === 'PLO' ? 'sky' : 'emerald'}>
                      {lo.outcome_type || 'CLO'}
                    </Badge>
                    <Badge variant="amber">{lo.bloom_level || 'Apply'}</Badge>
                  </div>
                  <button
                    type="button"
                    aria-label="Remove learning outcome"
                    onClick={() => removeOutcome(idx)}
                    className="text-slate-500 hover:text-rose-400"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
                <textarea
                  rows={2}
                  value={lo.statement || ''}
                  onChange={(e) => {
                    const val = e.target.value;
                    setCurriculum((prev) => {
                      const next = structuredClone(prev);
                      next.learning_outcomes[idx].statement = val;
                      return next;
                    });
                  }}
                  className="w-full rounded-xl border border-slate-800 bg-navy-950 px-3 py-2 text-sm text-slate-200 purple-ring"
                />
                <p className="text-xs text-slate-400">
                  Domain: {lo.category || 'Application-based'}
                </p>
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'industry' && (
        <div className="space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h2 className="text-lg font-semibold text-white">
                Industry Alignment Engine
              </h2>
              <p className="text-xs text-slate-400">
                AI-synthesized industry recommendations are explicitly labeled as advisory insights.
              </p>
            </div>
            <button
              type="button"
              disabled={aiBusy === 'industry'}
              onClick={regenerateAlignment}
              className="inline-flex items-center gap-1.5 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-4 py-2 text-xs font-semibold text-white shadow-glow"
            >
              {aiBusy === 'industry' ? (
                <Loader2 className="h-3.5 w-3.5 animate-spin" />
              ) : (
                <Sparkles className="h-3.5 w-3.5" />
              )}
              Refresh Industry Analysis
            </button>
          </div>

          <div className="rounded-xl border border-purple-500/30 bg-purple-500/5 px-4 py-3 text-xs text-purple-200 flex items-center justify-between gap-2">
            <span>
              <strong>Provenance Notice:</strong> Items below are AI-generated industry recommendations unless grounded by your uploaded Knowledge Base standards.
            </span>
            <Badge variant="purple">AI Recommendation</Badge>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {[
              { title: 'Technical Skills', items: industry.technical_skills, variant: 'purple' },
              { title: 'Emerging Technologies', items: industry.emerging_technologies, variant: 'sky' },
              { title: 'Recommended Tools', items: industry.recommended_tools, variant: 'emerald' },
              { title: 'Career Opportunities', items: industry.career_opportunities, variant: 'amber' },
            ].map((section) => (
              <div key={section.title} className="glass-panel rounded-2xl p-5 space-y-3">
                <h3 className="text-sm font-semibold text-white">{section.title}</h3>
                <div className="flex flex-wrap gap-2">
                  {(section.items || []).map((tag, i) => (
                    <Badge key={i} variant={section.variant}>
                      {typeof tag === 'string' ? tag : tag.name || JSON.stringify(tag)}
                    </Badge>
                  ))}
                </div>
              </div>
            ))}
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="glass-panel rounded-2xl p-5 space-y-2">
              <h3 className="text-sm font-semibold text-white">Industry Applications</h3>
              <ul className="list-disc pl-5 text-sm text-slate-300 space-y-1">
                {(industry.industry_applications || []).map((appItem, i) => (
                  <li key={i}>{appItem}</li>
                ))}
              </ul>
            </div>
            <div className="glass-panel rounded-2xl p-5 space-y-2">
              <h3 className="text-sm font-semibold text-white">
                Skill Gap Analysis &amp; Suggested Improvements
              </h3>
              <p className="text-sm text-slate-300 leading-relaxed">
                {industry.skill_gap_analysis || 'No skill gap summary generated yet.'}
              </p>
              {industry.suggested_improvements?.length > 0 && (
                <ul className="list-disc pl-5 text-xs text-purple-300 space-y-1 pt-2">
                  {industry.suggested_improvements.map((imp, i) => (
                    <li key={i}>{imp}</li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </div>
      )}

      {activeTab === 'assessments' && (
        <div className="space-y-5">
          <div className="glass-panel rounded-2xl p-5 flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 flex-1">
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">
                  Assessment Difficulty
                </label>
                <select
                  value={assessmentForm.difficulty}
                  onChange={(e) =>
                    setAssessmentForm((prev) => ({ ...prev, difficulty: e.target.value }))
                  }
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white purple-ring"
                >
                  <option>Beginner</option>
                  <option>Intermediate</option>
                  <option>Advanced</option>
                </select>
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-400 mb-1">
                  Assessment Type
                </label>
                <select
                  value={assessmentForm.assessment_type}
                  onChange={(e) =>
                    setAssessmentForm((prev) => ({
                      ...prev,
                      assessment_type: e.target.value,
                    }))
                  }
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white purple-ring"
                >
                  <option>Mixed (MCQ, Short/Long Answer, Labs &amp; Capstone)</option>
                  <option>Multiple-Choice Questions</option>
                  <option>Short &amp; Long Answer Exam</option>
                  <option>Practical Assignments &amp; Laboratory Exercises</option>
                  <option>Mini-Projects &amp; Capstone Projects</option>
                </select>
              </div>
            </div>
            <button
              type="button"
              disabled={aiBusy === 'assessments'}
              onClick={generateAssessments}
              className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-5 py-2.5 text-sm font-semibold text-white shadow-glow"
            >
              {aiBusy === 'assessments' ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              Generate Assessments
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {(curriculum.assessments || []).map((item, idx) => (
              <div key={item.id || idx} className="glass-panel rounded-2xl p-5 space-y-2.5">
                <div className="flex items-center justify-between gap-2">
                  <Badge variant="purple">{item.assessment_type}</Badge>
                  <Badge variant="amber">{item.difficulty || 'Intermediate'}</Badge>
                </div>
                <h3 className="text-base font-semibold text-white">{item.title}</h3>
                <p className="text-sm text-slate-300 leading-relaxed whitespace-pre-wrap">
                  {item.prompt}
                </p>
                {item.options?.length > 0 && (
                  <ul className="list-disc pl-5 text-xs text-slate-400 space-y-0.5">
                    {item.options.map((opt, oIdx) => (
                      <li key={oIdx}>{opt}</li>
                    ))}
                  </ul>
                )}
                {item.rubric && (
                  <div className="rounded-xl bg-navy-950 border border-slate-800 p-3 text-xs text-slate-300">
                    <span className="font-semibold text-purple-300">Rubric: </span>
                    {typeof item.rubric === 'string'
                      ? item.rubric
                      : JSON.stringify(item.rubric)}
                  </div>
                )}
              </div>
            ))}
          </div>
        </div>
      )}

      {activeTab === 'versions' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="text-lg font-semibold text-white">Version History</h2>
            {(curriculum.versions || []).length === 0 ? (
              <p className="text-sm text-slate-400">No snapshots saved yet.</p>
            ) : (
              <div className="space-y-3">
                {curriculum.versions.map((ver) => (
                  <div
                    key={ver.id}
                    className="flex items-center justify-between gap-3 rounded-xl border border-slate-800 bg-navy-950/70 p-3.5"
                  >
                    <div>
                      <div className="flex items-center gap-2">
                        <Badge variant="purple">v{ver.version_number}</Badge>
                        <span className="text-sm font-medium text-white">
                          {ver.change_summary || 'Curriculum snapshot'}
                        </span>
                      </div>
                      <p className="text-xs text-slate-500 mt-1">
                        {new Date(ver.created_at).toLocaleString()}
                      </p>
                    </div>
                    <button
                      type="button"
                      onClick={() => restoreVersion(ver.id)}
                      className="inline-flex items-center gap-1 rounded-lg border border-slate-700 px-3 py-1.5 text-xs font-medium text-slate-300 hover:text-white hover:border-purple-500/50"
                    >
                      <RotateCcw className="h-3.5 w-3.5" />
                      Restore
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="glass-panel rounded-2xl p-6 space-y-4">
            <h2 className="text-lg font-semibold text-white">
              RAG Reference Sources Used
            </h2>
            {(curriculum.rag_references || []).length === 0 ? (
              <p className="text-sm text-slate-400">
                No Knowledge Base documents were attached during generation.
              </p>
            ) : (
              <div className="space-y-3">
                {curriculum.rag_references.map((ref, idx) => (
                  <div
                    key={idx}
                    className="rounded-xl border border-slate-800 bg-navy-950/70 p-3.5 space-y-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="text-sm font-semibold text-purple-300">
                        {ref.title || ref.filename}
                      </span>
                      <Badge variant="sky">{ref.source_engine}</Badge>
                    </div>
                    <p className="text-xs text-slate-400 line-clamp-3">{ref.excerpt}</p>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
