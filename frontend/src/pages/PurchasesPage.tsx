import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Plus, Search, Trash2 } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../features/auth/AuthContext";
import { apiFetch } from "../services/api";
import type { PurchaseItem } from "../types/domain";
import { formatMoney } from "../utils/currency";

export function PurchasesPage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [showForm, setShowForm] = useState(false);

  const [productName, setProductName] = useState("");
  const [merchantName, setMerchantName] = useState("");
  const [amount, setAmount] = useState("");
  const [currency, setCurrency] = useState(user?.preferred_currency ?? "USD");
  const [itemCategory, setItemCategory] = useState("electronics");
  const [customCategory, setCustomCategory] = useState("");
  const [deliveryDate, setDeliveryDate] = useState("");
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: purchases = [], isLoading } = useQuery({
    queryKey: ["purchases", search, category],
    queryFn: () => {
      const params = new URLSearchParams();
      if (search) params.set("q", search);
      if (category) params.set("category", category);
      return apiFetch<PurchaseItem[]>(`/purchases?${params.toString()}`);
    },
  });

  const resolvedCategory =
    itemCategory === "__custom__"
      ? customCategory.trim().toLowerCase() || "general"
      : itemCategory;

  const createMutation = useMutation({
    mutationFn: () => {
      setErrorMsg(null);
      return apiFetch<PurchaseItem>("/purchases", {
        method: "POST",
        body: JSON.stringify({
          product_name: productName,
          merchant_name: merchantName,
          total_price_minor: Math.round(parseFloat(amount || "0") * 100),
          currency,
          category: resolvedCategory,
          delivery_date: deliveryDate ? new Date(deliveryDate).toISOString() : null,
        }),
      });
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["purchases"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
      setProductName("");
      setMerchantName("");
      setAmount("");
      setCustomCategory("");
      setDeliveryDate("");
      setShowForm(false);
    },
    onError: (err) => setErrorMsg(err instanceof Error ? err.message : "Failed to save purchase."),
  });

  const deleteMutation = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/purchases/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["purchases"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
    },
  });

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Purchases</h1>
          <p className="text-sm text-slate-500 mt-0.5">All tracked orders, items, and ownership states.</p>
        </div>
        <button
          onClick={() => setShowForm((v) => !v)}
          className="inline-flex items-center gap-2 px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
        >
          <Plus className="h-4 w-4 text-emerald-400" />
          Add purchase
        </button>
      </div>

      {errorMsg && (
        <div className="p-3 rounded-lg bg-red-50 border border-red-200 text-sm text-red-700">
          {errorMsg}
        </div>
      )}

      {showForm && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            createMutation.mutate();
          }}
          className="bg-white border border-stone-200/80 rounded-2xl p-5 grid sm:grid-cols-2 lg:grid-cols-3 gap-4 shadow-[0_1px_2px_rgba(0,0,0,0.03)]"
        >
          <input
            required
            placeholder="Product name"
            value={productName}
            onChange={(e) => setProductName(e.target.value)}
            className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <input
            required
            placeholder="Merchant (e.g. Amazon)"
            value={merchantName}
            onChange={(e) => setMerchantName(e.target.value)}
            className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <div className="flex gap-2">
            <input
              required
              type="number"
              step="0.01"
              min="0"
              placeholder="Total price"
              value={amount}
              onChange={(e) => setAmount(e.target.value)}
              className="flex-1 px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
            <select
              value={currency}
              onChange={(e) => setCurrency(e.target.value)}
              className="px-2.5 py-2 border border-slate-300 rounded-lg text-sm bg-white"
            >
              <option value="USD">USD</option>
              <option value="INR">INR</option>
              <option value="EUR">EUR</option>
              <option value="GBP">GBP</option>
            </select>
          </div>
          <div className="flex gap-2">
            <select
              value={itemCategory}
              onChange={(e) => setItemCategory(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white flex-1"
            >
              <option value="electronics">Electronics</option>
              <option value="appliances">Appliances</option>
              <option value="apparel">Apparel</option>
              <option value="general">General</option>
              <option value="__custom__">Other (custom)</option>
            </select>
            {itemCategory === "__custom__" && (
              <input
                required
                placeholder="Custom type (e.g. Furniture)"
                value={customCategory}
                onChange={(e) => setCustomCategory(e.target.value)}
                className="px-3 py-2 border border-slate-300 rounded-lg text-sm flex-1"
              />
            )}
          </div>
          <input
            type="date"
            value={deliveryDate}
            onChange={(e) => setDeliveryDate(e.target.value)}
            className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <div className="flex gap-2 items-center">
            <button
              type="submit"
              disabled={createMutation.isPending}
              className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
            >
              {createMutation.isPending ? "Saving..." : "Save"}
            </button>
            <button
              type="button"
              onClick={() => setShowForm(false)}
              className="px-3 py-2 text-sm text-slate-600"
            >
              Cancel
            </button>
          </div>
        </form>
      )}

      <div className="flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[220px]">
          <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            placeholder="Search products, brands, models..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-3 py-2 bg-white border border-slate-200 rounded-lg text-sm"
          />
        </div>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-sm"
        >
          <option value="">All categories</option>
          <option value="electronics">Electronics</option>
          <option value="appliances">Appliances</option>
          <option value="apparel">Apparel</option>
          <option value="general">General</option>
        </select>
      </div>

      <div className="bg-white border border-stone-200/80 rounded-2xl overflow-hidden shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        {isLoading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading purchases...</p>
        ) : purchases.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">
            No purchases found. Add one manually or confirm an uploaded invoice in Documents.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-stone-50 border-b border-stone-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-3">Product</th>
                  <th className="px-4 py-3">Merchant</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Amount</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {purchases.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-50/60">
                    <td className="px-4 py-3 font-medium text-slate-900">
                      <Link
                        to={`/purchases/${item.id}`}
                        className="text-indigo-600 hover:underline"
                      >
                        {item.product_name}
                      </Link>
                    </td>
                    <td className="px-4 py-3 text-slate-600">{item.order?.merchant_name ?? "—"}</td>
                    <td className="px-4 py-3 capitalize text-slate-600">{item.category}</td>
                    <td className="px-4 py-3 font-medium text-slate-900">
                      {formatMoney(item.total_price_minor, item.currency)}
                    </td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 rounded-full text-xs font-medium bg-slate-100 text-slate-700">
                        {item.ownership_status}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <button
                        onClick={() => deleteMutation.mutate(item.id)}
                        className="text-slate-400 hover:text-red-600 p-1"
                        title="Delete purchase"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}
