import { Link } from 'react-router-dom';
import {
  GraduationCap,
  Sparkles,
  Layers,
  Target,
  Briefcase,
  Database,
  FileDown,
  ArrowRight,
  CheckCircle2,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const FEATURES = [
  {
    icon: Layers,
    title: 'Hierarchical Curriculum Engine',
    description:
      'Generate semester-wise structures, modules, units, topics, teaching hours, and lab activities in normalized JSON.',
  },
  {
    icon: Target,
    title: "Bloom's Taxonomy Outcomes",
    description:
      'Build measurable CLOs and PLOs classified across Remember, Understand, Apply, Analyze, Evaluate, and Create.',
  },
  {
    icon: Briefcase,
    title: 'Industry Alignment & Gap Analysis',
    description:
      'Map emerging technologies, tools, career pathways, and skill gaps—separating AI insights from verified references.',
  },
  {
    icon: Database,
    title: 'Dual-Vector RAG Knowledge Base',
    description:
      'Upload syllabus standards into Hugging Face embeddings indexed across both ChromaDB and FAISS.',
  },
  {
    icon: Sparkles,
    title: 'Interactive AI Assistant',
    description:
      'Refine workloads, add hands-on projects, compare curriculum versions, and explain learning outcomes in context.',
  },
  {
    icon: FileDown,
    title: 'Academic PDF & DOCX Exports',
    description:
      'Produce publication-ready academic syllabus documents complete with outcomes, rubrics, and schedules.',
  },
];

export function LandingPage() {
  const { isAuthenticated } = useAuth();

  return (
    <div className="min-h-screen bg-obsidian text-slate-100">
      <div className="relative overflow-hidden">
        <div className="pointer-events-none absolute -top-40 left-1/2 -translate-x-1/2 h-[500px] w-[900px] rounded-full bg-purple-600/15 blur-[130px]" />

        <header className="relative z-10 max-w-7xl mx-auto px-6 py-5 flex items-center justify-between">
          <Link to="/" className="flex items-center gap-3">
            <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-purple-500 to-indigo-600 flex items-center justify-center shadow-glow">
              <GraduationCap className="h-5 w-5 text-white" />
            </div>
            <span className="text-lg font-bold tracking-tight text-white">
              CurricuForge
            </span>
          </Link>

          <div className="flex items-center gap-3">
            {isAuthenticated ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-4 py-2 text-sm font-semibold text-white transition-all shadow-glow"
              >
                Open Studio
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="rounded-xl px-4 py-2 text-sm font-medium text-slate-300 hover:text-white transition-colors"
                >
                  Sign In
                </Link>
                <Link
                  to="/register"
                  className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-4 py-2 text-sm font-semibold text-white transition-all shadow-glow"
                >
                  Get Started
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </header>

        <section className="relative z-10 max-w-5xl mx-auto px-6 pt-16 pb-20 text-center">
          <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-4 py-1.5 text-xs font-medium text-purple-300 mb-6">
            <Sparkles className="h-3.5 w-3.5" />
            Powered by Groq Cloud, ChromaDB, FAISS &amp; Hugging Face Embeddings
          </div>

          <h1 className="text-4xl sm:text-6xl font-extrabold tracking-tight text-white leading-[1.1]">
            Design Industry-Aligned{' '}
            <span className="bg-gradient-to-r from-purple-400 via-fuchsia-400 to-indigo-400 bg-clip-text text-transparent">
              Academic Curricula
            </span>{' '}
            in Minutes
          </h1>

          <p className="mt-6 text-lg text-slate-400 max-w-2xl mx-auto leading-relaxed">
            CurricuForge equips university faculty, instructional designers, and program chairs with an AI-native curriculum architecture studio—from Bloom&apos;s outcomes to RAG-grounded syllabi and exportable academic handbooks.
          </p>

          <div className="mt-9 flex flex-wrap items-center justify-center gap-4">
            <Link
              to={isAuthenticated ? '/generate' : '/register'}
              className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-6 py-3.5 text-sm font-semibold text-white shadow-glow transition-all"
            >
              Launch Curriculum Generator
              <ArrowRight className="h-4 w-4" />
            </Link>
            <Link
              to={isAuthenticated ? '/dashboard' : '/login'}
              className="inline-flex items-center gap-2 rounded-xl border border-slate-700 bg-navy-900/70 hover:bg-navy-800 px-6 py-3.5 text-sm font-semibold text-slate-200 transition-all"
            >
              Explore Workspace
            </Link>
          </div>

          <div className="mt-10 flex flex-wrap items-center justify-center gap-6 text-xs text-slate-400">
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-purple-400" />
              Structured JSON Normalization
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-purple-400" />
              Versioned Curriculum Editing
            </span>
            <span className="flex items-center gap-1.5">
              <CheckCircle2 className="h-4 w-4 text-purple-400" />
              Instant PDF &amp; DOCX Export
            </span>
          </div>
        </section>
      </div>

      <section className="max-w-7xl mx-auto px-6 pb-24">
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
          {FEATURES.map(({ icon: Icon, title, description }) => (
            <div
              key={title}
              className="glass-panel rounded-2xl p-6 hover:border-purple-500/40 transition-all duration-200"
            >
              <div className="h-11 w-11 rounded-xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-400 mb-4">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="text-base font-semibold text-white">{title}</h3>
              <p className="mt-2 text-sm text-slate-400 leading-relaxed">
                {description}
              </p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
