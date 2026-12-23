import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Calculator, Calendar, Wrench } from "lucide-react";
import { useState } from "react";
import { useAuth } from "../features/auth/AuthContext";
import { apiFetch } from "../services/api";
import type { PurchaseItem } from "../types/domain";
import { formatMoney } from "../utils/currency";

interface ScheduleItem {
  id: string;
  purchase_item_id: string;
  maintenance_type: string;
  interval_days: number;
  next_due_date: string;
  status: string;
}

interface RecordItem {
  id: string;
  purchase_item_id: string;
  service_date: string;
  service_type: string;
  service_provider: string | null;
  cost_minor: number;
  currency: string;
}

interface CalcResult {
  repair_annual_cost_minor: number;
  replacement_annual_cost_minor: number;
  annual_difference_minor: number;
  leaning: string;
  summary: string;
}

export function MaintenancePage() {
  const { user } = useAuth();
  const qc = useQueryClient();
  const currency = user?.preferred_currency ?? "USD";

  const [purchaseId, setPurchaseId] = useState("");
  const [maintType, setMaintType] = useState("");
  const [intervalDays, setIntervalDays] = useState("90");
  const [nextDue, setNextDue] = useState("");

  const [repairCost, setRepairCost] = useState("");
  const [repairYears, setRepairYears] = useState("2");
  const [replaceCost, setReplaceCost] = useState("");
  const [replaceYears, setReplaceYears] = useState("5");
  const [calcResult, setCalcResult] = useState<CalcResult | null>(null);

  const { data: purchases = [] } = useQuery({
    queryKey: ["purchases"],
    queryFn: () => apiFetch<PurchaseItem[]>("/purchases"),
  });
  const { data: schedules = [] } = useQuery({
    queryKey: ["maintenance-schedules"],
    queryFn: () => apiFetch<ScheduleItem[]>("/maintenance/schedules"),
  });
  const { data: records = [] } = useQuery({
    queryKey: ["maintenance-records"],
    queryFn: () => apiFetch<RecordItem[]>("/maintenance/records"),
  });

  const addSchedule = useMutation({
    mutationFn: () =>
      apiFetch("/maintenance/schedules", {
        method: "POST",
        body: JSON.stringify({
          purchase_item_id: purchaseId,
          maintenance_type: maintType,
          interval_days: Number(intervalDays),
          next_due_date: new Date(nextDue).toISOString(),
        }),
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["maintenance-schedules"] });
      setMaintType("");
    },
  });

  const runCalc = useMutation({
    mutationFn: () =>
      apiFetch<CalcResult>("/maintenance/repair-vs-replace", {
        method: "POST",
        body: JSON.stringify({
          repair_cost_minor: Math.round(parseFloat(repairCost || "0") * 100),
          expected_life_after_repair_years: parseFloat(repairYears || "1"),
          replacement_cost_minor: Math.round(parseFloat(replaceCost || "0") * 100),
          expected_new_product_life_years: parseFloat(replaceYears || "1"),
        }),
      }),
    onSuccess: (res) => setCalcResult(res),
  });

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-semibold text-slate-900">Maintenance & Repair Analysis</h1>
        <p className="text-sm text-slate-500 mt-0.5">
          Schedule recurring servicing and compare repair vs. replacement annualized costs.
        </p>
      </div>

      <div className="grid lg:grid-cols-2 gap-6">
        <form
          onSubmit={(e) => {
            e.preventDefault();
            addSchedule.mutate();
          }}
          className="bg-white border border-slate-200 rounded-xl p-5 space-y-3"
        >
          <div className="flex items-center gap-2">
            <Calendar className="h-4 w-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900">Add Maintenance Schedule</h2>
          </div>
          <select
            required
            value={purchaseId}
            onChange={(e) => setPurchaseId(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm bg-white"
          >
            <option value="">Select owned product...</option>
            {purchases.map((p) => (
              <option key={p.id} value={p.id}>
                {p.product_name}
              </option>
            ))}
          </select>
          <input
            required
            placeholder="Service type (e.g. Filter replacement)"
            value={maintType}
            onChange={(e) => setMaintType(e.target.value)}
            className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
          />
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">
                Repeat every (days)
              </label>
              <input
                required
                type="number"
                min="1"
                placeholder="90"
                value={intervalDays}
                onChange={(e) => setIntervalDays(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-500 mb-1">
                Next due date
              </label>
              <input
                required
                type="date"
                value={nextDue}
                onChange={(e) => setNextDue(e.target.value)}
                className="w-full px-3 py-2 border border-slate-300 rounded-lg text-sm"
              />
            </div>
          </div>
          <button
            type="submit"
            disabled={addSchedule.isPending}
            className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-xl hover:bg-slate-800"
          >
            Save schedule
          </button>
        </form>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            runCalc.mutate();
          }}
          className="bg-white border border-slate-200 rounded-xl p-5 space-y-3"
        >
          <div className="flex items-center gap-2">
            <Calculator className="h-4 w-4 text-indigo-600" />
            <h2 className="text-sm font-semibold text-slate-900">Repair vs. Replacement Calculator</h2>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <input
              required
              type="number"
              step="0.01"
              placeholder={`Repair cost (${currency})`}
              value={repairCost}
              onChange={(e) => setRepairCost(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
            <input
              required
              type="number"
              step="0.5"
              placeholder="Life after repair (yrs)"
              value={repairYears}
              onChange={(e) => setRepairYears(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
            <input
              required
              type="number"
              step="0.01"
              placeholder={`Replacement cost (${currency})`}
              value={replaceCost}
              onChange={(e) => setReplaceCost(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
            <input
              required
              type="number"
              step="0.5"
              placeholder="New product life (yrs)"
              value={replaceYears}
              onChange={(e) => setReplaceYears(e.target.value)}
              className="px-3 py-2 border border-slate-300 rounded-lg text-sm"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 bg-slate-900 text-white text-sm font-medium rounded-lg hover:bg-slate-800"
          >
            Compare annualized costs
          </button>

          {calcResult && (
            <div className="p-3 rounded-lg bg-slate-50 border border-slate-200 text-sm space-y-1">
              <p className="font-medium text-slate-900">{calcResult.summary}</p>
              <p className="text-xs text-slate-600">
                Repair: {formatMoney(calcResult.repair_annual_cost_minor, currency)}/yr · Replace:{" "}
                {formatMoney(calcResult.replacement_annual_cost_minor, currency)}/yr
              </p>
            </div>
          )}
        </form>
      </div>

      <div className="bg-white border border-stone-200/80 rounded-2xl divide-y divide-stone-100 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        {schedules.length === 0 && records.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">
            No maintenance schedules or service records yet.
          </p>
        ) : (
          schedules.map((s) => (
            <div key={s.id} className="p-4 flex items-center justify-between">
              <div className="flex items-center gap-3">
                <Wrench className="h-4 w-4 text-slate-400" />
                <div>
                  <p className="text-sm font-medium text-slate-900">{s.maintenance_type}</p>
                  <p className="text-xs text-slate-500">
                    Every {s.interval_days} days · Next due {new Date(s.next_due_date).toLocaleDateString()}
                  </p>
                </div>
              </div>
              <span className="px-2.5 py-0.5 rounded-full text-xs bg-slate-100 text-slate-700">
                {s.status}
              </span>
            </div>
          ))
        )}
      </div>
    </div>
  );
}
