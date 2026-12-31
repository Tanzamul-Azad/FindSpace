import {
  Alert,
  AlertDelivery,
  type AlertPauseDays,
  Alerts,
  NoContent,
  SavedIds,
  type AlertInput,
} from '@findspace/contracts';
import { api } from '@/lib/api';

/** The renter's saved places and alerts (PAGES_PLAN §2.4). Loaded on demand: it brings Zod. */

export const fetchSaved = () => api('/v1/me/saved', { schema: SavedIds });

export const putSaved = (id: string, idempotencyKey: string) =>
  api(`/v1/me/saved/${encodeURIComponent(id)}`, {
    method: 'PUT',
    schema: NoContent,
    idempotencyKey,
  });

export const deleteSaved = (id: string, idempotencyKey: string) =>
  api(`/v1/me/saved/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    schema: NoContent,
    idempotencyKey,
  });

export const fetchAlerts = () => api('/v1/me/alerts', { schema: Alerts });

export const changeDelivery = (alert: Alert, days: AlertPauseDays, idempotencyKey: string) =>
  api(`/v1/me/alerts/${encodeURIComponent(alert.id)}`, {
    method: 'PUT',
    body: { days, expectedVersion: alert.version },
    schema: AlertDelivery,
    idempotencyKey,
  });

export const deleteAlert = (id: string, idempotencyKey: string) =>
  api(`/v1/me/alerts/${encodeURIComponent(id)}`, {
    method: 'DELETE',
    schema: NoContent,
    idempotencyKey,
  });

export const seenAlert = (id: string) =>
  api(`/v1/me/alerts/${encodeURIComponent(id)}/seen`, { method: 'PUT', schema: NoContent });

export const createAlert = (input: AlertInput, idempotencyKey: string) =>
  api('/v1/me/alerts', { method: 'POST', body: input, schema: Alert, idempotencyKey });
