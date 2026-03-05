import os
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psycopg2
import json
from collections import Counter

def _secret(section, key):
    """Lit depuis st.secrets (local) ou variables d'env (Render)."""
    try:
        return st.secrets[section][key]
    except Exception:
        return os.environ.get(f"APP_{section.upper()}_{key.upper()}", "").strip()

# ─── Config ────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="OMDIE – KPIs Répondants",
    layout="wide",
)

# ─── Auth ──────────────────────────────────────────────────────────────────────
def check_password():
    if st.session_state.get("authenticated"):
        return True

    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; background-color: #f9fafb; }
    .login-box {
        max-width: 380px; margin: 80px auto 0; padding: 40px 36px;
        background: #fff; border: 1px solid #e5e7eb; border-radius: 16px;
        box-shadow: 0 4px 24px rgba(0,0,0,0.07);
    }
    .login-title { font-size: 22px; font-weight: 700; color: #111827; margin-bottom: 4px; }
    .login-sub   { font-size: 13px; color: #6b7280; margin-bottom: 24px; }
    </style>
    <div class="login-box">
        <div class="login-title">OMDIE</div>
        <div class="login-sub">Tableau de bord — accès restreint</div>
    </div>
    """, unsafe_allow_html=True)

    with st.form("login_form"):
        username = st.text_input("Identifiant")
        password = st.text_input("Mot de passe", type="password")
        submitted = st.form_submit_button("Se connecter", use_container_width=True)

    if submitted:
        if (username == _secret("auth", "username") and
                password == _secret("auth", "password")):
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("Identifiants incorrects.")

    return False

if not check_password():
    st.stop()

# ─── App ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Inter', sans-serif;
    background-color: #ffffff;
    color: #111827;
}

.block-container { padding-top: 5rem !important; max-width: 1200px; }

/* ── Toolbar Streamlit ── */
[data-testid="stToolbar"] {
    top: 0 !important;
    right: 0 !important;
    padding: 1rem !important;
    z-index: 999 !important;
}

/* ── Header ── */
.omdie-header {
    background: linear-gradient(135deg, #004144 0%, #09191A 60%, #18181B 100%);
    border-radius: 16px;
    padding: 32px 40px 28px;
    margin-bottom: 2rem;
    display: flex;
    flex-direction: column;
    gap: 6px;
}
.omdie-title {
    color: #ffffff;
    font-size: 28px;
    font-weight: 700;
    letter-spacing: -0.5px;
    margin: 0;
    line-height: 1.2;
}
.omdie-header p {
    color: #A7F0BA;
    font-size: 13px;
    margin: 0;
    font-weight: 400;
}

/* ── Section titles ── */
.section-header {
    display: flex;
    align-items: center;
    gap: 12px;
    margin: 2rem 0 0.4rem 0;
}
.section-badge {
    background: #DFEFE1;
    color: #004144;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 20px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}
.section-title {
    font-size: 17px;
    font-weight: 600;
    color: #111827;
    margin: 0;
}
.section-caption {
    font-size: 12.5px;
    color: #6b7280;
    margin: 0 0 1rem 0;
    padding-left: 2px;
}
.section-divider {
    border: none;
    border-top: 1px solid #f3f4f6;
    margin: 2.5rem 0 0 0;
}

/* ── Metric cards ── */
[data-testid="metric-container"] {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 14px;
    padding: 20px 22px 16px !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.05);
    transition: box-shadow 0.2s;
}
[data-testid="metric-container"]:hover {
    box-shadow: 0 4px 12px rgba(0,0,0,0.08);
}
[data-testid="metric-container"] [data-testid="stMetricLabel"] {
    font-size: 12px !important;
    font-weight: 600;
    color: #6b7280 !important;
    text-transform: uppercase;
    letter-spacing: 0.6px;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 30px !important;
    font-weight: 700;
    color: #111827 !important;
    line-height: 1.2;
}
[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    font-size: 13px !important;
}

/* ── Chart wrapper ── */
.chart-card {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 14px;
    padding: 4px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
    margin-bottom: 1rem;
}

/* ── Misc ── */
[data-testid="stDecoration"] { display: none; }
footer { display: none; }
#MainMenu { display: none; }
</style>
""", unsafe_allow_html=True)

DEPT_TO_REGION = {
    "01": "Auvergne-Rhône-Alpes",
    "02": "Hauts-de-France",
    "05": "Provence-Alpes-Côte d'Azur",
    "06": "Provence-Alpes-Côte d'Azur",
    "17": "Nouvelle-Aquitaine",
    "30": "Occitanie",
    "31": "Occitanie",
    "34": "Occitanie",
    "38": "Auvergne-Rhône-Alpes",
    "42": "Auvergne-Rhône-Alpes",
    "44": "Pays de la Loire",
    "45": "Centre-Val de Loire",
    "47": "Nouvelle-Aquitaine",
    "49": "Pays de la Loire",
    "53": "Pays de la Loire",
    "54": "Grand Est",
    "56": "Bretagne",
    "59": "Hauts-de-France",
    "64": "Nouvelle-Aquitaine",
    "66": "Occitanie",
    "67": "Grand Est",
    "68": "Grand Est",
    "69": "Auvergne-Rhône-Alpes",
    "75": "Île-de-France",
    "78": "Île-de-France",
    "79": "Nouvelle-Aquitaine",
    "82": "Occitanie",
    "91": "Île-de-France",
    "92": "Île-de-France",
    "93": "Île-de-France",
    "95": "Île-de-France",
    "973": "Guyane",
}

SECTEUR_LABELS = {
    "CONSEIL": "Conseil",
    "COMMERCE": "Commerce",
    "IT": "IT / Tech",
    "INDUSTRIE": "Industrie",
    "CONSTRUCTION": "Construction / BTP",
    "AUTRE": "Autre",
    "TOURISME": "Tourisme / Hôtellerie",
    "SANTE": "Santé",
    "BANQUE": "Banque / Finance",
    "TRANSPORT": "Transport / Logistique",
    "EDUCATION": "Éducation",
    "COMMUNICATION": "Communication / Médias",
    "AGRI": "Agriculture",
}

ROLE_LABELS = {
    "DG": "DG / PDG / CEO",
    "DSI": "DSI / CTO",
    "CDO": "CDO / Resp. Data",
    "DIR_OPERATIONS": "Dir. Opérations",
    "DIR_MARKETING": "Dir. Marketing",
    "DAF": "DAF / Dir. Finance",
    "DIR_COMMERCIAL": "Dir. Commercial",
    "DIR_BU": "Dir. BU",
    "AUTRE": "Autre",
}

# ─── DB ────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def load_data():
    conn = psycopg2.connect(
        host=_secret("database", "host"),
        port=int(_secret("database", "port")),
        dbname=_secret("database", "dbname"),
        user=_secret("database", "user"),
        password=_secret("database", "password"),
        sslmode="require",
        connect_timeout=15,
    )
    cur = conn.cursor()

    # ── FormSession ──────────────────────────────────────────────────────────
    cur.execute("""
        SELECT submitted, "lastPageCode",
               CASE WHEN email IS NULL OR email = '' THEN false ELSE true END AS has_email
        FROM public."FormSession"
    """)
    sessions_raw = cur.fetchall()

    # ── Submissions & Users ──────────────────────────────────────────────────
    cur.execute("""
        SELECT s."userId", s.branch
        FROM public."Submission" s
    """)
    submissions_raw = cur.fetchall()

    # ── Answers ──────────────────────────────────────────────────────────────
    cur.execute("""
        SELECT a."questionCode", a.value, s."userId"
        FROM public."Answer" a
        JOIN public."Submission" s ON s.id = a."submissionId"
        WHERE a."questionCode" IN ('Q2_SECTEUR','Q3_DEPARTEMENT','Q4_ROLES')
    """)
    answers_raw = cur.fetchall()

    # ── Répondants par organisation (toutes, même à 0) ───────────────────────
    cur.execute("""
        SELECT
            o.name AS organisation,
            COUNT(DISTINCT s."userId") AS nb_repondants,
            COUNT(s.id) AS nb_formulaires
        FROM public."Organization" o
        LEFT JOIN public."Admin" a ON a."organizationId" = o.id
        LEFT JOIN public."AdminLink" al ON al."adminId" = a.id
        LEFT JOIN public."Submission" s ON s."adminLinkId" = al.id
        GROUP BY o.name
        ORDER BY nb_repondants DESC, o.name
    """)
    orga_raw = cur.fetchall()

    cur.execute("""
        SELECT COUNT(DISTINCT "userId"), COUNT(*)
        FROM public."Submission"
        WHERE "adminLinkId" IS NULL
    """)
    orga_sans_lien = cur.fetchone()

    conn.close()
    return sessions_raw, submissions_raw, answers_raw, orga_raw, orga_sans_lien


sessions_raw, submissions_raw, answers_raw, orga_raw, orga_sans_lien = load_data()

# ─── FormSession ───────────────────────────────────────────────────────────────
def categorize_session(submitted, last_page, has_email):
    if submitted:
        return "Terminé"
    if last_page == "page-1-email" and not has_email:
        return "Abandonné — page email\n(sans identification)"
    return "Abandonné — en cours\n(avec email)"

session_cats = [categorize_session(*r) for r in sessions_raw]
session_counts = Counter(session_cats)

CAT_COLORS = {
    "Terminé": "#22c55e",
    "Abandonné — en cours\n(avec email)": "#f59e0b",
    "Abandonné — page email\n(sans identification)": "#e5e7eb",
}

# ─── Submissions ───────────────────────────────────────────────────────────────
df_sub = pd.DataFrame(submissions_raw, columns=["userId", "branch"])
total_submissions = len(df_sub)
branch_counts = df_sub["branch"].value_counts()

forms_per_user = df_sub.groupby("userId").size()
one_form = (forms_per_user == 1).sum()
two_forms = (forms_per_user == 2).sum()
total_users = len(forms_per_user)

# ─── Answers ───────────────────────────────────────────────────────────────────
df_ans = pd.DataFrame(answers_raw, columns=["questionCode", "value", "userId"])

# Déduplique par userId (1 réponse par user, prend la première occurrence)
def dedup_answers(code):
    return (
        df_ans[df_ans["questionCode"] == code]
        .drop_duplicates(subset="userId")
    )

# Secteur
df_secteur = dedup_answers("Q2_SECTEUR")
df_secteur["label"] = df_secteur["value"].map(lambda v: SECTEUR_LABELS.get(v, v))
secteur_counts = df_secteur["label"].value_counts().reset_index()
secteur_counts.columns = ["Secteur", "Répondants"]

# Département → Région
df_dept = dedup_answers("Q3_DEPARTEMENT")
df_dept["region"] = df_dept["value"].map(lambda v: DEPT_TO_REGION.get(str(v).strip(), "Autre / Inconnu"))
region_counts = df_dept["region"].value_counts().reset_index()
region_counts.columns = ["Région", "Répondants"]

# Rôle – nettoie les valeurs JSON parasites
def clean_role(v):
    v = str(v).strip()
    if v.startswith("["):
        try:
            parsed = json.loads(v)
            v = parsed[0] if parsed else v
        except Exception:
            pass
    return ROLE_LABELS.get(v, v)

df_role = dedup_answers("Q4_ROLES")
df_role = df_role.copy()
df_role["label"] = df_role["value"].map(clean_role)
role_counts = df_role["label"].value_counts().reset_index()
role_counts.columns = ["Rôle", "Répondants"]

# ─── Helpers graphiques ────────────────────────────────────────────────────────
CHART_FONT = dict(family="Inter, sans-serif", color="#111827", size=13)

def _base_layout(height, t=20, b=16, l=12, r=48):
    return dict(
        height=height,
        margin=dict(t=t, b=b, l=l, r=r),
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        font=CHART_FONT,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False, showline=False),
        yaxis=dict(showgrid=False, showline=False, tickfont=dict(size=13, color="#374151")),
    )

