import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Sparkles, Database, Loader2, Wand2 } from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';

const INITIAL_FORM = {
  course_name: '',
  academic_discipline: 'Computer Science & Engineering',
  educational_level: 'Undergraduate',
  degree_program: 'B.Tech / B.S.',
  course_duration: '16 Weeks',
  num_semesters: 2,
  weekly_teaching_hours: 4,
  total_credits: 4,
  prerequisites: '',
  difficulty: 'Intermediate',
  target_audience: 'Computer Science undergraduates',
  industry_domain: 'Artificial Intelligence & Cloud Systems',
  required_technical_skills: '',
  learning_methodology: 'Project-Based & Outcomes-Based Education (OBE)',
  additional_instructions: '',
  use_rag: true,
  rag_engine: 'both',
};

export function GeneratorPage() {
  const [form, setForm] = useState(INITIAL_FORM);
  const [generating, setGenerating] = useState(false);
  const [error, setError] = useState('');

  const toast = useToast();
  const navigate = useNavigate();

  const updateField = (key) => (e) => {
    const value =
      e.target.type === 'checkbox'
        ? e.target.checked
        : e.target.type === 'number'
        ? Number(e.target.value)
        : e.target.value;
    setForm((prev) => ({ ...prev, [key]: value }));
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!form.course_name.trim() || !form.academic_discipline.trim()) {
      setError('Course name and academic discipline are required.');
      return;
    }

    setGenerating(true);
    try {
      const result = await api.post('/curricula/generate', form);
      toast.success('Curriculum generated and saved successfully!');
      navigate(`/curricula/${result.curriculum.id}`);
    } catch (err) {
      setError(err.message || 'Curriculum generation failed.');
      toast.error(err.message || 'Generation failed');
    } finally {
      setGenerating(false);
    }
  };

  const inputClass =
    'w-full rounded-xl border border-slate-700 bg-navy-950 px-3.5 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring';
  const labelClass = 'block text-sm font-medium text-slate-300 mb-1.5';

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      <div>
        <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1 text-xs font-medium text-purple-300 mb-2">
          <Sparkles className="h-3.5 w-3.5" />
          Groq AI Curriculum Architect
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
          AI Curriculum Generator
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Specify your academic parameters and optional RAG reference engine to generate a normalized, editable curriculum.
        </p>
      </div>

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200"
        >
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit} className="glass-panel rounded-2xl p-6 sm:p-8 space-y-6">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          <div>
            <label htmlFor="course_name" className={labelClass}>
              1. Course Name *
            </label>
            <input
              id="course_name"
              type="text"
              required
              value={form.course_name}
              onChange={updateField('course_name')}
              placeholder="e.g., Applied Generative AI & MLOps"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="academic_discipline" className={labelClass}>
              2. Academic Discipline *
            </label>
            <input
              id="academic_discipline"
              type="text"
              required
              value={form.academic_discipline}
              onChange={updateField('academic_discipline')}
              placeholder="e.g., Computer Science & Engineering"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="educational_level" className={labelClass}>
              3. Educational Level
            </label>
            <select
              id="educational_level"
              value={form.educational_level}
              onChange={updateField('educational_level')}
              className={inputClass}
            >
              <option>Undergraduate</option>
              <option>Postgraduate / Master&apos;s</option>
              <option>Doctoral / PhD</option>
              <option>Diploma / Certificate</option>
              <option>Professional Bootcamp</option>
            </select>
          </div>

          <div>
            <label htmlFor="degree_program" className={labelClass}>
              4. Degree / Program
            </label>
            <input
              id="degree_program"
              type="text"
              value={form.degree_program}
              onChange={updateField('degree_program')}
              placeholder="e.g., B.Tech Computer Science"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="course_duration" className={labelClass}>
              5. Course Duration
            </label>
            <input
              id="course_duration"
              type="text"
              value={form.course_duration}
              onChange={updateField('course_duration')}
              placeholder="e.g., 16 Weeks per Semester"
              className={inputClass}
            />
          </div>

          <div className="grid grid-cols-3 gap-3">
            <div>
              <label htmlFor="num_semesters" className={labelClass}>
                6. Semesters
              </label>
              <input
                id="num_semesters"
                type="number"
                min={1}
                max={8}
                value={form.num_semesters}
                onChange={updateField('num_semesters')}
                className={inputClass}
              />
            </div>
            <div>
              <label htmlFor="weekly_teaching_hours" className={labelClass}>
                7. Hrs / Wk
              </label>
              <input
                id="weekly_teaching_hours"
                type="number"
                min={1}
                max={40}
                value={form.weekly_teaching_hours}
                onChange={updateField('weekly_teaching_hours')}
                className={inputClass}
              />
            </div>
            <div>
              <label htmlFor="total_credits" className={labelClass}>
                8. Credits
              </label>
              <input
                id="total_credits"
                type="number"
                min={1}
                max={60}
                value={form.total_credits}
                onChange={updateField('total_credits')}
                className={inputClass}
              />
            </div>
          </div>

          <div>
            <label htmlFor="prerequisites" className={labelClass}>
              9. Student Prerequisites
            </label>
            <input
              id="prerequisites"
              type="text"
              value={form.prerequisites}
              onChange={updateField('prerequisites')}
              placeholder="e.g., Python programming, Linear Algebra, Probability"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="difficulty" className={labelClass}>
              10. Course Difficulty
            </label>
            <select
              id="difficulty"
              value={form.difficulty}
              onChange={updateField('difficulty')}
              className={inputClass}
            >
              <option>Beginner / Introductory</option>
              <option>Intermediate</option>
              <option>Advanced</option>
              <option>Research / Expert</option>
            </select>
          </div>

          <div>
            <label htmlFor="target_audience" className={labelClass}>
              11. Target Audience
            </label>
            <input
              id="target_audience"
              type="text"
              value={form.target_audience}
              onChange={updateField('target_audience')}
              placeholder="e.g., 3rd-year engineering students"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="industry_domain" className={labelClass}>
              12. Industry Domain
            </label>
            <input
              id="industry_domain"
              type="text"
              value={form.industry_domain}
              onChange={updateField('industry_domain')}
              placeholder="e.g., Cloud Engineering, FinTech, Healthcare AI"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="required_technical_skills" className={labelClass}>
              13. Required Technical Skills
            </label>
            <input
              id="required_technical_skills"
              type="text"
              value={form.required_technical_skills}
              onChange={updateField('required_technical_skills')}
              placeholder="e.g., PyTorch, LangChain, Docker, REST APIs"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="learning_methodology" className={labelClass}>
              14. Preferred Learning Methodology
            </label>
            <input
              id="learning_methodology"
              type="text"
              value={form.learning_methodology}
              onChange={updateField('learning_methodology')}
              placeholder="e.g., Flipped Classroom, Lab-First, Project-Based"
              className={inputClass}
            />
          </div>
        </div>

        <div>
          <label htmlFor="additional_instructions" className={labelClass}>
            15. Additional Instructions
          </label>
          <textarea
            id="additional_instructions"
            rows={3}
            value={form.additional_instructions}
            onChange={updateField('additional_instructions')}
            placeholder="Include accreditation guidelines (ABET/NAAC), capstone expectations, ethics modules, or specific textbooks..."
            className={inputClass}
          />
        </div>

        <div className="rounded-xl border border-purple-500/30 bg-purple-500/5 p-4 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div className="flex items-start gap-3">
            <Database className="h-5 w-5 text-purple-400 shrink-0 mt-0.5" />
            <div>
              <label htmlFor="use_rag" className="text-sm font-semibold text-white cursor-pointer flex items-center gap-2">
                <input
                  id="use_rag"
                  type="checkbox"
                  checked={form.use_rag}
                  onChange={updateField('use_rag')}
                  className="rounded border-slate-600 bg-navy-950 text-purple-500 focus:ring-purple-500"
                />
                Ground generation with uploaded Knowledge Base (RAG)
              </label>
              <p className="text-xs text-slate-400 mt-0.5">
                Retrieves relevant syllabus excerpts via Hugging Face embeddings before prompting Groq.
              </p>
            </div>
          </div>

          {form.use_rag && (
            <select
              aria-label="Vector search engine"
              value={form.rag_engine}
              onChange={updateField('rag_engine')}
              className="rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-200 purple-ring"
            >
              <option value="both">ChromaDB + FAISS</option>
              <option value="chroma">ChromaDB Only</option>
              <option value="faiss">FAISS Only</option>
            </select>
          )}
        </div>

        <div className="flex items-center justify-end gap-3 pt-2">
          <button
            type="submit"
            disabled={generating}
            className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-6 py-3 text-sm font-semibold text-white shadow-glow transition-all"
          >
            {generating ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Forging Curriculum with Groq AI...
              </>
            ) : (
              <>
                <Wand2 className="h-4 w-4" />
                Generate Complete Curriculum
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
