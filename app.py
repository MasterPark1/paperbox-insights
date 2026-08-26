"""
PaperBox Insights — 주간 거래처 분석 웹앱
종이용기 공급사(당사) 관점에서 오뚜기라면·삼양라면·농심·팔도를 매주 분석하고 리포트를 생성한다.
"""
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta, timezone
import json
import os

from modules import news, dart, analyzer, report, mailer, config, history
from modules.news import COMPANIES
import scheduler

# ── 페이지 설정 ────────────────────────────────────────────────
st.set_page_config(
    page_title="PaperBox Insights",
    page_icon="📦",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── 커스텀 CSS (Precision Analytical System 디자인) ─────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600&family=Hanken+Grotesk:wght@600;700;800&family=JetBrains+Mono:wght@500&display=swap');

:root {
  --primary: #002271;
  --primary-c: #203a89;
  --secondary: #006e1d;
  --bg: #f4f7f9;
  --border: #E5E5E5;
  --text: #212529;
  --muted: #666666;
  --success: #28A745;
  --danger: #DC3545;
  --warning: #FFC107;
}

html, body, [class*="css"] { font-family: 'Inter', sans-serif !important; }

/* 사이드바 */
[data-testid="stSidebar"] {
  background: var(--primary) !important;
}
[data-testid="stSidebar"] * { color: rgba(255,255,255,0.85) !important; }
[data-testid="stSidebar"] .stRadio > label { font-family: 'Inter', sans-serif !important; font-size: 15px !important; }
[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label p { font-size: 15px !important; font-weight: 500 !important; }
[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label { padding: 6px 4px !important; }
[data-testid="stSidebar"] hr { border-color: rgba(255,255,255,0.15) !important; }

/* 사이드바 selectbox 전체 영역 — 연한 녹색 배경 */
[data-testid="stSidebar"] .stSelectbox,
[data-testid="stSidebar"] .stSelectbox > div,
[data-testid="stSidebar"] .stSelectbox > div > div,
[data-testid="stSidebar"] [data-baseweb="select"],
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="select"] > div > div,
[data-testid="stSidebar"] [data-baseweb="select"] input {
  background-color: #c8e6c9 !important;
  border-color: #81c784 !important;
  color: #1b2e1c !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] span,
[data-testid="stSidebar"] [data-baseweb="select"] * {
  color: #1b2e1c !important;
}
/* 드롭다운 팝업 */
[data-baseweb="popover"] [data-baseweb="menu"] {
  background: #fff !important;
}
[data-baseweb="popover"] [data-baseweb="menu"] li,
[data-baseweb="popover"] [data-baseweb="menu"] li * {
  color: #212529 !important;
}
[data-baseweb="popover"] [data-baseweb="menu"] li:hover {
  background: #e8f5e9 !important;
}

/* 사이드바 버튼 글자색 — 진한 청색 */
[data-testid="stSidebar"] .stButton button,
[data-testid="stSidebar"] .stButton button * {
  color: #002271 !important;
}
/* 사이드바 버튼 hover/active/focus 배경 — 연한 청색 */
[data-testid="stSidebar"] .stButton button:hover,
[data-testid="stSidebar"] .stButton button:active,
[data-testid="stSidebar"] .stButton button:focus {
  background-color: #b3c6f0 !important;
  border-color: #7a9fe0 !important;
  color: #002271 !important;
}

/* 헤더 */
h1, h2, h3 { font-family: 'Hanken Grotesk', sans-serif !important; color: var(--primary) !important; }

/* 카드 */
.card {
  background: #fff;
  border: 1px solid var(--border);
  border-radius: 8px;
  padding: 20px 22px;
  margin-bottom: 16px;
}
.card-title {
  font-family: 'Hanken Grotesk', sans-serif;
  font-size: 15px;
  font-weight: 700;
  color: var(--primary);
  margin-bottom: 14px;
}

/* 뱃지 */
.badge {
  display: inline-block;
  padding: 2px 9px;
  border-radius: 8px;
  font-size: 11.5px;
  font-weight: 600;
}
.badge-pos  { background: #d4edda; color: #155724; }
.badge-neg  { background: #f8d7da; color: #721c24; }
.badge-neu  { background: #e2e3e5; color: #383d41; }
.badge-high { background: #f8d7da; color: #721c24; }
.badge-mid  { background: #fff3cd; color: #856404; }
.badge-low  { background: #d4edda; color: #155724; }
.badge-A    { background: rgba(0,34,113,0.12); color: #002271; }
.badge-B    { background: rgba(0,110,29,0.12);  color: #006e1d; }
.badge-C    { background: #e2e3e5; color: #383d41; }
.badge-auto { background: rgba(0,34,113,0.1); color: var(--primary); }
.badge-manual{ background: rgba(0,110,29,0.1); color: var(--secondary); }
.badge-ok   { background: #d4edda; color: #155724; }
.badge-fail { background: #f8d7da; color: #721c24; }

/* 숫자 */
.mono { font-family: 'JetBrains Mono', monospace !important; font-size: 13px; }
.up   { color: var(--success); font-weight: 600; }
.down { color: var(--danger);  font-weight: 600; }

/* 섹션 구분선 */
.section-header {
  font-family: 'Hanken Grotesk', sans-serif;
  font-size: 13px;
  font-weight: 700;
  color: var(--muted);
  text-transform: uppercase;
  letter-spacing: 0.06em;
  padding: 6px 0 4px;
  border-bottom: 1px solid var(--border);
  margin: 16px 0 10px;
}

/* 인사이트 블록 */
.insight-block { background: #f8f9fb; border-left: 3px solid var(--primary-c); border-radius: 0 6px 6px 0; padding: 12px 14px; margin-bottom: 10px; }
.insight-risk  { border-left-color: var(--danger); }
.insight-opp   { border-left-color: var(--secondary); }
.insight-strat { border-left-color: var(--primary-c); }

/* 진행 단계 */
.step-row { display: flex; align-items: center; gap: 10px; padding: 7px 0; font-size: 13px; }
.step-done   { width:22px;height:22px;border-radius:50%;background:var(--success);color:#fff;display:flex;align-items:center;justify-content:center;font-size:13px;flex-shrink:0; }
.step-active { width:22px;height:22px;border-radius:50%;background:var(--primary-c);color:#fff;display:flex;align-items:center;justify-content:center;font-size:13px;flex-shrink:0; }
.step-pend   { width:22px;height:22px;border-radius:50%;background:var(--border);color:var(--muted);display:flex;align-items:center;justify-content:center;font-size:13px;flex-shrink:0; }
</style>
""", unsafe_allow_html=True)

# ── 스케줄러 초기화 (앱 시작 시 1회) ──────────────────────────
secrets = config.get_secrets()
scheduler.init_scheduler(
    hour=secrets.get("schedule_hour", 8),
    minute=secrets.get("schedule_minute", 0),
)

# ── 사이드바 ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="padding:8px 4px 16px">
      <div style="font-family:'Hanken Grotesk',sans-serif;font-size:18px;font-weight:800;color:#fff">📦 PaperBox</div>
      <div style="font-size:12px;color:rgba(255,255,255,0.55);margin-top:2px">Supply Chain Portal</div>
    </div>
    """, unsafe_allow_html=True)
    st.divider()

    page = st.radio(
        "메뉴",
        ["📊 리포트 생성", "📋 리포트 조회", "⏱ 실행 이력", "⚙️ 설정"],
        label_visibility="collapsed",
    )

    # ── 이전 분석결과 불러오기 (리포트 생성 메뉴에서만 표시) ──
    if page == "📊 리포트 생성":
        st.divider()
        st.markdown('<div style="font-size:15px;font-weight:600;color:rgba(255,255,255,0.85);margin-bottom:6px">📂 이전 분석결과 불러오기</div>', unsafe_allow_html=True)

        if "snapshots_loaded" not in st.session_state:
            st.session_state.snapshots_loaded = False
        if "snapshot_list" not in st.session_state:
            st.session_state.snapshot_list = []

        if st.button("목록 새로고침", use_container_width=True, key="btn_refresh_snapshots"):
            with st.spinner("목록 로딩 중..."):
                snaps, err = history.list_snapshots()
                st.session_state.snapshot_list = snaps
                st.session_state.snapshot_list_err = err
            st.session_state.snapshots_loaded = True

        if st.session_state.snapshots_loaded:
            snaps = st.session_state.snapshot_list
            err = st.session_state.get("snapshot_list_err", "")
            if err:
                st.caption(f"⚠️ {err}")
            elif not snaps:
                st.caption("저장된 분석결과가 없습니다.")
            else:
                options = {s["display"]: s for s in snaps}
                chosen_label = st.selectbox(
                    "날짜 선택",
                    list(options.keys()),
                    label_visibility="collapsed",
                    key="sel_snapshot",
                )
                col_load, col_del = st.columns(2)
                with col_load:
                    if st.button("불러오기", use_container_width=True, key="btn_load_snap"):
                        snap_info = options[chosen_label]
                        with st.spinner("로딩 중..."):
                            snap = history.load_snapshot(snap_info["path"])
                        if snap:
                            loaded_data = snap["data"]
                            st.session_state.report_data = loaded_data
                            # 불러온 데이터로 HTML 리포트도 즉시 생성 (메일 발송 가능하게)
                            try:
                                html_str, file_path = report.generate_report(loaded_data)
                                st.session_state.report_html = html_str
                                st.session_state.report_path = file_path
                            except Exception:
                                st.session_state.report_html = None
                                st.session_state.report_path = None
                            try:
                                _dt = datetime.strptime(snap_info["display"], "%Y-%m-%d %H:%M:%S")
                                st.session_state.report_generated_at = _dt.strftime("%y.%m.%d %H:%M")
                            except Exception:
                                st.session_state.report_generated_at = snap_info.get("display", "")
                            st.success(f"✅ {chosen_label} 불러옴")
                            st.rerun()
                        else:
                            st.error("불러오기 실패")
                with col_del:
                    if st.button("삭제", use_container_width=True, key="btn_del_snap"):
                        snap_info = options[chosen_label]
                        ok, msg = history.delete_snapshot(snap_info["path"], snap_info["sha"])
                        if ok:
                            st.session_state.snapshot_list = [
                                s for s in snaps if s["filename"] != snap_info["filename"]
                            ]
                            st.success("삭제 완료")
                            st.rerun()
                        else:
                            st.error(msg)

                if "confirm_delete_all" not in st.session_state:
                    st.session_state.confirm_delete_all = False

                if not st.session_state.confirm_delete_all:
                    if st.button("🗑 전체 삭제", use_container_width=True, key="btn_del_all"):
                        st.session_state.confirm_delete_all = True
                        st.rerun()
                else:
                    st.warning(f"⚠️ 저장된 리포트 {len(snaps)}개를 모두 삭제합니다.")
                    c1, c2 = st.columns(2)
                    with c1:
                        if st.button("확인", use_container_width=True, key="btn_del_all_confirm"):
                            with st.spinner("삭제 중..."):
                                ok_cnt, fail_cnt = history.delete_all_snapshots()
                            st.session_state.snapshot_list = []
                            st.session_state.snapshots_loaded = False
                            st.session_state.confirm_delete_all = False
                            st.success(f"✅ {ok_cnt}개 삭제 완료" + (f" ({fail_cnt}개 실패)" if fail_cnt else ""))
                            st.rerun()
                    with c2:
                        if st.button("취소", use_container_width=True, key="btn_del_all_cancel"):
                            st.session_state.confirm_delete_all = False
                            st.rerun()

    st.divider()
    next_run = scheduler.get_next_run()
    st.markdown(f"""
    <div style="font-size:11px;color:rgba(255,255,255,0.5);padding:4px 0">
      🗓 다음 자동 실행<br>
      <span style="color:rgba(255,255,255,0.8);font-size:12px">{next_run}</span>
    </div>
    """, unsafe_allow_html=True)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 탭 1: 리포트 생성
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
if page == "📊 리포트 생성":
    st.markdown("## 📊 주간 거래처 분석 리포트 생성")
    st.caption(f"분석 대상: **오뚜기라면 · 삼양라면 · 농심 · 팔도**")

    col_ctrl, col_prev = st.columns([4, 6], gap="large")

    with col_ctrl:
        # 분석 설정
        st.markdown('<div class="card-title">분석 설정</div>', unsafe_allow_html=True)
        days = st.selectbox(
            "조회 기간",
            options=[7, 14, 30],
            format_func=lambda d: f"최근 {d}일 ({(datetime.now()-timedelta(days=d)).strftime('%m.%d')} ~ {datetime.now().strftime('%m.%d')})",
        )

        run_btn = st.button("▶ 리포트 생성 시작", type="primary", use_container_width=True)

        st.markdown("---")
        st.markdown('<div class="card-title">생성 진행도</div>', unsafe_allow_html=True)

        if "report_data" not in st.session_state:
            st.session_state.report_data = None
        if "gen_step" not in st.session_state:
            st.session_state.gen_step = 0

        # 진행 단계 표시
        STEPS = [
            "네이버 뉴스 수집 (4개사)",
            "DART 공시·재무 수집",
            "OpenAI 분석 및 요약",
            "통합 리포트 생성",
        ]

        progress_bar = st.progress(st.session_state.gen_step / len(STEPS))
        step_placeholders = [st.empty() for _ in STEPS]

        def render_steps(current_step: int) -> None:
            for i, s in enumerate(STEPS):
                if i < current_step:
                    icon, style = "✅", "color:#155724"
                elif i == current_step:
                    icon, style = "⟳", "color:#002271;font-weight:600"
                else:
                    icon, style = "○", "color:#aaa"
                step_placeholders[i].markdown(
                    f'<div class="step-row"><span>{icon}</span><span style="{style}">{s}</span></div>',
                    unsafe_allow_html=True,
                )

        render_steps(st.session_state.gen_step)

    # 리포트 생성 실행
    if run_btn:
        secrets = config.get_secrets()
        data = {}

        with col_ctrl:
            # Step 1: 뉴스
            st.session_state.gen_step = 0
            render_steps(0)
            progress_bar.progress(0.1)
            with st.spinner("뉴스 수집 중..."):
                data["news"] = news.fetch_all_news(
                    COMPANIES,
                    secrets.get("naver_client_id", ""),
                    secrets.get("naver_client_secret", ""),
                    days=days,
                )
            st.session_state.gen_step = 1
            render_steps(1)

            # Step 2: DART
            progress_bar.progress(0.35)
            with st.spinner("DART 공시 수집 중..."):
                data["disclosures"] = dart.fetch_all_disclosures(
                    COMPANIES, secrets.get("dart_api_key", ""), days=days
                )
                data["financials"] = dart.fetch_all_financials(
                    COMPANIES, secrets.get("dart_api_key", "")
                )
                # 오뚜기 본사 재무와 동일한 bsns_year/reprt_code로 오뚜기라면 XML 조회
                ottogi_fin = data["financials"].get("오뚜기")
                ottogi_bsns_year = ottogi_fin.get("bsns_year") if ottogi_fin else None
                ottogi_reprt_code = ottogi_fin.get("reprt_code") if ottogi_fin else None
                data["ottogi_ramen_detail"] = dart.fetch_ottogi_ramen_detail(
                    secrets.get("dart_api_key", ""),
                    bsns_year=ottogi_bsns_year,
                    reprt_code=ottogi_reprt_code,
                )
                detail_fin = data["ottogi_ramen_detail"]
                data["ottogi_ramen"] = detail_fin.get("financials") if detail_fin else None
            st.session_state.gen_step = 2
            render_steps(2)

            # Step 3: AI 분석
            progress_bar.progress(0.6)
            oai_key = secrets.get("openai_api_key", "")
            data["news_analysis"] = {}
            data["disclosure_analysis"] = {}
            data["insights"] = {}

            with st.spinner("OpenAI 분석 중..."):
                for c in COMPANIES:
                    name = c["name"]
                    data["news_analysis"][name] = analyzer.analyze_news(
                        name, data["news"].get(name, []), oai_key
                    )
                    data["disclosure_analysis"][name] = analyzer.analyze_disclosures(
                        name, data["disclosures"].get(name, []), oai_key
                    )
                    ramen_fin = data.get("ottogi_ramen") if name == "오뚜기" else None
                    data["insights"][name] = analyzer.generate_insight(
                        name,
                        data["news_analysis"][name],
                        data["disclosure_analysis"][name],
                        data["financials"].get(name),
                        oai_key,
                        subsidiary_ramen=ramen_fin,
                    )
                data["financial_comment"] = analyzer.analyze_financials(
                    data["financials"], oai_key
                )
            st.session_state.gen_step = 3
            render_steps(3)

            # Step 4: 리포트 생성
            progress_bar.progress(0.9)
            with st.spinner("리포트 생성 중..."):
                html_str, file_path = report.generate_report(data, days=days)
                st.session_state.report_data = data
                st.session_state.report_html = html_str
                st.session_state.report_path = file_path
                _kst = timezone(timedelta(hours=9))
                st.session_state.report_generated_at = datetime.now(_kst).strftime("%y.%m.%d %H:%M")
            st.session_state.gen_step = 4
            render_steps(4)

            progress_bar.progress(1.0)
            st.success(f"✅ 리포트 생성 완료 — {file_path}")

            # 스냅샷 자동 저장
            ok, msg = history.save_snapshot(data)
            if ok:
                st.caption(f"💾 기록 저장됨: {msg}")
            else:
                st.caption(f"⚠️ 기록 저장 실패: {msg}")

            config.append_log({
                "timestamp": datetime.now().isoformat(),
                "type": "manual",
                "status": "success",
                "report_path": file_path,
                "mail_sent": 0,
                "mail_failed": 0,
            })

    # 분석 결과 영역
    with col_prev:
        _gen_at = st.session_state.get("report_generated_at", "")
        _title_suffix = f' <span style="font-size:13px;font-weight:400;color:#666;">( 분석시간: {_gen_at} 기준)</span>' if _gen_at else ""
        st.markdown(f'<div class="card-title">분석 결과{_title_suffix}</div>', unsafe_allow_html=True)

        if st.session_state.report_data:
            data = st.session_state.report_data
            tab_fin, tab_news, tab_disc, tab_ins, tab_ramen = st.tabs(
                ["📈 재무분석", "📰 뉴스", "📋 공시", "💡 인사이트", "🍜 오뚜기라면"]
            )

            # ── 재무분석 탭 ──
            with tab_fin:
                fin_rows = []
                for c in COMPANIES:
                    fd = data["financials"].get(c["name"])
                    if fd:
                        rev_c = fd.get("매출액", {}).get("current") or 0
                        rev_p = fd.get("매출액", {}).get("previous") or 0
                        op_c  = fd.get("영업이익", {}).get("current") or 0
                        op_p  = fd.get("영업이익", {}).get("previous") or 0
                        rev_chg = ((rev_c - rev_p) / abs(rev_p) * 100) if rev_p else 0
                        op_chg  = ((op_c - op_p) / abs(op_p) * 100) if op_p else 0
                        op_margin = (op_c / rev_c * 100) if rev_c else 0
                        fin_rows.append({
                            "거래처": c["name"],
                            "기간": fd.get("period", "-"),
                            "매출액(억원)": f"{rev_c/1e8:.1f}",
                            "매출 증감률(%)": f"{rev_chg:+.1f}",
                            "영업이익(억원)": f"{op_c/1e8:.1f}",
                            "영업이익 증가율(%)": f"{op_chg:+.1f}",
                            "영업이익률(%)": f"{op_margin:.1f}",
                        })

                if fin_rows:
                    df = pd.DataFrame(fin_rows)
                    st.dataframe(df, use_container_width=True, hide_index=True)

                    # 막대 차트 — 매출액·영업이익 절대값
                    companies  = [r["거래처"] for r in fin_rows]
                    rev_vals   = [float(r["매출액(억원)"]) for r in fin_rows]
                    op_vals    = [float(r["영업이익(억원)"]) for r in fin_rows]

                    fig = go.Figure(data=[
                        go.Bar(name="매출액(억원)", x=companies, y=rev_vals,
                               marker_color="#002271", opacity=0.85),
                        go.Bar(name="영업이익(억원)", x=companies, y=op_vals,
                               marker_color="#006e1d", opacity=0.85),
                    ])
                    fig.update_layout(
                        barmode="group", height=300,
                        margin=dict(l=0, r=0, t=30, b=0),
                        plot_bgcolor="#fff", paper_bgcolor="#fff",
                        legend=dict(orientation="h", y=-0.2),
                        font=dict(family="Inter"),
                    )
                    fig.update_xaxes(showgrid=False)
                    fig.update_yaxes(gridcolor="#f0f0f0")
                    st.plotly_chart(fig, use_container_width=True)

                    # 증감률 비교 차트
                    rev_chg_vals = [float(r["매출 증감률(%)"]) for r in fin_rows]
                    op_chg_vals  = [float(r["영업이익 증가율(%)"]) for r in fin_rows]

                    fig2 = go.Figure(data=[
                        go.Bar(name="매출 증감률(%)", x=companies, y=rev_chg_vals,
                               marker_color="#4472C4", opacity=0.85),
                        go.Bar(name="영업이익 증가율(%)", x=companies, y=op_chg_vals,
                               marker_color="#ED7D31", opacity=0.85),
                    ])
                    fig2.update_layout(
                        title="전년동기 대비 증감률 비교",
                        barmode="group", height=300,
                        margin=dict(l=0, r=0, t=40, b=0),
                        plot_bgcolor="#fff", paper_bgcolor="#fff",
                        legend=dict(orientation="h", y=-0.2),
                        font=dict(family="Inter"),
                    )
                    fig2.add_hline(y=0, line_color="#999", line_width=1)
                    fig2.update_xaxes(showgrid=False)
                    fig2.update_yaxes(gridcolor="#f0f0f0", ticksuffix="%")
                    st.plotly_chart(fig2, use_container_width=True)

                if data.get("financial_comment"):
                    st.info(f"💬 AI 종합 코멘트: {data['financial_comment']}")
                else:
                    st.info("재무 데이터가 없습니다.")

            # ── 오뚜기라면 탭 ──
            with tab_ramen:
                st.markdown(
                    "<h3 style='color:#002271;margin-bottom:4px;'>"
                    "오뚜기라면 별도 분기(반기)(년) 분석</h3>",
                    unsafe_allow_html=True,
                )
                detail = data.get("ottogi_ramen_detail")
                if not detail:
                    st.warning("오뚜기라면㈜ 데이터를 불러오지 못했습니다. 리포트를 다시 생성해 주세요.")
                else:
                    report_nm = detail.get("report_nm", "사업보고서")
                    period = detail.get("period", "")
                    st.caption(f"출처: DART {report_nm} ({period})")

                    st.markdown("---")

                    # ── 섹션 1: 종속회사별 요약 재무현황 ──
                    st.markdown("#### 1. 종속회사별 요약 재무현황 — 오뚜기라면㈜")
                    fin = detail.get("financials")
                    if fin:
                        unit = fin.get("단위", "천원")
                        st.caption(f"단위: 백만원 (원본: {unit})")

                        def _fmt_mn(v):
                            if v is None:
                                return "N/A"
                            return f"{v // 1_000:,}"

                        fin_df = pd.DataFrame([
                            {"항목": "자산",       "금액 (백만원)": _fmt_mn(fin.get("자산"))},
                            {"항목": "부채",       "금액 (백만원)": _fmt_mn(fin.get("부채"))},
                            {"항목": "자본",       "금액 (백만원)": _fmt_mn(fin.get("자본"))},
                            {"항목": "매출액",     "금액 (백만원)": _fmt_mn(fin.get("매출액"))},
                            {"항목": "분기순이익", "금액 (백만원)": _fmt_mn(fin.get("분기순이익"))},
                        ])
                        st.dataframe(fin_df, use_container_width=True, hide_index=True)
                    else:
                        st.info("재무현황 테이블 데이터를 찾을 수 없습니다.")

                    st.markdown("---")

                    # ── 섹션 2: 사업의 개요 ──
                    st.markdown("#### 2. 사업의 개요 — 오뚜기라면㈜")
                    paragraphs = detail.get("overview_paragraphs", [])
                    if paragraphs:
                        for p in paragraphs:
                            st.markdown(
                                f'<div style="background:#f8f9fb;border-left:3px solid #002271;'
                                f'border-radius:0 6px 6px 0;padding:10px 14px;margin-bottom:8px;'
                                f'font-size:13px;line-height:1.7;color:#212529;">{p}</div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.info("사업의 개요에서 오뚜기라면㈜ 관련 설명을 찾지 못했습니다.")

                    st.markdown("---")

                    # ── 섹션 3: 오뚜기라면 관련 뉴스 ──
                    st.markdown("#### 3. 오뚜기라면 관련 뉴스")
                    all_ottogi_news = data.get("news", {}).get("오뚜기", [])
                    ramen_news = [
                        item for item in all_ottogi_news
                        if all(
                            kw in item.get("title", "") + item.get("description", "")
                            for kw in ["오뚜기", "라면"]
                        )
                    ]
                    if ramen_news:
                        # AI 요약 분석
                        oai_key = secrets.get("openai_api_key", "")
                        ramen_ana = analyzer.analyze_news("오뚜기라면", ramen_news, oai_key)
                        sentiment = ramen_ana.get("sentiment", "중립")
                        badge_cls = {"긍정": "badge-pos", "부정": "badge-neg"}.get(sentiment, "badge-neu")

                        # 뱃지 + 건수
                        st.markdown(
                            f'<span class="badge {badge_cls}">{sentiment}</span> '
                            f'<span style="font-size:12px;color:#666;">오뚜기라면 관련 뉴스 {len(ramen_news)}건</span>',
                            unsafe_allow_html=True,
                        )
                        st.markdown("")

                        # AI 요약 블록
                        summary = ramen_ana.get("summary", "")
                        impact = ramen_ana.get("impact", "")
                        issues = ramen_ana.get("top_issues", [])
                        if summary:
                            st.markdown(
                                f'<div class="insight-block">'
                                f'<div style="font-size:12px;font-weight:700;color:#002271;margin-bottom:6px;">📝 AI 요약</div>'
                                f'<div style="font-size:13px;line-height:1.7;">{summary}</div>'
                                f'{"<div style=margin-top:8px;font-size:13px;line-height:1.7;><b>영향:</b> " + impact + "</div>" if impact else ""}'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                        if issues:
                            st.markdown("**주요 이슈**")
                            for issue in issues:
                                st.markdown(f"• {issue}")
                        st.markdown("---")

                        # 뉴스 기사 리스트
                        for item in ramen_news:
                            title = item.get("title", "–")
                            link = item.get("link", "#")
                            date = item.get("pubDate", "")[:10]
                            desc = item.get("description", "")
                            st.markdown(
                                f'<div style="background:#fff;border:1px solid #E5E5E5;border-radius:6px;'
                                f'padding:10px 14px;margin-bottom:8px;">'
                                f'<div style="font-size:13px;font-weight:600;margin-bottom:4px;">'
                                f'<a href="{link}" target="_blank" style="color:#002271;text-decoration:none;">{title}</a>'
                                f'</div>'
                                f'<div style="font-size:12px;color:#666;margin-bottom:4px;">{date}</div>'
                                f'<div style="font-size:12px;color:#444;line-height:1.5;">{desc}</div>'
                                f'</div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.info("이번 기간에 '오뚜기라면' 키워드가 포함된 뉴스가 없습니다.")

            # ── 뉴스 탭 ──
            def _filter_news(name: str, items: list) -> list:
                result = []
                for item in items:
                    text = item.get("title", "") + item.get("description", "")
                    if name == "팔도":
                        if "팔도" in text and ("라면" in text or "비빔면" in text):
                            result.append(item)
                    elif name == "농심":
                        if "농심" in text and ("라면" in text or "그룹" in text):
                            result.append(item)
                    elif name == "삼양식품":
                        if "삼양" in text and ("라면" in text or "식품" in text or "불닭볶음면" in text):
                            result.append(item)
                    else:
                        result.append(item)
                return result

            with tab_news:
                for c in COMPANIES:
                    name = c["name"]
                    ana = data["news_analysis"].get(name, {})
                    raw_items = data["news"].get(name, [])
                    items = _filter_news(name, raw_items)
                    sentiment = ana.get("sentiment", "중립")
                    badge_cls = {"긍정": "badge-pos", "부정": "badge-neg"}.get(sentiment, "badge-neu")
                    imp = ana.get("importance", "보통")
                    imp_cls = {"높음": "badge-high", "보통": "badge-mid", "낮음": "badge-low"}.get(imp, "badge-mid")

                    filtered_note = f" (필터 후 {len(items)}건)" if name == "팔도" and len(items) != len(raw_items) else ""
                    with st.expander(f"**{name}** — 뉴스 {len(items)}건{filtered_note}", expanded=(name == COMPANIES[0]["name"])):
                        st.markdown(
                            f'<span class="badge {badge_cls}">{sentiment}</span> '
                            f'<span class="badge {imp_cls}">중요도: {imp}</span>',
                            unsafe_allow_html=True,
                        )
                        st.markdown(f"**요약**: {ana.get('summary','–')}")
                        st.markdown(f"**영향 분석**: {ana.get('impact','–')}")
                        issues = ana.get("top_issues", [])
                        if issues:
                            st.markdown("**주요 이슈 Top 3**")
                            for issue in issues[:3]:
                                st.markdown(f"• {issue}")
                        if items:
                            st.markdown("**뉴스 목록**")
                            for item in items[:5]:
                                st.markdown(f"- [{item.get('title','–')}]({item.get('link','#')}) `{item.get('pubDate','')[:10]}`")
                        elif name == "팔도":
                            st.caption("팔도 관련 뉴스가 없거나 모두 필터링되었습니다.")

            # ── 공시 탭 ──
            with tab_disc:
                all_disc = []
                for c in COMPANIES:
                    for d in data["disclosures"].get(c["name"], []):
                        d["company"] = c["name"]
                        all_disc.append(d)

                if all_disc:
                    for c in COMPANIES:
                        name = c["name"]
                        items = data["disclosures"].get(name, [])
                        ana = data["disclosure_analysis"].get(name, {})
                        if not items:
                            continue
                        grade = ana.get("grade", "중")
                        g_cls = {"상": "badge-high", "중": "badge-mid", "하": "badge-low"}.get(grade, "badge-mid")
                        with st.expander(f"**{name}** — 공시 {len(items)}건", expanded=False):
                            st.markdown(
                                f'<span class="badge {g_cls}">중요도: {grade}</span>',
                                unsafe_allow_html=True,
                            )
                            st.markdown(f"**요약**: {ana.get('summary','–')}")
                            st.markdown(f"**영향**: {ana.get('impact','–')}")
                            for item in items[:5]:
                                st.markdown(f"- [{item.get('report_nm','–')}]({item.get('url','#')}) `{item.get('rcept_dt','')}`")
                else:
                    st.info("해당 기간 공시 자료가 없습니다.")

            # ── 인사이트 탭 ──
            with tab_ins:
                for c in COMPANIES:
                    name = c["name"]
                    ins = data["insights"].get(name, {})
                    priority = ins.get("priority", "B")
                    p_cls = {"A": "badge-A", "B": "badge-B", "C": "badge-C"}.get(priority, "badge-B")
                    with st.expander(f"**{name}**", expanded=True):
                        st.markdown(
                            f'<span class="badge {p_cls}">영업 우선순위: {priority}등급</span>',
                            unsafe_allow_html=True,
                        )
                        st.markdown(f"**발주 전망**: {ins.get('order_forecast','–')}")
                        col_r, col_o = st.columns(2)
                        with col_r:
                            st.markdown("**⚠ 리스크**")
                            for r in ins.get("risks", []):
                                st.markdown(f"• {r}")
                        with col_o:
                            st.markdown("**✅ 기회**")
                            for o in ins.get("opportunities", []):
                                st.markdown(f"• {o}")
                        st.markdown(f"**대응 전략**: {ins.get('strategy','–')}")

            st.divider()
            # 메일 발송
            col_m1, col_m2 = st.columns([3, 1])
            with col_m1:
                recipients = config.load_recipients()
                active = [r for r in recipients if r.get("active")]
                st.caption(f"활성 수신자 {len(active)}명에게 발송합니다.")
            with col_m2:
                if st.button("✉ 메일 발송", type="secondary", use_container_width=True):
                    if not active:
                        st.warning("활성화된 수신자가 없습니다.")
                    else:
                        secrets = config.get_secrets()
                        smtp_cfg = {
                            "host": secrets.get("smtp_host"),
                            "port": secrets.get("smtp_port", 587),
                            "user": secrets.get("smtp_user"),
                            "password": secrets.get("smtp_password"),
                            "from": secrets.get("smtp_from"),
                        }
                        result = mailer.send_report(
                            st.session_state.report_html,
                            active, smtp_cfg,
                            attachment_path=st.session_state.get("report_path"),
                        )
                        st.success(f"발송 성공: {len(result['success'])}명")
                        if result["failed"]:
                            st.error(f"발송 실패: {len(result['failed'])}명")
                        config.append_log({
                            "timestamp": datetime.now().isoformat(),
                            "type": "manual_mail",
                            "status": "success",
                            "report_path": st.session_state.get("report_path", ""),
                            "mail_sent": len(result["success"]),
                            "mail_failed": len(result["failed"]),
                        })
        else:
            st.markdown("""
            <div style="text-align:center;padding:60px 20px;color:#aaa">
              <div style="font-size:48px">📊</div>
              <div style="margin-top:12px;font-size:15px">왼쪽에서 기간을 선택하고<br>리포트 생성 시작 버튼을 눌러주세요</div>
            </div>
            """, unsafe_allow_html=True)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 탭 2: 리포트 조회
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif page == "📋 리포트 조회":
    st.markdown("## 📋 리포트 조회")

    reports_list = config.list_reports()
    if not reports_list:
        st.info("저장된 리포트가 없습니다. 먼저 리포트를 생성해주세요.")
    else:
        options = {r["filename"]: r["path"] for r in reports_list}
        selected = st.selectbox(
            "리포트 선택",
            list(options.keys()),
            format_func=lambda f: f.replace("report_", "").replace(".html", "").replace("_", " "),
        )
        with open(options[selected], "r", encoding="utf-8") as f:
            html_content = f.read()
        col_dl, col_mail, _ = st.columns([2, 2, 6])
        with col_dl:
            st.download_button(
                "⬇ 다운로드",
                data=html_content,
                file_name=selected,
                mime="text/html",
            )
        with col_mail:
            if st.button("✉ 메일 발송", type="secondary", use_container_width=True, key="report_view_mail"):
                recipients = config.load_recipients()
                active = [r for r in recipients if r.get("active")]
                if not active:
                    st.warning("활성화된 수신자가 없습니다.")
                else:
                    secrets = config.get_secrets()
                    smtp_cfg = {
                        "host": secrets.get("smtp_host"),
                        "port": secrets.get("smtp_port", 587),
                        "user": secrets.get("smtp_user"),
                        "password": secrets.get("smtp_password"),
                        "from": secrets.get("smtp_from"),
                    }
                    result = mailer.send_report(html_content, active, smtp_cfg)
                    if result["success"]:
                        st.success(f"발송 성공: {len(result['success'])}명")
                    if result["failed"]:
                        st.error(f"발송 실패: {len(result['failed'])}명")
        st.components.v1.html(html_content, height=800, scrolling=True)

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 탭 3: 실행 이력
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif page == "⏱ 실행 이력":
    st.markdown("## ⏱ 실행 이력")

    logs = config.load_logs()
    if not logs:
        st.info("실행 이력이 없습니다.")
    else:
        rows = []
        for log in logs:
            ts = log.get("timestamp", "")[:16].replace("T", " ")
            run_type = log.get("type", "-")
            type_badge = "자동" if run_type == "auto" else "수동"
            type_cls = "badge-auto" if run_type == "auto" else "badge-manual"
            status = log.get("status", "-")
            status_cls = "badge-ok" if status == "success" else "badge-fail"
            status_label = "성공" if status == "success" else "실패"
            rows.append({
                "실행일시": ts,
                "실행유형": f'<span class="badge {type_cls}">{type_badge}</span>',
                "상태": f'<span class="badge {status_cls}">{status_label}</span>',
                "메일 발송": f'{log.get("mail_sent", 0)}명',
                "리포트": log.get("report_path", "-").split("/")[-1] or "-",
            })

        df = pd.DataFrame(rows)
        st.write(
            df.to_html(escape=False, index=False, classes="dataframe"),
            unsafe_allow_html=True,
        )

# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# 탭 5: 설정
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
elif page == "⚙️ 설정":
    st.markdown("## ⚙️ 시스템 설정")

    # ── 관리자 인증 ──
    if "admin_authed" not in st.session_state:
        st.session_state.admin_authed = False

    if not st.session_state.admin_authed:
        st.warning("🔒 이 페이지는 관리자 전용입니다.")
        pw_input = st.text_input("관리자 비밀번호", type="password", key="admin_pw_input")
        if st.button("확인", key="btn_admin_login"):
            try:
                admin_pw = str(st.secrets.get("admin_password") or "")
            except Exception:
                admin_pw = ""
            if admin_pw and pw_input == admin_pw:
                st.session_state.admin_authed = True
                st.rerun()
            else:
                st.error("비밀번호가 올바르지 않습니다.")
        st.stop()

    st.info("💡 API 키는 Streamlit Community Cloud의 Secrets 설정에서 관리합니다. 아래는 현재 연결 상태를 확인하는 테스트 기능입니다.")

    secrets = config.get_secrets()

    # ── 설정 하위 탭 ──
    tab_recipients, tab_api, tab_schedule = st.tabs(["👥 수신자 관리", "🔌 API 연결 설정", "🗓 스케줄 설정"])

    with tab_recipients:
        st.markdown("#### 수신자 추가")
        with st.form("add_recipient_form", clear_on_submit=True):
            c1, c2, c3, c4 = st.columns([2, 3, 2, 1])
            with c1:
                new_name = st.text_input("이름", placeholder="홍길동")
            with c2:
                new_email = st.text_input("이메일", placeholder="hong@company.com")
            with c3:
                new_dept = st.text_input("부서", placeholder="영업팀")
            with c4:
                st.markdown("<br>", unsafe_allow_html=True)
                submitted = st.form_submit_button("➕ 추가", use_container_width=True)
            if submitted:
                if not new_name or not new_email:
                    st.error("이름과 이메일은 필수입니다.")
                elif "@" not in new_email:
                    st.error("유효한 이메일 주소를 입력하세요.")
                else:
                    config.add_recipient(new_name, new_email, new_dept)
                    st.success(f"✅ {new_name} ({new_email}) 추가 완료")
                    st.rerun()

        st.divider()
        recipients = config.load_recipients()
        if not recipients:
            st.info("등록된 수신자가 없습니다.")
        else:
            st.markdown(f"#### 수신자 목록 ({len(recipients)}명 / 활성: {sum(1 for r in recipients if r.get('active'))}명)")
            header = st.columns([2, 3, 2, 1, 1])
            for h, t in zip(header, ["이름", "이메일", "부서", "활성화", "삭제"]):
                h.markdown(f"**{t}**")
            st.markdown("<hr style='margin:4px 0'>", unsafe_allow_html=True)
            for idx, r in enumerate(recipients):
                col1, col2, col3, col4, col5 = st.columns([2, 3, 2, 1, 1])
                col1.write(r.get("name", ""))
                col2.write(r.get("email", ""))
                col3.write(r.get("dept", ""))
                is_active = r.get("active", True)
                badge = '<span class="badge badge-ok">활성</span>' if is_active else '<span class="badge badge-neu">비활성</span>'
                col4.markdown(badge, unsafe_allow_html=True)
                if col5.button("🗑", key=f"del_{idx}_{r['email']}", help=f"{r['email']} 삭제"):
                    config.delete_recipient(r["email"])
                    st.rerun()
                if col4.button("전환", key=f"tog_{idx}_{r['email']}", help="활성/비활성 전환"):
                    config.toggle_recipient(r["email"])
                    st.rerun()

    with tab_api:
        st.info("💡 API 키는 Streamlit Community Cloud의 Secrets 설정에서 관리합니다.")

        with st.expander("📡 네이버 뉴스 API", expanded=True):
            c1, c2 = st.columns(2)
            c1.text_input("Client ID", value=secrets.get("naver_client_id", "")[:4] + "****" if secrets.get("naver_client_id") else "", disabled=True, key="cfg_naver_id")
            c2.text_input("Client Secret", value="****" if secrets.get("naver_client_secret") else "미설정", disabled=True, key="cfg_naver_secret")
            if st.button("🔌 네이버 API 연결 테스트", key="btn_test_naver"):
                cid = secrets.get("naver_client_id", "")
                csec = secrets.get("naver_client_secret", "")
                if not cid or not csec:
                    st.error("❌ Client ID / Secret 미설정")
                else:
                    import requests as _req
                    try:
                        r = _req.get(
                            "https://openapi.naver.com/v1/search/news.json",
                            headers={"X-Naver-Client-Id": cid, "X-Naver-Client-Secret": csec},
                            params={"query": "테스트", "display": 1},
                            timeout=5,
                        )
                        if r.status_code == 200:
                            st.success("✅ 네이버 API 연결 성공")
                        else:
                            st.error(f"❌ 응답 오류: {r.status_code}")
                    except Exception as e:
                        st.error(f"❌ 연결 실패: {e}")

        with st.expander("📂 DART Open API"):
            st.text_input("API Key", value="****" if secrets.get("dart_api_key") else "미설정", disabled=True, key="cfg_dart_key")
            if st.button("🔌 DART API 연결 테스트", key="btn_test_dart"):
                key = secrets.get("dart_api_key", "")
                if not key:
                    st.error("❌ API Key 미설정")
                else:
                    import requests as _req
                    try:
                        r = _req.get(
                            "https://opendart.fss.or.kr/api/list.json",
                            params={"crtfc_key": key, "corp_code": "00155653", "page_count": 1},
                            timeout=5,
                        )
                        res = r.json()
                        if res.get("status") in ("000", "013"):
                            st.success("✅ DART API 연결 성공")
                        else:
                            st.error(f"❌ 응답 코드: {res.get('status')} — {res.get('message','')}")
                    except Exception as e:
                        st.error(f"❌ 연결 실패: {e}")

        with st.expander("🤖 OpenAI API"):
            st.text_input("API Key", value="sk-****" if secrets.get("openai_api_key") else "미설정", disabled=True, key="cfg_oai_key")
            st.text_input("모델", value="gpt-4o-mini", disabled=True, key="cfg_oai_model")
            if st.button("🔌 OpenAI API 연결 테스트", key="btn_test_oai"):
                key = secrets.get("openai_api_key", "")
                if not key:
                    st.error("❌ API Key 미설정")
                else:
                    try:
                        from openai import OpenAI as _OAI
                        client = _OAI(api_key=key)
                        resp = client.chat.completions.create(
                            model="gpt-4o-mini",
                            messages=[{"role": "user", "content": "hi"}],
                            max_tokens=5,
                        )
                        st.success("✅ OpenAI API 연결 성공")
                    except Exception as e:
                        st.error(f"❌ 연결 실패: {e}")

        with st.expander("📧 SMTP 메일 설정"):
            c1, c2 = st.columns([3, 1])
            c1.text_input("서버 주소", value=secrets.get("smtp_host", "미설정"), disabled=True, key="cfg_smtp_host")
            c2.text_input("포트", value=str(secrets.get("smtp_port", 587)), disabled=True, key="cfg_smtp_port")
            st.text_input("계정", value=secrets.get("smtp_user", "미설정"), disabled=True, key="cfg_smtp_user")
            st.text_input("비밀번호", value="****" if secrets.get("smtp_password") else "미설정", type="password", disabled=True, key="cfg_smtp_pw")
            st.text_input("발신자 이메일", value=secrets.get("smtp_from", "미설정"), disabled=True, key="cfg_smtp_from")
            if st.button("🔌 SMTP 연결 테스트", key="btn_test_smtp"):
                smtp_cfg = {
                    "host": secrets.get("smtp_host"),
                    "port": secrets.get("smtp_port", 587),
                    "user": secrets.get("smtp_user"),
                    "password": secrets.get("smtp_password"),
                    "from": secrets.get("smtp_from"),
                }
                ok, msg = mailer.test_smtp_connection(smtp_cfg)
                if ok:
                    st.success(f"✅ {msg}")
                else:
                    st.error(f"❌ {msg}")

    with tab_schedule:
        sh = secrets.get("schedule_hour", 8)
        sm = secrets.get("schedule_minute", 0)
        st.markdown(f"**현재 스케줄**: 매주 월요일 `{sh:02d}:{sm:02d}` 자동 실행")
        st.markdown(f"**다음 실행**: {scheduler.get_next_run()}")
        st.caption("스케줄 시각 변경은 Streamlit Secrets의 SCHEDULE_HOUR / SCHEDULE_MINUTE를 수정 후 앱을 재시작하세요.")
