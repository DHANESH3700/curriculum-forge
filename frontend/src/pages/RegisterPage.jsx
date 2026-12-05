import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { GraduationCap, User, Mail, Lock, Building2, ArrowRight, Loader2 } from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useToast } from '../context/ToastContext';

export function RegisterPage() {
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    institution: '',
    password: '',
    confirmPassword: '',
  });
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');

  const { register } = useAuth();
  const toast = useToast();
  const navigate = useNavigate();

  const updateField = (field) => (e) =>
    setForm((prev) => ({ ...prev, [field]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');

    if (!form.full_name.trim() || !form.email.trim() || !form.password) {
      setError('Full name, email, and password are required.');
      return;
    }
    if (form.password.length < 8) {
      setError('Password must be at least 8 characters long.');
      return;
    }
    if (form.password !== form.confirmPassword) {
      setError('Passwords do not match.');
      return;
    }

    setSubmitting(true);
    try {
      await register({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        institution: form.institution.trim(),
        password: form.password,
      });
      toast.success('Account created! Welcome to CurricuForge.');
      navigate('/dashboard', { replace: true });
    } catch (err) {
      setError(err.message || 'Registration failed');
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen bg-obsidian flex items-center justify-center px-4 py-12">
      <div className="w-full max-w-md">
        <Link to="/" className="flex items-center justify-center gap-3 mb-8">
          <div className="h-10 w-10 rounded-xl bg-gradient-to-br from-purple-500 to-indigo-600 flex items-center justify-center shadow-glow">
            <GraduationCap className="h-5 w-5 text-white" />
          </div>
          <span className="text-xl font-bold text-white">CurricuForge</span>
        </Link>

        <div className="glass-panel rounded-2xl p-8">
          <h1 className="text-2xl font-bold text-white">Create educator account</h1>
          <p className="mt-1.5 text-sm text-slate-400">
            Start designing AI-assisted, outcomes-based curricula.
          </p>

          {error && (
            <div
              role="alert"
              className="mt-5 rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-sm text-rose-200"
            >
              {error}
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4" noValidate>
            <div>
              <label
                htmlFor="reg-name"
                className="block text-sm font-medium text-slate-300 mb-1.5"
              >
                Full Name
              </label>
              <div className="relative">
                <User className="h-4 w-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-name"
                  type="text"
                  required
                  value={form.full_name}
                  onChange={updateField('full_name')}
                  placeholder="Dr. Elena Vance"
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 pl-10 pr-4 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="reg-email"
                className="block text-sm font-medium text-slate-300 mb-1.5"
              >
                Email Address
              </label>
              <div className="relative">
                <Mail className="h-4 w-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-email"
                  type="email"
                  autoComplete="email"
                  required
                  value={form.email}
                  onChange={updateField('email')}
                  placeholder="educator@university.edu"
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 pl-10 pr-4 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="reg-institution"
                className="block text-sm font-medium text-slate-300 mb-1.5"
              >
                Institution / Department (Optional)
              </label>
              <div className="relative">
                <Building2 className="h-4 w-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-institution"
                  type="text"
                  value={form.institution}
                  onChange={updateField('institution')}
                  placeholder="Department of Computer Science"
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 pl-10 pr-4 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="reg-password"
                className="block text-sm font-medium text-slate-300 mb-1.5"
              >
                Password
              </label>
              <div className="relative">
                <Lock className="h-4 w-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-password"
                  type="password"
                  autoComplete="new-password"
                  required
                  value={form.password}
                  onChange={updateField('password')}
                  placeholder="Minimum 8 characters"
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 pl-10 pr-4 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring"
                />
              </div>
            </div>

            <div>
              <label
                htmlFor="reg-confirm"
                className="block text-sm font-medium text-slate-300 mb-1.5"
              >
                Confirm Password
              </label>
              <div className="relative">
                <Lock className="h-4 w-4 text-slate-500 absolute left-3.5 top-1/2 -translate-y-1/2" />
                <input
                  id="reg-confirm"
                  type="password"
                  autoComplete="new-password"
                  required
                  value={form.confirmPassword}
                  onChange={updateField('confirmPassword')}
                  placeholder="Repeat your password"
                  className="w-full rounded-xl border border-slate-700 bg-navy-950 pl-10 pr-4 py-2.5 text-sm text-white placeholder:text-slate-500 purple-ring"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={submitting}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-purple-600 hover:bg-purple-500 disabled:opacity-60 px-4 py-3 text-sm font-semibold text-white shadow-glow transition-all mt-2"
            >
              {submitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Creating Account...
                </>
              ) : (
                <>
                  Create Account
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          <p className="mt-6 text-center text-sm text-slate-400">
            Already registered?{' '}
            <Link
              to="/login"
              className="font-semibold text-purple-400 hover:text-purple-300"
            >
              Sign in instead
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
