"""리포트 스냅샷을 GitHub에 저장하고 불러온다."""
import json
import base64
import requests
import os
import time
from datetime import datetime, timedelta, timezone

import streamlit as st

KST = timezone(timedelta(hours=9))

def _now_kst() -> datetime:
    return datetime.now(KST)

_GITHUB_REPO = "MasterPark1/paperbox-insights"
_GITHUB_BRANCH = "main"
_HISTORY_DIR = "report_history"


def _github_token() -> str:
    try:
        for k in ("GITHUB_TOKEN", "github_token"):
            v = st.secrets.get(k)
            if v:
                return str(v)
    except Exception:
        pass
    return os.environ.get("GITHUB_TOKEN", "")


def _headers() -> dict:
    return {
        "Authorization": f"token {_github_token()}",
        "Accept": "application/vnd.github.v3+json",
    }


# ---------------------------------------------------------------------------
# 저장
# ---------------------------------------------------------------------------

def _slim_data(data: dict) -> dict:
    """세션 data에서 저장할 항목만 추려 반환한다."""
    slim: dict = {}

    slim["financials"] = data.get("financials", {})
    slim["ottogi_ramen_detail"] = data.get("ottogi_ramen_detail")
    slim["insights"] = data.get("insights", {})
    slim["financial_comment"] = data.get("financial_comment", "")
    slim["news_analysis"] = data.get("news_analysis", {})
    slim["disclosure_analysis"] = data.get("disclosure_analysis", {})

    # 뉴스: 제목·링크·날짜만 보관 (description 제외해 용량 절감)
    news_slim = {}
    for company, items in (data.get("news") or {}).items():
        news_slim[company] = [
            {"title": n.get("title", ""), "link": n.get("link", ""),
             "pubDate": n.get("pubDate", "")}
            for n in (items or [])
        ]
    slim["news"] = news_slim

    # 공시: 제목·날짜·corp_code만 보관
    disc_slim = {}
    for company, items in (data.get("disclosures") or {}).items():
        disc_slim[company] = [
            {"report_nm": d.get("report_nm", ""), "rcept_dt": d.get("rcept_dt", ""),
             "rcept_no": d.get("rcept_no", ""), "corp_name": d.get("corp_name", "")}
            for d in (items or [])
        ]
    slim["disclosures"] = disc_slim

    return slim


def save_snapshot(data: dict, label: str = "") -> tuple[bool, str]:
    """리포트 데이터를 GitHub report_history/ 에 JSON으로 저장한다.

    Returns:
        (success, message)
    """
    token = _github_token()
    if not token:
        return False, "GitHub 토큰이 없어 저장하지 못했습니다."

    ts = _now_kst().strftime("%Y%m%d_%H%M%S")
    filename = f"{ts}.json"
    path = f"{_HISTORY_DIR}/{filename}"

    snapshot = {
        "saved_at": _now_kst().isoformat(timespec="seconds"),
        "label": label or ts,
        "data": _slim_data(data),
    }

    content_b64 = base64.b64encode(
        json.dumps(snapshot, ensure_ascii=False, indent=2).encode("utf-8")
    ).decode("utf-8")

    url = f"https://api.github.com/repos/{_GITHUB_REPO}/contents/{path}"
    payload = {
        "message": f"리포트 스냅샷 저장: {ts}",
        "content": content_b64,
        "branch": _GITHUB_BRANCH,
    }
    r = requests.put(url, headers=_headers(), json=payload, timeout=20)
    if r.status_code in (200, 201):
        return True, filename
    return False, f"GitHub 저장 실패 ({r.status_code}): {r.text[:200]}"


# ---------------------------------------------------------------------------
# 목록
# ---------------------------------------------------------------------------

