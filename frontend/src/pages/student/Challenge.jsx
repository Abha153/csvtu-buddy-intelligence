import { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams, Link } from "react-router-dom";
import { CheckCircle2, XCircle, Clock, Zap, Sparkles, Trophy, ArrowRight, RotateCcw } from "lucide-react";
import { challengesApi } from "../../api/endpoints";
import { Card, Button, PageHeader, EmptyState } from "../../components/Primitives";

const OPTION_LETTERS = ["A", "B", "C", "D"];

function formatClock(totalSeconds) {
  const s = Math.max(0, totalSeconds);
  const m = Math.floor(s / 60);
  const r = s % 60;
  return `${m}:${String(r).padStart(2, "0")}`;
}

// ---------------------------------------------------------------------------
// Countdown — purely visual pressure/motivation. It never blocks answering:
// the backend requires every question to be answered before scoring, so a
// hard cutoff here would strand a student mid-attempt with no way to finish.
// ---------------------------------------------------------------------------
function useCountdown(totalSeconds, active) {
  const [remaining, setRemaining] = useState(totalSeconds);
  useEffect(() => {
    setRemaining(totalSeconds);
  }, [totalSeconds]);

  useEffect(() => {
    if (!active) return undefined;
    const id = setInterval(() => {
      setRemaining((r) => Math.max(0, r - 1));
    }, 1000);
    return () => clearInterval(id);
  }, [active]);

  return remaining;
}

function StartScreen({ nodeName, trackName, onStart, starting, error }) {
  return (
    <Card className="mx-auto max-w-lg text-center">
      <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gold-100 text-gold-600">
        <Zap size={26} />
      </div>
      <p className="font-display text-xl font-semibold text-ink">15-Minute Challenge</p>
      <p className="mt-2 text-sm text-muted">
        {nodeName ? (
          <>
            10 questions on <span className="font-medium text-ink-soft">{nodeName}</span>
            {trackName && <> · {trackName}</>}
          </>
        ) : (
          "We'll pick your biggest skill gap automatically."
        )}
      </p>
      <ul className="mx-auto mt-4 max-w-xs space-y-1.5 text-left text-sm text-muted">
        <li>• Answer in order — no skipping ahead</li>
        <li>• Instant feedback with an explanation after each question</li>
        <li>• Your mastery gain scales with your score, not a flat bump</li>
      </ul>
      {error && <p className="mt-4 rounded-xl bg-danger-100 p-3 text-sm text-danger-700">{error}</p>}
      <Button className="mt-6 w-full" disabled={starting} onClick={onStart}>
        {starting ? "Setting up…" : "Start Challenge"}
      </Button>
    </Card>
  );
}

