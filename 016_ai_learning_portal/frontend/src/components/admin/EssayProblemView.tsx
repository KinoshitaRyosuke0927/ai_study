// 自由記述の問題の表示(講座エディタ用)。編集は講座ノートブックで行うため、ここでは内容を確認するだけ
import type { ProblemIn } from '../../api/adminTypes'
import { Markdown } from '../Markdown'

export function EssayProblemView({ problem }: { problem: ProblemIn }) {
  return (
    <div className="essay-view">
      <p className="muted essay-view-note">
        自由記述の問題は、エディタでは編集できません。変更するときは講座ノートブックを直して取り込み直してください。
      </p>
      <div className="essay-view-row">
        <b>タイトル</b>
        <span>{problem.title}</span>
      </div>
      <div className="essay-view-row">
        <b>問題文</b>
        <div>
          <Markdown source={problem.prompt} />
        </div>
      </div>
      <div className="essay-view-row">
        <b>合格点・文字数</b>
        <span>
          合格点 {problem.pass_score ?? 0} 点 / 回答は {problem.max_chars ?? 0} 字以内
        </span>
      </div>
      <div className="essay-view-row">
        <b>採点観点</b>
        <ul>
          {(problem.rubric ?? []).map((r, i) => (
            <li key={i}>
              ({r.points} 点){r.criterion}
            </li>
          ))}
        </ul>
      </div>
      {problem.hint && (
        <div className="essay-view-row">
          <b>ヒント</b>
          <span>{problem.hint}</span>
        </div>
      )}
      <div className="essay-view-row">
        <b>模範解答と解説</b>
        <div>
          <Markdown source={problem.explanation} />
        </div>
      </div>
    </div>
  )
}
