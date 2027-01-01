'use client';

import bn from '@findspace/i18n/messages/error.bn';
import en from '@findspace/i18n/messages/error.en';

interface Widget {
  render(
    target: HTMLElement,
    options: {
      sitekey: string;
      action: string;
      size: 'compact' | 'normal';
      callback: (token: string) => void;
      'error-callback': () => void;
      'expired-callback': () => void;
      'timeout-callback': () => void;
    },
  ): string;
  remove(id: string): void;
}

let loading: Promise<Widget> | undefined;

function loadWidget() {
  if (!loading) {
    loading = new Promise<Widget>((resolve, reject) => {
      const script = document.createElement('script');
      const failed = () => {
        window.clearTimeout(timer);
        script.remove();
        loading = undefined;
        reject(new Error('CHECK_UNAVAILABLE'));
      };
      const timer = window.setTimeout(failed, 12000);
      script.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit';
      script.onerror = failed;
      script.onload = () => {
        window.clearTimeout(timer);
        const widget = (window as Window & { turnstile?: Widget }).turnstile;
        if (widget) resolve(widget);
        else failed();
      };
      document.head.append(script);
    });
  }
  return loading;
}

// Created on demand, only for a server challenge. Never attach form values to the widget.
export async function humanCheck(sitekey: string, action: string, signal?: AbortSignal) {
  signal?.throwIfAborted();
  if (document.getElementById('human-check')) throw new Error('CHECK_BUSY');
  const t = document.documentElement.lang === 'bn' ? bn : en;
  const dialog = document.createElement('dialog');
  dialog.id = 'human-check';
  dialog.className =
    'm-auto rounded-md border border-line bg-surface p-5 text-ink shadow-float backdrop:bg-black/40';
  dialog.setAttribute('aria-labelledby', 'human-check-title');
  const title = document.createElement('h2');
  title.id = 'human-check-title';
  title.textContent = t.check;
  const target = document.createElement('div');
  target.className = 'my-4 grid min-h-16 place-items-center';
  const cancel = document.createElement('button');
  cancel.type = 'button';
  cancel.className = 'ui-button ui-button-md ui-button-secondary w-full';
  cancel.textContent = t.cancel;
  dialog.append(title, target, cancel);
  document.body.append(dialog);
  let widget: Widget | undefined;
  let id: string | undefined;
  let timer: number | undefined;
  const abort = () => dialog.close();
  try {
    dialog.showModal();
    return await new Promise<string>((resolve, reject) => {
      const fail = () => reject(signal?.reason ?? new Error('CHECK_UNAVAILABLE'));
      signal?.addEventListener('abort', abort, { once: true });
      cancel.onclick = abort;
      dialog.onclose = fail;
      timer = window.setTimeout(fail, 90000);
      void loadWidget()
        .then((loaded) => {
          if (!dialog.open) return;
          widget = loaded;
          id = loaded.render(target, {
            sitekey,
            action,
            size: window.innerWidth < 390 ? 'compact' : 'normal',
            callback: (token) => {
              if (dialog.open && typeof token === 'string' && /^[!-~]{1,2048}$/.test(token))
                resolve(token);
              else fail();
            },
            'error-callback': fail,
            'expired-callback': fail,
            'timeout-callback': fail,
          });
        })
        .catch(fail);
    });
  } finally {
    window.clearTimeout(timer);
    signal?.removeEventListener('abort', abort);
    dialog.onclose = null;
    dialog.close();
    try {
      if (id) widget?.remove(id);
    } finally {
      dialog.remove();
    }
  }
}
