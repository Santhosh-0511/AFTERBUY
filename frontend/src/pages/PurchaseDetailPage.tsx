import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, Clock, Download, FileText, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { Link, useParams } from "react-router-dom";
import { apiFetch, getStoredTokens } from "../services/api";
import type { DocumentRecord, PurchaseItem, ReturnEligibility } from "../types/domain";
import { formatMoney } from "../utils/currency";

interface TimelineEvent {
  event: string;
  timestamp: string;
  detail: string;
}

export function PurchaseDetailPage() {
  const { id } = useParams<{ id: string }>();
  const qc = useQueryClient();
  const [notes, setNotes] = useState<string | null>(null);
  const [status, setStatus] = useState<string | null>(null);
  const [deliveryDate, setDeliveryDate] = useState<string | null>(null);
  const [savedMsg, setSavedMsg] = useState(false);

  const { data: purchase, isLoading } = useQuery({
    queryKey: ["purchase", id],
    queryFn: () => apiFetch<PurchaseItem>(`/purchases/${id}`),
    enabled: Boolean(id),
  });

  const { data: timeline = [] } = useQuery({
    queryKey: ["purchase-timeline", id],
    queryFn: () => apiFetch<TimelineEvent[]>(`/purchases/${id}/timeline`),
    enabled: Boolean(id),
  });

  const { data: eligibility } = useQuery({
    queryKey: ["purchase-eligibility", id],
    queryFn: () => apiFetch<ReturnEligibility>(`/purchases/${id}/return-eligibility`),
    enabled: Boolean(id),
  });

  const { data: linkedDocs = [] } = useQuery({
    queryKey: ["purchase-docs", id],
    queryFn: () => apiFetch<DocumentRecord[]>(`/purchases/${id}/documents`),
    enabled: Boolean(id),
  });

  const handleDownloadDoc = async (doc: DocumentRecord) => {
    const baseUrl = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000/api/v1";
    const { accessToken } = getStoredTokens();
    const res = await fetch(`${baseUrl}/documents/${doc.id}/download`, {
      headers: accessToken ? { Authorization: `Bearer ${accessToken}` } : {},
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = doc.original_filename;
    a.click();
    URL.revokeObjectURL(url);
  };

  const updateMutation = useMutation({
    mutationFn: () => {
      const resolvedDelivery =
        deliveryDate !== null
          ? deliveryDate
            ? new Date(deliveryDate).toISOString()
            : null
          : purchase?.delivery_date ?? null;
      return apiFetch<PurchaseItem>(`/purchases/${id}`, {
        method: "PATCH",
        body: JSON.stringify({
          ownership_status: status ?? purchase?.ownership_status,
          notes: notes ?? purchase?.notes,
          delivery_date: resolvedDelivery,
        }),
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["purchase", id] });
      qc.invalidateQueries({ queryKey: ["purchase-eligibility", id] });
      qc.invalidateQueries({ queryKey: ["purchase-timeline", id] });
      qc.invalidateQueries({ queryKey: ["purchases"] });
      setSavedMsg(true);
      setTimeout(() => setSavedMsg(false), 2500);
    },
  });

  if (isLoading) {
    return <p className="text-sm text-slate-500">Loading purchase details...</p>;
  }

  if (!purchase) {
    return <p className="text-sm text-red-600">Purchase not found.</p>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-3">
        <Link
          to="/purchases"
          className="inline-flex items-center gap-1.5 text-sm text-slate-600 hover:text-slate-900"
        >
          <ArrowLeft className="h-4 w-4" />
          Back to purchases
        </Link>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl p-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">{purchase.product_name}</h1>
          <p className="text-sm text-slate-500 mt-1">
            {purchase.order?.merchant_name ?? "Merchant"} ·{" "}
            <span className="capitalize">{purchase.category}</span>
            {purchase.order?.external_order_id ? ` · Order ${purchase.order.external_order_id}` : ""}
          </p>
        </div>
        <div className="text-right">
          <p className="text-2xl font-semibold text-slate-900">
            {formatMoney(purchase.total_price_minor, purchase.currency)}
          </p>
          <p className="text-xs text-slate-500 mt-0.5">Qty: {purchase.quantity}</p>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4">
          <h2 className="text-sm font-semibold text-slate-900">Ownership & Notes</h2>

          {savedMsg && (
            <div className="p-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-700">
              Changes saved.
            </div>
          )}

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Ownership Status</label>
            <select
              value={status ?? purchase.ownership_status}
              onChange={(e) => setStatus(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
            >
              <option value="ACTIVE">ACTIVE</option>
              <option value="RETURNED">RETURNED</option>
              <option value="SOLD">SOLD</option>
              <option value="DONATED">DONATED</option>
              <option value="RETIRED">RETIRED</option>
              <option value="ARCHIVED">ARCHIVED</option>
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Delivery Date</label>
            <input
              type="date"
              value={
                deliveryDate ??
                (purchase.delivery_date ? purchase.delivery_date.slice(0, 10) : "")
              }
              onChange={(e) => setDeliveryDate(e.target.value)}
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Notes</label>
            <textarea
              rows={3}
              value={notes ?? purchase.notes ?? ""}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Serial number notes, accessories, or condition..."
              className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
          </div>

          <button
            onClick={() => updateMutation.mutate()}
            disabled={updateMutation.isPending}
            className="px-4 py-2 bg-indigo-600 text-white text-sm font-medium rounded-lg hover:bg-indigo-700"
          >
            {updateMutation.isPending ? "Saving..." : "Save updates"}
          </button>
        </div>

        <div className="space-y-6">
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-2">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-indigo-600" />
              <h2 className="text-sm font-semibold text-slate-900">Return Eligibility</h2>
            </div>
            {eligibility ? (
              <div className="text-sm space-y-1">
                <p className="font-medium text-slate-900 uppercase">
                  {eligibility.eligibility_status}
                </p>
                <p className="text-slate-600 text-xs">{eligibility.reason}</p>
              </div>
            ) : (
              <p className="text-xs text-slate-500">Checking eligibility...</p>
            )}
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
            <div className="flex items-center gap-2">
              <FileText className="h-4 w-4 text-slate-500" />
              <h2 className="text-sm font-semibold text-slate-900">Linked Documents</h2>
            </div>
            {linkedDocs.length === 0 ? (
              <p className="text-xs text-slate-500">No invoices or documents linked yet.</p>
            ) : (
              <div className="space-y-2">
                {linkedDocs.map((doc) => (
                  <div
                    key={doc.id}
                    className="flex items-center justify-between gap-2 text-sm py-1.5 border-b border-slate-100 last:border-0"
                  >
                    <span className="truncate text-slate-700">{doc.original_filename}</span>
                    <button
                      type="button"
                      onClick={() => void handleDownloadDoc(doc)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium bg-stone-100 hover:bg-stone-200 text-slate-800 rounded-lg shrink-0"
                    >
                      <Download className="h-3.5 w-3.5" />
                      Download
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
            <div className="flex items-center gap-2">
              <Clock className="h-4 w-4 text-slate-500" />
              <h2 className="text-sm font-semibold text-slate-900">Ownership Timeline</h2>
            </div>
            <div className="space-y-2.5">
              {timeline.map((ev, idx) => (
                <div key={idx} className="text-sm border-l-2 border-slate-200 pl-3 py-0.5">
                  <p className="font-medium text-slate-900">{ev.event}</p>
                  <p className="text-xs text-slate-600">{ev.detail}</p>
                  <p className="text-[11px] text-slate-400">
                    {new Date(ev.timestamp).toLocaleString()}
                  </p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
