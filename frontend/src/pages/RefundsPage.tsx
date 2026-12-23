import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Check, Plus, RefreshCw, Upload, X } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../features/auth/AuthContext";
import { apiFetch } from "../services/api";
import type { RefundMatchRecord, RefundRecord } from "../types/domain";
import { formatMoney } from "../utils/currency";

export function RefundsPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [merchant, setMerchant] = useState("");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState(user?.preferred_currency ?? "USD");
  const [refCode, setRefCode] = useState("");
  const [reconcileResult, setReconcileResult] = useState<RefundMatchRecord[] | null>(null);
  const [selectedRefundId, setSelectedRefundId] = useState<string | null>(null);
  const [importMsg, setImportMsg] = useState<string | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: refunds = [], isLoading } = useQuery({
    queryKey: ["refunds"],
    queryFn: () => apiFetch<RefundRecord[]>("/refunds"),
  });

  const { data: selectedMatches = [] } = useQuery({
    queryKey: ["refund-matches", selectedRefundId],
    queryFn: () => apiFetch<RefundMatchRecord[]>(`/refunds/${selectedRefundId}/matches`),
    enabled: Boolean(selectedRefundId),
  });

  const createMutation = useMutation({
    mutationFn: () => {
      setErrorMsg(null);
      return apiFetch<RefundRecord>("/refunds", {
        method: "POST",
        body: JSON.stringify({
          merchant_name: merchant,
          expected_amount_minor: Math.round(parseFloat(amount || "0") * 100),
          currency,
          external_reference: refCode || null,
        }),
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["refunds"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
      setMerchant("");
      setAmount("");
      setRefCode("");
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : "Failed to create refund."),
  });

  const importCsvMutation = useMutation({
    mutationFn: async (file: File) => {
      setErrorMsg(null);
      const form = new FormData();
      form.append("file", file);
      return apiFetch<{ imported: number; skipped_duplicates: number }>("/transactions/import", {
        method: "POST",
        body: form,
      });
    },
    onSuccess: (res) => {
      setImportMsg(
        `Imported ${res.imported} transactions (${res.skipped_duplicates} duplicates skipped).`
      );
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : "CSV import failed."),
  });

  const reconcileMutation = useMutation({
    mutationFn: () => apiFetch<RefundMatchRecord[]>("/refunds/reconcile", { method: "POST" }),
    onSuccess: (matches) => {
      setReconcileResult(matches);
      qc.invalidateQueries({ queryKey: ["refunds"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
      if (selectedRefundId) {
        qc.invalidateQueries({ queryKey: ["refund-matches", selectedRefundId] });
      }
    },
  });

  const confirmMatchMutation = useMutation({
    mutationFn: ({
      refundId,
      matchId,
      approve,
    }: {
      refundId: string;
      matchId: string;
      approve: boolean;
    }) =>
      apiFetch(`/refunds/${refundId}/confirm-match`, {
        method: "POST",
        body: JSON.stringify({ match_id: matchId, approve }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["refunds"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
      if (selectedRefundId) {
        qc.invalidateQueries({ queryKey: ["refund-matches", selectedRefundId] });
      }
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Refund Reconciliation</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Track expected merchant refunds and match them against imported bank CSV credits.
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <label className="inline-flex items-center gap-2 px-3.5 py-2 bg-white border border-stone-200 text-slate-700 text-sm font-medium rounded-xl hover:bg-stone-50 cursor-pointer">
            <Upload className="h-4 w-4" />
            Import CSV
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => {
                const f = e.target.files?.[0];
                e.target.value = "";
                if (f) importCsvMutation.mutate(f);
              }}
            />
          </label>
          <button
            onClick={() => reconcileMutation.mutate()}
            disabled={reconcileMutation.isPending}
            className="inline-flex items-center gap-2 px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
          >
            <RefreshCw className="h-4 w-4 text-emerald-400" />
            {reconcileMutation.isPending ? "Matching..." : "Run reconciliation"}
          </button>
        </div>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
          {errorMsg}
        </div>
      )}

      {importMsg && (
        <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-sm text-emerald-800">
          {importMsg}
        </div>
      )}

      {reconcileResult && (
        <div className="p-4 rounded-xl bg-white border border-stone-200 text-sm">
          <p className="font-medium text-slate-900">
            Reconciliation finished: {reconcileResult.length} match(es) proposed.
          </p>
        </div>
      )}

      <form
        onSubmit={(e) => {
          e.preventDefault();
          createMutation.mutate();
        }}
        className="bg-white border border-stone-200/80 rounded-2xl p-5 grid sm:grid-cols-2 lg:grid-cols-5 gap-3 shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
      >
        <input
          required
          placeholder="Merchant"
          value={merchant}
          onChange={(e) => setMerchant(e.target.value)}
          className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
        />
        <input
          required
          type="number"
          step="0.01"
          min="0.01"
          placeholder="Expected amount"
          value={amount}
          onChange={(e) => setAmount(e.target.value)}
          className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
        />
        <select
          value={currency}
          onChange={(e) => setCurrency(e.target.value)}
          className="px-3 py-2 border border-stone-300 rounded-lg text-sm bg-white"
        >
          <option value="USD">USD</option>
          <option value="INR">INR</option>
          <option value="EUR">EUR</option>
          <option value="GBP">GBP</option>
        </select>
        <input
          placeholder="Reference / UTR (optional)"
          value={refCode}
          onChange={(e) => setRefCode(e.target.value)}
          className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
        />
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="inline-flex items-center justify-center gap-1.5 px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
        >
          <Plus className="h-4 w-4" />
          Expect refund
        </button>
      </form>

      {selectedRefundId && (
        <div className="bg-white border border-stone-200 rounded-2xl p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Candidate Transaction Matches</h2>
            <button
              onClick={() => setSelectedRefundId(null)}
              className="text-xs text-slate-500 hover:text-slate-900"
            >
              Close
            </button>
          </div>
          {selectedMatches.length === 0 ? (
            <p className="text-xs text-slate-500">
              No matches proposed yet. Import your bank CSV and click Run reconciliation.
            </p>
          ) : (
            <div className="divide-y divide-stone-100">
              {selectedMatches.map((m) => (
                <div key={m.id} className="py-2.5 flex flex-wrap items-center justify-between gap-3 text-sm">
                  <div>
                    <p className="font-medium text-slate-900">
                      Confidence: {Math.round(m.confidence_score * 100)}% ({m.matching_method})
                    </p>
                    <p className="text-xs text-slate-500">Status: {m.verification_status}</p>
                  </div>
                  {m.verification_status === "PENDING_CONFIRMATION" && (
                    <div className="flex gap-2">
                      <button
                        onClick={() =>
                          confirmMatchMutation.mutate({
                            refundId: selectedRefundId,
                            matchId: m.id,
                            approve: true,
                          })
                        }
                        className="inline-flex items-center gap-1 px-2.5 py-1 bg-emerald-600 text-white text-xs rounded-lg hover:bg-emerald-700"
                      >
                        <Check className="h-3 w-3" /> Confirm
                      </button>
                      <button
                        onClick={() =>
                          confirmMatchMutation.mutate({
                            refundId: selectedRefundId,
                            matchId: m.id,
                            approve: false,
                          })
                        }
                        className="inline-flex items-center gap-1 px-2.5 py-1 bg-stone-200 text-slate-700 text-xs rounded-lg hover:bg-stone-300"
                      >
                        <X className="h-3 w-3" /> Reject
                      </button>
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <div className="bg-white border border-stone-200/80 rounded-2xl overflow-hidden shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        {isLoading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading refunds...</p>
        ) : refunds.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">No refunds tracked yet.</p>
        ) : (
          <table className="w-full text-sm text-left">
            <thead className="bg-stone-50 border-b border-stone-200 text-xs uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Merchant</th>
                <th className="px-4 py-3">Expected Amount</th>
                <th className="px-4 py-3">Reference</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3 text-right">Matches</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-stone-100">
              {refunds.map((r) => (
                <tr key={r.id}>
                  <td className="px-4 py-3 font-medium text-slate-900">{r.merchant_name}</td>
                  <td className="px-4 py-3 font-medium text-slate-900">
                    {formatMoney(r.expected_amount_minor, r.currency)}
                  </td>
                  <td className="px-4 py-3 text-slate-600">{r.external_reference ?? "—"}</td>
                  <td className="px-4 py-3">
                    <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-stone-100 text-slate-700">
                      {r.status}
                    </span>
                  </td>
                  <td className="px-4 py-3 text-right">
                    <button
                      onClick={() => setSelectedRefundId(r.id)}
                      className="text-xs font-medium text-slate-700 hover:text-slate-900 underline"
                    >
                      Review matches
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
