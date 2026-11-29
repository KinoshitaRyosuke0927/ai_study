// 演習セル(コード問題はコードを書いて実行し、選択式・数値入力・表形式は回答を選んで、提出して採点する)
import { useCallback, useState } from 'react'
import { api } from '../api/client'
import type { Dataset, EssayFeedback, Exercise, SubmitResult } from '../api/types'
import { AnswerInput, FORMAT_LABEL, hasAnswer } from './AnswerInput'
import { RunButton } from './CodeCell'
import { CodeEditor } from './CodeEditor'
import { CheckIcon } from './Icons'
import { Markdown } from './Markdown'
import { OutputView } from './OutputView'
import { useCellRunner } from './useCellRunner'

interface Props {
  ctx: string
  exercise: Exercise
  datasets: Dataset[]
  onSubmitted: (result: SubmitResult) => void
}

type Verdict = { passed: boolean; message: string } | null

export function ExerciseCell(props: Props) {
  if (props.exercise.answer_format === 'code') return <CodeExercise {...props} />
  if (props.exercise.answer_format === 'essay') return <EssayExercise {...props} />
  return <KeyedExercise {...props} />
}

/** 自由記述の採点結果(合計点・合否・観点ごとの得点とコメント・総評・合格時の模範解答) */
function EssayResultView({
  score,
  passScore,
  feedback,
  modelAnswer,
}: {
  score: number
  passScore: number
  feedback: EssayFeedback
  modelAnswer: string | null | undefined
}) {
  const passed = score >= passScore
  return (
    <div className={`essay-result ${passed ? 'essay-result-pass' : 'essay-result-fail'}`} role="status">
      <div className="essay-score">
        {passed && <CheckIcon size={18} />}
        <b>{passed ? '合格' : '不合格'}</b>
        <span className="essay-score-num">
          {score} 点<span className="muted"> / 合格点 {passScore} 点</span>
        </span>
      </div>
      <table className="essay-criteria">
        <thead>
          <tr>
            <th>採点観点</th>
            <th className="essay-points">得点</th>
            <th>コメント</th>
          </tr>
        </thead>
        <tbody>
          {feedback.criteria.map((c, i) => (
            <tr key={i} className={`essay-level-${c.level}`}>
              <td>{c.criterion}</td>
              <td className="essay-points">
                {c.points} / {c.max}
              </td>
              <td>{c.comment}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {feedback.overall && (
        <div className="essay-overall">
          <b>総評</b>
          <p>{feedback.overall}</p>
        </div>
      )}
      {passed && modelAnswer && (
        <details className="essay-model" open>
          <summary>模範解答と解説</summary>
          <Markdown source={modelAnswer} />
        </details>
      )}
    </div>
  )
}

/** 自由記述の演習(回答を送り、AI が採点観点ごとに採点する。1日の提出回数に上限がある) */
function EssayExercise({ exercise, onSubmitted }: Props) {
  const maxChars = exercise.max_chars ?? 400
  const passScore = exercise.pass_score ?? 0
  const [answer, setAnswer] = useState(exercise.last_answer ?? '')
  const [passed, setPassed] = useState(exercise.passed)
  const [showHint, setShowHint] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [notice, setNotice] = useState<string | null>(null)
  const [remaining, setRemaining] = useState<number | null>(exercise.remaining_today ?? null)
  // 表示する採点結果(ページを開いたときは前回の提出の結果)
  const [result, setResult] = useState<{ score: number; feedback: EssayFeedback; modelAnswer: string | null | undefined } | null>(
    exercise.last_score != null && exercise.last_feedback
      ? { score: exercise.last_score, feedback: exercise.last_feedback, modelAnswer: exercise.model_answer }
      : null,
  )
  const length = answer.trim().length
  const over = length > maxChars
  const exhausted = remaining !== null && remaining <= 0
  const ready = length > 0 && !over && !exhausted

  // 回答を送信して AI で採点(記録されなかった場合は、回答を残したまま理由を表示する)
  const onSubmit = async () => {
    setSubmitting(true)
    setNotice(null)
    try {
      const graded = await api.submitEssay(exercise.problem_id, answer)
      if (graded.remaining_today !== undefined) setRemaining(graded.remaining_today ?? null)
      if (graded.graded === false || graded.score == null || !graded.feedback) {
        setNotice(graded.message)
        return
      }
      setResult({ score: graded.score, feedback: graded.feedback, modelAnswer: graded.model_answer })
      if (graded.passed) setPassed(true)
      onSubmitted(graded)
    } catch (err) {
      setNotice(err instanceof Error ? err.message : String(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="exercise exercise-essay" aria-label={exercise.title}>
      <ExerciseHead exercise={exercise} passed={passed} method={FORMAT_LABEL.essay} />
      <div className="exercise-prompt">
        <Markdown source={exercise.prompt} />
      </div>
      <div className="exercise-answer">
        <textarea
          className="essay-input"
          aria-label={`${exercise.title} の回答`}
          value={answer}
          rows={8}
          onChange={(e) => {
            setAnswer(e.target.value)
            setNotice(null)
          }}
          disabled={submitting}
          placeholder={`${maxChars} 字以内で回答してください`}
        />
        <div className={`essay-count ${over ? 'essay-count-over' : ''}`}>
          {length} / {maxChars} 字{over && '(上限を超えています)'}
        </div>
      </div>
      <div className="exercise-actions">
        <button type="button" className="btn btn-primary" onClick={() => void onSubmit()} disabled={submitting || !ready}>
          {submitting ? 'AI が採点しています…' : '提出して採点'}
        </button>
        {exercise.hint && (
          <button type="button" className="btn" onClick={() => setShowHint((v) => !v)} aria-expanded={showHint}>
            ヒント
          </button>
        )}
        <span className="essay-remaining muted">
          合格点 {passScore} 点
          {remaining !== null && (exhausted ? '・本日の提出回数の上限に達しました' : `・本日あと ${remaining} 回提出できます`)}
        </span>
      </div>
      {submitting && <div className="muted essay-wait">採点には 30 秒ほどかかることがあります。このままお待ちください。</div>}
      {showHint && <div className="exercise-hint">{exercise.hint}</div>}
      {notice && (
        <div className="verdict verdict-fail" role="alert">
          <div>
            <span className="verdict-message">{notice}</span>
          </div>
        </div>
      )}
      {result && (
        <EssayResultView score={result.score} passScore={passScore} feedback={result.feedback} modelAnswer={result.modelAnswer} />
      )}
    </section>
  )
}

/** 演習の見出し(タイトル・正解済みバッジ・採点方法) */
function ExerciseHead({ exercise, passed, method }: { exercise: Exercise; passed: boolean; method: string }) {
  return (
    <div className="exercise-head">
      <span className="exercise-label">演習</span>
      <span className="exercise-title">{exercise.title}</span>
      {passed && (
        <span className="badge badge-pass">
          <CheckIcon size={12} />
          {exercise.answer_format === 'essay' ? '合格済み' : '正解済み'}
        </span>
      )}
      <span className="exercise-grading">{method}</span>
    </div>
  )
}

/** 採点結果の表示 */
function VerdictView({ verdict }: { verdict: Verdict }) {
  if (!verdict) return null
  return (
    <div className={`verdict ${verdict.passed ? 'verdict-pass' : 'verdict-fail'}`} role="status">
      {verdict.passed && <CheckIcon size={18} />}
      <div>
        <b>{verdict.passed ? '正解です。' : 'まだ正解ではありません。'}</b>
        <span className="verdict-message">{verdict.message.replace(/^正解です。/, '')}</span>
      </div>
    </div>
  )
}

/** 選択式・数値入力・表形式の演習(コードを実行せず、回答をサーバで採点する) */
function KeyedExercise({ exercise, onSubmitted }: Props) {
  const format = exercise.answer_format as Exclude<Exercise['answer_format'], 'code'>
  const [answer, setAnswer] = useState(exercise.last_answer ?? '')
  const [passed, setPassed] = useState(exercise.passed)
  const [showHint, setShowHint] = useState(false)
  const [verdict, setVerdict] = useState<Verdict>(null)
  const [submitting, setSubmitting] = useState(false)
  const ready = hasAnswer(format, answer, exercise.matrix_rows.length)

  // 回答を送信して採点
  const onSubmit = async () => {
    setSubmitting(true)
    setVerdict(null)
    try {
      const graded = await api.submitAnswer(exercise.problem_id, answer)
      setVerdict({ passed: graded.passed, message: graded.message })
      if (graded.passed) setPassed(true)
      onSubmitted(graded)
    } catch (err) {
      setVerdict({ passed: false, message: err instanceof Error ? err.message : String(err) })
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section className="exercise exercise-keyed" aria-label={exercise.title}>
      <ExerciseHead exercise={exercise} passed={passed} method={FORMAT_LABEL[format]} />
      <div className="exercise-prompt">
        <Markdown source={exercise.prompt} />
      </div>
      <div className="exercise-answer">
        <AnswerInput
          name={`ex-${exercise.problem_id}`}
          label={exercise.title}
          format={format}
          choices={exercise.choices}
          rows={exercise.matrix_rows}
          value={answer}
          onChange={(v) => {
            setAnswer(v)
            setVerdict(null)
          }}
          disabled={submitting}
        />
      </div>
      <div className="exercise-actions">
        <button type="button" className="btn btn-primary" onClick={() => void onSubmit()} disabled={submitting || !ready}>
          {submitting ? '採点中…' : '回答して採点'}
        </button>
        {exercise.hint && (
          <button type="button" className="btn" onClick={() => setShowHint((v) => !v)} aria-expanded={showHint}>
            ヒント
          </button>
        )}
      </div>
      {showHint && <div className="exercise-hint">{exercise.hint}</div>}
      <VerdictView verdict={verdict} />
    </section>
  )
}

/** コード問題の演習(ブラウザで実行した結果を送って採点する) */
function CodeExercise({ ctx, exercise, datasets, onSubmitted }: Props) {
  const [code, setCode] = useState(exercise.last_answer ?? exercise.starter_code)
  const [passed, setPassed] = useState(exercise.passed)
  const [showHint, setShowHint] = useState(false)
  const [verdict, setVerdict] = useState<Verdict>(null)
  const [submitting, setSubmitting] = useState(false)
  const { running, result, failure, run, clear } = useCellRunner(ctx, datasets)

  const onRun = useCallback(() => void run(code), [run, code])

  // 実行 → 結果を送信して採点
  const onSubmit = async () => {
    setSubmitting(true)
    setVerdict(null)
    try {
      const test = exercise.grading === 'test' ? exercise.test_code : undefined
      const res = await run(code, test)
      if (!res) return // 実行環境の問題(停止・読み込み失敗)は採点しない
      const graded = await api.submitCode(exercise.problem_id, {
        code,
        output: res.output,
        error: res.error,
        test_passed: res.test_passed,
      })
      // テストに落ちた場合は、テストのメッセージも表示する
      const message =
        !graded.passed && res.test_message ? `${graded.message}\n${res.test_message}` : graded.message
      setVerdict({ passed: graded.passed, message })
      if (graded.passed) setPassed(true)
      onSubmitted(graded)
    } catch (err) {
      setVerdict({ passed: false, message: err instanceof Error ? err.message : String(err) })
    } finally {
      setSubmitting(false)
    }
  }

  const onReset = () => {
    setCode(exercise.starter_code)
    setVerdict(null)
    clear()
  }

  const busy = running || submitting

  return (
    <section className="exercise" aria-label={exercise.title}>
      <ExerciseHead
        exercise={exercise}
        passed={passed}
        method={exercise.grading === 'test' ? 'テストコードで採点' : '出力一致で採点'}
      />
      <div className="exercise-prompt">
        <Markdown source={exercise.prompt} />
      </div>
      <div className="nb-cell">
        <RunButton running={running} onRun={onRun} label="演習セルを実行" primary />
        <div className="cell-box cell-box-exercise">
          <div className="cell-box-bar">
            <span>演習セル(編集できます)</span>
            <span className="mono">Python ・ ブラウザ実行</span>
          </div>
          <div className="cell-editor">
            <CodeEditor value={code} onChange={setCode} onRun={onRun} ariaLabel={`${exercise.title} のコード`} />
          </div>
          <OutputView result={result} failure={failure} />
        </div>
      </div>
      <div className="exercise-actions">
        <button type="button" className="btn btn-primary" onClick={() => void onSubmit()} disabled={busy}>
          {submitting ? '採点中…' : '提出して採点'}
        </button>
        {exercise.hint && (
          <button type="button" className="btn" onClick={() => setShowHint((v) => !v)} aria-expanded={showHint}>
            ヒント
          </button>
        )}
        <button type="button" className="btn" onClick={onReset} disabled={busy}>
          初期コードに戻す
        </button>
      </div>
      {showHint && <div className="exercise-hint">{exercise.hint}</div>}
      <VerdictView verdict={verdict} />
    </section>
  )
}
