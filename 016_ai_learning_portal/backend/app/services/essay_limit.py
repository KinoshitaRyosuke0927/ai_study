"""自由記述の1日あたりの提出回数を数えるモジュール。

「1日」は日本時間の0時で区切る。提出日時(submissions.created_at)は DB の現在時刻で記録されるため、
DB の時計(Azure の MySQL は UTC、ローカルは日本時間のこともある)に合わせて日の境目を求める。
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config.settings import get_settings
from app.models import Submission, User

JST = timezone(timedelta(hours=9))


def _db_now(session: Session) -> datetime:
    """
    DB の現在時刻を返す(タイムゾーンなし)

    Args
    -----------------
    - session: Session,                 DB セッション

    Returns
    -----------------
    - now: datetime,                    DB の現在時刻

    """
    # DB に現在時刻を問い合わせる(SQLite では文字列で返るため読み替える)
    value = session.scalar(select(func.now()))
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    return value.replace(tzinfo=None)


def today_start_in_db_clock(session: Session) -> datetime:
    """
    日本時間の今日の0時を、DB の時計の時刻で返す

    Args
    -----------------
    - session: Session,                 DB セッション

    Returns
    -----------------
    - start: datetime,                  日本時間の今日0時に当たる、DB の時計の時刻

    """
    # DB の時計と UTC のずれ(15分単位に丸める)を求める
    utc_now = datetime.now(timezone.utc)
    offset_minutes = round((_db_now(session) - utc_now.replace(tzinfo=None)).total_seconds() / 60 / 15) * 15
    # 日本時間の今日0時を UTC に直し、DB の時計のずれを足す
    jst_midnight = utc_now.astimezone(JST).replace(hour=0, minute=0, second=0, microsecond=0)
    utc_midnight = jst_midnight.astimezone(timezone.utc).replace(tzinfo=None)
    return utc_midnight + timedelta(minutes=offset_minutes)


def count_today(session: Session, user: User, problem_id: int) -> int:
    """
    同じ人・同じ問題の、日本時間の今日の提出件数を返す

    Args
    -----------------
    - session: Session,                 DB セッション
    - user: User,                       受講者
    - problem_id: int,                  問題 ID

    Returns
    -----------------
    - count: int,                       今日の提出件数

    """
    # 今日0時以降の提出を数える(AI の採点に失敗した提出は記録していないため含まれない)
    start = today_start_in_db_clock(session)
    return session.scalar(
        select(func.count())
        .select_from(Submission)
        .where(Submission.user_id == user.id, Submission.problem_id == problem_id, Submission.created_at >= start)
    ) or 0


def remaining_today(session: Session, user: User, problem_id: int) -> int | None:
    """
    今日あと何回提出できるかを返す(管理者は上限なしのため None)

    Args
    -----------------
    - session: Session,                 DB セッション
    - user: User,                       受講者
    - problem_id: int,                  問題 ID

    Returns
    -----------------
    - remaining: int | None,            残り回数(管理者は None)

    """
    # 管理者は上限なし
    if user.is_admin:
        return None
    # 上限から今日の提出件数を引く
    return max(0, get_settings().essay_daily_limit - count_today(session, user, problem_id))
