import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { useAuth } from "../features/auth/AuthContext";

export function GoogleCallbackPage() {
  const [params] = useSearchParams();
  const { loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const code = params.get("code");
    if (!code) {
      setError("Missing Google authorization code.");
      return;
    }
    loginWithGoogle(code)
      .then(() => navigate("/dashboard", { replace: true }))
      .catch((err) => setError(err instanceof Error ? err.message : "Google sign-in failed."));
  }, [params, loginWithGoogle, navigate]);

  return (
    <div className="min-h-screen flex items-center justify-center bg-slate-50 px-4">
      <div className="bg-white border border-slate-200 rounded-xl p-6 max-w-sm w-full text-center text-sm">
        {error ? (
          <div className="space-y-3">
            <p className="text-red-600">{error}</p>
            <Link
              to="/login"
              className="inline-block text-xs font-medium text-slate-700 hover:text-slate-900 underline"
            >
              Back to sign in
            </Link>
          </div>
        ) : (
          <p className="text-slate-600">Completing Google sign-in...</p>
        )}
      </div>
    </div>
  );
}
