import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertOctagon } from "lucide-react";
import { useState } from "react";
import { apiFetch } from "../services/api";

interface RecallAlert {
  id: string;
  brand: string;
  model_number: string | null;
  recall_title: string;
  official_url: string | null;
  match_confidence: string;
  status: string;
}

export function RecallsPage() {
  const qc = useQueryClient();
  const [brand, setBrand] = useState("");
  const [modelNumber, setModelNumber] = useState("");
  const [title, setTitle] = useState("");
  const [officialUrl, setOfficialUrl] = useState("");

  const { data: alerts = [], isLoading } = useQuery({
    queryKey: ["recalls"],
    queryFn: () => apiFetch<RecallAlert[]>("/recalls"),
  });

  const checkMutation = useMutation({
    mutationFn: () =>
      apiFetch<RecallAlert[]>("/recalls/check", {
        method: "POST",
        body: JSON.stringify({
          brand,
          model_number: modelNumber || null,
          recall_title: title,
          official_url: officialUrl || null,
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["recalls"] });
      setBrand("");
      setModelNumber("");
      setTitle("");
      setOfficialUrl("");
    },
  });

  const resolveMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/recalls/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status: "RESOLVED" }),
      }),
    onSuccess: () => qc.invalidateQueries({ queryKey: ["recalls"] }),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Product Safety & Recalls</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Check official recall notices against your owned brands and exact model numbers.
        </p>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          checkMutation.mutate();
        }}
        className="bg-white border border-slate-200 rounded-xl p-5 grid sm:grid-cols-2 lg:grid-cols-4 gap-3"
      >
        <input
          required
          placeholder="Brand (e.g. LG)"
          value={brand}
          onChange={(e) => setBrand(e.target.value)}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
        />
        <input
          placeholder="Model number (optional)"
          value={modelNumber}
          onChange={(e) => setModelNumber(e.target.value)}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
        />
        <input
          required
          placeholder="Recall notice title"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
        />
        <button
          type="submit"
          disabled={checkMutation.isPending}
          className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
        >
          Check owned items
        </button>
      </form>

      <div className="bg-white border border-stone-200/80 rounded-2xl divide-y divide-stone-100 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        {isLoading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading recall alerts...</p>
        ) : alerts.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">No recall alerts matched your items.</p>
        ) : (
          alerts.map((a) => (
            <div key={a.id} className="p-4 flex flex-wrap items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <AlertOctagon className="h-5 w-5 text-amber-600 mt-0.5" />
                <div>
                  <p className="text-sm font-medium text-slate-900">{a.recall_title}</p>
                  <p className="text-xs text-slate-500">
                    {a.brand} {a.model_number ? `· Model ${a.model_number}` : ""} · Match:{" "}
                    <span className="font-medium uppercase">{a.match_confidence}</span>
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2">
                <span className="px-2.5 py-0.5 rounded-full text-xs bg-slate-100 text-slate-700">
                  {a.status}
                </span>
                {a.status !== "RESOLVED" && (
                  <button
                    onClick={() => resolveMutation.mutate(a.id)}
                    className="px-3 py-1 text-xs font-medium bg-slate-900 text-white rounded-lg hover:bg-slate-800"
                  >
                    Mark resolved
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