function QuestionScreen({ startData, remaining, question, feedback, selected, onSelect, onSubmit, onNext, submitting, correctCount, answeredSoFar }) {
  const total = startData.total_questions;
  const pct = Math.round((answeredSoFar / total) * 100);

  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-4 flex items-center justify-between text-sm">
        <span className="font-medium text-ink-soft">
          Question {question.index} of {question.total}
        </span>
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1 rounded-full bg-success-100 px-2.5 py-1 text-xs font-medium text-success-700">
            <CheckCircle2 size={12} /> {correctCount} correct
          </span>
          <span className={`flex items-center gap-1 rounded-full px-2.5 py-1 text-xs font-medium font-mono-data ${remaining <= 60 ? "bg-danger-100 text-danger-700" : "bg-brand-50 text-brand-600"}`}>
            <Clock size={12} /> {formatClock(remaining)}
          </span>
        </div>
      </div>

      <div className="mb-6 h-1.5 overflow-hidden rounded-full bg-border">
        <div className="h-full rounded-full bg-brand-500 transition-all" style={{ width: `${pct}%` }} />
      </div>

      <Card>
        <p className="font-display text-lg font-medium leading-snug text-ink">{question.question_text}</p>

        <div className="mt-5 flex flex-col gap-2.5">
          {OPTION_LETTERS.map((letter) => {
            const text = question[`option_${letter.toLowerCase()}`];
            const isSelected = selected === letter;
            const isCorrectAnswer = feedback && feedback.correct_option === letter;
            const isWrongSelection = feedback && isSelected && !feedback.is_correct;

            let stateClasses = "border-border hover:border-brand-400 hover:bg-brand-50/40";
            if (feedback) {
              if (isCorrectAnswer) stateClasses = "border-success-500 bg-success-100";
              else if (isWrongSelection) stateClasses = "border-danger-500 bg-danger-100";
              else stateClasses = "border-border opacity-60";
            } else if (isSelected) {
              stateClasses = "border-brand-500 bg-brand-50";
            }

            return (
              <button
                key={letter}
                disabled={!!feedback}
                onClick={() => onSelect(letter)}
                className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm transition-colors disabled:cursor-default ${stateClasses}`}
              >
                <span
                  className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-semibold ${
                    feedback && isCorrectAnswer
                      ? "bg-success-500 text-white"
                      : feedback && isWrongSelection
                      ? "bg-danger-500 text-white"
                      : isSelected
                      ? "bg-brand-500 text-white"
                      : "bg-bg text-muted"
                  }`}
                >
                  {letter}
                </span>
                <span className="text-ink-soft">{text}</span>
                {feedback && isCorrectAnswer && <CheckCircle2 size={16} className="ml-auto shrink-0 text-success-500" />}
                {feedback && isWrongSelection && <XCircle size={16} className="ml-auto shrink-0 text-danger-500" />}
              </button>
            );
          })}
        </div>

        {feedback && (
          <div className={`mt-4 rounded-xl p-3.5 text-sm ${feedback.is_correct ? "bg-success-100 text-success-700" : "bg-danger-100 text-danger-700"}`}>
            <p className="font-medium">{feedback.is_correct ? "Correct!" : "Not quite."}</p>
            {feedback.explanation && <p className="mt-1 text-ink-soft">{feedback.explanation}</p>}
          </div>
        )}

        <div className="mt-5">
          {!feedback ? (
            <Button className="w-full" disabled={!selected || submitting} onClick={onSubmit}>
              {submitting ? "Checking…" : "Submit Answer"}
            </Button>
          ) : (
            <Button className="w-full" onClick={onNext} disabled={submitting}>
              {feedback.is_complete ? (
                <>
                  See Results <ArrowRight size={16} />
                </>
              ) : (
                <>
                  Next Question <ArrowRight size={16} />
                </>
              )}
            </Button>
          )}
        </div>
      </Card>
    </div>
  );
}

function ResultScreen({ result, onRetry }) {
  const perfect = result.correct_count === result.total_questions;
  return (
    <Card className="mx-auto max-w-lg text-center">
      <div className={`mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl ${perfect ? "bg-gold-100 text-gold-600" : "bg-brand-50 text-brand-500"}`}>
        <Trophy size={26} />
      </div>
      <p className="font-display text-xl font-semibold text-ink">
        {result.correct_count}/{result.total_questions} · {result.score_pct.toFixed(0)}%
      </p>
      <p className="mt-1 text-sm text-muted">on {result.node_name}</p>

      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-xl bg-bg p-3.5">
          <p className="font-mono-data text-lg font-semibold text-gold-600">+{result.xp_earned} XP</p>
          <p className="text-xs text-muted">earned</p>
        </div>
        <div className="rounded-xl bg-bg p-3.5">
          <p className="font-mono-data text-lg font-semibold text-brand-600">
            {result.proficiency_before.toFixed(0)}% → {result.proficiency_after.toFixed(0)}%
          </p>
          <p className="text-xs text-muted">mastery (+{result.mastery_gain.toFixed(1)})</p>
        </div>
      </div>

      {result.next_best_action?.node_id ? (
        <div className="mt-5 rounded-xl border border-gold-400/40 bg-gold-100/40 p-4 text-left">
          <p className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-gold-600">
            <Sparkles size={13} /> Up next
          </p>
          <p className="mt-1 font-medium text-ink">{result.next_best_action.title}</p>
          <p className="mt-0.5 text-sm text-muted">{result.next_best_action.why}</p>
        </div>
      ) : (
        <p className="mt-5 text-sm text-muted">You're on track — every skill in this path is at or above target.</p>
      )}

      <div className="mt-6 flex flex-col gap-2 sm:flex-row">
        {result.next_best_action?.node_id ? (
          <Button className="w-full" onClick={() => onRetry(result.next_best_action.node_id)}>
            <Zap size={16} /> Challenge This Next
          </Button>
        ) : (
          <Link to="/student/career" className="w-full">
            <Button className="w-full">Back to Career Hub</Button>
          </Link>
        )}
        <Link to="/student/career" className="w-full">
          <Button variant="ghost" className="w-full">
            <RotateCcw size={14} /> Career Hub
          </Button>
        </Link>
      </div>
    </Card>
  );
}

