'use client';

import type { AvailabilityAction, ListerPlace } from '@findspace/contracts';
import { Button } from '@findspace/ui/button';
import { onAccountExit } from '@/features/auth/session';
import { userResource, useUserResource } from '@/features/saved/user-resource';
import { inbox } from '@/features/messages/messages-api';
import { ApiError, newIdempotencyKey } from '@/lib/api';
import { Gate } from './gate';
import { Owner, type ChangeResult } from './owner';
import { changeAvailability, fetchPlaces } from './places-api';
import type { WorkspaceProps } from './workspace-page';

const places = userResource<ListerPlace[]>(fetchPlaces, []);
onAccountExit(() => places.follow(null));

/** The owner workspace for the signed-in lister, over their own places from the API. */
export default function OwnerContent({
  owner,
  ...props
}: WorkspaceProps & { resume: string; owner: string }) {
  const resource = useUserResource(places, owner);
  const { data: conversations } = useUserResource(inbox, owner);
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
      <Owner {...props} places={resource.data} conversations={conversations} onChange={onChange} />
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
