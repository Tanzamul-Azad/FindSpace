'use client';

import { useRef, useState } from 'react';
import type { StaffQuestion } from '@findspace/contracts';
import { fill, formatAgo, formatNumber } from '@findspace/i18n/format';
import { cn } from '@findspace/ui/cn';
import { Field } from '@findspace/ui/field';
import { primary } from '@/features/workspace/shared';
import { useIdempotencyKey } from '@/lib/use-idempotency-key';
import { answerQuestion } from './desk-api';
import type { ConsoleData, Problem } from './desk-props';
import { address } from './route';
import { noteStyles } from './send-back';

/** One question: what they asked, where they want the answer, and our answer. */
export function QuestionCase({
  question,
  data,
  onAnswered,
  onProblem,
}: {
  question: StaffQuestion;
  data: ConsoleData;
  onAnswered: (emailed: boolean) => void;
  onProblem: (error: unknown) => Problem;
}) {
  const { d, locale } = data;
  const words = d.questionsView;
  const [decision, setDecision] = useState('');
  const campaign = question.campaign;
  const creative = campaign?.creative;
  const [reviewed, setReviewed] = useState(false);
  const checkNeeded = !!creative && decision === 'quote';
  const [answer, setAnswer] = useState('');
  const [missing, setMissing] = useState(false);
  const [busy, setBusy] = useState(false);
  const box = useRef<HTMLTextAreaElement>(null);
  const key = useIdempotencyKey();
  const byEmail = question.replyTo.includes('@');

  async function send() {
    if (answer.trim().length < 3) {
      setMissing(true);
      box.current?.focus();
      return;
    }
    setBusy(true);
    try {
      onAnswered(
        (
          await answerQuestion(
            question.reference,
            answer.trim(),
            key.get(),
            decision || undefined,
            checkNeeded ? reviewed : undefined,
          )
        ).emailed,
      );
    } catch (error) {
      if (onProblem(error) !== 'failed') key.reset();
      setBusy(false);
    }
  }

  return (
    <article className="rounded-lg border border-line-strong bg-surface p-5 md:p-7">
      <header className="flex flex-wrap items-start justify-between gap-x-6 gap-y-2">
        <div className="min-w-0">
          <h2 className="text-2xl tracking-tight text-ink md:text-[1.75rem]">
            {campaign ? words.ads.decision : (data.topics[question.topic] ?? question.topic)}
          </h2>
          <p className="mt-0.5 text-sm text-muted">
            {question.reference} ·{' '}
            {formatAgo(new Date(question.createdAt), new Date(data.now), locale)}
          </p>
        </div>
        {question.account && data.sections.includes('people') && (
          <a
            href={address('people', question.account)}
            className="inline-flex min-h-11 items-center text-sm font-medium text-navy underline-offset-4 hover:underline"
          >
            {words.person}
          </a>
        )}
      </header>
      {campaign && (
        <div className="mt-5 rounded-lg bg-tint-sky p-4 text-ink">
          <p className="font-medium">
            {words.ads[campaign.placement]} ·{' '}
            {fill(words.ads.days, { days: formatNumber(campaign.days, locale) })}
          </p>
          {creative && (
            <div className="my-3 grid gap-2 rounded-sm bg-surface p-3 text-sm wrap-anywhere">
              <p className="font-medium">
                {words.ads[creative.kind]}
                {creative.seconds && (
                  <> · {fill(words.ads.seconds, { n: formatNumber(creative.seconds, locale) })}</>
                )}
              </p>
              <p lang={question.language}>{creative.headline || words.ads.noHeadline}</p>
              {creative.kind !== 'text' && (
                <>
                  <p className="text-muted">
                    {creative.kind === 'image' ? words.ads.alt : words.ads.caption}
                  </p>
                  <p lang={question.language} className="whitespace-pre-wrap">
                    {creative.description}
                  </p>
                  {creative.rights && <p>{words.ads.rights}</p>}
                  {!campaign.decision && (
                    <p>{creative.kind === 'image' ? words.ads.checkImage : words.ads.checkVideo}</p>
                  )}
                </>
              )}
            </div>
          )}
          {!campaign.decision && <p className="mt-1 text-sm">{words.ads.review}</p>}
          {campaign.decision ? (
            <p className="mt-2 font-medium">{words.ads[campaign.decision]}</p>
          ) : (
            <label className="mt-3 grid gap-1 text-sm">
              {words.ads.decision}
              <select
                value={decision}
                onChange={(e) => {
                  key.reset();
                  setReviewed(false);
                  setDecision(e.target.value);
                }}
                disabled={busy}
                className="min-h-11 rounded-sm border border-line-strong bg-surface px-2"
              >
                <option value="">{words.ads.choose}</option>
                {(['quote', 'revise', 'decline'] as const).map((v) => (
                  <option value={v} key={v}>
                    {words.ads[v]}
                  </option>
                ))}
              </select>
            </label>
          )}
          {checkNeeded && (
            <label className="mt-3 flex min-h-11 items-start gap-3 text-sm">
              <input
                type="checkbox"
                checked={reviewed}
                className="mt-1 size-5 shrink-0 accent-navy"
                disabled={busy}
                onChange={(event) => {
                  key.reset();
                  setReviewed(event.target.checked);
                }}
              />
              {words.ads.checked}
            </label>
          )}
        </div>
      )}
      <section aria-labelledby="asked" className="mt-6">
        <h3 id="asked" className="text-sm text-muted">
          {words.asked}
        </h3>
        <blockquote
          lang={question.language}
          className="mt-1.5 max-w-[60ch] text-lg text-pretty wrap-anywhere whitespace-pre-wrap text-ink"
        >
          {question.text}
        </blockquote>
      </section>
      <div className="mt-7 border-t border-line pt-5">
        {question.answeredAt ? (
          <>
            <h3 className="text-sm text-muted">{words.given}</h3>
            <p className="mt-1.5 max-w-[60ch] wrap-anywhere whitespace-pre-wrap text-ink">
              {question.answer}
            </p>
          </>
        ) : (
          <>
            <Field
              label={words.answer}
              hint={fill(byEmail ? words.answerHint : words.answerPhone, { to: question.replyTo })}
              error={missing ? words.missing : null}
              errorPrefix={data.errorPrefix}
            >
              {(ids) => (
                <textarea
                  {...ids}
                  ref={box}
                  rows={5}
                  maxLength={2000}
                  value={answer}
                  onChange={(event) => {
                    key.reset();
                    setAnswer(event.target.value);
                    setMissing(false);
                  }}
                  className={noteStyles}
                />
              )}
            </Field>
            <button
              type="button"
              className={cn(primary, 'mt-4 max-sm:w-full')}
              disabled={busy || (!!campaign && !decision) || (checkNeeded && !reviewed)}
              onClick={() => void send()}
            >
              {byEmail ? words.send : words.keep}
            </button>
          </>
        )}
      </div>
    </article>
  );
}
