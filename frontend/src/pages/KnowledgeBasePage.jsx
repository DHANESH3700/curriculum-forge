import { useCallback, useEffect, useState } from 'react';
import {
  Upload,
  Database,
  Search,
  Trash2,
  FileText,
  Loader2,
  AlertCircle,
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../context/ToastContext';
import { LoadingSpinner } from '../components/LoadingSpinner';
import { EmptyState } from '../components/EmptyState';
import { Badge } from '../components/Badge';

export function KnowledgeBasePage() {
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [file, setFile] = useState(null);
  const [title, setTitle] = useState('');
  const [subject, setSubject] = useState('');

  const [query, setQuery] = useState('');
  const [engine, setEngine] = useState('both');
  const [subjectFilter, setSubjectFilter] = useState('');
  const [searching, setSearching] = useState(false);
  const [results, setResults] = useState(null);

  const toast = useToast();

  const loadDocuments = useCallback(async () => {
    setLoading(true);
    try {
      const data = await api.get('/knowledge/documents');
      setDocuments(data.documents || []);
    } catch (err) {
      toast.error(err.message || 'Failed to load documents');
    } finally {
      setLoading(false);
    }
  }, [toast]);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  const handleUpload = async (e) => {
    e.preventDefault();
    if (!file) {
      toast.warning('Please select a PDF, DOCX, TXT, or MD file.');
      return;
    }

    const formData = new FormData();
    formData.append('file', file);
    if (title.trim()) formData.append('title', title.trim());
    if (subject.trim()) formData.append('subject', subject.trim());

    setUploading(true);
    try {
      await api.upload('/knowledge/upload', formData);
      toast.success('Document indexed into ChromaDB and FAISS!');
      setFile(null);
      setTitle('');
      setSubject('');
      const fileInput = document.getElementById('rag-file-input');
      if (fileInput) fileInput.value = '';
      loadDocuments();
    } catch (err) {
      toast.error(err.message || 'Upload failed');
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (docId) => {
    try {
      await api.delete(`/knowledge/documents/${docId}`);
      toast.success('Document removed from knowledge base');
      loadDocuments();
    } catch (err) {
      toast.error(err.message || 'Failed to delete document');
    }
  };

  const handleSearch = async (e) => {
    e.preventDefault();
    if (!query.trim()) return;
    setSearching(true);
    try {
      const data = await api.post('/knowledge/search', {
        query: query.trim(),
        engine,
        subject: subjectFilter.trim(),
        top_k: 5,
      });
      setResults(data.results || []);
    } catch (err) {
      toast.error(err.message || 'Vector search failed');
    } finally {
      setSearching(false);
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <div className="inline-flex items-center gap-2 rounded-full border border-purple-500/30 bg-purple-500/10 px-3 py-1 text-xs font-medium text-purple-300 mb-2">
          <Database className="h-3.5 w-3.5" />
          ChromaDB + FAISS + Hugging Face Embeddings
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
          Knowledge Base &amp; RAG Studio
        </h1>
        <p className="mt-1 text-sm text-slate-400">
          Upload institutional syllabi, accreditation frameworks, or reference texts to ground AI curriculum generation.
        </p>
      </div>

      <div className="rounded-xl border border-amber-500/30 bg-amber-500/5 px-4 py-3 flex items-start gap-3 text-xs text-amber-200">
        <AlertCircle className="h-4 w-4 shrink-0 mt-0.5 text-amber-400" />
        <p>
          Reference documents uploaded here provide grounding context to Groq. AI-generated curricula still require faculty review before official academic accreditation.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleUpload} className="glass-panel rounded-2xl p-6 space-y-4">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <Upload className="h-4 w-4 text-purple-400" />
            Upload Reference Document
          </h2>

          <div>
            <label htmlFor="rag-file-input" className="block text-sm font-medium text-slate-300 mb-1.5">
              Document File (PDF, DOCX, TXT, MD — max 10 MB)
            </label>
            <input
              id="rag-file-input"
              type="file"
              accept=".pdf,.docx,.txt,.md"
              onChange={(e) => setFile(e.target.files?.[0] || null)}
              className="block w-full text-sm text-slate-300 file:mr-4 file:rounded-xl file:border-0 file:bg-purple-600/20 file:px-4 file:py-2 file:text-sm file:font-semibold file:text-purple-300 hover:file:bg-purple-600/30 cursor-pointer"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label htmlFor="rag-title" className="block text-xs font-medium text-slate-400 mb-1">
                Document Title (Optional)
              </label>
              <input
                id="rag-title"
                type="text"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                placeholder="ACM CS2023 Guidelines"
                className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white purple-ring"
              />
            </div>
            <div>
              <label htmlFor="rag-subject" className="block text-xs font-medium text-slate-400 mb-1">
                Subject / Discipline
              </label>
              <input
                id="rag-subject"
                type="text"
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                placeholder="Computer Science"
                className="w-full rounded-xl border border-slate-700 bg-navy-950 px-3 py-2 text-sm text-white purple-ring"
              />
            </div>
          </div>

          <button
            type="submit"
            disabled={uploading}
            className="inline-flex items-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-5 py-2.5 text-sm font-semibold text-white shadow-glow transition-all"
          >
            {uploading ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" />
                Chunking &amp; Embedding...
              </>
            ) : (
              <>
                <Upload className="h-4 w-4" />
                Upload &amp; Index
              </>
            )}
          </button>
        </form>

        <form onSubmit={handleSearch} className="glass-panel rounded-2xl p-6 space-y-4">
          <h2 className="text-lg font-semibold text-white flex items-center gap-2">
            <Search className="h-4 w-4 text-purple-400" />
            Test Vector Retrieval
          </h2>

          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="text"
              aria-label="Semantic search query"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="e.g., distributed systems laboratory competencies"
              className="flex-1 rounded-xl border border-slate-700 bg-navy-950 px-3.5 py-2.5 text-sm text-white purple-ring"
            />
            <input
              type="text"
              aria-label="Filter by subject"
              value={subjectFilter}
              onChange={(e) => setSubjectFilter(e.target.value)}
              placeholder="Subject filter"
              className="w-full sm:w-36 rounded-xl border border-slate-700 bg-navy-950 px-3 py-2.5 text-sm text-white purple-ring"
            />
            <select
              aria-label="Search engine"
              value={engine}
              onChange={(e) => setEngine(e.target.value)}
              className="rounded-xl border border-slate-700 bg-navy-950 px-3 py-2.5 text-sm text-slate-200 purple-ring"
            >
              <option value="both">ChromaDB + FAISS</option>
              <option value="chroma">ChromaDB</option>
              <option value="faiss">FAISS</option>
            </select>
          </div>

          <button
            type="submit"
            disabled={searching}
            className="inline-flex items-center gap-2 rounded-xl border border-purple-500/40 bg-purple-600/20 hover:bg-purple-600/30 px-4 py-2 text-sm font-semibold text-purple-200 transition-all"
          >
            {searching ? <Loader2 className="h-4 w-4 animate-spin" /> : <Search className="h-4 w-4" />}
            Run Similarity Search
          </button>

          {results !== null && (
            <div className="space-y-2.5 max-h-56 overflow-y-auto pt-2">
              {results.length === 0 ? (
                <p className="text-xs text-slate-400">No matching chunks retrieved.</p>
              ) : (
                results.map((r, i) => (
                  <div
                    key={`${r.document_id}-${i}`}
                    className="rounded-xl border border-slate-800 bg-navy-950/80 p-3 text-xs space-y-1"
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold text-purple-300">
                        {r.title || r.filename}
                      </span>
                      <Badge variant="purple">
                        {r.source_engine} • {Number(r.score || 0).toFixed(3)}
                      </Badge>
                    </div>
                    <p className="text-slate-300 leading-relaxed line-clamp-3">
                      {r.text}
                    </p>
                  </div>
                ))
              )}
            </div>
          )}
        </form>
      </div>

      <div className="space-y-4">
        <h2 className="text-lg font-semibold text-white">Indexed Reference Documents</h2>
        {loading ? (
          <LoadingSpinner label="Loading indexed documents..." />
        ) : documents.length === 0 ? (
          <EmptyState
            icon={FileText}
            title="Knowledge base is empty"
            description="Upload syllabus PDFs, DOCX guidelines, or markdown notes above to activate RAG retrieval."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {documents.map((doc) => (
              <div key={doc.id} className="glass-panel rounded-2xl p-5 flex flex-col justify-between gap-3">
                <div>
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-semibold text-white text-sm truncate">
                      {doc.title || doc.original_filename}
                    </h3>
                    <Badge variant="purple">{doc.file_type?.toUpperCase()}</Badge>
                  </div>
                  <p className="text-xs text-slate-400 mt-1">
                    {doc.subject || 'General'} • {doc.chunk_count} chunks
                  </p>
                </div>

                <div className="flex items-center justify-between pt-2 border-t border-slate-800/80 text-xs text-slate-500">
                  <span>{new Date(doc.created_at).toLocaleDateString()}</span>
                  <button
                    type="button"
                    onClick={() => handleDelete(doc.id)}
                    className="inline-flex items-center gap-1 text-rose-400 hover:text-rose-300"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                    Remove
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
