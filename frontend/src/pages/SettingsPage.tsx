import { Download, Trash2 } from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuth } from "../features/auth/AuthContext";
import { apiFetch, clearStoredTokens } from "../services/api";
import type { User } from "../types/auth";

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const navigate = useNavigate();

  const [displayName, setDisplayName] = useState(user?.display_name ?? "");
  const [currency, setCurrency] = useState(user?.preferred_currency ?? "USD");
  const [timezone, setTimezone] = useState(user?.timezone ?? "UTC");
  const [allowLlm, setAllowLlm] = useState(
    user?.preferences?.privacy_preferences.allow_llm_document_processing ?? false
  );
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault();
    setStatusMsg(null);
    await apiFetch<User>("/users/me", {
      method: "PATCH",
      body: JSON.stringify({
        display_name: displayName,
        preferred_currency: currency,
        timezone,
      }),
    });
    await apiFetch("/users/me/preferences", {
      method: "PATCH",
      body: JSON.stringify({
        privacy_preferences: {
          allow_llm_document_processing: allowLlm,
        },
      }),
    });
    await refreshUser();
    setStatusMsg("Settings saved.");
  };

  const handleExport = async () => {
    const data = await apiFetch<Record<string, unknown>>("/users/me/export");
    const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "afterbuy-data-export.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDeleteAccount = async () => {
    await apiFetch<void>("/users/me", { method: "DELETE" });
    clearStoredTokens();
    navigate("/");
  };

  return (
    <div className="max-w-2xl space-y-8">
      <div>
        <h1 className="text-2xl font-bold text-slate-900">Account & Privacy Settings</h1>
        <p className="text-sm text-slate-600 mt-1">
          Manage your profile, privacy preferences, and data controls.
        </p>
      </div>

      {statusMsg && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-emerald-800">
          {statusMsg}
        </div>
      )}

      <form
        onSubmit={handleProfileSave}
        className="bg-white border border-stone-200/80 rounded-2xl p-6 space-y-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
      >
        <h2 className="font-semibold text-slate-900">Profile</h2>
        <div>
          <label className="block text-sm font-medium text-slate-700 mb-1">Display name</label>
          <input
            type="text"
            value={displayName}
            onChange={(e) => setDisplayName(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
        </div>

        <div className="grid grid-cols-2 gap-4">
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Currency</label>
            <select
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
            >
              <option value="USD">USD</option>
              <option value="INR">INR</option>
              <option value="EUR">EUR</option>
              <option value="GBP">GBP</option>
            </select>
          </div>
          <div>
            <label className="block text-sm font-medium text-slate-700 mb-1">Timezone</label>
            <input
              type="text"
              value={timezone}
              onChange={(e) => setTimezone(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
          </div>
        </div>

        <div className="pt-2 border-t border-slate-200">
          <label className="flex items-start gap-3 cursor-pointer">
            <input
              type="checkbox"
              checked={allowLlm}
              onChange={(e) => setAllowLlm(e.target.checked)}
              className="mt-1 rounded border-slate-300 text-indigo-600"
            />
            <div>
              <span className="block text-sm font-medium text-slate-900">
                Allow automated document & policy drafting
              </span>
              <span className="block text-xs text-slate-500">
                When enabled, personal details are redacted before external processing. Core
                features work without this.
              </span>
            </div>
          </label>
        </div>

        <button
          type="submit"
          className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800 transition-colors"
        >
          Save changes
        </button>
      </form>

      <div className="bg-white border border-stone-200/80 rounded-2xl p-6 space-y-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <h2 className="font-semibold text-slate-900">Data Portability & Deletion</h2>
        <div className="flex flex-wrap gap-3">
          <button
            type="button"
            onClick={handleExport}
            className="inline-flex items-center gap-2 px-4 py-2 border border-slate-300 text-sm font-medium text-slate-700 rounded-lg hover:bg-slate-50"
          >
            <Download className="h-4 w-4" />
            Export my data (JSON)
          </button>

          {!confirmDelete ? (
            <button
              type="button"
              onClick={() => setConfirmDelete(true)}
              className="inline-flex items-center gap-2 px-4 py-2 border border-red-200 text-sm font-medium text-red-600 rounded-lg hover:bg-red-50"
            >
              <Trash2 className="h-4 w-4" />
              Delete account
            </button>
          ) : (
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={handleDeleteAccount}
                className="px-4 py-2 bg-red-600 text-white text-sm font-medium rounded-lg hover:bg-red-700"
              >
                Confirm permanent deletion
              </button>
              <button
                type="button"
                onClick={() => setConfirmDelete(false)}
                className="px-3 py-2 text-sm text-slate-600 hover:text-slate-900"
              >
                Cancel
              </button>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
