'use client';

import { useEffect, useState } from 'react';
import { OwnerQuestions, type AvailabilityAction, type ListerPlace } from '@findspace/contracts';
import { Button } from '@findspace/ui/button';
import { onAccountExit } from '@/features/auth/session';
import { userResource, useUserResource } from '@/features/saved/user-resource';
import { api, ApiError, newIdempotencyKey } from '@/lib/api';
import { Gate } from './gate';
import { Owner, type ChangeResult } from './owner';
import { changeAvailability, fetchPlaces } from './places-api';
import type { OwnerProps } from './workspace-page';

const places = userResource<ListerPlace[]>(fetchPlaces, []);
onAccountExit(() => places.follow(null));

/** The owner workspace for the signed-in lister, over their own places from the API. */
export default function OwnerContent({ owner, ...props }: OwnerProps & { owner: string }) {
  const resource = useUserResource(places, owner);
  const [questions, setQuestions] = useState<OwnerQuestions>();
  useEffect(() => {
    const controller = new AbortController();
    void api('/v1/me/messages/questions', {
      schema: OwnerQuestions,
      signal: controller.signal,
      fresh: true,
    }).then(
      (next) => {
        if (!controller.signal.aborted) setQuestions(next);
      },
      () => {
        // A missing badge must never block editing a listing. The inbox link stays available.
      },
    );
    return () => controller.abort();
  }, [owner]);
  const { t } = props;

  async function onChange(place: ListerPlace, action: AvailabilityAction): Promise<ChangeResult> {
    try {
      const next = await changeAvailability(place, action, newIdempotencyKey());
      if (places.get().owner !== owner) return 'saved';
      places.update((list) =>
        list.map((item) => (item.id === next.id ? { ...next, fee: item.fee } : item)),
      );
      return 'saved';
    } catch (error) {
      if (error instanceof ApiError && error.code === 'VERSION_CONFLICT') {
        // Someone changed it elsewhere: show the latest before they try again. The list is swapped
        // in place, so the workspace (and its conflict notice) stays on screen; if this read fails
        // too, the notice still says to try again and the next change reads afresh.
        void fetchPlaces().then(
          (latest) => {
            if (places.get().owner === owner) places.update(() => latest);
          },
          () => undefined,
        );
        return 'conflict';
      }
      return 'failed';
    }
  }

  if (resource.status === 'ready') {
    return (
      <Owner key={owner} {...props} places={resource.data} unread={questions} onChange={onChange} />
    );
  }
  return (
    <Gate
      header={props.header}
      loading={resource.status === 'failed' ? null : t.loading}
      title={t.loadFailed}
      action={<Button onClick={() => places.follow(owner)}>{t.retry}</Button>}
    />
  );
}
