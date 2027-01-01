import { afterEach, expect, test, vi } from 'vitest';
import { ask, clearAssistant, startOver } from './store';

const { send, session } = vi.hoisted(() => ({ send: vi.fn(), session: vi.fn() }));
vi.mock('./ask-api', () => ({ askAssistant: send }));
vi.mock('../auth/session', () => ({ sessionKnown: session }));

afterEach(() => {
  clearAssistant();
  vi.resetAllMocks();
});

test.each(['ready', 'start over', 'account exit'])(
  'question during session startup – %s',
  async (action) => {
    let resume!: () => void;
    session.mockReturnValueOnce(
      new Promise<void>((resolve) => {
        resume = resolve;
      }),
    );
    send.mockResolvedValueOnce({ places: [] });
    const pending = ask('Room in Rampura', { listing: null, say: () => 'Reply' });
    await vi.waitFor(() => expect(session).toHaveBeenCalledOnce());
    expect(send).not.toHaveBeenCalled();
    if (action === 'start over') startOver();
    if (action === 'account exit') clearAssistant();
    resume();
    const reply = await pending;
    if (action === 'ready') {
      expect(send).toHaveBeenCalledOnce();
      expect(reply).toEqual({ places: [] });
    } else {
      expect(send).not.toHaveBeenCalled();
      expect(reply).toBeNull();
    }
  },
);