def list_snapshots() -> tuple[list[dict], str]:
    """report_history/ 디렉토리의 파일 목록을 최신순으로 반환한다.

    Returns:
        (files, error_message) — 성공 시 error_message는 ""
    """
    token = _github_token()
    if not token:
        return [], "GitHub 토큰이 설정되지 않았습니다. Streamlit Secrets에 GITHUB_TOKEN을 추가하세요."

    try:
        # 1단계: 최신 커밋 SHA 조회 (캐시 우회)
        ref_url = f"https://api.github.com/repos/{_GITHUB_REPO}/git/refs/heads/{_GITHUB_BRANCH}"
        ref_r = requests.get(ref_url, headers=_headers(), timeout=15)
        if ref_r.status_code == 401:
            return [], "GitHub 토큰 인증 실패. 토큰을 확인하세요."
        if ref_r.status_code != 200:
            return [], f"GitHub API 오류 ({ref_r.status_code})"
        commit_sha = ref_r.json()["object"]["sha"]

        # 2단계: Git Trees API로 파일 목록 조회 (캐시 영향 없음)
        tree_url = f"https://api.github.com/repos/{_GITHUB_REPO}/git/trees/{commit_sha}"
        tree_r = requests.get(tree_url, headers=_headers(),
                              params={"recursive": "1"}, timeout=15)
        if tree_r.status_code != 200:
            return [], f"트리 조회 실패 ({tree_r.status_code})"
    except Exception as e:
        return [], f"네트워크 오류: {e}"

    files = []
    for item in tree_r.json().get("tree", []):
        path = item.get("path", "")
        if not path.startswith(_HISTORY_DIR + "/") or not path.endswith(".json"):
            continue
        name = path.split("/")[-1]
        try:
            dt = datetime.strptime(name.replace(".json", ""), "%Y%m%d_%H%M%S")
            display = dt.strftime("%Y-%m-%d %H:%M:%S")
        except ValueError:
            display = name
        files.append({
            "filename": name,
            "path": path,
            "sha": item.get("sha", ""),
            "display": display,
        })

    files.sort(key=lambda x: x["filename"], reverse=True)
    return files, ""


# ---------------------------------------------------------------------------
# 불러오기
# ---------------------------------------------------------------------------

def load_snapshot(github_path: str) -> dict | None:
    """GitHub 경로에서 스냅샷 JSON을 읽어 data 딕셔너리를 반환한다."""
    token = _github_token()
    if not token:
        return None

    url = f"https://api.github.com/repos/{_GITHUB_REPO}/contents/{github_path}"
    r = requests.get(url, headers=_headers(),
                     params={"ref": _GITHUB_BRANCH}, timeout=20)
    if r.status_code != 200:
        return None

    try:
        raw = base64.b64decode(r.json()["content"]).decode("utf-8")
        snapshot = json.loads(raw)
        return snapshot  # {"saved_at": .., "label": .., "data": {..}}
    except Exception:
        return None


def delete_all_snapshots() -> tuple[int, int]:
    """report_history/ 의 모든 스냅샷을 삭제한다.

    Returns:
        (성공 건수, 실패 건수)
    """
    snapshots, _ = list_snapshots()
    success, failed = 0, 0
    for snap in snapshots:
        ok, _ = delete_snapshot(snap["path"], snap["sha"])
        if ok:
            success += 1
        else:
            failed += 1
    return success, failed


def delete_snapshot(github_path: str, sha: str) -> tuple[bool, str]:
    """GitHub에서 스냅샷 파일을 삭제한다."""
    token = _github_token()
    if not token:
        return False, "GitHub 토큰이 없습니다."

    url = f"https://api.github.com/repos/{_GITHUB_REPO}/contents/{github_path}"
    payload = {
        "message": f"리포트 스냅샷 삭제: {github_path}",
        "sha": sha,
        "branch": _GITHUB_BRANCH,
    }
    r = requests.delete(url, headers=_headers(), json=payload, timeout=15)
    if r.status_code == 200:
        return True, "삭제되었습니다."
    return False, f"삭제 실패 ({r.status_code})"
