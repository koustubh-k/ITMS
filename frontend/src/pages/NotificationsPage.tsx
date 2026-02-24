import { useEffect, useMemo, useState } from "react";
import { Bell, CheckCheck, RefreshCw, Trash2 } from "lucide-react";

import { notificationsApi } from "@/lib/api";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { GlowCard } from "@/components/aceternity/GlowCard";
import { Skeleton } from "@/components/ui/skeleton";

function formatTime(value?: string) {
  if (!value) return "-";
  const timestamp = new Date(value);
  if (Number.isNaN(timestamp.getTime())) return "-";
  return timestamp.toLocaleString();
}

export default function NotificationsPage() {
  const [notifications, setNotifications] = useState<any[]>([]);
  const [loading, setLoading] = useState(false);
  const [actionLoading, setActionLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [showUnreadOnly, setShowUnreadOnly] = useState(false);

  const loadNotifications = async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await notificationsApi.list();
      setNotifications(response.data || []);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to load notifications");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadNotifications();
  }, []);

  const unreadCount = useMemo(
    () => notifications.filter((item) => !item.read).length,
    [notifications],
  );

  const visibleItems = useMemo(
    () => (showUnreadOnly ? notifications.filter((item) => !item.read) : notifications),
    [notifications, showUnreadOnly],
  );

  const markOneRead = async (notificationId: string) => {
    setActionLoading(true);
    setError(null);
    try {
      await notificationsApi.markRead(notificationId);
      await loadNotifications();
      window.dispatchEvent(new Event("notifications:updated"));
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to mark notification");
    } finally {
      setActionLoading(false);
    }
  };

  const markAllRead = async () => {
    setActionLoading(true);
    setError(null);
    try {
      await notificationsApi.markAllRead();
      await loadNotifications();
      window.dispatchEvent(new Event("notifications:updated"));
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to mark all notifications");
    } finally {
      setActionLoading(false);
    }
  };

  const dismissOne = async (notificationId: string) => {
    setActionLoading(true);
    setError(null);
    try {
      await notificationsApi.dismiss(notificationId);
      await loadNotifications();
      window.dispatchEvent(new Event("notifications:updated"));
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to dismiss notification");
    } finally {
      setActionLoading(false);
    }
  };

  const clearAll = async () => {
    setActionLoading(true);
    setError(null);
    try {
      await notificationsApi.clearAll();
      await loadNotifications();
      window.dispatchEvent(new Event("notifications:updated"));
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to clear notifications");
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-start justify-between rounded-2xl border border-cyan-100 bg-gradient-to-r from-cyan-50 via-white to-emerald-50 p-6">
        <div>
          <h1 className="flex items-center gap-2 text-2xl font-semibold tracking-tight text-slate-900">
            <Bell className="h-6 w-6 text-cyan-600" />
            Notifications
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Review system alerts, matching updates, and agent activity.
          </p>
        </div>
        <div className="flex items-center gap-2">
          <Button variant="outline" size="sm" onClick={() => loadNotifications()} disabled={loading || actionLoading}>
            <RefreshCw className="mr-1 h-4 w-4" />
            Refresh
          </Button>
          <Button size="sm" onClick={markAllRead} disabled={actionLoading || unreadCount === 0}>
            <CheckCheck className="mr-1 h-4 w-4" />
            Mark All Read
          </Button>
          <Button size="sm" variant="outline" onClick={clearAll} disabled={actionLoading || notifications.length === 0}>
            <Trash2 className="mr-1 h-4 w-4" />
            Clear All
          </Button>
        </div>
      </div>
      <p className="text-xs text-slate-500">
        Notifications auto-expire after 10 minutes.
      </p>

      <div className="flex items-center gap-2">
        <Badge
          variant={showUnreadOnly ? "outline" : "secondary"}
          className="cursor-pointer"
          onClick={() => setShowUnreadOnly(false)}
        >
          All ({notifications.length})
        </Badge>
        <Badge
          variant={showUnreadOnly ? "secondary" : "outline"}
          className="cursor-pointer"
          onClick={() => setShowUnreadOnly(true)}
        >
          Unread ({unreadCount})
        </Badge>
      </div>

      {error && (
        <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
          {error}
        </div>
      )}

      <div className="space-y-3">
        {loading ? (
          <>
            <Skeleton className="h-20" />
            <Skeleton className="h-20" />
            <Skeleton className="h-20" />
          </>
        ) : visibleItems.length === 0 ? (
          <GlowCard>
            <p className="text-sm text-muted-foreground">
              {showUnreadOnly ? "No unread notifications." : "No notifications yet."}
            </p>
          </GlowCard>
        ) : (
          visibleItems.map((item) => (
            <GlowCard key={item.notification_id || item.id} glowColor={item.read ? "teal" : "emerald"}>
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="mb-1 flex items-center gap-2">
                    <Badge variant={item.read ? "outline" : "secondary"}>
                      {item.read ? "Read" : "Unread"}
                    </Badge>
                    {item.type && <Badge variant="outline">{item.type}</Badge>}
                  </div>
                  {item.title && <p className="text-sm font-semibold text-slate-900">{item.title}</p>}
                  <p className="text-sm text-slate-700">{item.message || "-"}</p>
                  <p className="mt-1 text-xs text-slate-500">{formatTime(item.created_at)}</p>
                </div>
                <div className="flex flex-col gap-2">
                  {!item.read && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => markOneRead(item.notification_id || item.id)}
                      disabled={actionLoading}
                    >
                      Mark Read
                    </Button>
                  )}
                  {item.read && (
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => dismissOne(item.notification_id || item.id)}
                      disabled={actionLoading}
                    >
                      Dismiss
                    </Button>
                  )}
                </div>
              </div>
            </GlowCard>
          ))
        )}
      </div>
    </div>
  );
}
