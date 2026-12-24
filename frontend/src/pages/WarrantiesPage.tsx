import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PackageCheck, Pencil, Shield, Trash2 } from "lucide-react";
import { useState } from "react";
import { apiFetch } from "../services/api";
import type {
  PolicyRecord,
  PurchaseItem,
  ReturnEligibility,
  ReturnRequestRecord,
  WarrantyRecord,
} from "../types/domain";

export function WarrantiesPage() {
  const qc = useQueryClient();
  const [selectedPurchaseId, setSelectedPurchaseId] = useState("");
  const [eligibility, setEligibility] = useState<ReturnEligibility | null>(null);

  const [provider, setProvider] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");

  const [policyMerchant, setPolicyMerchant] = useState("");
  const [policyCategory, setPolicyCategory] = useState("general");
  const [policyWindowDays, setPolicyWindowDays] = useState("7");
  const [showPolicies, setShowPolicies] = useState(false);
  const [editingPolicyId, setEditingPolicyId] = useState<string | null>(null);
  const [editMerchant, setEditMerchant] = useState("");
  const [editCategory, setEditCategory] = useState("general");
  const [editDays, setEditDays] = useState("7");
  const [returnPurchaseId, setReturnPurchaseId] = useState("");
  const [returnReason, setReturnReason] = useState("");

  const { data: purchases = [] } = useQuery({
    queryKey: ["purchases"],
    queryFn: () => apiFetch<PurchaseItem[]>("/purchases"),
  });
  const { data: warranties = [] } = useQuery({
    queryKey: ["warranties"],
    queryFn: () => apiFetch<WarrantyRecord[]>("/warranties"),
  });
  const { data: policies = [] } = useQuery({
    queryKey: ["policies"],
    queryFn: () => apiFetch<PolicyRecord[]>("/policies"),
  });
  const { data: returns = [] } = useQuery({
    queryKey: ["returns"],
    queryFn: () => apiFetch<ReturnRequestRecord[]>("/returns"),
  });

  const addWarrantyMutation = useMutation({
    mutationFn: () =>
      apiFetch("/warranties", {
        method: "POST",
        body: JSON.stringify({
          purchase_item_id: selectedPurchaseId,
          provider,
          warranty_type: "manufacturer",
          start_date: new Date(startDate).toISOString(),
          end_date: new Date(endDate).toISOString(),
          coverage: ["manufacturing_defects"],
          exclusions: ["physical_damage"],
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["warranties"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
      setProvider("");
    },
  });

  const addPolicyMutation = useMutation({
    mutationFn: () =>
      apiFetch("/policies", {
        method: "POST",
        body: JSON.stringify({
          merchant_name: policyMerchant,
          policy_type: "replacement",
          product_category: policyCategory.trim().toLowerCase() || "general",
          rule: {
            window_days: Number(policyWindowDays),
            deadline_from: "delivery_date",
            replacement_allowed: true,
            refund_allowed: true,
            exceptions: ["physical_damage"],
          },
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["policies"] });
      setPolicyMerchant("");
      if (selectedPurchaseId) {
        void checkEligibility(selectedPurchaseId);
      }
    },
  });

  const updatePolicyMutation = useMutation({
    mutationFn: (id: string) =>
      apiFetch(`/policies/${id}`, {
        method: "PATCH",
        body: JSON.stringify({
          merchant_name: editMerchant,
          product_category: editCategory,
          window_days: Number(editDays),
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["policies"] });
      setEditingPolicyId(null);
      if (selectedPurchaseId) {
        void checkEligibility(selectedPurchaseId);
      }
    },
  });

  const deletePolicyMutation = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/policies/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["policies"] });
      if (selectedPurchaseId) {
        void checkEligibility(selectedPurchaseId);
      }
    },
  });

  const createReturnMutation = useMutation({
    mutationFn: () =>
      apiFetch<ReturnRequestRecord>("/returns", {
        method: "POST",
        body: JSON.stringify({
          purchase_item_id: returnPurchaseId,
          reason: returnReason,
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["returns"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
      setReturnReason("");
    },
  });

  const updateReturnStatusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: string }) =>
      apiFetch(`/returns/${id}`, {
        method: "PATCH",
        body: JSON.stringify({ status }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["returns"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
    },
  });

  const checkEligibility = async (id: string) => {
    setSelectedPurchaseId(id);
    if (!id) {
      setEligibility(null);
      return;
    }
    const res = await apiFetch<ReturnEligibility>(`/purchases/${id}/return-eligibility`);
    setEligibility(res);
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Warranties & Return Policies</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Track active warranties and evaluate return eligibility against verified merchant rules.
        </p>
      </div>

      <div className="bg-white border border-stone-200/80 rounded-2xl p-5 space-y-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <h2 className="text-sm font-semibold text-slate-900">Check Return Eligibility</h2>
        <select
          value={selectedPurchaseId}
          onChange={(e) => void checkEligibility(e.target.value)}
          className="w-full max-w-md px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
        >
          <option value="">Select a purchase...</option>
          {purchases.map((p) => (
            <option key={p.id} value={p.id}>
              {p.product_name} ({p.order?.merchant_name ?? "Merchant"})
            </option>
          ))}
        </select>

        {eligibility && (
          <div className="p-4 rounded-lg bg-slate-50 border border-slate-200 text-sm space-y-1">
            <p className="font-medium text-slate-900">
              Status: <span className="uppercase">{eligibility.eligibility_status}</span>
            </p>
            <p className="text-slate-600">{eligibility.reason}</p>
            {eligibility.deadline && (
              <p className="text-xs text-slate-500">
                Deadline: {new Date(eligibility.deadline).toLocaleDateString()} ({eligibility.days_remaining} days left)
              </p>
            )}
          </div>
        )}
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addWarrantyMutation.mutate();
          }}
          className="bg-white border border-slate-200 rounded-xl p-5 space-y-3"
        >
          <h2 className="text-sm font-semibold text-slate-900">Add Warranty</h2>
          <select
            required
            value={selectedPurchaseId}
            onChange={(e) => setSelectedPurchaseId(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
          >
            <option value="">Select purchase...</option>
            {purchases.map((p) => (
              <option key={p.id} value={p.id}>
                {p.product_name}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Warranty provider (e.g. AppleCare, Sony)"
            value={provider}
            onChange={(e) => setProvider(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <input
              required
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
            <input
              required
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
          </div>
          <button
            type="submit"
            disabled={addWarrantyMutation.isPending}
            className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
          >
            Save warranty
          </button>
        </form>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            addPolicyMutation.mutate();
          }}
          className="bg-white border border-slate-200 rounded-xl p-5 space-y-3"
        >
          <h2 className="text-sm font-semibold text-slate-900">Add Verified Return Policy</h2>
          <input
            required
            placeholder="Merchant name (e.g. Amazon)"
            value={policyMerchant}
            onChange={(e) => setPolicyMerchant(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <select
            value={policyCategory}
            onChange={(e) => setPolicyCategory(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
          >
            <option value="general">All categories (general)</option>
            <option value="electronics">Electronics</option>
            <option value="appliances">Appliances</option>
            <option value="apparel">Apparel</option>
          </select>
          <input
            required
            type="number"
            min="0"
            max="365"
            placeholder="Return window (days)"
            value={policyWindowDays}
            onChange={(e) => setPolicyWindowDays(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <button
            type="submit"
            disabled={addPolicyMutation.isPending}
            className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-lg hover:bg-slate-800"
          >
            Save policy rule
          </button>
          <div>
            <button
              type="button"
              onClick={() => setShowPolicies((v) => !v)}
              className="text-xs text-slate-500 hover:text-slate-900 cursor-pointer"
            >
              {policies.length} verified policy rule(s) on file.
            </button>
          </div>
          {showPolicies && policies.length > 0 && (
            <ul className="space-y-2 text-xs text-slate-600">
              {policies.map((p) => (
                <li
                  key={p.id}
                  className="p-2 rounded-lg bg-stone-50 border border-stone-200/70 space-y-2"
                >
                  {editingPolicyId === p.id ? (
                    <div className="flex flex-wrap gap-2 items-center">
                      <input
                        value={editMerchant}
                        onChange={(e) => setEditMerchant(e.target.value)}
                        className="px-2 py-1 border border-stone-300 rounded text-xs flex-1 min-w-[100px]"
                      />
                      <select
                        value={editCategory}
                        onChange={(e) => setEditCategory(e.target.value)}
                        className="px-2 py-1 border border-stone-300 rounded text-xs bg-white"
                      >
                        <option value="general">general</option>
                        <option value="electronics">electronics</option>
                        <option value="appliances">appliances</option>
                        <option value="apparel">apparel</option>
                      </select>
                      <input
                        type="number"
                        min="0"
                        max="365"
                        value={editDays}
                        onChange={(e) => setEditDays(e.target.value)}
                        className="w-16 px-2 py-1 border border-stone-300 rounded text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => updatePolicyMutation.mutate(p.id)}
                        className="px-2.5 py-1 bg-slate-900 text-white rounded text-xs"
                      >
                        Save
                      </button>
                      <button
                        type="button"
                        onClick={() => setEditingPolicyId(null)}
                        className="px-2 py-1 text-slate-500 text-xs"
                      >
                        Cancel
                      </button>
                    </div>
                  ) : (
                    <div className="flex items-center justify-between gap-2">
                      <span>
                        <span className="font-medium text-slate-800">{p.merchant_name}</span> (
                        {p.product_category}) — {p.rules[0]?.structured_rule?.window_days ?? "?"} days
                      </span>
                      <div className="flex items-center gap-1.5">
                        <button
                          type="button"
                          onClick={() => {
                            setEditingPolicyId(p.id);
                            setEditMerchant(p.merchant_name);
                            setEditCategory(p.product_category);
                            setEditDays(String(p.rules[0]?.structured_rule?.window_days ?? 7));
                          }}
                          className="p-1 text-slate-400 hover:text-slate-800"
                          title="Edit policy"
                        >
                          <Pencil className="h-3.5 w-3.5" />
                        </button>
                        <button
                          type="button"
                          onClick={() => deletePolicyMutation.mutate(p.id)}
                          className="p-1 text-slate-400 hover:text-red-600"
                          title="Delete policy"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </form>
      </div>

      <div className="bg-white border border-slate-200 rounded-xl divide-y divide-slate-100">
        {warranties.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">No warranties recorded yet.</p>
        ) : (
          warranties.map((w) => (
            <div key={w.id} className="p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Shield className="h-4 w-4 text-indigo-600" />
                <div>
                  <p className="text-sm font-medium text-slate-900">{w.provider}</p>
                  <p className="text-xs text-slate-500">
                    Expires {new Date(w.end_date).toLocaleDateString()} · {w.warranty_type}
                  </p>
                </div>
              </div>
              <span className="px-2.5 py-0.5 rounded-full text-xs bg-emerald-50 text-emerald-700">
                {w.verification_status}
              </span>
            </div>
          ))
        )}
      </div>

      <div className="bg-white border border-stone-200/80 rounded-2xl p-5 space-y-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <div className="flex items-center gap-2">
          <PackageCheck className="h-4 w-4 text-slate-700" />
          <h2 className="text-sm font-semibold text-slate-900">Return Requests</h2>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            createReturnMutation.mutate();
          }}
          className="grid sm:grid-cols-3 gap-3"
        >
          <select
            required
            value={returnPurchaseId}
            onChange={(e) => setReturnPurchaseId(e.target.value)}
            className="px-3 py-2 border border-stone-300 rounded-lg text-sm bg-white"
          >
            <option value="">Select purchase to return...</option>
            {purchases.map((p) => (
              <option key={p.id} value={p.id}>
                {p.product_name}
              </option>
            ))}
          </select>
          <input
            required
            minLength={3}
            placeholder="Reason (e.g. Defective speaker)"
            value={returnReason}
            onChange={(e) => setReturnReason(e.target.value)}
            className="px-3 py-2 border border-stone-300 rounded-lg text-sm"
          />
          <button
            type="submit"
            disabled={createReturnMutation.isPending}
            className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
          >
            {createReturnMutation.isPending ? "Submitting..." : "Log return request"}
          </button>
        </form>

        {returns.length === 0 ? (
          <p className="text-xs text-slate-500">No return requests logged yet.</p>
        ) : (
          <div className="divide-y divide-stone-100">
            {returns.map((ret) => {
              const item = purchases.find((p) => p.id === ret.purchase_item_id);
              return (
                <div
                  key={ret.id}
                  className="py-3 flex flex-wrap items-center justify-between gap-3 text-sm"
                >
                  <div>
                    <p className="font-medium text-slate-900">
                      {item?.product_name ?? "Purchased item"}
                    </p>
                    <p className="text-xs text-slate-500">
                      {ret.reason}
                      {ret.deadline
                        ? ` · Deadline: ${new Date(ret.deadline).toLocaleDateString()}`
                        : ""}
                    </p>
                  </div>
                  <select
                    value={ret.status}
                    onChange={(e) =>
                      updateReturnStatusMutation.mutate({
                        id: ret.id,
                        status: e.target.value,
                      })
                    }
                    className="px-2.5 py-1 border border-stone-300 rounded-lg text-xs bg-white font-medium text-slate-800"
                  >
                    <option value="REQUESTED">REQUESTED</option>
                    <option value="APPROVED">APPROVED</option>
                    <option value="PICKUP_PENDING">PICKUP_PENDING</option>
                    <option value="RETURNED">RETURNED</option>
                    <option value="COMPLETED">COMPLETED</option>
                    <option value="EXCHANGE_REQUESTED">EXCHANGE_REQUESTED</option>
                    <option value="REJECTED">REJECTED</option>
                    <option value="CANCELLED">CANCELLED</option>
                  </select>
                </div>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
