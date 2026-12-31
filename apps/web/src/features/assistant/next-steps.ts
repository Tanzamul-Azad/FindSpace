import type { AssistantReply } from '@findspace/contracts';
import { queryOf } from './say';
import type { AssistantText } from './text';

/** Keep prompts executable as ordinary questions. Only offer visible ordinal choices. */
export function nextSteps(
  { search, topic, places }: AssistantReply,
  a: AssistantText['a'],
  shown: number,
  listing: string | null,
): string[] {
  const { next } = a;
  if (topic === 'choose_home') {
    return shown ? [next.first, next.second, next.third].slice(0, shown) : [next.example];
  }
  if (topic === 'compare' && places.length > 1)
    return [next.first, next.second, next.third].slice(0, places.length);
  if (topic === 'fees' || topic === 'post') return [next.boost, next.pro];
  if (topic === 'boost' || topic === 'owner_pro') return [next.fees, next.advertise];
  if (topic === 'advertise') return [next.boost, next.fees];
  if (places.length === 1 && (!listing || places[0]?.id === listing)) {
    return [
      ...(topic !== 'advance' ? [a.hereExamples.advance] : []),
      ...(topic !== 'total' ? [next.monthly] : []),
      ...(topic !== 'fresh' ? [a.hereExamples.fresh] : []),
    ].slice(0, 2);
  }
  if (topic === 'unclear') return [a.next.example, a.next.help];
  if (!search) return [];
  if (search.total === 0) {
    const filters = queryOf(search.params);
    return [
      ...(filters.has.length ? [a.next.without[filters.has[0]!]] : []),
      ...(filters.max ? [a.next.budget] : []),
      ...(filters.area.length || filters.near ? [a.next.anywhere] : []),
    ].slice(0, 2);
  }
  const query = queryOf(search.params);
  return [
    ...(places.length > 1 ? [next.compare] : []),
    ...(search.total > 1 && query.sort !== 'price' ? [a.next.price] : []),
    ...(search.total > 3 && !query.has.includes('wifi') ? [a.next.wifi] : []),
    ...(search.total < 2 && query.area.length > 0 ? [a.next.anywhere] : []),
  ].slice(0, 2);
}
