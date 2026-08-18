import { useCallback, useEffect, useState } from "react";
import { useSearchParams, Link } from "react-router-dom";
import { MessageSquare, Sparkles, CheckCircle2, ArrowRight, Trophy, RotateCcw } from "lucide-react";
import { interviewApi } from "../../api/endpoints";
import { Card, Button, PageHeader, Textarea, EmptyState } from "../../components/Primitives";

const CATEGORY_LABEL = { technical: "Technical", behavioral: "Behavioral" };

function StartScreen({ onStart, starting, error }) {
  return (
    <Card className="mx-auto max-w-lg text-center">
      <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-500">
        <MessageSquare size={26} />
      </div>
      <p className="font-display text-xl font-semibold text-ink">Mock Interview</p>
      <p className="mt-2 text-sm text-muted">5 questions for your selected career track — a mix of technical and behavioral. No timer; take your time on each answer.</p>
      <ul className="mx-auto mt-4 max-w-xs space-y-1.5 text-left text-sm text-muted">
        <li>• Answers are scored against real key points, shown after each question</li>
        <li>• Nothing is scored by a black box — you'll see exactly what was covered and what wasn't</li>
      </ul>
      {error && <p className="mt-4 rounded-xl bg-danger-100 p-3 text-sm text-danger-700">{error}</p>}
      <Button className="mt-6 w-full" disabled={starting} onClick={onStart}>
        {starting ? "Setting up…" : "Start Mock Interview"}
      </Button>
    </Card>
  );
}