def _donut_layout(title, height=320):
    return dict(
        title=dict(text=title, font=dict(family="Inter, sans-serif", size=14, color="#374151"), x=0.5, xanchor="center"),
        showlegend=False,
        height=height,
        margin=dict(t=44, b=16, l=16, r=16),
        paper_bgcolor="#ffffff",
        font=CHART_FONT,
    )

def _hbar(df, x, y, color, height):
    df_s = df.sort_values(x)
    fig = go.Figure(go.Bar(
        x=df_s[x],
        y=df_s[y],
        orientation="h",
        marker=dict(color=color, line=dict(width=0)),
        text=df_s[x],
        textposition="outside",
        textfont=dict(size=13, color="#111827", family="Inter, sans-serif"),
        cliponaxis=False,
    ))
    fig.update_layout(**_base_layout(height))
    return fig

def _section(badge, title, caption="", divider=True):
    hr = '<hr class="section-divider"/>' if divider else ""
    st.markdown(f"""
    {hr}
    <div class="section-header">
        <span class="section-badge">{badge}</span>
        <p class="section-title">{title}</p>
    </div>
    {"" if not caption else f'<p class="section-caption">{caption}</p>'}
    """, unsafe_allow_html=True)

# ─── UI ────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="omdie-header">
    <div class="omdie-title">OMDIE — Tableau de bord répondants</div>
    <p>Données issues de la base Supabase &nbsp;·&nbsp; Actualisation toutes les 5 min</p>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════
