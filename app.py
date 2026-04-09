import io
import json
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px

from utils import (
    extract_text, extract_skills, extract_skills_by_category,
    match_score, matched_skills, missing_skills, bonus_skills,
    suggestions, ats_score, detect_seniority, detect_years_experience,
    parse_resume_sections, rank_resumes,
    ai_executive_summary, ai_interview_questions, ai_hiring_recommendation
)

# ─────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="ResumeAI Pro",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ─────────────────────────────────────────────
# GLOBAL CSS
# ─────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Syne:wght@400;600;700;800&family=DM+Sans:wght@300;400;500;600&display=swap');

*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

html, body, [data-testid="stAppViewContainer"] {
    font-family: 'DM Sans', sans-serif;
    background: #080810;
    color: #e8e8f0;
}

[data-testid="stHeader"], [data-testid="stToolbar"],
#MainMenu, footer { display: none !important; visibility: hidden !important; }

/* Scrollbar */
::-webkit-scrollbar { width: 6px; }
::-webkit-scrollbar-track { background: #0d0d1a; }
::-webkit-scrollbar-thumb { background: #3a3a6a; border-radius: 99px; }

/* HERO */
.hero {
    padding: 56px 24px 32px;
    text-align: center;
}
.hero-eyebrow {
    font-family: 'Syne', sans-serif;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 3px;
    text-transform: uppercase;
    color: #6c63ff;
    margin-bottom: 16px;
}
.hero-h1 {
    font-family: 'Syne', sans-serif;
    font-size: clamp(38px, 6vw, 72px);
    font-weight: 800;
    line-height: 1.05;
    color: #f0f0ff;
    margin-bottom: 16px;
}
.hero-h1 span {
    background: linear-gradient(120deg, #6c63ff 0%, #c084fc 50%, #f472b6 100%);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.hero-sub {
    font-size: 17px;
    font-weight: 400;
    color: #7878a0;
    max-width: 520px;
    margin: 0 auto 8px;
    line-height: 1.65;
}

/* PANELS */
.panel {
    background: #10101e;
    border: 1px solid #1e1e36;
    border-radius: 20px;
    padding: 28px 28px 24px;
    margin-bottom: 20px;
}
.panel-title {
    font-family: 'Syne', sans-serif;
    font-size: 15px;
    font-weight: 700;
    color: #c8c8e8;
    margin-bottom: 14px;
    display: flex;
    align-items: center;
    gap: 8px;
}

/* SCORE RING */
.score-ring-wrap {
    background: radial-gradient(circle at 50% 40%, #1a1040 0%, #080810 70%);
    border: 1px solid #1e1e36;
    border-radius: 20px;
    padding: 40px 20px;
    text-align: center;
}
.score-big {
    font-family: 'Syne', sans-serif;
    font-size: 88px;
    font-weight: 800;
    line-height: 1;
    background: linear-gradient(135deg, #6c63ff, #c084fc, #f472b6);
    -webkit-background-clip: text;
    -webkit-text-fill-color: transparent;
    background-clip: text;
}
.score-unit {
    font-family: 'Syne', sans-serif;
    font-size: 28px;
    font-weight: 600;
    color: #5555a0;
}
.score-label {
    font-size: 12px;
    font-weight: 600;
    letter-spacing: 2.5px;
    text-transform: uppercase;
    color: #5555a0;
    margin-top: 8px;
}

/* STAT PILLS */
.stat-row { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 20px; }
.stat-pill {
    flex: 1;
    min-width: 80px;
    background: #14142a;
    border: 1px solid #1e1e40;
    border-radius: 14px;
    padding: 14px 10px;
    text-align: center;
}
.stat-pill .val {
    font-family: 'Syne', sans-serif;
    font-size: 28px;
    font-weight: 700;
    color: #f0f0ff;
}
.stat-pill .lbl {
    font-size: 11px;
    font-weight: 500;
    letter-spacing: 0.5px;
    color: #50508a;
    margin-top: 3px;
}

/* VERDICT BADGE */
.verdict {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 22px;
    border-radius: 99px;
    font-family: 'Syne', sans-serif;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.5px;
    margin-top: 16px;
}
.verdict.hire    { background: rgba(34,197,94,0.12); border:1px solid rgba(34,197,94,0.35); color: #22c55e; }
.verdict.maybe   { background: rgba(234,179,8,0.12);  border:1px solid rgba(234,179,8,0.35);  color: #eab308; }
.verdict.pass    { background: rgba(239,68,68,0.12);  border:1px solid rgba(239,68,68,0.35);  color: #ef4444; }

/* SKILL CHIPS */
.chips { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 6px; }
.chip {
    padding: 7px 16px;
    border-radius: 10px;
    font-size: 13px;
    font-weight: 500;
    transition: transform .15s;
}
.chip:hover { transform: translateY(-2px); }
.chip.green  { background: rgba(34,197,94,0.1);  border: 1px solid rgba(34,197,94,0.3);  color: #4ade80; }
.chip.red    { background: rgba(239,68,68,0.1);  border: 1px solid rgba(239,68,68,0.3);  color: #f87171; }
.chip.purple { background: rgba(139,92,246,0.1); border: 1px solid rgba(139,92,246,0.3); color: #c084fc; }
.chip.gray   { background: rgba(148,163,184,0.1);border: 1px solid rgba(148,163,184,0.2);color: #94a3b8; }

/* ATS ROW */
.ats-row { display: flex; gap: 10px; flex-wrap: wrap; margin-top: 4px; }
.ats-dim {
    flex: 1;
    min-width: 90px;
    background: #0d0d1c;
    border: 1px solid #1a1a32;
    border-radius: 12px;
    padding: 12px 10px;
    text-align: center;
}
.ats-dim .av { font-family:'Syne',sans-serif; font-size:22px; font-weight:700; }
.ats-dim .al { font-size:10px; font-weight:600; letter-spacing:0.5px; color:#50508a; margin-top:3px; }

/* QUESTION CARDS */
.q-card {
    background: #0d0d1e;
    border: 1px solid #1a1a36;
    border-left: 3px solid #6c63ff;
    border-radius: 12px;
    padding: 16px 20px;
    margin-bottom: 10px;
    font-size: 14.5px;
    color: #c8c8e8;
    line-height: 1.55;
    transition: border-color .2s;
}
.q-card:hover { border-left-color: #c084fc; }

/* SUGGESTION CARD */
.sug-card {
    background: #0c0c1e;
    border: 1px solid #18183a;
    border-radius: 14px;
    padding: 16px 20px;
    margin-bottom: 10px;
    font-size: 14px;
    color: #a0a0cc;
    line-height: 1.6;
}

/* EXEC SUMMARY */
.exec-box {
    background: linear-gradient(135deg, rgba(108,99,255,0.06) 0%, rgba(192,132,252,0.06) 100%);
    border: 1px solid rgba(108,99,255,0.2);
    border-radius: 16px;
    padding: 22px 24px;
    font-size: 15px;
    line-height: 1.7;
    color: #c0c0e0;
    margin-top: 8px;
}

/* BATCH TABLE */
.rank-row {
    display: grid;
    grid-template-columns: 30px 1fr 70px 70px 80px 90px;
    gap: 12px;
    align-items: center;
    padding: 14px 18px;
    border-radius: 12px;
    margin-bottom: 8px;
    background: #10101e;
    border: 1px solid #1a1a32;
    font-size: 14px;
    transition: background .2s;
}
.rank-row:hover { background: #14142a; }
.rank-num { font-family:'Syne',sans-serif; font-weight:700; color:#4040a0; }
.rank-name { font-weight:600; color:#e0e0f8; }
.rank-val  { text-align:center; font-weight:600; }

/* TABS */
[data-testid="stTabs"] button {
    font-family: 'Syne', sans-serif !important;
    font-weight: 600 !important;
    font-size: 13px !important;
    letter-spacing: 0.5px !important;
    color: #50508a !important;
    border-radius: 10px !important;
}
[data-testid="stTabs"] button[aria-selected="true"] {
    color: #c084fc !important;
    background: rgba(192,132,252,0.1) !important;
}

/* STREAMLIT OVERRIDES */
.stTextArea textarea {
    background: #0d0d1c !important;
    border: 1px solid #1e1e38 !important;
    border-radius: 14px !important;
    color: #e8e8f8 !important;
    font-family: 'DM Sans', sans-serif !important;
    font-size: 14px !important;
    padding: 16px !important;
}
.stTextArea textarea:focus {
    border-color: rgba(108,99,255,0.5) !important;
    box-shadow: 0 0 0 3px rgba(108,99,255,0.1) !important;
}
[data-testid="stFileUploader"] {
    background: #0d0d1c !important;
    border: 2px dashed #1e1e38 !important;
    border-radius: 14px !important;
    padding: 20px !important;
}
[data-testid="stFileUploader"]:hover {
    border-color: rgba(108,99,255,0.4) !important;
}
.stButton > button {
    background: linear-gradient(135deg, #6c63ff, #9b5de5) !important;
    color: white !important;
    border: none !important;
    border-radius: 12px !important;
    font-family: 'Syne', sans-serif !important;
    font-weight: 700 !important;
    font-size: 14px !important;
    padding: 12px 28px !important;
    letter-spacing: 0.5px !important;
    transition: all .25s !important;
}
.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 8px 24px rgba(108,99,255,0.4) !important;
}
[data-testid="stExpander"] {
    background: #10101e !important;
    border: 1px solid #1e1e36 !important;
    border-radius: 14px !important;
}
.stProgress > div > div { background: linear-gradient(90deg, #6c63ff, #c084fc) !important; border-radius: 99px !important; }

/* DIVIDER */
.div { height:1px; background: linear-gradient(90deg,transparent,#1e1e40,transparent); margin: 36px 0; }

/* MODE TOGGLE */
.mode-tab {
    display: inline-flex;
    background: #10101e;
    border: 1px solid #1e1e36;
    border-radius: 12px;
    padding: 4px;
    gap: 4px;
    margin-bottom: 24px;
}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────
def chips_html(items: list, style: str) -> str:
    if not items:
        return '<span style="color:#40406a;font-size:13px;">None found</span>'
    return (
        '<div class="chips">'
        + "".join(f'<span class="chip {style}">{s}</span>' for s in items)
        + '</div>'
    )


def ats_color(val: float) -> str:
    if val >= 75: return "#22c55e"
    if val >= 50: return "#eab308"
    return "#ef4444"


def verdict_class(decision: str) -> str:
    d = decision.lower()
    if "strongly" in d or d == "recommend": return "hire"
    if "maybe" in d: return "maybe"
    return "pass"


def verdict_icon(decision: str) -> str:
    d = decision.lower()
    if "strongly" in d or d == "recommend": return "✓"
    if "maybe" in d: return "?"
    return "✗"


def radar_chart(categories: list, values: list, title: str):
    fig = go.Figure(go.Scatterpolar(
        r=values + [values[0]],
        theta=categories + [categories[0]],
        fill='toself',
        fillcolor='rgba(108,99,255,0.15)',
        line=dict(color='#9b5de5', width=2),
        marker=dict(size=5, color='#c084fc')
    ))
    fig.update_layout(
        polar=dict(
            bgcolor='rgba(0,0,0,0)',
            radialaxis=dict(visible=True, range=[0, 100],
                            gridcolor='#1e1e40', tickfont=dict(color='#40406a', size=10),
                            linecolor='#1e1e40'),
            angularaxis=dict(gridcolor='#1e1e40', linecolor='#1e1e40',
                             tickfont=dict(color='#8080c0', size=12))
        ),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='DM Sans', color='#8080c0'),
        margin=dict(t=30, b=10, l=20, r=20),
        title=dict(text=title, font=dict(color='#c8c8e8', size=14, family='Syne'), x=0.5)
    )
    return fig


def bar_chart_skills(categories: dict):
    labels = [c.replace("_", " ").title() for c in categories]
    counts = [len(v) for v in categories.values()]
    fig = px.bar(
        x=counts, y=labels, orientation='h',
        color=counts,
        color_continuous_scale=[[0, '#1a1a40'], [0.5, '#6c63ff'], [1, '#c084fc']]
    )
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(family='DM Sans', color='#8080c0', size=12),
        coloraxis_showscale=False,
        margin=dict(t=10, b=10, l=0, r=10),
        xaxis=dict(gridcolor='#1e1e30', color='#40406a'),
        yaxis=dict(gridcolor='rgba(0,0,0,0)', color='#8080c0'),
        height=260
    )
    fig.update_traces(marker_line_width=0)
    return fig


# ─────────────────────────────────────────────
# HERO
# ─────────────────────────────────────────────
st.markdown("""
<div class="hero">
    <div class="hero-eyebrow">⚡ Intelligent Hiring Platform</div>
    <h1 class="hero-h1">Resume<span>AI</span> Pro</h1>
    <p class="hero-sub">
        ATS scoring · Semantic matching · AI-generated insights ·
        Batch comparison — everything you need to hire with confidence.
    </p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# MODE SELECTOR
# ─────────────────────────────────────────────
mode = st.radio(
    "Mode",
    ["🔍 Single Resume", "📊 Batch Compare"],
    horizontal=True,
    label_visibility="collapsed"
)

st.markdown('<div class="div"></div>', unsafe_allow_html=True)


# ═══════════════════════════════════════════════
# MODE 1: SINGLE RESUME
# ═══════════════════════════════════════════════
if mode == "🔍 Single Resume":

    col1, col2 = st.columns([1.4, 1], gap="large")

    with col1:
        st.markdown('<div class="panel-title">📋 Job Description</div>', unsafe_allow_html=True)
        job_description = st.text_area(
            "JD", label_visibility="collapsed",
            placeholder="Paste the full job description here — include required skills, responsibilities, and qualifications.",
            height=230
        )

    with col2:
        st.markdown('<div class="panel-title">📄 Candidate Resume (PDF)</div>', unsafe_allow_html=True)
        resume_file = st.file_uploader(
            "Resume", type=["pdf"], label_visibility="collapsed",
            help="Upload candidate resume in PDF format"
        )

    # AI toggle
    use_ai = st.checkbox("✨ Enable AI insights (executive summary, interview questions, hiring recommendation)", value=True)

    if resume_file and job_description:
        with st.spinner("⚡ Analysing resume…"):
            resume_text   = extract_text(resume_file)
            job_text      = job_description.lower()

            resume_skills = extract_skills(resume_text)
            job_skills    = extract_skills(job_text)

            score    = match_score(resume_skills, job_skills)
            matched  = matched_skills(resume_skills, job_skills)
            missing  = missing_skills(resume_skills, job_skills)
            bonus    = bonus_skills(resume_skills, job_skills)
            sugg     = suggestions(missing)
            ats      = ats_score(resume_text, job_text)
            seniority= detect_seniority(resume_text)
            yoe      = detect_years_experience(resume_text)
            skill_cats = extract_skills_by_category(resume_text)

        st.markdown('<div class="div"></div>', unsafe_allow_html=True)

        # ── Row 1: Score + Stats ──────────────────────
        r1c1, r1c2 = st.columns([1, 2.2], gap="large")

        with r1c1:
            if score >= 75:
                s_label, s_icon = "Excellent Match", "🌟"
            elif score >= 50:
                s_label, s_icon = "Good Potential", "👍"
            else:
                s_label, s_icon = "Needs Development", "📈"

            st.markdown(f"""
            <div class="score-ring-wrap">
                <div class="score-big">{score}<span class="score-unit">%</span></div>
                <div class="score-label">Skill Match Score</div>
                <div style="margin-top:16px;">
                    <span class="verdict {'hire' if score>=75 else 'maybe' if score>=50 else 'pass'}">
                        {s_icon} {s_label}
                    </span>
                </div>
            </div>
            """, unsafe_allow_html=True)

        with r1c2:
            sc1, sc2, sc3, sc4 = st.columns(4)
            with sc1:
                st.markdown(f'<div class="stat-pill"><div class="val" style="color:#22c55e">{len(matched)}</div><div class="lbl">Matched</div></div>', unsafe_allow_html=True)
            with sc2:
                st.markdown(f'<div class="stat-pill"><div class="val" style="color:#ef4444">{len(missing)}</div><div class="lbl">Missing</div></div>', unsafe_allow_html=True)
            with sc3:
                st.markdown(f'<div class="stat-pill"><div class="val" style="color:#c084fc">{len(bonus)}</div><div class="lbl">Bonus</div></div>', unsafe_allow_html=True)
            with sc4:
                st.markdown(f'<div class="stat-pill"><div class="val" style="color:#60a5fa">{ats["overall"]}%</div><div class="lbl">ATS Score</div></div>', unsafe_allow_html=True)

            # Candidate meta
            st.markdown(f"""
            <div style="margin-top:14px; display:flex; gap:10px; flex-wrap:wrap;">
                <span class="chip gray">🎯 Seniority: {seniority.title()}</span>
                <span class="chip gray">📅 Experience: {yoe}</span>
                <span class="chip gray">📂 Skills detected: {len(resume_skills)}</span>
            </div>
            """, unsafe_allow_html=True)

            # ATS breakdown
            st.markdown('<div style="margin-top:18px;"></div>', unsafe_allow_html=True)
            st.markdown('<div class="panel-title" style="font-size:12px;color:#40406a;">ATS Breakdown</div>', unsafe_allow_html=True)
            st.markdown('<div class="ats-row">' + "".join([
                f'<div class="ats-dim"><div class="av" style="color:{ats_color(ats[k])}">{ats[k]}%</div><div class="al">{k.title()}</div></div>'
                for k in ["keyword","skills","sections","format","length"]
            ]) + '</div>', unsafe_allow_html=True)

        st.markdown('<div class="div"></div>', unsafe_allow_html=True)

        # ── Tabs ─────────────────────────────────────
        tab1, tab2, tab3, tab4, tab5 = st.tabs(
            ["🎯 Skills Analysis", "📈 Visualisations", "🤖 AI Insights",
             "❓ Interview Questions", "💡 Recommendations"]
        )

        # ── TAB 1: Skills ────────────────────────────
        with tab1:
            t1c1, t1c2, t1c3 = st.columns(3, gap="large")
            with t1c1:
                st.markdown('<div class="panel-title">✅ Matched Skills</div>', unsafe_allow_html=True)
                st.markdown(chips_html(matched, "green"), unsafe_allow_html=True)
            with t1c2:
                st.markdown('<div class="panel-title">❌ Missing Skills</div>', unsafe_allow_html=True)
                st.markdown(chips_html(missing, "red"), unsafe_allow_html=True)
            with t1c3:
                st.markdown('<div class="panel-title">⭐ Bonus Skills</div>', unsafe_allow_html=True)
                st.markdown(chips_html(bonus, "purple"), unsafe_allow_html=True)

        # ── TAB 2: Visualisations ────────────────────
        with tab2:
            v1, v2 = st.columns(2, gap="large")

            with v1:
                ats_cats   = ["Keyword", "Skills", "Sections", "Format", "Length"]
                ats_vals   = [ats["keyword"], ats["skills"], ats["sections"], ats["format"], ats["length"]]
                st.plotly_chart(radar_chart(ats_cats, ats_vals, "ATS Score Radar"), use_container_width=True)

            with v2:
                if skill_cats:
                    st.plotly_chart(bar_chart_skills(skill_cats), use_container_width=True)
                    st.markdown('<div class="panel-title" style="margin-top:8px;">Skill Coverage by Category</div>', unsafe_allow_html=True)

            # Skill gap progress bars
            st.markdown('<div class="div"></div>', unsafe_allow_html=True)
            st.markdown('<div class="panel-title">📊 Skill Gap Overview</div>', unsafe_allow_html=True)
            if job_skills:
                covered = len(matched) / len(job_skills)
                st.write(f"**{len(matched)}/{len(job_skills)} required skills matched**")
                st.progress(covered)
            else:
                st.info("No specific skills detected in the job description.")

        # ── TAB 3: AI Insights ───────────────────────
        with tab3:
            if use_ai:
                with st.spinner("🤖 Generating AI insights…"):
                    summary    = ai_executive_summary(resume_text, job_text, score)
                    rec        = ai_hiring_recommendation(score, ats, seniority, missing)

                st.markdown('<div class="panel-title">📝 Executive Summary</div>', unsafe_allow_html=True)
                st.markdown(f'<div class="exec-box">{summary}</div>', unsafe_allow_html=True)

                st.markdown('<div class="div"></div>', unsafe_allow_html=True)
                st.markdown('<div class="panel-title">🏷️ Hiring Recommendation</div>', unsafe_allow_html=True)

                vc = verdict_class(rec["decision"])
                vi = verdict_icon(rec["decision"])
                st.markdown(f"""
                <div style="display:flex;align-items:flex-start;gap:20px;flex-wrap:wrap;margin-top:8px;">
                    <span class="verdict {vc}" style="font-size:16px;padding:12px 28px;">
                        {vi} {rec['decision']}
                    </span>
                    <div>
                        <div style="font-size:13px;color:#50508a;margin-bottom:4px;">Confidence</div>
                        <div style="font-family:'Syne',sans-serif;font-size:22px;font-weight:700;color:#c084fc;">{rec['confidence']}%</div>
                    </div>
                    <div style="flex:1;min-width:200px;font-size:14px;color:#8080b0;line-height:1.6;padding-top:4px;">
                        {rec['rationale']}
                    </div>
                </div>
                """, unsafe_allow_html=True)

                # Radar vs ideal
                dimensions = ["Skill Match", "ATS Score", "Experience", "Section Quality", "Bonus Skills"]
                exp_map = {"junior": 30, "mid": 60, "senior": 80, "manager": 90}
                candidate_vals = [
                    score,
                    ats["overall"],
                    exp_map.get(seniority, 50),
                    ats["sections"],
                    min(len(bonus) * 10, 100)
                ]
                st.markdown('<div class="div"></div>', unsafe_allow_html=True)
                st.plotly_chart(
                    radar_chart(dimensions, candidate_vals, "Candidate Profile Radar"),
                    use_container_width=True
                )
            else:
                st.info("Enable Claude AI insights above to see executive summary, hiring recommendation, and candidate profile radar.")

        # ── TAB 4: Interview Questions ───────────────
        with tab4:
            if use_ai:
                with st.spinner("🧠 Generating interview questions…"):
                    questions = ai_interview_questions(missing, job_text)

                st.markdown('<div class="panel-title">❓ Tailored Interview Questions</div>', unsafe_allow_html=True)
                st.markdown('<p style="color:#50508a;font-size:13px;margin-bottom:16px;">Generated based on the role requirements and candidate skill gaps.</p>', unsafe_allow_html=True)

                for i, q in enumerate(questions, 1):
                    st.markdown(f'<div class="q-card"><strong style="color:#6c63ff;">Q{i}.</strong> {q}</div>', unsafe_allow_html=True)
            else:
                st.info("Enable Claude AI insights above to generate tailored interview questions.")

        # ── TAB 5: Recommendations ───────────────────
        with tab5:
            if sugg:
                st.markdown('<div class="panel-title">💡 Learning Recommendations</div>', unsafe_allow_html=True)
                st.markdown('<p style="color:#50508a;font-size:13px;margin-bottom:16px;">Actionable steps to close skill gaps.</p>', unsafe_allow_html=True)
                for s in sugg:
                    st.markdown(f'<div class="sug-card">→ {s}</div>', unsafe_allow_html=True)

            # Resume sections detected
            sections = parse_resume_sections(resume_text)
            if sections:
                st.markdown('<div class="div"></div>', unsafe_allow_html=True)
                st.markdown('<div class="panel-title">📂 Detected Resume Sections</div>', unsafe_allow_html=True)
                for sec, content in sections.items():
                    with st.expander(f"📌 {sec.title()}"):
                        st.write(content[:400] + ("…" if len(content) > 400 else ""))

            # Download JSON report
            report = {
                "match_score":    score,
                "ats_score":      ats,
                "seniority":      seniority,
                "years_experience": yoe,
                "matched_skills": matched,
                "missing_skills": missing,
                "bonus_skills":   bonus,
                "recommendations": sugg
            }
            st.markdown('<div class="div"></div>', unsafe_allow_html=True)
            st.download_button(
                label="⬇️ Download Analysis Report (JSON)",
                data=json.dumps(report, indent=2),
                file_name="resume_analysis_report.json",
                mime="application/json"
            )

    else:
        st.markdown("""
        <div style="text-align:center;padding:64px 24px;background:#0d0d1c;border:2px dashed #1a1a36;border-radius:20px;">
            <div style="font-size:56px;margin-bottom:16px;opacity:0.4;">⚡</div>
            <div style="font-family:'Syne',sans-serif;font-size:22px;font-weight:700;color:#3030604;margin-bottom:8px;color:#c8c8e8;">Ready to Analyse</div>
            <div style="color:#40406a;font-size:15px;">Paste a job description and upload a PDF resume above to get started.</div>
        </div>
        """, unsafe_allow_html=True)


# ═══════════════════════════════════════════════
# MODE 2: BATCH COMPARE
# ═══════════════════════════════════════════════
else:
    st.markdown('<div class="panel-title" style="margin-bottom:12px;">📋 Job Description</div>', unsafe_allow_html=True)
    job_description = st.text_area(
        "JD", label_visibility="collapsed",
        placeholder="Paste the job description here…",
        height=160
    )

    st.markdown('<div class="panel-title" style="margin-top:20px;margin-bottom:12px;">📄 Upload Multiple Resumes (PDF)</div>', unsafe_allow_html=True)
    resume_files = st.file_uploader(
        "Resumes", type=["pdf"],
        accept_multiple_files=True,
        label_visibility="collapsed"
    )

    if resume_files and job_description:
        with st.spinner(f"⚡ Analysing {len(resume_files)} resume(s)…"):
            resumes_data = [
                {"name": f.name.replace(".pdf", ""), "text": extract_text(f)}
                for f in resume_files
            ]
            rankings = rank_resumes(resumes_data, job_description.lower())

        st.markdown('<div class="div"></div>', unsafe_allow_html=True)
        st.markdown('<div class="panel-title" style="font-size:18px;">🏆 Candidate Rankings</div>', unsafe_allow_html=True)
        st.markdown('<p style="color:#50508a;font-size:13px;margin-bottom:20px;">Sorted by combined score (60% skill match + 40% ATS).</p>', unsafe_allow_html=True)

        # Header row
        st.markdown("""
        <div class="rank-row" style="background:transparent;border-color:#1a1a40;">
            <span style="color:#50508a;font-size:11px;">#</span>
            <span style="color:#50508a;font-size:11px;font-weight:700;">CANDIDATE</span>
            <span style="color:#50508a;font-size:11px;text-align:center;">SKILL %</span>
            <span style="color:#50508a;font-size:11px;text-align:center;">ATS %</span>
            <span style="color:#50508a;font-size:11px;text-align:center;">COMBINED</span>
            <span style="color:#50508a;font-size:11px;text-align:center;">SENIORITY</span>
        </div>
        """, unsafe_allow_html=True)

        for idx, r in enumerate(rankings, 1):
            comb_color = ats_color(r["combined"])
            medal = {1: "🥇", 2: "🥈", 3: "🥉"}.get(idx, f"#{idx}")
            st.markdown(f"""
            <div class="rank-row">
                <span class="rank-num">{medal}</span>
                <span class="rank-name">{r['name']}</span>
                <span class="rank-val" style="color:#60a5fa;">{r['skill_match']}%</span>
                <span class="rank-val" style="color:#c084fc;">{r['ats_score']}%</span>
                <span class="rank-val" style="color:{comb_color};font-size:16px;">{r['combined']}%</span>
                <span class="rank-val"><span class="chip gray" style="font-size:11px;">{r['seniority'].title()}</span></span>
            </div>
            """, unsafe_allow_html=True)

        # Detailed expandable per candidate
        st.markdown('<div class="div"></div>', unsafe_allow_html=True)
        st.markdown('<div class="panel-title">📋 Detailed Breakdown</div>', unsafe_allow_html=True)
        for r in rankings:
            with st.expander(f"👤 {r['name']}  —  {r['combined']}% combined"):
                d1, d2 = st.columns(2)
                with d1:
                    st.markdown('<div class="panel-title" style="font-size:12px;">✅ Matched Skills</div>', unsafe_allow_html=True)
                    st.markdown(chips_html(r["matched"], "green"), unsafe_allow_html=True)
                with d2:
                    st.markdown('<div class="panel-title" style="font-size:12px;">❌ Missing Skills</div>', unsafe_allow_html=True)
                    st.markdown(chips_html(r["missing"], "red"), unsafe_allow_html=True)

        # Download rankings
        st.markdown('<div class="div"></div>', unsafe_allow_html=True)
        st.download_button(
            label="⬇️ Download Rankings (JSON)",
            data=json.dumps(rankings, indent=2),
            file_name="candidate_rankings.json",
            mime="application/json"
        )

    else:
        st.markdown("""
        <div style="text-align:center;padding:64px 24px;background:#0d0d1c;border:2px dashed #1a1a36;border-radius:20px;">
            <div style="font-size:56px;margin-bottom:16px;opacity:0.4;">📊</div>
            <div style="font-family:'Syne',sans-serif;font-size:22px;font-weight:700;color:#c8c8e8;margin-bottom:8px;">Batch Mode</div>
            <div style="color:#40406a;font-size:15px;">Paste a job description and upload multiple PDF resumes to rank candidates.</div>
        </div>
        """, unsafe_allow_html=True)


# ─────────────────────────────────────────────
# FOOTER
# ─────────────────────────────────────────────
st.markdown("""
<div class="div"></div>
<div style="text-align:center;padding:20px;color:#30305a;font-size:13px;">
    <span style="font-family:'Syne',sans-serif;font-weight:700;
          background:linear-gradient(120deg,#6c63ff,#c084fc);
          -webkit-background-clip:text;-webkit-text-fill-color:transparent;
          background-clip:text;">ResumeAI Pro</span>
    &nbsp;·&nbsp; Intelligent Hiring Platform
</div>
""", unsafe_allow_html=True)