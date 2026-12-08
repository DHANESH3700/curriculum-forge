import { useCallback, useEffect, useRef, useState } from 'react';
import {
  MessageSquareCode,
  Send,
  Plus,
  Loader2,
  Trash2,
  Sparkles,
  Bot,
  User as UserIcon,
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingSpinner } from '../components/LoadingSpinner';

const QUICK_PROMPTS = [
  'Improve this curriculum with stronger hands-on capstone milestones.',
  'Add more practical laboratory topics and real-world datasets.',
  'Align this course with current industry requirements and cloud tooling.',
  'Reduce the weekly workload while preserving core learning outcomes.',
  'Generate 5 innovative project ideas tailored to this syllabus.',
  'Explain the highest-level Bloom’s taxonomy learning outcome and how to assess it.',
];

export function AssistantPage() {
  const [curricula, setCurricula] = useState([]);
  const [sessions, setSessions] = useState([]);
  const [activeSessionId, setActiveSessionId] = useState(null);
  const [selectedCurriculumId, setSelectedCurriculumId] = useState('');
  const [compareCurriculumId, setCompareCurriculumId] = useState('');
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(true);
  const [sending, setSending] = useState(false);
  const [proposal, setProposal] = useState(null);

  const bottomRef = useRef(null);
  const toast = useToast();

  const loadInitial = useCallback(async () => {
    setLoading(true);
    try {
      const [currRes, sessRes] = await Promise.all([
        api.get('/curricula'),
        api.get('/ai/chat/sessions'),
      ]);
      setCurricula(currRes.curricula || []);
      setSessions(sessRes.sessions || []);
    } catch (err) {
      toast.error(err.message || 'Failed to load assistant workspace');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadInitial();
  }, [loadInitial]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const loadSession = async (sessionId) => {
    try {
      const data = await api.get(`/ai/chat/sessions/${sessionId}`);
      setActiveSessionId(sessionId);
      setMessages(data.messages || []);
      if (data.session?.curriculum_id) {
        setSelectedCurriculumId(String(data.session.curriculum_id));
      }
    } catch (err) {
      toast.error(err.message || 'Could not load chat session');
    }
  };

  const startNewChat = () => {
    setActiveSessionId(null);
    setMessages([]);
  };

  const deleteSession = async (sessionId, e) => {
    e.stopPropagation();
    try {
      await api.delete(`/ai/chat/sessions/${sessionId}`);
      setSessions((prev) => prev.filter((s) => s.id !== sessionId));
      if (activeSessionId === sessionId) {
        startNewChat();
      }
      toast.success('Conversation deleted');
    } catch (err) {
      toast.error(err.message || 'Delete failed');
    }
  };

  const sendMessage = async (textOverride) => {
    const content = (textOverride ?? input).trim();
    if (!content || sending) return;

    const optimisticMsg = { id: `tmp-${Date.now()}`, role: 'user', content };
    setMessages((prev) => [...prev, optimisticMsg]);
    if (!textOverride) setInput('');
    setSending(true);

    try {
      const data = await api.post('/ai/chat', {
        session_id: activeSessionId,
        curriculum_id: selectedCurriculumId ? Number(selectedCurriculumId) : null,
        compare_curriculum_id: compareCurriculumId ? Number(compareCurriculumId) : null,
        message: content,
      });
      setActiveSessionId(data.session_id);
      setMessages(data.messages || []);
      const sessRes = await api.get('/ai/chat/sessions');
      setSessions(sessRes.sessions || []);
    } catch (err) {
      toast.error(err.message || 'AI Assistant could not respond');
      setMessages((prev) => prev.filter((m) => m.id !== optimisticMsg.id));
    } finally {
      setSending(false);
    }
  };

  const generateProposal = async (intent) => {
    if (!selectedCurriculumId) {
      toast.warning('Select a primary curriculum first.');
      return;
    }
    try {
      const data = await api.post(`/features/${selectedCurriculumId}/proposal`, { intent });
      setProposal(data.proposal);
      toast.success('AI proposal ready for review');
    } catch (err) {
      toast.error(err.message || 'Could not generate proposal');
    }
  };

  const applyProposal = async () => {
    if (!proposal || !selectedCurriculumId) return;
    try {
      await api.post(`/features/${selectedCurriculumId}/proposal/apply`, {
        title: `Applied: ${proposal.title}`,
        patch: proposal.patch,
      });
      setProposal(null);
      toast.success('Proposal applied as a new curriculum version');
    } catch (err) {
      toast.error(err.message || 'Could not apply proposal');
    }
  };

  if (loading) {
    return <LoadingSpinner label="Loading AI Curriculum Assistant..." />;
  }

  return (
    <div className="space-y-6">
      <div>
        <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1 text-xs font-medium text-purple-300 mb-2">
          <MessageSquareCode className="h-3.5 w-3.5" />
          Context-Aware Groq Assistant
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
          AI Curriculum Assistant
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Iterate on curricula, balance credit hours, generate lab ideas, or compare two curriculum designs.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
        {/* Sessions Sidebar */}
        <div className="glass-panel rounded-2xl p-4 space-y-4 h-fit">
          <button
            type="button"
            onClick={startNewChat}
            className="w-full flex items-center justify-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 px-3 py-2.5 text-sm font-semibold text-white shadow-glow transition-all"
          >
            <Plus className="h-4 w-4" />
            New Conversation
          </button>

          <div className="space-y-3 border-t border-slate-800 pt-3">
            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">
                Primary Curriculum Context
              </label>
              <select
                value={selectedCurriculumId}
                onChange={(e) => setSelectedCurriculumId(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-200 purple-ring"
              >
                <option value="">None (General Advice)</option>
                {curricula.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-medium text-slate-400 mb-1">
                Compare With (Optional)
              </label>
              <select
                value={compareCurriculumId}
                onChange={(e) => setCompareCurriculumId(e.target.value)}
                className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-xs text-slate-200 purple-ring"
              >
                <option value="">No Comparison</option>
                {curricula.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.title}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="space-y-2 border-t border-slate-800 pt-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 px-1">
              Applyable AI Suggestions
            </p>
            <div className="grid grid-cols-1 gap-2">
              <button type="button" onClick={() => generateProposal('workload')} className="rounded-lg border border-slate-700 px-2.5 py-2 text-xs text-slate-300 hover:border-purple-500/50">
                Balance workload
              </button>
              <button type="button" onClick={() => generateProposal('assessment')} className="rounded-lg border border-slate-700 px-2.5 py-2 text-xs text-slate-300 hover:border-purple-500/50">
                Add capstone assessment
              </button>
              <button type="button" onClick={() => generateProposal('outcomes')} className="rounded-lg border border-slate-700 px-2.5 py-2 text-xs text-slate-300 hover:border-purple-500/50">
                Add higher-order outcome
              </button>
            </div>
            {proposal && (
              <div className="rounded-xl border border-purple-500/30 bg-purple-500/5 p-3 space-y-2">
                <b className="block text-xs text-purple-200">{proposal.title}</b>
                <p className="text-[11px] text-slate-400">{proposal.description}</p>
                <div className="flex gap-2">
                  <button type="button" onClick={applyProposal} className="rounded-lg bg-purple-600 px-2.5 py-1.5 text-[11px] font-semibold text-white">Apply &amp; snapshot</button>
                  <button type="button" onClick={() => setProposal(null)} className="rounded-lg border border-slate-700 px-2.5 py-1.5 text-[11px] text-slate-300">Reject</button>
                </div>
              </div>
            )}
          </div>

          <div className="space-y-1.5 border-t border-slate-800 pt-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 px-1">
              Recent Sessions
            </p>
            {sessions.length === 0 ? (
              <p className="text-xs text-slate-500 px-1 py-2">No saved chats yet.</p>
            ) : (
              sessions.map((s) => (
                <div
                  key={s.id}
                  onClick={() => loadSession(s.id)}
                  role="button"
                  tabIndex={0}
                  onKeyDown={(e) => e.key === 'Enter' && loadSession(s.id)}
                  className={`group flex items-center justify-between rounded-xl px-3 py-2 text-xs cursor-pointer transition-colors ${
                    activeSessionId === s.id
                      ? 'bg-purple-600/20 text-purple-200 border border-purple-500/40'
                      : 'text-slate-300 hover:bg-navy-800/70'
                  }`}
                >
                  <span className="truncate">{s.title}</span>
                  <button
                    type="button"
                    aria-label="Delete chat session"
                    onClick={(e) => deleteSession(s.id, e)}
                    className="opacity-0 group-hover:opacity-100 text-slate-400 hover:text-rose-400 p-1"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        {/* Chat Area */}
        <div className="lg:col-span-3 glass-panel rounded-2xl flex flex-col h-[640px] overflow-hidden">
          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.length === 0 ? (
              <div className="h-full flex flex-col items-center justify-center text-center max-w-xl mx-auto">
                <div className="h-12 w-12 rounded-2xl bg-purple-500/15 border border-purple-500/30 flex items-center justify-center text-purple-400 mb-4">
                  <Sparkles className="h-6 w-6" />
                </div>
                <h2 className="text-lg font-semibold text-white">
                  Ask CurricuForge Assistant
                </h2>
                <p className="mt-1 text-sm text-slate-400">
                  Select a curriculum on the left for grounded analysis, or click a quick action below.
                </p>

                <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-2.5 w-full text-left">
                  {QUICK_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => sendMessage(prompt)}
                      className="rounded-xl border border-slate-800 bg-navy-950/80 hover:border-purple-500/40 hover:bg-navy-800/80 p-3 text-xs text-slate-300 transition-all"
                    >
                      {prompt}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              messages.map((msg, idx) => (
                <div
                  key={msg.id || idx}
                  className={`flex items-start gap-3 ${
                    msg.role === 'user' ? 'justify-end' : 'justify-start'
                  }`}
                >
                  {msg.role !== 'user' && (
                    <div className="h-8 w-8 rounded-xl bg-purple-600/20 border border-purple-500/30 flex items-center justify-center text-purple-300 shrink-0">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}
                  <div
                    className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap leading-relaxed ${
                      msg.role === 'user'
                        ? 'bg-purple-600 text-white'
                        : 'bg-navy-950 border border-slate-800 text-slate-200'
                    }`}
                  >
                    {msg.content}
                  </div>
                  {msg.role === 'user' && (
                    <div className="h-8 w-8 rounded-xl bg-slate-800 flex items-center justify-center text-slate-300 shrink-0">
                      <UserIcon className="h-4 w-4" />
                    </div>
                  )}
                </div>
              ))
            )}
            {sending && (
              <div className="flex items-center gap-2 text-xs text-purple-300">
                <Loader2 className="h-4 w-4 animate-spin" />
                Analyzing curriculum context...
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="border-t border-slate-800 p-4 bg-navy-950/70 flex gap-3"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask to improve modules, adjust workload, generate projects, or compare curricula..."
              className="flex-1 rounded-xl border border-slate-700 bg-navy-900 px-4 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring"
            />
            <button
              type="submit"
              disabled={sending || !input.trim()}
              className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-50 px-5 py-2.5 text-sm font-semibold text-white transition-all"
            >
              <Send className="h-4 w-4" />
              Send
            </button>
          </form>
        </div>
      </div>
    </div>
  );
}