# BLOC 1 — Complétion des formulaires
# ══════════════════════════════════════════════════════════
_section("01", "Complétion des sessions",
         "En compte depuis le mardi 24/02 · Basé sur la table FormSession. Les sessions bloquées à la page email sans identification sont isolées.",
         divider=False)

total_sessions = len(sessions_raw)
finished       = session_counts.get("Terminé", 0)
dropped_email  = session_counts.get("Abandonné — page email\n(sans identification)", 0)
dropped_inprog = session_counts.get("Abandonné — en cours\n(avec email)", 0)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Sessions totales", total_sessions)
col2.metric("Terminées", finished, f"{finished/total_sessions:.0%}", delta_color="normal")
col3.metric("Abandonnées", dropped_inprog, f"{dropped_inprog/total_sessions:.0%}", delta_color="inverse")
col4.metric("Page email (sans id.)", dropped_email, f"{dropped_email/total_sessions:.0%}",
            delta_color="off",
            help="Arrivées sur la page email sans s'identifier — catégorie isolée.")

st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

fig_session = go.Figure(go.Pie(
    labels=["Terminé", "Abandonné (en cours)", "Page email sans id."],
    values=[finished, dropped_inprog, dropped_email],
    hole=0.58,
    marker=dict(
        colors=["#A7F0BA", "#f59e0b", "#e5e7eb"],
        line=dict(color="#ffffff", width=3),
    ),
    textinfo="label+percent",
    textfont=dict(size=13, family="Inter, sans-serif"),
    pull=[0.04, 0, 0],
    direction="clockwise",
))
fig_session.update_layout(**_donut_layout("", height=300))
st.plotly_chart(fig_session, use_container_width=True)

