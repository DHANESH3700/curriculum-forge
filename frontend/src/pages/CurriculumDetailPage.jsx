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
  CalendarDays,
  Loader2,
  RotateCcw,
  Plus,
  Trash2,
  ArrowUp,
  ArrowDown,
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { Badge } from '../components/Badge';

const TABS = [
  { id: 'overview', label: 'Overview & Structure', icon: BookOpen },
  { id: 'schedule', label: 'Timetable', icon: CalendarDays },
  { id: 'outcomes', label: 'Learning Outcomes', icon: Target },
  { id: 'industry', label: 'Industry Alignment', icon: Briefcase },
  { id: 'assessments', label: 'Question Bank', icon: ClipboardCheck },
  { id: 'versions', label: 'Versions & Sources', icon: History },
];

const formatScheduleDate = (value) =>
  new Intl.DateTimeFormat(undefined, {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  }).format(new Date(`${value}T00:00:00`));

export function CurriculumDetailPage() {
  const { id } = useParams();
  const [curriculum, setCurriculum] = useState(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [activeTab, setActiveTab] = useState('overview');
  const [aiBusy, setAiBusy] = useState('');
  const [selectedSemester, setSelectedSemester] = useState('');
  const [questionBank, setQuestionBank] = useState(null);
  const [questionTemplates, setQuestionTemplates] = useState([]);
  const [templateName, setTemplateName] = useState('');
  const [selectedQuestionTemplate, setSelectedQuestionTemplate] = useState('');
  const [questionBankSettings, setQuestionBankSettings] = useState({
    difficulty_balance: 'balanced',
    bloom_focus: 'balanced',
    chapter_weights: {},
  });
  const [paperVariants, setPaperVariants] = useState('3');
  const [examPapers, setExamPapers] = useState([]);
  const [manualPaperSelection, setManualPaperSelection] = useState({ short: [], long: [] });
  const [editingQuestion, setEditingQuestion] = useState(null);
  const [questionDraft, setQuestionDraft] = useState(null);

  const toast = useToast();

  const loadCurriculum = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.get(`/curricula/${id}`);
      setCurriculum(data.curriculum);
      const firstSemester = data.curriculum.semesters?.[0];
      setSelectedSemester(String(firstSemester?.semester_number || ''));
      setQuestionBank(null);
      setExamPapers([]);
      setManualPaperSelection({ short: [], long: [] });
      setQuestionBankSettings((prev) => ({
        ...prev,
        chapter_weights: Object.fromEntries(
          (firstSemester?.modules || []).map((module) => [module.title, 1])
        ),
      }));
    } catch (err) {
      toast.error(err.message || 'Failed to load curriculum');
    } finally {
      setLoading(false);
    }
  }, [id, toast]);

  useEffect(() => {
    loadCurriculum();
  }, [loadCurriculum]);

  useEffect(() => {
    if (!selectedSemester) return undefined;
    let cancelled = false;
    Promise.all([
      api.get(`/curricula/${id}/question-bank?semester_number=${selectedSemester}`),
      api.get(`/curricula/${id}/question-bank/papers?semester_number=${selectedSemester}`),
    ])
      .then(([bankResult, paperResult]) => {
        if (!cancelled) {
          setQuestionBank(bankResult.question_bank);
          setExamPapers(paperResult.papers || []);
        }
      })
      .catch((err) => {
        if (!cancelled) toast.error(err.message || 'Failed to load question bank');
      });
    return () => {
      cancelled = true;
    };
  }, [id, selectedSemester, toast]);

  useEffect(() => {
    api.get('/question-bank/templates')
      .then((result) => setQuestionTemplates(result.templates || []))
      .catch((err) => toast.error(err.message || 'Could not load question templates'));
  }, []);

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

  const generateQuestionBank = async () => {
    if (!selectedSemester) {
      toast.warning('This curriculum has no semester to generate questions for.');
      return;
    }
    setAiBusy('assessments');
    try {
      const data = await api.post(`/curricula/${id}/question-bank`, {
        semester_number: Number(selectedSemester),
        ...questionBankSettings,
      });
      setQuestionBank(data.question_bank);
      setExamPapers([]);
      setManualPaperSelection({ short: [], long: [] });
      toast.success('Semester question bank generated and saved');
    } catch (err) {
      toast.error(err.message || 'Failed to generate question bank');
    } finally {
      setAiBusy('');
    }
  };

  const saveQuestionTemplate = async () => {
    if (!templateName.trim()) {
      toast.warning('Enter a name for this question template.');
      return;
    }
    try {
      const result = await api.post('/question-bank/templates', {
        title: templateName.trim(),
        settings: questionBankSettings,
      });
      setQuestionTemplates((prev) => [...prev, result.template]);
      setTemplateName('');
      toast.success('Question-generation template saved');
    } catch (err) {
      toast.error(err.message || 'Could not save template');
    }
  };

  const applyQuestionTemplate = (templateId) => {
    const template = questionTemplates.find((item) => String(item.id) === templateId);
    if (!template) return;
    const settings = template.settings || {};
    setQuestionBankSettings((prev) => ({
      ...prev,
      ...settings,
      chapter_weights: {
        ...prev.chapter_weights,
        ...(settings.chapter_weights || {}),
      },
    }));
    toast.success(`Applied "${template.title}" settings`);
  };

  const deleteQuestionTemplate = async (templateId) => {
    try {
      await api.delete(`/question-bank/templates/${templateId}`);
      setQuestionTemplates((prev) => prev.filter((item) => item.id !== templateId));
      toast.success('Template deleted');
    } catch (err) {
      toast.error(err.message || 'Could not delete template');
    }
  };

  const persistQuestion = async (section, question, changes) => {
    try {
      const result = await api.put(
        `/curricula/${id}/question-bank/questions/${section}/${question.number}?semester_number=${selectedSemester}`,
        changes
      );
      setQuestionBank(result.question_bank);
      setEditingQuestion(null);
      setQuestionDraft(null);
      toast.success('Question saved');
    } catch (err) {
      toast.error(err.message || 'Could not save question');
    }
  };

  const markQuestionSetReviewed = async (section, approved) => {
    try {
      const result = await api.put(`/curricula/${id}/question-bank/review`, {
        semester_number: Number(selectedSemester),
        section,
        approved,
      });
      setQuestionBank(result.question_bank);
      toast.success(approved ? 'Questions marked as reviewed' : 'Review marks cleared');
    } catch (err) {
      toast.error(err.message || 'Could not update question review status');
    }
  };

  const regenerateQuestion = async (section, question) => {
    setAiBusy(`question-${section}-${question.number}`);
    try {
      const result = await api.post(
        `/curricula/${id}/question-bank/questions/${section}/${question.number}/regenerate?semester_number=${selectedSemester}`,
        {}
      );
      setQuestionBank(result.question_bank);
      toast.success('Question regenerated');
    } catch (err) {
      toast.error(err.message || 'Could not regenerate question');
    } finally {
      setAiBusy('');
    }
  };

  const moveQuestion = async (section, index, offset) => {
    const questions = [...(questionBank?.[section] || [])];
    const targetIndex = index + offset;
    if (targetIndex < 0 || targetIndex >= questions.length) return;
    [questions[index], questions[targetIndex]] = [questions[targetIndex], questions[index]];
    try {
      const result = await api.put(`/curricula/${id}/question-bank/reorder`, {
        semester_number: Number(selectedSemester),
        section,
        order: questions.map((item) => item.number),
      });
      setQuestionBank(result.question_bank);
    } catch (err) {
      toast.error(err.message || 'Could not reorder questions');
    }
  };

  const buildExamPapers = async () => {
    try {
      const result = await api.post(`/curricula/${id}/question-bank/papers`, {
        semester_number: Number(selectedSemester),
        variants: Number(paperVariants),
      });
      setExamPapers((prev) => [...result.papers, ...prev]);
      toast.success(`${result.papers.length} balanced paper version(s) created`);
    } catch (err) {
      toast.error(err.message || 'Could not build exam papers');
    }
  };

  const buildSelectedExamPaper = async () => {
    if (manualPaperSelection.short.length !== 10 || manualPaperSelection.long.length !== 5) {
      toast.warning('Select exactly 10 short and 5 long questions for a 70-mark paper.');
      return;
    }
    try {
      const result = await api.post(`/curricula/${id}/question-bank/papers`, {
        semester_number: Number(selectedSemester),
        variants: 1,
        title: `Custom - ${curriculum.title}`,
        question_numbers: manualPaperSelection,
      });
      setExamPapers((prev) => [...result.papers, ...prev]);
      setManualPaperSelection({ short: [], long: [] });
      toast.success('Custom exam paper created');
    } catch (err) {
      toast.error(err.message || 'Could not build selected exam paper');
    }
  };

  const downloadQuestionExport = async (format) => {
    try {
      const isQti = format === 'qti';
      const extension = isQti ? 'qti.zip' : 'moodle.xml';
      const label = isQti ? 'Canvas QTI package' : 'Moodle question-bank XML';
      await api.download(
        `/export/${id}/question-bank.${extension}?semester_number=${selectedSemester}`,
        `${curriculum.title}-semester-${selectedSemester}-${extension}`
      );
      toast.success(`Downloaded ${label}`);
    } catch (err) {
      toast.error(err.message || `Could not export ${format} questions`);
    }
  };

  const downloadQuestionBank = async () => {
    try {
      const safe = (curriculum?.title || 'curriculum')
        .toLowerCase()
        .replace(/[^a-z0-9]+/g, '-');
      await api.download(
        `/export/${id}/question-bank.pdf?semester_number=${selectedSemester}`,
        `${safe}-semester-${selectedSemester}-question-bank.pdf`
      );
      toast.success('Downloaded semester question bank PDF');
    } catch (err) {
      toast.error(err.message || 'Could not download question bank');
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

      {activeTab === 'schedule' && (
        <div className="space-y-5">
          <div className="glass-panel rounded-2xl p-5">
            <h2 className="text-lg font-semibold text-white">Calendar-aware semester timetable</h2>
            <p className="mt-1 text-sm text-slate-400">
              Sessions use the requested semester duration and weekly teaching hours. Sundays and public holidays in{' '}
              <span className="font-medium text-sky-300">
                {curriculum.schedule_settings?.holiday_region || 'the selected calendar'}
              </span>{' '}
              are excluded; sessions are moved forward to preserve the planned teaching hours.
            </p>
          </div>

          {(curriculum.semesters || []).map((sem, semIdx) => {
            const schedule = sem.schedule || {};
            return (
              <section key={sem.id || semIdx} className="glass-panel rounded-2xl p-5 space-y-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <h3 className="text-base font-bold text-white">
                      Semester {sem.semester_number}: {sem.title}
                    </h3>
                    {schedule.start_date && schedule.end_date && (
                      <p className="mt-1 text-xs text-slate-400">
                        {formatScheduleDate(schedule.start_date)} – {formatScheduleDate(schedule.end_date)}
                        {' · '}{schedule.duration_weeks} weeks
                      </p>
                    )}
                  </div>
                  <div className="flex flex-wrap gap-2">
                    <Badge variant="purple">{schedule.sessions?.length || 0} Classes</Badge>
                    <Badge variant="sky">{schedule.scheduled_hours || 0} Scheduled Hours</Badge>
                  </div>
                </div>

                {schedule.sessions?.length ? (
                  <div className="overflow-x-auto rounded-xl border border-slate-800">
                    <table className="w-full min-w-[720px] text-left text-xs">
                      <thead className="bg-navy-950 text-slate-400">
                        <tr>
                          <th className="px-3 py-2.5 font-medium">Class</th>
                          <th className="px-3 py-2.5 font-medium">Date</th>
                          <th className="px-3 py-2.5 font-medium">Day</th>
                          <th className="px-3 py-2.5 font-medium">Time</th>
                          <th className="px-3 py-2.5 font-medium">Hours</th>
                          <th className="px-3 py-2.5 font-medium">Topics</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-800/80">
                        {schedule.sessions.map((session) => (
                          <tr key={session.session_number} className="text-slate-300">
                            <td className="px-3 py-2.5">{session.session_number}</td>
                            <td className="px-3 py-2.5 whitespace-nowrap">{formatScheduleDate(session.date)}</td>
                            <td className="px-3 py-2.5">{session.weekday}</td>
                            <td className="px-3 py-2.5 whitespace-nowrap">
                              {session.start_time}–{session.end_time}
                            </td>
                            <td className="px-3 py-2.5">{session.duration_hours}</td>
                            <td className="px-3 py-2.5">
                              {(session.topics || [])
                                .map((item) => `${item.module}: ${item.topic}`)
                                .join('; ')}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="text-sm text-slate-400">
                    No timetable is available for this semester.
                  </p>
                )}

                {schedule.skipped_holidays?.length > 0 && (
                  <details className="rounded-xl border border-slate-800 bg-navy-950/60 p-3">
                    <summary className="cursor-pointer text-xs font-medium text-slate-300">
                      {schedule.skipped_holidays.length} public holiday
                      {schedule.skipped_holidays.length === 1 ? '' : 's'} skipped
                    </summary>
                    <ul className="mt-2 grid gap-1 text-xs text-slate-400 sm:grid-cols-2">
                      {schedule.skipped_holidays.map((holiday) => (
                        <li key={holiday.date}>
                          {formatScheduleDate(holiday.date)} — {holiday.name}
                        </li>
                      ))}
                    </ul>
                  </details>
                )}
              </section>
            );
          })}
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
          <div className="glass-panel rounded-2xl p-5 space-y-4">
            <div className="flex flex-col lg:flex-row lg:items-end justify-between gap-4">
              <div className="max-w-2xl">
                <h2 className="text-lg font-semibold text-white">Semester Exam Question Bank</h2>
                <p className="mt-1 text-sm text-slate-400">
                  Questions are generated from each chapter/module in the selected semester. The default 70-mark theory paper has 10 short answers × 2 marks and 5 long answers × 10 marks, selected from the question bank. Practical questions are provided as a separate practice set.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <div>
                  <label htmlFor="question-bank-semester" className="block text-xs text-slate-400 mb-1">
                    Semester
                  </label>
                  <select
                    id="question-bank-semester"
                    value={selectedSemester}
                    onChange={(e) => {
                      setSelectedSemester(e.target.value);
                      setQuestionBank(null);
                      setManualPaperSelection({ short: [], long: [] });
                      const semester = curriculum.semesters.find(
                        (item) => String(item.semester_number) === e.target.value
                      );
                      setQuestionBankSettings((prev) => ({
                        ...prev,
                        chapter_weights: Object.fromEntries(
                          (semester?.modules || []).map((module) => [module.title, 1])
                        ),
                      }));
                    }}
                    className="rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white purple-ring"
                  >
                    {(curriculum.semesters || []).map((semester) => (
                      <option key={semester.semester_number} value={semester.semester_number}>
                        Semester {semester.semester_number}
                      </option>
                    ))}
                  </select>
                </div>
                <button
                  type="button"
                  disabled={aiBusy === 'assessments' || !selectedSemester}
                  onClick={generateQuestionBank}
                  className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-4 py-2.5 text-sm font-semibold text-white shadow-glow"
                >
                  {aiBusy === 'assessments' ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Sparkles className="h-4 w-4" />
                  )}
                  {questionBank ? 'Regenerate Question Bank' : 'Generate Question Bank'}
                </button>
                <button
                  type="button"
                  disabled={!questionBank}
                  onClick={downloadQuestionBank}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-700 px-4 py-2.5 text-sm font-semibold text-slate-200 hover:border-purple-500/50 disabled:opacity-50"
                >
                  <FileDown className="h-4 w-4 text-purple-300" />
                  Download PDF
                </button>
              </div>
            </div>

            <div className="grid grid-cols-2 lg:grid-cols-4 gap-3">
              {[
                ['Exam total', '70 marks'],
                ['Short-answer bank', '20 × 2 marks'],
                ['Long-answer bank', '20 × 10 marks'],
                ['Practical bank', '10 × 10 marks'],
              ].map(([label, value]) => (
                <div key={label} className="rounded-xl border border-slate-800 bg-navy-950/70 p-3">
                  <p className="text-[11px] text-slate-400">{label}</p>
                  <p className="mt-1 text-sm font-semibold text-purple-200">{value}</p>
                </div>
              ))}
            </div>
            <p className="text-xs text-slate-400">
              Exam pattern: Section A — answer 10 of the 20 short questions (20 marks); Section B — answer 5 of the 20 long questions (50 marks). The practical set is supplementary and not included in the 70-mark theory total.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 border-t border-slate-800 pt-4">
              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-white">Generation preferences</h3>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label htmlFor="question-difficulty" className="block text-xs text-slate-400 mb-1">Difficulty</label>
                    <select
                      id="question-difficulty"
                      value={questionBankSettings.difficulty_balance}
                      onChange={(e) => setQuestionBankSettings((prev) => ({ ...prev, difficulty_balance: e.target.value }))}
                      className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white"
                    >
                      <option value="balanced">Balanced mix</option>
                      <option value="beginner">Beginner</option>
                      <option value="intermediate">Intermediate</option>
                      <option value="advanced">Advanced</option>
                    </select>
                  </div>
                  <div>
                    <label htmlFor="question-bloom" className="block text-xs text-slate-400 mb-1">Bloom focus</label>
                    <select
                      id="question-bloom"
                      value={questionBankSettings.bloom_focus}
                      onChange={(e) => setQuestionBankSettings((prev) => ({ ...prev, bloom_focus: e.target.value }))}
                      className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white"
                    >
                      <option value="balanced">Balanced across levels</option>
                      <option value="remember">Remember</option>
                      <option value="understand">Understand</option>
                      <option value="apply">Apply</option>
                      <option value="analyze">Analyze</option>
                      <option value="evaluate">Evaluate</option>
                      <option value="create">Create</option>
                    </select>
                  </div>
                </div>
                <div>
                  <p className="text-xs text-slate-400 mb-2">Chapter emphasis (1–5)</p>
                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
                    {(curriculum.semesters || [])
                      .find((semester) => String(semester.semester_number) === selectedSemester)
                      ?.modules.map((module) => (
                        <label key={module.title} className="flex items-center justify-between gap-2 rounded-lg border border-slate-800 px-3 py-2 text-xs text-slate-300">
                          <span className="truncate">{module.title}</span>
                          <input
                            type="number"
                            min="1"
                            max="5"
                            aria-label={`Emphasis for ${module.title}`}
                            value={questionBankSettings.chapter_weights[module.title] || 1}
                            onChange={(e) => setQuestionBankSettings((prev) => ({
                              ...prev,
                              chapter_weights: {
                                ...prev.chapter_weights,
                                [module.title]: Number(e.target.value),
                              },
                            }))}
                            className="w-14 rounded border border-slate-700 bg-navy-950 px-2 py-1 text-center text-white"
                          />
                        </label>
                      ))}
                  </div>
                </div>
              </div>
              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-white">Reusable instructor templates</h3>
                <div className="flex gap-2">
                  <select
                    aria-label="Apply a saved question template"
                    value={selectedQuestionTemplate}
                    onChange={(e) => {
                      setSelectedQuestionTemplate(e.target.value);
                      applyQuestionTemplate(e.target.value);
                    }}
                    className="min-w-0 flex-1 rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white"
                  >
                    <option value="">Choose saved template</option>
                    {questionTemplates.map((template) => (
                      <option key={template.id} value={template.id}>{template.title}</option>
                    ))}
                  </select>
                  {questionTemplates.length > 0 && (
                    <button
                      type="button"
                      aria-label="Delete selected question template"
                      disabled={!selectedQuestionTemplate}
                      onClick={() => {
                        deleteQuestionTemplate(Number(selectedQuestionTemplate));
                        setSelectedQuestionTemplate('');
                      }}
                      className="rounded-xl border border-slate-700 px-3 text-xs text-rose-300"
                    >
                      Delete
                    </button>
                  )}
                </div>
                <div className="flex gap-2">
                  <input
                    aria-label="New template name"
                    value={templateName}
                    onChange={(e) => setTemplateName(e.target.value)}
                    placeholder="e.g. Balanced end-semester"
                    className="min-w-0 flex-1 rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white"
                  />
                  <button type="button" onClick={saveQuestionTemplate} className="rounded-xl bg-navy-800 px-3 py-2 text-xs font-semibold text-white">
                    Save template
                  </button>
                </div>
                <button
                  type="button"
                  disabled={!questionBank}
                  onClick={() => downloadQuestionExport('moodle')}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-700 px-3 py-2 text-xs font-semibold text-slate-200 disabled:opacity-50"
                >
                  <FileDown className="h-4 w-4 text-sky-300" />
                  Export all questions for Moodle (XML)
                </button>
                <button
                  type="button"
                  disabled={!questionBank}
                  onClick={() => downloadQuestionExport('qti')}
                  className="inline-flex items-center gap-2 rounded-xl border border-slate-700 px-3 py-2 text-xs font-semibold text-slate-200 disabled:opacity-50"
                >
                  <FileDown className="h-4 w-4 text-purple-300" />
                  Export all questions for Canvas (QTI ZIP)
                </button>
              </div>
            </div>
          </div>

          {!questionBank && (
            <div className="glass-panel rounded-2xl p-8 text-center">
              <ClipboardCheck className="h-8 w-8 text-purple-400 mx-auto mb-3" />
              <p className="text-sm text-slate-300">
                Generate a chapter-wise bank to preview questions and download a printable PDF.
              </p>
            </div>
          )}

          {questionBank && (
            <div className="space-y-5">
              {[
                {
                  title: 'Short Answer Questions',
                  subtitle: '20 questions · 2 marks each · answer any 10 in the 70-mark exam',
                  key: 'short_questions',
                  variant: 'sky',
                },
                {
                  title: 'Long Answer Questions',
                  subtitle: '20 questions · 10 marks each · answer any 5 in the 70-mark exam',
                  key: 'long_questions',
                  variant: 'purple',
                },
                {
                  title: 'Practical Questions',
                  subtitle: '10 hands-on questions · 10 marks each · supplementary practice set',
                  key: 'practical_questions',
                  variant: 'emerald',
                },
              ].map((section) => (
                <section key={section.key} className="glass-panel rounded-2xl p-5 space-y-3">
                  <div>
                    <h3 className="text-base font-semibold text-white">{section.title}</h3>
                    <p className="text-xs text-slate-400 mt-1">{section.subtitle}</p>
                  </div>
                  <button
                    type="button"
                    onClick={() => markQuestionSetReviewed(section.key, true)}
                    className="rounded-lg border border-emerald-700/60 px-3 py-1.5 text-xs text-emerald-300"
                  >
                    Mark section reviewed
                  </button>
                  <div className="space-y-2">
                    {(questionBank[section.key] || []).map((item, index) => {
                      const editKey = `${section.key}:${item.number}`;
                      const isEditing = editingQuestion === editKey;
                      return (
                        <article
                          key={`${section.key}-${item.number}`}
                          className="rounded-xl border border-slate-800 bg-navy-950/60 p-3 space-y-2"
                        >
                          <div className="flex flex-wrap items-center gap-2">
                            {section.key !== 'practical_questions' && (
                              <input
                                type="checkbox"
                                aria-label={`Select ${section.key === 'short_questions' ? 'short' : 'long'} question ${item.number} for exam`}
                                checked={manualPaperSelection[section.key === 'short_questions' ? 'short' : 'long'].includes(item.number)}
                                onChange={(e) => {
                                  const type = section.key === 'short_questions' ? 'short' : 'long';
                                  setManualPaperSelection((prev) => ({
                                    ...prev,
                                    [type]: e.target.checked
                                      ? [...prev[type], item.number]
                                      : prev[type].filter((number) => number !== item.number),
                                  }));
                                }}
                                className="rounded border-slate-600 bg-navy-950 text-purple-500"
                              />
                            )}
                            <Badge variant={section.variant}>Q{item.number}</Badge>
                            <Badge variant="amber">{item.marks} marks</Badge>
                            <span className="text-xs text-slate-400">{item.chapter}</span>
                            {item.difficulty && <Badge variant="sky">{item.difficulty}</Badge>}
                            {item.bloom_level && <Badge variant="purple">{item.bloom_level}</Badge>}
                            {item.approved && <Badge variant="emerald">Reviewed</Badge>}
                            {item.practical_type && <span className="text-xs text-emerald-300">{item.practical_type}</span>}
                          </div>
                          {isEditing ? (
                            <>
                              <textarea
                                aria-label={`Edit question ${item.number}`}
                                rows={3}
                                value={questionDraft.question}
                                onChange={(e) => setQuestionDraft((prev) => ({ ...prev, question: e.target.value }))}
                                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white"
                              />
                              <textarea
                                aria-label={`Edit answer outline ${item.number}`}
                                rows={2}
                                value={questionDraft.answer_outline}
                                onChange={(e) => setQuestionDraft((prev) => ({ ...prev, answer_outline: e.target.value }))}
                                className="w-full rounded-lg border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-200"
                              />
                              <div className="flex flex-wrap gap-2">
                                <select
                                  aria-label={`Difficulty for question ${item.number}`}
                                  value={questionDraft.difficulty}
                                  onChange={(e) => setQuestionDraft((prev) => ({ ...prev, difficulty: e.target.value }))}
                                  className="rounded-lg border border-slate-700 bg-navy-950 px-2 py-1.5 text-xs text-white"
                                >
                                  <option>Beginner</option><option>Intermediate</option><option>Advanced</option>
                                </select>
                                <select
                                  aria-label={`Bloom level for question ${item.number}`}
                                  value={questionDraft.bloom_level}
                                  onChange={(e) => setQuestionDraft((prev) => ({ ...prev, bloom_level: e.target.value }))}
                                  className="rounded-lg border border-slate-700 bg-navy-950 px-2 py-1.5 text-xs text-white"
                                >
                                  <option>Remember</option><option>Understand</option><option>Apply</option><option>Analyze</option><option>Evaluate</option><option>Create</option>
                                </select>
                                <button type="button" onClick={() => persistQuestion(section.key, item, questionDraft)} className="rounded-lg bg-purple-600 px-3 py-1.5 text-xs font-semibold text-white">Save edit</button>
                                <button type="button" onClick={() => { setEditingQuestion(null); setQuestionDraft(null); }} className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-300">Cancel</button>
                              </div>
                            </>
                          ) : (
                            <>
                              <p className="text-sm text-slate-200 leading-relaxed">{item.question}</p>
                              <div className="flex flex-wrap items-center gap-2">
                                <button
                                  type="button"
                                  onClick={() => {
                                    setEditingQuestion(editKey);
                                    setQuestionDraft({
                                      question: item.question,
                                      answer_outline: item.answer_outline || '',
                                      difficulty: item.difficulty || 'Intermediate',
                                      bloom_level: item.bloom_level || 'Apply',
                                    });
                                  }}
                                  className="rounded-lg border border-slate-700 px-2.5 py-1.5 text-xs text-slate-300"
                                >
                                  Edit
                                </button>
                                <button type="button" onClick={() => persistQuestion(section.key, item, { approved: !item.approved })} className="rounded-lg border border-emerald-700/60 px-2.5 py-1.5 text-xs text-emerald-300">
                                  {item.approved ? 'Unmark reviewed' : 'Mark reviewed'}
                                </button>
                                <button
                                  type="button"
                                  disabled={aiBusy === `question-${section.key}-${item.number}`}
                                  onClick={() => regenerateQuestion(section.key, item)}
                                  className="rounded-lg border border-purple-700/60 px-2.5 py-1.5 text-xs text-purple-200 disabled:opacity-50"
                                >
                                  {aiBusy === `question-${section.key}-${item.number}` ? 'Regenerating…' : 'Regenerate'}
                                </button>
                                <button type="button" aria-label={`Move question ${item.number} up`} disabled={index === 0} onClick={() => moveQuestion(section.key, index, -1)} className="rounded-lg border border-slate-700 p-1.5 text-slate-300 disabled:opacity-30"><ArrowUp className="h-3.5 w-3.5" /></button>
                                <button type="button" aria-label={`Move question ${item.number} down`} disabled={index === questionBank[section.key].length - 1} onClick={() => moveQuestion(section.key, index, 1)} className="rounded-lg border border-slate-700 p-1.5 text-slate-300 disabled:opacity-30"><ArrowDown className="h-3.5 w-3.5" /></button>
                              </div>
                            </>
                          )}
                        </article>
                      );
                    })}
                  </div>
                </section>
              ))}
              <section className="glass-panel rounded-2xl p-5 space-y-4">
                <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3">
                  <div>
                    <h3 className="text-base font-semibold text-white">Build balanced exam versions</h3>
                    <p className="text-xs text-slate-400 mt-1">Each paper selects 10 distinct short and 5 distinct long questions, with chapter coverage, for 70 marks.</p>
                  </div>
                  <div className="flex gap-2">
                    <select aria-label="Number of exam versions" value={paperVariants} onChange={(e) => setPaperVariants(e.target.value)} className="rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white">
                      <option value="1">1 version</option><option value="2">2 versions</option><option value="3">3 versions</option>
                    </select>
                    <button type="button" onClick={buildExamPapers} className="rounded-xl bg-purple-600 px-4 py-2 text-sm font-semibold text-white">Build paper(s)</button>
                  </div>
                </div>
                <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 rounded-xl border border-slate-800 p-3">
                  <p className="text-xs text-slate-400">
                    Custom selection: {manualPaperSelection.short.length}/10 short and {manualPaperSelection.long.length}/5 long questions selected.
                  </p>
                  <button
                    type="button"
                    onClick={buildSelectedExamPaper}
                    disabled={manualPaperSelection.short.length !== 10 || manualPaperSelection.long.length !== 5}
                    className="rounded-xl border border-purple-500/50 px-4 py-2 text-xs font-semibold text-purple-200 disabled:opacity-40"
                  >
                    Build custom paper from selection
                  </button>
                </div>
                {examPapers.map((paper) => (
                  <div key={paper.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 p-3">
                    <div>
                      <b className="text-sm text-white">{paper.title}</b>
                      <p className="text-xs text-slate-400">{paper.total_marks} marks · {new Date(paper.created_at || Date.now()).toLocaleString()}</p>
                    </div>
                    <div className="flex flex-wrap gap-2">
                      <button type="button" onClick={() => api.download(`/export/${id}/exam-paper.pdf?paper_id=${paper.id}`, `${paper.title}.pdf`).catch((err) => toast.error(err.message || 'Paper download failed'))} className="rounded-lg border border-slate-700 px-3 py-1.5 text-xs text-slate-200">Question paper PDF</button>
                      <button type="button" onClick={() => api.download(`/export/${id}/answer-key.pdf?paper_id=${paper.id}`, `${paper.title}-answer-key.pdf`).catch((err) => toast.error(err.message || 'Answer key download failed'))} className="rounded-lg border border-amber-700/60 px-3 py-1.5 text-xs text-amber-200">Instructor answer key PDF</button>
                    </div>
                  </div>
                ))}
              </section>
            </div>
          )}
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