// ---------------------------------------------------------------------------
export default function StudentChallenge() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const nodeIdParam = searchParams.get("node_id");
  const trackIdParam = searchParams.get("track_id");

  const [phase, setPhase] = useState("start"); // start | question | result
  const [startData, setStartData] = useState(null);
  const [question, setQuestion] = useState(null);
  const [selected, setSelected] = useState(null);
  const [feedback, setFeedback] = useState(null);
  const [correctCount, setCorrectCount] = useState(0);
  const [answeredSoFar, setAnsweredSoFar] = useState(0);
  const [result, setResult] = useState(null);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const attemptIdRef = useRef(null);
  const remaining = useCountdown(startData?.time_limit_seconds ?? 900, phase === "question");

  const handleStart = useCallback(async () => {
    setStarting(true);
    setError(null);
    try {
      const payload = {};
      if (nodeIdParam) payload.node_id = nodeIdParam;
      else if (trackIdParam) payload.track_id = trackIdParam;
      const res = await challengesApi.start(payload);
      attemptIdRef.current = res.data.attempt_id;
      setStartData(res.data);
      setQuestion(res.data.question);
      setSelected(null);
      setFeedback(null);
      setCorrectCount(0);
      setAnsweredSoFar(0);
      setPhase("question");
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't start a challenge right now. Try again in a moment.");
    } finally {
      setStarting(false);
    }
  }, [nodeIdParam, trackIdParam]);

  async function handleSubmit() {
    if (!selected) return;
    setSubmitting(true);
    try {
      const res = await challengesApi.answer(attemptIdRef.current, {
        question_id: question.question_id,
        selected_option: selected,
      });
      setFeedback(res.data);
      setCorrectCount(res.data.correct_count_so_far);
      setAnsweredSoFar(res.data.answered_so_far);
    } catch (err) {
      setError(err.response?.data?.detail || "That answer didn't go through — try again.");
    } finally {
      setSubmitting(false);
    }
  }

  async function handleNext() {
    if (feedback.is_complete) {
      setSubmitting(true);
      try {
        const res = await challengesApi.finish(attemptIdRef.current);
        setResult(res.data);
        setPhase("result");
      } catch (err) {
        setError(err.response?.data?.detail || "Couldn't score this attempt — try finishing again.");
      } finally {
        setSubmitting(false);
      }
      return;
    }
    setQuestion(feedback.next_question);
    setSelected(null);
    setFeedback(null);
  }

  function handleRetry(nextNodeId) {
    navigate(`/student/challenge?node_id=${nextNodeId}`, { replace: true });
    setPhase("start");
    setStartData(null);
    setResult(null);
  }

  // Re-arm the start screen whenever the target node changes via the URL
  // (e.g. clicking "Challenge This Next" from a previous result).
  useEffect(() => {
    setPhase("start");
    setStartData(null);
    setResult(null);
    setError(null);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [nodeIdParam, trackIdParam]);

  return (
    <div>
      <PageHeader title="15-Minute Challenge" subtitle="Sharpen one skill at a time." />

      {phase === "start" && (
        <StartScreen
          nodeName={null}
          trackName={null}
          onStart={handleStart}
          starting={starting}
          error={error}
        />
      )}

      {phase === "question" && startData && question && (
        <>
          {error && (
            <div className="mx-auto mb-4 max-w-2xl rounded-xl bg-danger-100 p-3 text-center text-sm text-danger-700">{error}</div>
          )}
          <div className="mx-auto mb-4 max-w-2xl text-center text-xs font-medium uppercase tracking-wide text-muted">
            {startData.node_name} · {startData.track_name}
          </div>
          <QuestionScreen
            startData={startData}
            remaining={remaining}
            question={question}
            feedback={feedback}
            selected={selected}
            onSelect={(letter) => !feedback && setSelected(letter)}
            onSubmit={handleSubmit}
            onNext={handleNext}
            submitting={submitting}
            correctCount={correctCount}
            answeredSoFar={answeredSoFar}
          />
        </>
      )}

      {phase === "result" && result && <ResultScreen result={result} onRetry={handleRetry} />}

      {phase === "start" && !startData && !nodeIdParam && !trackIdParam && (
        <div className="mx-auto mt-6 max-w-lg">
          <EmptyState
            icon={Sparkles}
            title="No target skill selected"
            subtitle="Starting will pick your Next Best Action automatically, or head to the Career Hub to pick a specific skill."
          />
        </div>
      )}
    </div>
  );
}
