import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, FileText, Trash2, Upload } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../features/auth/AuthContext";
import { apiFetch } from "../services/api";
import type { DocumentRecord } from "../types/domain";

export function DocumentsPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [selectedDoc, setSelectedDoc] = useState<DocumentRecord | null>(null);
  const [productName, setProductName] = useState("");
  const [merchantName, setMerchantName] = useState("");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState(user?.preferred_currency ?? "USD");
  const [category, setCategory] = useState("electronics");
  const [deliveryDate, setDeliveryDate] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [isDragging, setIsDragging] = useState(false);

  const { data: docs = [], isLoading } = useQuery({
    queryKey: ["documents"],
    queryFn: () => apiFetch<DocumentRecord[]>("/documents"),
  });

  const uploadMutation = useMutation({
    mutationFn: async (file: File) => {
      setErrorMsg(null);
      const form = new FormData();
      form.append("file", file);
      form.append("document_type", "invoice");
      return apiFetch<DocumentRecord>("/documents/upload", { method: "POST", body: form });
    },
    onSuccess: (doc) => {
      qc.invalidateQueries({ queryKey: ["documents"] });
      openReview(doc);
    },
    onError: (err) => {
      setErrorMsg(err instanceof Error ? err.message : "Document upload failed.");
    },
  });

  const confirmMutation = useMutation({
    mutationFn: (docId: string) => {
      setErrorMsg(null);
      return apiFetch(`/documents/${docId}/confirm-extraction`, {
        method: "POST",
        body: JSON.stringify({
          product_name: productName,
          merchant_name: merchantName,
          total_amount_minor: Math.round(parseFloat(amount || "0") * 100),
          currency,
          category: category.trim().toLowerCase() || "general",
          delivery_date: deliveryDate ? new Date(deliveryDate).toISOString() : null,
        }),
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["documents"] });
      qc.invalidateQueries({ queryKey: ["purchases"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
      setSelectedDoc(null);
    },
    onError: (err) => {
      setErrorMsg(err instanceof Error ? err.message : "Failed to confirm extraction.");
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/documents/${id}`, { method: "DELETE" }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["documents"] }),
  });

  const openReview = (doc: DocumentRecord) => {
    const fields = doc.extractions?.[0]?.extracted_fields ?? {};
    setSelectedDoc(doc);
    setProductName(String(fields.product_name ?? ""));
    setMerchantName(String(fields.merchant_name ?? ""));
    const minor = Number(fields.total_amount_minor ?? 0);
    setAmount(minor ? (minor / 100).toFixed(2) : "");
    setCurrency(String(fields.currency ?? user?.preferred_currency ?? "USD"));
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">Document Center</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Upload PDF invoices or receipt photos, review extracted fields, and confirm purchases.
        </p>
      </div>

      <label
        onDragOver={(e) => {
          e.preventDefault();
          setIsDragging(true);
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={(e) => {
          e.preventDefault();
          setIsDragging(false);
          const file = e.dataTransfer.files?.[0];
          if (file) uploadMutation.mutate(file);
        }}
        className={`flex flex-col items-center justify-center p-8 rounded-2xl border-2 border-dashed cursor-pointer transition-colors ${
          isDragging
            ? "border-slate-900 bg-stone-100"
            : "border-stone-300 bg-white hover:bg-stone-50/70"
        }`}
      >
        <div className="h-11 w-11 rounded-xl bg-stone-100 flex items-center justify-center mb-3">
          <Upload className="h-5 w-5 text-slate-700" />
        </div>
        <p className="text-sm font-semibold text-slate-900">
          {uploadMutation.isPending ? "Uploading & extracting..." : "Drop invoice here or click to upload"}
        </p>
        <p className="text-xs text-slate-500 mt-1">
          Supports PDF, PNG, JPG, WEBP, or TXT up to 15 MB
        </p>
        <input
          type="file"
          accept=".pdf,.png,.jpg,.jpeg,.webp,.txt"
          className="hidden"
          onChange={(e) => {
            const file = e.target.files?.[0];
            e.target.value = "";
            if (file) uploadMutation.mutate(file);
          }}
        />
      </label>

      {errorMsg && (
        <div className="p-3 rounded-xl bg-red-50 border border-red-200 text-sm text-red-700">
          {errorMsg}
        </div>
      )}

      {selectedDoc && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            confirmMutation.mutate(selectedDoc.id);
          }}
          className="bg-white border border-stone-300 rounded-2xl p-5 space-y-4 shadow-sm"
        >
          <div className="flex items-center justify-between">
            <h2 className="font-semibold text-slate-900 text-sm">
              Review Extracted Fields: {selectedDoc.original_filename}
            </h2>
            <button
              type="button"
              onClick={() => setSelectedDoc(null)}
              className="text-xs text-slate-500 hover:text-slate-900"
            >
              Close
            </button>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <input
              required
              placeholder="Product name"
              value={productName}
              onChange={(e) => setProductName(e.target.value)}
              className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
            />
            <input
              required
              placeholder="Merchant"
              value={merchantName}
              onChange={(e) => setMerchantName(e.target.value)}
              className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
            />
            <input
              required
              type="number"
              step="0.01"
              placeholder="Total amount"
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
              placeholder="Category (e.g. electronics)"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
            />
            <input
              type="date"
              title="Delivery date"
              value={deliveryDate}
              onChange={(e) => setDeliveryDate(e.target.value)}
              className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={confirmMutation.isPending}
            className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
          >
            {confirmMutation.isPending ? "Confirming..." : "Confirm & create purchase"}
          </button>
        </form>
      )}

      <div className="bg-white border border-stone-200/80 rounded-2xl divide-y divide-stone-100 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        {isLoading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading documents...</p>
        ) : docs.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">
            No documents uploaded yet. Upload a PDF invoice or receipt above to begin.
          </p>
        ) : (
          docs.map((doc) => (
            <div key={doc.id} className="p-4 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-center gap-3">
                <div className="h-9 w-9 rounded-lg bg-stone-100 flex items-center justify-center">
                  <FileText className="h-4 w-4 text-slate-600" />
                </div>
                <div>
                  <p className="text-sm font-medium text-slate-900">{doc.original_filename}</p>
                  <p className="text-xs text-slate-500">
                    {(doc.file_size_bytes / 1024).toFixed(1)} KB · {doc.extraction_status}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                {doc.duplicate_of_id && (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs bg-amber-50 text-amber-700">
                    <AlertTriangle className="h-3 w-3" /> Duplicate
                  </span>
                )}
                {doc.extraction_status === "CONFIRMED" ? (
                  <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-full text-xs bg-emerald-50 text-emerald-700">
                    <CheckCircle2 className="h-3 w-3" /> Confirmed
                  </span>
                ) : (
                  <button
                    onClick={() => openReview(doc)}
                    className="px-3 py-1.5 text-xs font-medium bg-stone-100 hover:bg-stone-200 text-slate-800 rounded-lg"
                  >
                    Review & confirm
                  </button>
                )}
                <button
                  onClick={() => deleteMutation.mutate(doc.id)}
                  className="p-1.5 text-slate-400 hover:text-red-600"
                  title="Delete document"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