# ══════════════════════════════════════════════════════════
# BLOC 2 — Répondants & parcours
# ══════════════════════════════════════════════════════════
_section("02", "Répondants & parcours",
         f"{total_users} répondants uniques · {total_submissions} formulaires complétés.")

colA, colB, colC, colD = st.columns(4)
colA.metric("Répondants uniques", total_users)
colB.metric("Formulaires complétés", total_submissions)
colC.metric("Parcours DATA", branch_counts.get("DATA", 0),
            f"{branch_counts.get('DATA',0)/total_submissions:.0%}")
colD.metric("Parcours IA", branch_counts.get("IA", 0),
            f"{branch_counts.get('IA',0)/total_submissions:.0%}")

st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)
col_1f, col_2f = st.columns(2)

with col_1f:
    fig_forms = go.Figure(go.Pie(
        labels=["1 parcours", "2 parcours"],
        values=[one_form, two_forms],
        hole=0.58,
        marker=dict(colors=["#004144", "#DFEFE1"], line=dict(color="#ffffff", width=3)),
        textinfo="label+percent+value",
        textfont=dict(size=13, family="Inter, sans-serif"),
    ))
    fig_forms.update_layout(**_donut_layout("Parcours par répondant"))
    st.plotly_chart(fig_forms, use_container_width=True)

with col_2f:
    fig_branch = go.Figure(go.Pie(
        labels=["DATA", "IA"],
        values=[branch_counts.get("DATA", 0), branch_counts.get("IA", 0)],
        hole=0.58,
        marker=dict(colors=["#A7F0BA", "#004144"], line=dict(color="#ffffff", width=3)),
        textinfo="label+percent+value",
        textfont=dict(size=13, family="Inter, sans-serif"),
    ))
    fig_branch.update_layout(**_donut_layout("Répartition DATA / IA"))
    st.plotly_chart(fig_branch, use_container_width=True)

# ══════════════════════════════════════════════════════════
# BLOC 3 — Profil des répondants
# ══════════════════════════════════════════════════════════
_section("03", "Profil des répondants",
         "Dédupliqué par répondant (1 réponse par personne) · source : réponses au formulaire.")

col_sect, col_role = st.columns(2)
with col_sect:
    fig_sect = _hbar(secteur_counts, "Répondants", "Secteur", "#004144", 420)
    fig_sect.update_layout(title=dict(text="Par secteur d'activité",
        font=dict(size=13, color="#6b7280", family="Inter, sans-serif")), margin_t=36)
    st.plotly_chart(fig_sect, use_container_width=True)

