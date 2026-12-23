import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, CheckSquare, Copy, LifeBuoy } from "lucide-react";
import { useState } from "react";
import { apiFetch } from "../services/api";
import type { PurchaseItem, SupportCaseRecord } from "../types/domain";

export function SupportPage() {
  const qc = useQueryClient();
  const [purchaseId, setPurchaseId] = useState("");
  const [issue, setIssue] = useState("");
  const [editedDrafts, setEditedDrafts] = useState<Record<string, string>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);

  const { data: purchases = [] } = useQuery({
    queryKey: ["purchases"],
    queryFn: () => apiFetch<PurchaseItem[]>("/purchases"),
  });
  const { data: cases = [] } = useQuery({
    queryKey: ["support-cases"],
    queryFn: () => apiFetch<SupportCaseRecord[]>("/support/cases"),
  });

  const prepareMutation = useMutation({
    mutationFn: () =>
      apiFetch<SupportCaseRecord>("/agents/prepare-support-request", {
        method: "POST",
        body: JSON.stringify({
          purchase_item_id: purchaseId,
          issue_description: issue,
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["support-cases"] });
      setIssue("");
    },
  });

  const updateCaseMutation = useMutation({
    mutationFn: ({
      caseId,
      draft_message,
      status,
    }: {
      caseId: string;
      draft_message?: string;
      status?: string;
    }) =>
      apiFetch(`/support/cases/${caseId}`, {
        method: "PATCH",
        body: JSON.stringify({ draft_message, status }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["support-cases"] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Support Assistant</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Generate evidence-backed claim checklists and editable support drafts. Nothing is sent
          without your approval.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          prepareMutation.mutate();
        }}
        className="bg-white border border-stone-200/80 rounded-2xl p-5 space-y-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
      >
        <select
          required
          value={purchaseId}
          onChange={(e) => setPurchaseId(e.target.value)}
          className="w-full max-w-md px-3 py-2 border border-stone-300 rounded-lg text-sm bg-white"
        >
          <option value="">Select affected purchase...</option>
          {purchases.map((p) => (
            <option key={p.id} value={p.id}>
              {p.product_name}
            </option>
          ))}
        </select>

        <textarea
          required
          rows={3}
          placeholder="Describe the defect or issue..."
          value={issue}
          onChange={(e) => setIssue(e.target.value)}
          className="w-full px-3 py-2 border border-stone-300 rounded-lg text-sm"
        />

        <button
          type="submit"
          disabled={prepareMutation.isPending}
          className="inline-flex items-center gap-2 px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
        >
          <LifeBuoy className="h-4 w-4 text-emerald-400" />
          {prepareMutation.isPending ? "Preparing draft..." : "Prepare support draft"}
        </button>
      </form>

      <div className="space-y-4">
        {cases.map((c) => {
          const currentDraft = editedDrafts[c.id] ?? c.draft_message;
          const isDirty = currentDraft !== c.draft_message;
          return (
            <div
              key={c.id}
              className="bg-white border border-stone-200/80 rounded-2xl p-5 space-y-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
            >
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm font-semibold text-slate-900">{c.issue_description}</p>
                <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-stone-100 text-slate-700 shrink-0">
                  {c.status}
                </span>
              </div>

              <div className="grid md:grid-cols-2 gap-4">
                <div>
                  <p className="text-xs font-semibold uppercase text-slate-500 mb-2">Checklist</p>
                  <ul className="space-y-1.5 text-sm text-slate-700">
                    {c.checklist.map((step, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <CheckSquare className="h-4 w-4 text-emerald-600 shrink-0 mt-0.5" />
                        <span>{step}</span>
                      </li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="text-xs font-semibold uppercase text-slate-500 mb-2">
                    Evidence Referenced
                  </p>
                  <ul className="space-y-1 text-xs text-slate-600">
                    {c.evidence_refs.map((ref, idx) => (
                      <li key={idx}>• {ref.label}</li>
                    ))}
                  </ul>
                </div>
              </div>

              <div>
                <p className="text-xs font-semibold uppercase text-slate-500 mb-1.5">
                  Editable Draft Message (Review before sending)
                </p>
                <textarea
                  rows={6}
                  value={currentDraft}
                  onChange={(e) =>
                    setEditedDrafts((prev) => ({ ...prev, [c.id]: e.target.value }))
                  }
                  className="w-full text-sm bg-stone-50 border border-stone-200 rounded-xl p-3 text-slate-800"
                />
              </div>

              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={async () => {
                    await navigator.clipboard.writeText(currentDraft);
                    setCopiedId(c.id);
                    setTimeout(() => setCopiedId(null), 2000);
                  }}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 border border-stone-300 text-slate-700 text-xs font-medium rounded-lg hover:bg-stone-50"
                >
                  {copiedId === c.id ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-600" /> Copied
                    </>
                  ) : (
                    <>
                      <Copy className="h-3.5 w-3.5" /> Copy message
                    </>
                  )}
                </button>
                {isDirty && (
                  <button
                    onClick={() =>
                      updateCaseMutation.mutate({ caseId: c.id, draft_message: currentDraft })
                    }
                    className="px-3.5 py-1.5 border border-stone-300 text-slate-700 text-xs font-medium rounded-lg hover:bg-stone-50"
                  >
                    Save draft edits
                  </button>
                )}
                {c.status === "DRAFT_READY" && (
                  <button
                    onClick={() =>
                      updateCaseMutation.mutate({
                        caseId: c.id,
                        draft_message: currentDraft,
                        status: "APPROVED",
                      })
                    }
                    className="px-3.5 py-1.5 bg-slate-900 text-white text-xs font-medium rounded-lg hover:bg-slate-800"
                  >
                    Approve draft
                  </button>
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}
