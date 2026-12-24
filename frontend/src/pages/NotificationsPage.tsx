import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Bell, Check, Trash2 } from "lucide-react";
import { apiFetch } from "../services/api";
import type { NotificationRecord } from "../types/domain";

export function NotificationsPage() {
  const qc = useQueryClient();
  const { data: notifications = [], isLoading } = useQuery({
    queryKey: ["notifications"],
    queryFn: () => apiFetch<NotificationRecord[]>("/notifications"),
  });

  const markRead = useMutation({
    mutationFn: (id: string) => apiFetch(`/notifications/${id}/read`, { method: "PATCH" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
    },
  });

  const deleteNotif = useMutation({
    mutationFn: (id: string) => apiFetch<void>(`/notifications/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
    },
  });

  const markAllRead = useMutation({
    mutationFn: () => apiFetch("/notifications/read-all", { method: "POST" }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ["notifications"] });
      qc.invalidateQueries({ queryKey: ["analytics-overview"] });
    },
  });

  const hasUnread = notifications.some((n) => !n.read_at);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Notifications</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Scheduled warranty, return deadline, and maintenance reminders.
          </p>
        </div>
        {hasUnread && (
          <button
            onClick={() => markAllRead.mutate()}
            disabled={markAllRead.isPending}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-slate-900 text-white text-xs font-medium rounded-xl hover:bg-slate-800"
          >
            <Check className="h-3.5 w-3.5 text-emerald-400" />
            {markAllRead.isPending ? "Updating..." : "Mark all read"}
          </button>
        )}
      </div>

      <div className="bg-white border border-stone-200/80 rounded-2xl divide-y divide-stone-100 shadow-[0_1px_2px_rgba(0,0,0,0.03)]">
        {isLoading ? (
          <p className="p-8 text-center text-sm text-slate-500">Loading notifications...</p>
        ) : notifications.length === 0 ? (
          <p className="p-8 text-center text-sm text-slate-500">No notifications yet.</p>
        ) : (
          notifications.map((n) => (
            <div key={n.id} className="p-4 flex items-center justify-between gap-4">
              <div className="flex items-start gap-3">
                <Bell className="h-4 w-4 text-emerald-600 mt-1 shrink-0" />
                <div>
                  <p className="text-sm font-medium text-slate-900">{n.title}</p>
                  <p className="text-xs text-slate-600 mt-0.5">{n.body}</p>
                  <p className="text-xs text-slate-400 mt-1">
                    Scheduled: {new Date(n.scheduled_at).toLocaleString()} · {n.delivery_status}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-2 shrink-0">
                {!n.read_at && (
                  <button
                    onClick={() => markRead.mutate(n.id)}
                    className="inline-flex items-center gap-1 px-2.5 py-1 text-xs font-medium bg-stone-100 hover:bg-stone-200 text-slate-700 rounded-lg"
                  >
                    <Check className="h-3 w-3" /> Mark read
                  </button>
                )}
                <button
                  onClick={() => deleteNotif.mutate(n.id)}
                  className="p-1.5 text-slate-400 hover:text-red-600"
                  title="Delete notification"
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