with col_role:
    fig_role = _hbar(role_counts, "Répondants", "Rôle", "#A7F0BA", 420)
    fig_role.update_layout(title=dict(text="Par poste / fonction",
        font=dict(size=13, color="#6b7280", family="Inter, sans-serif")), margin_t=36)
    st.plotly_chart(fig_role, use_container_width=True)

fig_region = _hbar(region_counts, "Répondants", "Région", "#004144",
                   max(340, len(region_counts) * 50 + 80))
fig_region.update_layout(title=dict(text="Par région (via département déclaré)",
    font=dict(size=13, color="#6b7280", family="Inter, sans-serif")), margin_t=36)
st.plotly_chart(fig_region, use_container_width=True)

# ══════════════════════════════════════════════════════════
# BLOC 4 — Répondants par organisation
# ══════════════════════════════════════════════════════════
_section("04", "Répondants par organisation partenaire",
         "Chaîne : Submission → AdminLink → Admin → Organisation.")

df_orga = pd.DataFrame(orga_raw, columns=["Organisation", "Répondants", "Formulaires"])
sans_repondants, sans_formulaires = orga_sans_lien

df_public = pd.DataFrame([{
    "Organisation": "Public (accès direct)",
    "Répondants": int(sans_repondants),
    "Formulaires": int(sans_formulaires),
}])
df_orga_full = pd.concat([df_orga, df_public], ignore_index=True)
orgas_actives = (df_orga["Répondants"] > 0).sum()

col_o1, col_o2, col_o3, col_o4 = st.columns(4)
col_o1.metric("Organisations total", len(df_orga))
col_o2.metric("Organisations actives", int(orgas_actives))
col_o3.metric("Répondants via orga", int(df_orga["Répondants"].sum()))
col_o4.metric("Répondants publics", int(sans_repondants),
              help="Accès direct sans lien organisation.")

st.markdown("<div style='height:1rem'></div>", unsafe_allow_html=True)

# Camembert
df_pie = df_orga_full[df_orga_full["Répondants"] > 0].copy()
PALETTE = ["#004144","#A7F0BA","#DFEFE1","#09191A","#18181B","#004144","#A7F0BA","#DFEFE1","#09191A","#18181B"]
colors_pie = [
    "#9ca3af" if row["Organisation"] == "Public (accès direct)"
    else PALETTE[i % len(PALETTE)]
    for i, (_, row) in enumerate(df_pie.iterrows())
]

col_pie, col_bar = st.columns([1, 1])

with col_pie:
    fig_pie_orga = go.Figure(go.Pie(
        labels=df_pie["Organisation"],
        values=df_pie["Répondants"],
        hole=0.52,
        marker=dict(colors=colors_pie, line=dict(color="#ffffff", width=3)),
        textinfo="label+percent",
        textfont=dict(size=12, family="Inter, sans-serif"),
        hovertemplate="<b>%{label}</b><br>%{value} répondants · %{percent}<extra></extra>",
    ))
    fig_pie_orga.update_layout(**_donut_layout("Répartition par organisation", height=400))
    st.plotly_chart(fig_pie_orga, use_container_width=True)

with col_bar:
    df_orga_s = df_orga_full.sort_values("Répondants")
    bar_colors_orga = [
        "#9ca3af" if row["Organisation"] == "Public (accès direct)"
        else ("#004144" if row["Répondants"] > 0 else "#e5e7eb")
        for _, row in df_orga_s.iterrows()
    ]
    fig_orga = go.Figure(go.Bar(
        x=df_orga_s["Répondants"],
        y=df_orga_s["Organisation"],
        orientation="h",
        marker=dict(color=bar_colors_orga, line=dict(width=0)),
        text=df_orga_s["Répondants"],
        textposition="outside",
        textfont=dict(size=13, color="#111827", family="Inter, sans-serif"),
        customdata=df_orga_s["Formulaires"],
        hovertemplate="<b>%{y}</b><br>%{x} répondants · %{customdata} formulaires<extra></extra>",
        cliponaxis=False,
    ))
    fig_orga.update_layout(
        **_base_layout(max(400, len(df_orga_full) * 48 + 80)),
        title=dict(text="Toutes les organisations (y compris à 0)",
                   font=dict(size=13, color="#6b7280", family="Inter, sans-serif")),
    )
    fig_orga.update_layout(margin_t=36)
    st.plotly_chart(fig_orga, use_container_width=True)

st.markdown("<div style='height:2rem'></div>", unsafe_allow_html=True)
