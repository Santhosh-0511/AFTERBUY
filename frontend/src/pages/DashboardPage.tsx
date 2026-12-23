import { useQuery } from "@tanstack/react-query";
import { ArrowUpRight, Bell, CalendarClock, Package, RefreshCw, Shield } from "lucide-react";
import { Link } from "react-router-dom";
import { useAuth } from "../features/auth/AuthContext";
import { apiFetch } from "../services/api";
import type { AnalyticsOverview, PurchaseItem, WarrantyRecord } from "../types/domain";
import { formatMoney } from "../utils/currency";

interface MaintenanceSched {
  id: string;
  maintenance_type: string;
  next_due_date: string;
  status: string;
}

export function DashboardPage() {
  const { user } = useAuth();
  const { data: overview, isLoading } = useQuery({
    queryKey: ["analytics-overview"],
    queryFn: () => apiFetch<AnalyticsOverview>("/analytics/overview"),
  });
  const { data: recentPurchases = [] } = useQuery({
    queryKey: ["recent-purchases"],
    queryFn: () => apiFetch<PurchaseItem[]>("/purchases?limit=5"),
  });
  const { data: warranties = [] } = useQuery({
    queryKey: ["warranties"],
    queryFn: () => apiFetch<WarrantyRecord[]>("/warranties"),
  });
  const { data: schedules = [] } = useQuery({
    queryKey: ["maintenance-schedules"],
    queryFn: () => apiFetch<MaintenanceSched[]>("/maintenance/schedules"),
  });

  const nowMs = Date.now();
  const upcomingDeadlines = [
    ...warranties
      .filter((w) => new Date(w.end_date).getTime() >= nowMs)
      .map((w) => ({
        id: `w-${w.id}`,
        title: `${w.provider} warranty expires`,
        date: w.end_date,
        to: "/warranties",
      })),
    ...schedules
      .filter((s) => new Date(s.next_due_date).getTime() >= nowMs)
      .map((s) => ({
        id: `m-${s.id}`,
        title: s.maintenance_type,
        date: s.next_due_date,
        to: "/maintenance",
      })),
  ]
    .sort((a, b) => new Date(a.date).getTime() - new Date(b.date).getTime())
    .slice(0, 5);

  const currency = overview?.currency || user?.preferred_currency || "USD";
  const maxCategorySpend = Math.max(
    1,
    ...(overview?.by_category.map((c) => c.total_minor) ?? [1])
  );

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Welcome back, {user?.display_name}
          </h1>
          <p className="text-sm text-slate-500 mt-1">
            Everything you own, protected in one place · {currency}
          </p>
        </div>
        <div className="flex gap-2.5">
          <Link
            to="/documents"
            className="px-4 py-2 text-sm font-medium bg-slate-900 text-white rounded-xl hover:bg-slate-800 transition-colors shadow-sm"
          >
            Upload invoice
          </Link>
          <Link
            to="/purchases"
            className="px-4 py-2 text-sm font-medium bg-white border border-stone-200 text-slate-700 rounded-xl hover:bg-stone-50 transition-colors"
          >
            Add purchase
          </Link>
        </div>
      </div>

      <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="bg-white border border-stone-200/80 rounded-2xl p-5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-medium text-slate-500">Tracked Purchases</span>
            <div className="h-8 w-8 rounded-lg bg-stone-100 flex items-center justify-center">
              <Package className="h-4 w-4 text-slate-700" />
            </div>
          </div>
          <p className="text-2xl font-bold text-slate-900">
            {isLoading ? "—" : overview?.total_purchases ?? 0}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            Total value {isLoading ? "—" : formatMoney(overview?.total_value_minor ?? 0, currency)}
          </p>
        </div>

        <div className="bg-white border border-stone-200/80 rounded-2xl p-5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-medium text-slate-500">Active Warranties</span>
            <div className="h-8 w-8 rounded-lg bg-emerald-50 flex items-center justify-center">
              <Shield className="h-4 w-4 text-emerald-700" />
            </div>
          </div>
          <p className="text-2xl font-bold text-slate-900">
            {isLoading ? "—" : overview?.active_warranties ?? 0}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {overview?.expiring_warranties ?? 0} expiring in 30 days
          </p>
        </div>

        <div className="bg-white border border-stone-200/80 rounded-2xl p-5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-medium text-slate-500">Pending Refunds</span>
            <div className="h-8 w-8 rounded-lg bg-amber-50 flex items-center justify-center">
              <RefreshCw className="h-4 w-4 text-amber-700" />
            </div>
          </div>
          <p className="text-2xl font-bold text-slate-900">
            {isLoading ? "—" : formatMoney(overview?.pending_refunds_minor ?? 0, currency)}
          </p>
          <p className="text-xs text-emerald-700 mt-1">
            Reconciled {formatMoney(overview?.reconciled_refunds_minor ?? 0, currency)}
          </p>
        </div>

        <div className="bg-white border border-stone-200/80 rounded-2xl p-5 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="flex items-center justify-between mb-3">
            <span className="text-xs font-medium text-slate-500">Unread Alerts</span>
            <div className="h-8 w-8 rounded-lg bg-stone-100 flex items-center justify-center">
              <Bell className="h-4 w-4 text-slate-700" />
            </div>
          </div>
          <p className="text-2xl font-bold text-slate-900">
            {isLoading ? "—" : overview?.unread_notifications ?? 0}
          </p>
          <p className="text-xs text-slate-500 mt-1">
            {overview?.open_returns ?? 0} open return requests
          </p>
        </div>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="bg-white border border-stone-200/80 rounded-2xl p-6 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <h2 className="text-sm font-semibold text-slate-900 mb-4">Spend by Category</h2>
          {!overview?.by_category.length ? (
            <p className="text-sm text-slate-500 py-8 text-center">
              Upload an invoice or add a purchase to see your category breakdown.
            </p>
          ) : (
            <div className="space-y-3.5">
              {overview.by_category.map((cat) => {
                const pct = Math.max(6, Math.round((cat.total_minor / maxCategorySpend) * 100));
                return (
                  <div key={cat.category} className="space-y-1.5">
                    <div className="flex items-center justify-between text-sm">
                      <span className="capitalize font-medium text-slate-700">
                        {cat.category}{" "}
                        <span className="text-xs font-normal text-slate-400">({cat.count})</span>
                      </span>
                      <span className="font-semibold text-slate-900">
                        {formatMoney(cat.total_minor, currency)}
                      </span>
                    </div>
                    <div className="h-2 rounded-full bg-stone-100 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-slate-800 transition-all"
                        style={{ width: `${pct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>

        <div className="bg-white border border-stone-200/80 rounded-2xl p-6 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-slate-900">Recent Purchases</h2>
            <Link
              to="/purchases"
              className="inline-flex items-center gap-1 text-xs font-medium text-slate-600 hover:text-slate-900"
            >
              View all <ArrowUpRight className="h-3.5 w-3.5" />
            </Link>
          </div>
          {recentPurchases.length === 0 ? (
            <p className="text-sm text-slate-500 py-8 text-center">No recent purchases yet.</p>
          ) : (
            <div className="divide-y divide-stone-100">
              {recentPurchases.map((item) => (
                <Link
                  key={item.id}
                  to={`/purchases/${item.id}`}
                  className="flex items-center justify-between py-3 first:pt-0 last:pb-0 hover:bg-stone-50/60 -mx-2 px-2 rounded-lg transition-colors"
                >
                  <div>
                    <p className="text-sm font-medium text-slate-900">{item.product_name}</p>
                    <p className="text-xs text-slate-500">
                      {item.order?.merchant_name ?? "Merchant"} ·{" "}
                      <span className="capitalize">{item.category}</span>
                    </p>
                  </div>
                  <div className="text-right">
                    <p className="text-sm font-semibold text-slate-900">
                      {formatMoney(item.total_price_minor, item.currency)}
                    </p>
                    <span className="text-[11px] font-medium text-emerald-700">
                      {item.ownership_status}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>

      <div className="bg-white border border-stone-200/80 rounded-2xl p-6 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        <div className="flex items-center gap-2 mb-4">
          <CalendarClock className="h-4 w-4 text-slate-600" />
          <h2 className="text-sm font-semibold text-slate-900">Upcoming Deadlines</h2>
        </div>
        {upcomingDeadlines.length === 0 ? (
          <p className="text-sm text-slate-500 py-4 text-center">
            No upcoming warranty expirations or maintenance due dates.
          </p>
        ) : (
          <div className="divide-y divide-stone-100">
            {upcomingDeadlines.map((d) => {
              const daysLeft = Math.max(
                0,
                Math.ceil((new Date(d.date).getTime() - nowMs) / (1000 * 60 * 60 * 24))
              );
              return (
                <Link
                  key={d.id}
                  to={d.to}
                  className="flex items-center justify-between py-2.5 first:pt-0 last:pb-0 hover:bg-stone-50/60 -mx-2 px-2 rounded-lg transition-colors"
                >
                  <div>
                    <p className="text-sm font-medium text-slate-900">{d.title}</p>
                    <p className="text-xs text-slate-500">
                      {new Date(d.date).toLocaleDateString()}
                    </p>
                  </div>
                  <span className="px-2.5 py-0.5 rounded-full text-xs font-medium bg-stone-100 text-slate-700">
                    {daysLeft} days left
                  </span>
                </Link>
              );
            })}
          </div>
        )}
      </div>
    </div>
  );
}
