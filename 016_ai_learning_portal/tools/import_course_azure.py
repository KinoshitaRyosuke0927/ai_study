"""ローカルで作成・確認した講座フォルダを、Azure 上の本番環境に取り込むスクリプト。

ローカルの DB に取り込む `python -m app.cli import-course` と同じ取り込み処理を、接続先を本番に向けて実行する。
取り込むのは指定した講座だけで、ほかの講座や受講記録には触れない。

    # 016_ai_learning_portal/ で実行する(az login 済みであること)
    backend/.venv/Scripts/python.exe tools/import_course_azure.py content/<講座> --dry-run   # 本番で確認だけ(保存しない)
    backend/.venv/Scripts/python.exe tools/import_course_azure.py content/<講座>             # 本番に下書きとして取り込む

処理の流れ:
    1. 講座フォルダを確認し、取り込み内容を表示して確認を求める
    2. 本番の DB が停止中なら起動する
    3. DB のファイアウォールに、この PC のグローバル IP を一時的に追加する
    4. 本番の DB と Blob Storage(講座の画像)に向けて講座を取り込む
    5. 追加した IP を削除する(途中で失敗しても必ず削除する)

DB 停止ジョブ(60 分使われていなければ停止)に作業中の DB を止められないよう、取り込みの前に最終アクセス日時を記録する。

接続情報は infra/.env.azure(MYSQL_SERVER / MYSQL_APP_USER / MYSQL_APP_PASSWORD)と、
az コマンドで取得するストレージアカウントの接続文字列を使う(どちらも画面には表示しない)。
手順は docs/azure_deploy.md の「講座の追加(本番環境)」を参照。
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

# 016_ai_learning_portal/(このスクリプトの1つ上)と backend/
ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
# 本番環境の既定値(docs/azure_deploy.md の構成)
DEFAULT_RESOURCE_GROUP = "test20251008"
DEFAULT_STORAGE_ACCOUNT = "stailearningportal"
DEFAULT_IMAGE_CONTAINER = "course-images"
# DB の起動を待つ上限(秒)
DB_START_TIMEOUT = 900


def read_env_file(path: Path) -> dict[str, str]:
    """
    KEY=VALUE 形式のファイルを読み込む

    Args
    -----------------
    - path: Path,                       ファイルのパス

    Returns
    -----------------
    - values: dict[str, str],           キーと値

    """
    # 空行とコメント行を除いて、最初の = で分ける
    values: dict[str, str] = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip()
    return values


def az(*args: str) -> str:
    """
    az コマンドを実行して標準出力を返す(失敗したら終了する)

    Args
    -----------------
    - *args: str,                       az に渡す引数

    Returns
    -----------------
    - output: str,                      標準出力(前後の空白を除く)

    """
    # Windows では az.cmd を探して実行する
    exe = shutil.which("az")
    if exe is None:
        sys.exit("az コマンドが見つかりません。Azure CLI をインストールして az login してください。")
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    result = subprocess.run([exe, *args], capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    if result.returncode != 0:
        sys.exit(f"az {' '.join(args[:3])} … に失敗しました:\n{result.stderr.strip()}")
    return result.stdout.strip()


def my_global_ip() -> str:
    """
    この PC のグローバル IP を取得する

    Returns
    -----------------
    - ip: str,                          グローバル IP アドレス

    """
    # IP を返すだけの外部サービスに問い合わせる
    with urllib.request.urlopen("https://api.ipify.org", timeout=15) as res:
        return res.read().decode().strip()


def ensure_db_ready(rg: str, server: str) -> None:
    """
    本番の DB が起動していなければ起動し、使える状態になるまで待つ

    Args
    -----------------
    - rg: str,                          リソースグループ
    - server: str,                      MySQL サーバー名

    """
    # 現在の状態を確認
    state = az("mysql", "flexible-server", "show", "-g", rg, "-n", server, "--query", "state", "-o", "tsv")
    print(f"  DB の状態: {state}")
    if state == "Ready":
        return
    # 停止中なら起動を要求する(停止処理中・起動処理中は待つだけ)
    if state == "Stopped":
        print("  DB を起動します(数分かかります)…")
        az("mysql", "flexible-server", "start", "-g", rg, "-n", server, "-o", "none")
    # Ready になるまで待つ
    deadline = time.time() + DB_START_TIMEOUT
    while time.time() < deadline:
        state = az("mysql", "flexible-server", "show", "-g", rg, "-n", server, "--query", "state", "-o", "tsv")
        if state == "Ready":
            print("  DB が起動しました")
            return
        if state == "Stopped":
            az("mysql", "flexible-server", "start", "-g", rg, "-n", server, "-o", "none")
        time.sleep(20)
    sys.exit(f"DB が起動しませんでした(状態: {state})")


class _DryRunImageStore:
    """確認だけのときに使う画像の保存先(何も保存しない)。"""

    def put(self, key: str, data: bytes) -> None:
        """画像を保存したことにする"""

    def get(self, key: str) -> bytes | None:
        """画像は無いものとする"""
        return None

    def delete(self, key: str) -> None:
        """何もしない"""

    def delete_prefix(self, prefix: str) -> None:
        """何もしない"""


def import_to_production(course_dir: Path, author_login: str, replace: bool, keep_status: bool, dry_run: bool) -> None:
    """
    本番の DB・Blob Storage に向けて講座を取り込む(環境変数は呼び出し前に設定しておく)

    Args
    -----------------
    - course_dir: Path,                 講座フォルダ
    - author_login: str,                作成者として記録するユーザのログイン名
    - replace: bool,                    同じ識別名の講座を置き換えるか
    - keep_status: bool,                course.json の status のまま取り込むか(False なら下書き)
    - dry_run: bool,                    確認だけ(最後に取り消して何も保存しない)

    """
    # 環境変数を設定してから読み込む(設定は最初の読み込み時に確定するため)
    sys.path.insert(0, str(BACKEND))
    from sqlalchemy import select

    from app.common.constants import CourseStatus
    from app.infra.db import new_session
    from app.infra.image_store import set_image_store
    from app.models import Course, User
    from app.services.activity_service import record_activity
    from app.services.notebook_import import NotebookFormatError, import_course

    # 最終アクセス日時を記録する(DB 停止ジョブが「使われていない」と判断して、作業中に DB を止めないようにする)
    record_activity()
    # 確認だけのときは、画像を Blob Storage に送らない
    if dry_run:
        set_image_store(_DryRunImageStore())
    with new_session() as session:
        # 作成者を本番のユーザから探す
        author = session.scalar(select(User).where(User.login_name == author_login))
        if author is None:
            sys.exit(f"本番にユーザ '{author_login}' がいません(--author で本番に存在するログイン名を指定してください)")
        # 取り込む(書き方の誤り・前提講座の不足などがあれば何も登録しない)
        try:
            course = import_course(
                session,
                course_dir,
                author=author,
                replace=replace,
                force_status=None if keep_status else CourseStatus.DRAFT,
            )
        except NotebookFormatError as e:
            session.rollback()
            sys.exit(f"取り込みに失敗しました: {e}")
        summary = f"{course.title}({course.slug} / 単元 {len(course.units)} / {course.status})"
        # 確認だけなら取り消し、そうでなければ確定する
        if dry_run:
            session.rollback()
            print(f"  確認できました(保存はしていません): {summary}")
            return
        session.commit()
        print(f"  取り込みました: {summary}")
        # 本番の講座数を表示(取り込み結果の確認用)
        total = len(session.scalars(select(Course.id)).all())
        print(f"  本番の講座数: {total}")


def main() -> None:
    """
    コマンド引数を解釈して、本番環境への講座の取り込みを行う
    """
    parser = argparse.ArgumentParser(description="講座フォルダを Azure 上の本番環境に取り込む")
    parser.add_argument("course_dir", help="講座フォルダ(例: content/titanic-eda)")
    parser.add_argument("--author", default="admin", help="作成者として記録する本番のユーザ(既定: admin)")
    parser.add_argument("--dry-run", action="store_true", help="本番で取り込めるか確認だけする(保存しない・画像も送らない)")
    parser.add_argument("--replace", action="store_true", help="同じ識別名の講座を置き換える(その講座の受講記録も削除される)")
    parser.add_argument("--keep-status", action="store_true", help="course.json の status のまま取り込む(既定は下書き)")
    parser.add_argument("--yes", action="store_true", help="確認の入力を省略する")
    parser.add_argument("--resource-group", default=DEFAULT_RESOURCE_GROUP)
    parser.add_argument("--storage-account", default=DEFAULT_STORAGE_ACCOUNT)
    args = parser.parse_args()

    # 1. 講座フォルダと接続情報を確認する
    course_dir = Path(args.course_dir).resolve()
    meta_path = course_dir / "course.json"
    if not meta_path.is_file():
        sys.exit(f"{course_dir} に course.json がありません")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    env_path = ROOT / "infra" / ".env.azure"
    if not env_path.is_file():
        sys.exit(f"{env_path} がありません(本番の DB の接続情報)")
    azure_env = read_env_file(env_path)
    server = azure_env.get("MYSQL_SERVER", "").removesuffix(".mysql.database.azure.com")
    if not (server and azure_env.get("MYSQL_APP_USER") and azure_env.get("MYSQL_APP_PASSWORD")):
        sys.exit("infra/.env.azure に MYSQL_SERVER / MYSQL_APP_USER / MYSQL_APP_PASSWORD を設定してください")
    account = az("account", "show", "--query", "user.name", "-o", "tsv")

    # 取り込む内容を表示して確認する
    status = meta.get("status", "draft") if args.keep_status else "draft"
    print("本番環境(Azure)に講座を取り込みます")
    print(f"  講座       : {meta.get('title')}({meta.get('slug')})")
    print(f"  単元       : {len(meta.get('units', []))} / 前提講座: {', '.join(meta.get('prerequisites', [])) or 'なし'}")
    print(f"  公開状態   : {status}")
    print(f"  作成者     : {args.author}")
    print(f"  接続先     : {server}(リソースグループ {args.resource_group}) / 画像: {args.storage_account}")
    print(f"  Azure      : {account}")
    print(f"  モード     : {'確認だけ(保存しない)' if args.dry_run else '取り込む'}")
    if args.replace:
        print("  ※ --replace: 同じ識別名の講座が本番にあれば削除して作り直します。その講座の受講記録もすべて削除されます。")
    if not args.yes:
        if input("続けますか? (y/N) ").strip().lower() != "y":
            sys.exit("中止しました")
        if args.replace and not args.dry_run:
            if input(f"本番の講座 '{meta.get('slug')}' と受講記録を置き換えます。よろしいですか? (y/N) ").strip().lower() != "y":
                sys.exit("中止しました")

    # 2. 本番の DB を起動する
    print("DB を確認しています")
    ensure_db_ready(args.resource_group, server)

    # 本番に向けた接続設定(backend/.env より環境変数が優先される)
    import certifi

    os.environ.update(
        {
            "MYSQL_HOST": f"{server}.mysql.database.azure.com",
            "MYSQL_PORT": "3306",
            "MYSQL_USER": azure_env["MYSQL_APP_USER"],
            "MYSQL_PASSWORD": azure_env["MYSQL_APP_PASSWORD"],
            "MYSQL_DATABASE": azure_env.get("MYSQL_DATABASE", "ai_learning_portal"),
            "MYSQL_SSL_CA": certifi.where(),
            "IMAGE_STORE": "azure_blob",
            "AZURE_STORAGE_CONTAINER": DEFAULT_IMAGE_CONTAINER,
            "AZURE_STORAGE_CONNECTION_STRING": az(
                "storage", "account", "show-connection-string",
                "-g", args.resource_group, "-n", args.storage_account, "--query", "connectionString", "-o", "tsv",
            ),
            # このスクリプトから DB を起動・停止しない(2 で起動済み)
            "DB_AUTOSTART_ENABLED": "false",
        }
    )

    # 3. この PC の IP をファイアウォールに一時的に追加する
    ip = my_global_ip()
    rule = f"tmp-course-import-{datetime.now():%Y%m%d%H%M%S}"
    print(f"ファイアウォールに {ip} を一時的に追加します({rule})")
    az(
        "mysql", "flexible-server", "firewall-rule", "create", "-g", args.resource_group, "-n", server,
        "--rule-name", rule, "--start-ip-address", ip, "--end-ip-address", ip, "-o", "none",
    )
    try:
        # ファイアウォールの設定中に DB 停止ジョブが DB を止めていないか、もう一度確認する
        ensure_db_ready(args.resource_group, server)
        # 4. 本番に向けて取り込む
        print("講座を取り込んでいます")
        import_to_production(course_dir, args.author, args.replace, args.keep_status, args.dry_run)
    finally:
        # 5. 追加した IP を必ず削除する
        print(f"ファイアウォールから {ip} を削除します")
        az(
            "mysql", "flexible-server", "firewall-rule", "delete", "-g", args.resource_group, "-n", server,
            "--rule-name", rule, "--yes", "-o", "none",
        )

    # 次の作業を案内する
    if not args.dry_run:
        print("完了しました。本番の画面(管理 › 講座管理)で内容を確認し、公開前チェックから公開してください。")
        print("DB は 60 分使われなければ自動で停止します。")


if __name__ == "__main__":
    main()