function QuestionScreen({ trackName, question, feedback, answerText, setAnswerText, onSubmit, onNext, submitting }) {
  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-4 flex items-center justify-between text-sm">
        <span className="font-medium text-ink-soft">
          Question {question.index} of {question.total} · {trackName}
        </span>
        <span className="rounded-full bg-bg px-2.5 py-1 text-xs font-medium text-muted">{CATEGORY_LABEL[question.category] || question.category}</span>
      </div>

      <Card>
        <p className="font-display text-lg font-medium leading-snug text-ink">{question.question_text}</p>

        <Textarea
          className="mt-4"
          rows={6}
          value={answerText}
          disabled={!!feedback}
          onChange={(e) => setAnswerText(e.target.value)}
          placeholder="Type your answer as you'd say it in a real interview…"
        />

        {feedback && (
          <div className="mt-4 flex flex-col gap-3">
            <div className={`rounded-xl p-3.5 text-sm ${feedback.score_pct >= 60 ? "bg-success-100 text-success-700" : "bg-warning-100 text-warning-700"}`}>
              <p className="font-medium">Score: {feedback.score_pct.toFixed(0)}%</p>
            </div>
            {feedback.strengths.length > 0 && (
              <div>
                <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Strengths</p>
                <ul className="flex flex-col gap-1 text-sm text-ink-soft">
                  {feedback.strengths.map((s, i) => (
                    <li key={i} className="flex gap-1.5">
                      <CheckCircle2 size={14} className="mt-0.5 shrink-0 text-success-500" /> {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {feedback.improvements.length > 0 && (
              <div>
                <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">To improve</p>
                <ul className="flex flex-col gap-1 text-sm text-ink-soft">
                  {feedback.improvements.map((s, i) => (
                    <li key={i} className="flex gap-1.5">
                      <span className="mt-0.5 shrink-0 text-warning-500">•</span> {s}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {feedback.model_answer_notes && <p className="text-xs text-muted">{feedback.model_answer_notes}</p>}
            {!feedback.ai_used && <p className="text-xs text-muted">Scored by matching your answer against the question's key points.</p>}
          </div>
        )}

        <div className="mt-5">
          {!feedback ? (
            <Button className="w-full" disabled={!answerText.trim() || submitting} onClick={onSubmit}>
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
  return (
    <Card className="mx-auto max-w-2xl text-center">
      <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-50 text-brand-500">
        <Trophy size={26} />
      </div>
      <p className="font-display text-xl font-semibold text-ink">{result.overall_score_pct.toFixed(0)}% · {result.readiness_label}</p>
      <p className="mt-1 text-sm text-muted">across {result.total_questions} questions</p>

      <div className="mt-6 flex flex-col gap-3 text-left">
        {result.breakdown.map((item, i) => (
          <div key={i} className="rounded-xl border border-border p-3.5">
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-medium text-ink">{item.question_text}</p>
              <span className={`shrink-0 font-mono-data text-sm ${item.score_pct >= 60 ? "text-success-600" : "text-warning-600"}`}>{item.score_pct.toFixed(0)}%</span>
            </div>
            {item.improvements.length > 0 && <p className="mt-1 text-xs text-muted">{item.improvements[0]}</p>}
          </div>
        ))}
      </div>

      <div className="mt-6 flex flex-col gap-2 sm:flex-row">
        <Button className="w-full" onClick={onRetry}>
          <RotateCcw size={14} /> Try Another Interview
        </Button>
        <Link to="/student/career" className="w-full">
          <Button variant="ghost" className="w-full">
            Career Hub
          </Button>
        </Link>
      </div>
    </Card>
  );
}

// ---------------------------------------------------------------------------
export default function StudentInterview() {
  const [searchParams] = useSearchParams();
  const trackIdParam = searchParams.get("track_id");

  const [phase, setPhase] = useState("start"); // start | question | result
  const [trackName, setTrackName] = useState(null);
  const [attemptId, setAttemptId] = useState(null);
  const [question, setQuestion] = useState(null);
  const [answerText, setAnswerText] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [result, setResult] = useState(null);
  const [starting, setStarting] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const handleStart = useCallback(async () => {
    setStarting(true);
    setError(null);
    try {
      const res = await interviewApi.start(trackIdParam);
      setAttemptId(res.data.attempt_id);
      setTrackName(res.data.track_name);
      setQuestion(res.data.question);
      setAnswerText("");
      setFeedback(null);
      setPhase("question");
    } catch (err) {
      setError(err.response?.data?.detail || "Couldn't start an interview right now.");
    } finally {
      setStarting(false);
    }
  }, [trackIdParam]);

  useEffect(() => {
    setPhase("start");
    setResult(null);
    setError(null);
  }, [trackIdParam]);

  async function handleSubmit() {
    if (!answerText.trim()) return;
    setSubmitting(true);
    try {
      const res = await interviewApi.answer(attemptId, { question_id: question.question_id, answer_text: answerText });
      setFeedback(res.data);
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
        const res = await interviewApi.finish(attemptId);
        setResult(res.data);
        setPhase("result");
      } catch (err) {
        setError(err.response?.data?.detail || "Couldn't score this interview — try finishing again.");
      } finally {
        setSubmitting(false);
      }
      return;
    }
    setQuestion(feedback.next_question);
    setAnswerText("");
    setFeedback(null);
  }

  function handleRetry() {
    setPhase("start");
    setResult(null);
  }

  return (
    <div>
      <PageHeader title="Mock Interview" subtitle="Practice real interview questions for your career track." />

      {phase === "start" && <StartScreen onStart={handleStart} starting={starting} error={error} />}

      {phase === "question" && question && (
        <>
          {error && <div className="mx-auto mb-4 max-w-2xl rounded-xl bg-danger-100 p-3 text-center text-sm text-danger-700">{error}</div>}
          <QuestionScreen
            trackName={trackName}
            question={question}
            feedback={feedback}
            answerText={answerText}
            setAnswerText={setAnswerText}
            onSubmit={handleSubmit}
            onNext={handleNext}
            submitting={submitting}
          />
        </>
      )}

      {phase === "result" && result && <ResultScreen result={result} onRetry={handleRetry} />}

      {phase === "start" && !question && (
        <div className="mx-auto mt-6 max-w-lg">
          <EmptyState icon={Sparkles} title="Ready when you are" subtitle="We'll pick 5 questions for your selected career track." />
        </div>
      )}
    </div>
  );
}
