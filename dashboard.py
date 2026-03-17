import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import psycopg2
import json
import base64
from collections import Counter
from datetime import datetime
from pathlib import Path

def _secret(section, key):
    return st.secrets[section][key]

def _img_b64(path) -> str:
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()

# ─── Config ────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="OMDIE – Rapport répondants",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─── CSS ───────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

html, body, [class*="css"], .stApp {
    font-family: 'Inter', sans-serif;
    background-color: #f8fafc;
    color: #111827;
}

/* ── Main content area ── */
.block-container {
    padding-top: 2rem !important;
    padding-left: 2rem !important;
    padding-right: 2rem !important;
    max-width: 1300px;
}

/* ── Sidebar ── */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #004144 0%, #09191A 60%, #18181B 100%) !important;
    border-right: none !important;
    overflow: hidden !important;
}
[data-testid="stSidebar"] > div:first-child {
    overflow: hidden !important;
}
[data-testid="stSidebar"] * { color: #ffffff !important; }
[data-testid="stSidebarCollapsedControl"],
[data-testid="stSidebarCollapsedControl"] * { color: inherit !important; }
[data-testid="stSidebarNav"] { display: none; }

/* ── Bouton réouverture sidebar ── */
[data-testid="stSidebarCollapsedControl"] {
    background: #09191A !important;
    border-radius: 0 8px 8px 0 !important;
    box-shadow: 2px 0 8px rgba(0,0,0,0.4) !important;
}
[data-testid="stSidebarCollapsedControl"] svg {
    color: #ffffff !important;
    fill: #ffffff !important;
}

/* Logo sidebar */
.sidebar-logo {
    width: 90px;
    display: block;
    margin: 0 auto 8px auto;
}
.sidebar-brand {
    text-align: center;
    font-size: 11px;
    font-weight: 600;
    color: #A7F0BA !important;
    letter-spacing: 1.5px;
    text-transform: uppercase;
    margin-bottom: 2rem;
}
.sidebar-date {
    text-align: center;
    font-size: 10.5px;
    color: rgba(167,240,186,0.6) !important;
    margin-top: 0.2rem;
}

/* Nav items */
.nav-item {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 10px 16px;
    border-radius: 10px;
    margin-bottom: 4px;
    cursor: pointer;
    transition: background 0.15s;
}
.nav-item:hover { background: rgba(167,240,186,0.12); }
.nav-item.active {
    background: rgba(167,240,186,0.18);
    border-left: 3px solid #A7F0BA;
}
.nav-num {
    font-size: 10px;
    font-weight: 700;
    color: #A7F0BA !important;
    background: rgba(167,240,186,0.15);
    padding: 2px 7px;
    border-radius: 20px;
    letter-spacing: 0.5px;
}
.nav-label {
    font-size: 13px;
    font-weight: 500;
    color: #ffffff !important;
}

/* Sidebar radio hack */
[data-testid="stSidebar"] .stRadio > div {
    gap: 2px !important;
}
[data-testid="stSidebar"] .stRadio label {
    background: transparent !important;
    border: none !important;
    padding: 10px 16px !important;
    border-radius: 10px !important;
    font-size: 13px !important;
    font-weight: 500 !important;
    color: #ffffff !important;
    cursor: pointer !important;
    transition: background 0.15s !important;
    width: 100% !important;
}
[data-testid="stSidebar"] .stRadio label:hover {
    background: rgba(167,240,186,0.12) !important;
}
[data-testid="stSidebar"] .stRadio label[data-baseweb="radio"] input:checked + div + div,
[data-testid="stSidebar"] .stRadio [aria-checked="true"] {
    background: rgba(167,240,186,0.18) !important;
}
[data-testid="stSidebar"] .stRadio div[role="radiogroup"] label[data-checked="true"] {
    background: rgba(167,240,186,0.18) !important;
    border-left: 3px solid #A7F0BA !important;
}
/* Hide only the radio circle dot, keep the label text */
[data-testid="stSidebar"] .stRadio div[role="radio"] { display: none; }

/* Sidebar divider */
.sidebar-divider {
    border: none;
    border-top: 1px solid rgba(167,240,186,0.15);
    margin: 1.2rem 0;
}
.sidebar-section-label {
    font-size: 10px !important;
    font-weight: 700 !important;
    color: rgba(167,240,186,0.5) !important;
    text-transform: uppercase !important;
    letter-spacing: 1.2px !important;
    padding: 0 16px !important;
    margin-bottom: 6px !important;
}

/* Selectbox filtre dans sidebar */
[data-testid="stSidebar"] [data-testid="stSelectbox"] > div > div {
    background: rgba(167,240,186,0.1) !important;
    border: 1px solid rgba(167,240,186,0.3) !important;
    border-radius: 10px !important;
    color: #ffffff !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg {
    fill: #A7F0BA !important;
}
[data-testid="stSidebar"] [data-testid="stSelectbox"] span {
    color: #ffffff !important;
    font-size: 13px !important;
}

/* ── Page header ── */
.page-header {
    background: #ffffff;
    border-radius: 16px;
    padding: 24px 32px;
    margin-bottom: 1.5rem;
    display: flex;
    align-items: center;
    justify-content: space-between;
    border: 1px solid #e5e7eb;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
}
.page-title {
    font-size: 22px;
    font-weight: 800;
    color: #09191A;
    margin: 0 0 4px 0;
    letter-spacing: -0.4px;
}
.page-subtitle {
    font-size: 12.5px;
    color: #6b7280;
    margin: 0;
}
.page-badge {
    background: #DFEFE1;
    color: #004144;
    font-size: 11px;
    font-weight: 700;
    padding: 6px 14px;
    border-radius: 20px;
    letter-spacing: 0.5px;
    text-transform: uppercase;
}

/* ── KPI cards ── */
[data-testid="metric-container"] {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-top: 3px solid #A7F0BA;
    border-radius: 14px;
    padding: 20px 22px 16px !important;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
    transition: box-shadow 0.2s, transform 0.15s;
}
[data-testid="metric-container"]:hover {
    box-shadow: 0 6px 20px rgba(0,65,68,0.09);
    transform: translateY(-2px);
}
[data-testid="metric-container"] [data-testid="stMetricLabel"] {
    font-size: 11px !important;
    font-weight: 700 !important;
    color: #6b7280 !important;
    text-transform: uppercase;
    letter-spacing: 0.8px;
}
[data-testid="metric-container"] [data-testid="stMetricValue"] {
    font-size: 32px !important;
    font-weight: 800 !important;
    color: #09191A !important;
    line-height: 1.1;
}
[data-testid="metric-container"] [data-testid="stMetricDelta"] {
    font-size: 12px !important;
}

/* ── Chart card ── */
.chart-card {
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 14px;
    padding: 4px;
    box-shadow: 0 1px 4px rgba(0,0,0,0.04);
    margin-bottom: 1rem;
}

/* ── Section label ── */
.section-label {
    font-size: 11px;
    font-weight: 700;
    color: #004144;
    text-transform: uppercase;
    letter-spacing: 0.8px;
    margin: 1.5rem 0 0.8rem 0;
    display: flex;
    align-items: center;
    gap: 8px;
}
.section-label::after {
    content: "";
    flex: 1;
    height: 1px;
    background: #e5e7eb;
}

/* ── Misc ── */
[data-testid="stDecoration"] { display: none; }
footer { display: none; }
#MainMenu { display: none; }
[data-testid="stAppDeployButton"] { display: none; }
[data-testid="stToolbarActions"] { display: none; }
/* header : masquer tout sauf le bouton expand sidebar */
[data-testid="stHeader"] { background: transparent !important; box-shadow: none !important; }
/* bouton expand sidebar — le vrai sélecteur */
[data-testid="stExpandSidebarButton"] {
    visibility: visible !important;
    display: flex !important;
    opacity: 1 !important;
    pointer-events: all !important;
    background: #09191A !important;
    border-radius: 0 8px 8px 0 !important;
    box-shadow: 2px 0 8px rgba(0,0,0,0.4) !important;
}
[data-testid="stExpandSidebarButton"] span,
[data-testid="stExpandSidebarButton"] svg {
    color: #ffffff !important;
    fill: #ffffff !important;
}


/* ── Footer ── */
.page-footer {
    text-align: center;
    font-size: 11px;
    color: #9ca3af;
    margin-top: 2rem;
    padding-top: 1rem;
    border-top: 1px solid #f3f4f6;
}

/* ── Scroll indicator (fixed) ── */
.scroll-indicator {
    position: fixed;
    bottom: 24px;
    left: calc(50% + 140px);
    transform: translateX(-50%);
    z-index: 9998;
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
    pointer-events: none;
    animation: fadeInBounce 4s ease-in-out forwards;
}
.scroll-indicator span {
    font-size: 10px;
    color: #004144;
    font-weight: 600;
    letter-spacing: 0.8px;
    text-transform: uppercase;
    background: rgba(223,239,225,0.9);
    padding: 2px 10px;
    border-radius: 20px;
}
@keyframes fadeInBounce {
    0%   { opacity: 0; transform: translateX(-50%) translateY(0); }
    15%  { opacity: 1; }
    45%  { transform: translateX(-50%) translateY(0); }
    55%  { transform: translateX(-50%) translateY(7px); }
    65%  { transform: translateX(-50%) translateY(0); }
    75%  { transform: translateX(-50%) translateY(5px); }
    85%  { transform: translateX(-50%) translateY(0); opacity: 1; }
    100% { opacity: 0; transform: translateX(-50%) translateY(0); }
}
</style>
""", unsafe_allow_html=True)


# ─── Dictionnaires ──────────────────────────────────────────────────────────────
DEPT_TO_REGION = {
    "01":"Auvergne-Rhône-Alpes","02":"Hauts-de-France","05":"Provence-Alpes-Côte d'Azur",
    "06":"Provence-Alpes-Côte d'Azur","17":"Nouvelle-Aquitaine","30":"Occitanie",
    "31":"Occitanie","34":"Occitanie","38":"Auvergne-Rhône-Alpes","42":"Auvergne-Rhône-Alpes",
    "44":"Pays de la Loire","45":"Centre-Val de Loire","47":"Nouvelle-Aquitaine",
    "49":"Pays de la Loire","53":"Pays de la Loire","54":"Grand Est","56":"Bretagne",
    "59":"Hauts-de-France","64":"Nouvelle-Aquitaine","66":"Occitanie","67":"Grand Est",
    "68":"Grand Est","69":"Auvergne-Rhône-Alpes","75":"Île-de-France","78":"Île-de-France",
    "79":"Nouvelle-Aquitaine","82":"Occitanie","91":"Île-de-France","92":"Île-de-France",
    "93":"Île-de-France","95":"Île-de-France","973":"Guyane",
}
SECTEUR_LABELS = {
    "CONSEIL":"Conseil","COMMERCE":"Commerce","IT":"IT / Tech","INDUSTRIE":"Industrie",
    "CONSTRUCTION":"Construction / BTP","AUTRE":"Autre","TOURISME":"Tourisme / Hôtellerie",
    "SANTE":"Santé","BANQUE":"Banque / Finance","TRANSPORT":"Transport / Logistique",
    "EDUCATION":"Éducation","COMMUNICATION":"Communication / Médias","AGRI":"Agriculture",
}
ROLE_LABELS = {
    "DG":"DG / PDG / CEO","DSI":"DSI / CTO","CDO":"CDO / Resp. Data",
    "DIR_OPERATIONS":"Dir. Opérations","DIR_MARKETING":"Dir. Marketing",
    "DAF":"DAF / Dir. Finance","DIR_COMMERCIAL":"Dir. Commercial","DIR_BU":"Dir. BU","AUTRE":"Autre",
}

# ─── DB ────────────────────────────────────────────────────────────────────────
@st.cache_data(ttl=300)
def load_data():
    conn = psycopg2.connect(
        host=_secret("database","host"), port=int(_secret("database","port")),
        dbname=_secret("database","dbname"), user=_secret("database","user"),
        password=_secret("database","password"), sslmode="require", connect_timeout=15,
    )
    cur = conn.cursor()

    cur.execute("""
        SELECT submitted, "lastPageCode",
               CASE WHEN email IS NULL OR email = '' THEN false ELSE true END AS has_email,
               "createdAt"
        FROM public."FormSession"
    """)
    sessions_raw = cur.fetchall()

    cur.execute("""
        SELECT s."userId", s.branch, COALESCE(o.name, 'Public (accès direct)') AS organisation
        FROM public."Submission" s
        LEFT JOIN public."AdminLink" al ON al.id = s."adminLinkId"
        LEFT JOIN public."Admin" a ON a.id = al."adminId"
        LEFT JOIN public."Organization" o ON o.id = a."organizationId"
    """)
    submissions_raw = cur.fetchall()

    cur.execute("""
        SELECT a."questionCode", a.value, s."userId"
        FROM public."Answer" a
        JOIN public."Submission" s ON s.id = a."submissionId"
        WHERE a."questionCode" IN ('Q2_SECTEUR','Q3_DEPARTEMENT','Q4_ROLES')
    """)
    answers_raw = cur.fetchall()

    cur.execute("""
        SELECT o.name, COUNT(DISTINCT s."userId"), COUNT(s.id)
        FROM public."Organization" o
        LEFT JOIN public."Admin" a ON a."organizationId" = o.id
        LEFT JOIN public."AdminLink" al ON al."adminId" = a.id
        LEFT JOIN public."Submission" s ON s."adminLinkId" = al.id
        GROUP BY o.name ORDER BY 2 DESC, o.name
    """)
    orga_raw = cur.fetchall()

    cur.execute('SELECT COUNT(DISTINCT "userId"), COUNT(*) FROM public."Submission" WHERE "adminLinkId" IS NULL')
    orga_sans_lien = cur.fetchone()

    try:
        cur.execute("""
            SELECT o.name, al.label, COUNT(DISTINCT s."userId"), COUNT(s.id)
            FROM public."AdminLink" al
            JOIN public."Admin" a ON a.id = al."adminId"
            JOIN public."Organization" o ON o.id = a."organizationId"
            LEFT JOIN public."Submission" s ON s."adminLinkId" = al.id
            GROUP BY o.name, al.label ORDER BY o.name, 3 DESC
        """)
        links_raw = cur.fetchall()
    except Exception:
        conn.rollback(); links_raw = []

    try:
        cur.execute("""
            SELECT COALESCE(o.name,'Public'), COUNT(DISTINCT u.id),
                   COUNT(DISTINCT CASE WHEN u.phone IS NOT NULL AND u.phone <> '' THEN u.id END)
            FROM public."User" u
            LEFT JOIN public."Submission" s ON s."userId" = u.id
            LEFT JOIN public."AdminLink" al ON al.id = s."adminLinkId"
            LEFT JOIN public."Admin" adm ON adm.id = al."adminId"
            LEFT JOIN public."Organization" o ON o.id = adm."organizationId"
            WHERE u."wantsToBeContacted" = true
            GROUP BY COALESCE(o.name,'Public') ORDER BY 2 DESC
        """)
        leads_raw = cur.fetchall()
    except Exception:
        conn.rollback(); leads_raw = []

    try:
        cur.execute("""
            SELECT u.region, COUNT(DISTINCT u.id)
            FROM public."User" u
            JOIN public."Submission" s ON s."userId" = u.id
            WHERE u.region IS NOT NULL AND u.region <> ''
            GROUP BY u.region
        """)
        region_user_raw = cur.fetchall()
    except Exception:
        conn.rollback()
        region_user_raw = []

    conn.close()
    return sessions_raw, submissions_raw, answers_raw, orga_raw, orga_sans_lien, links_raw, leads_raw, region_user_raw

sessions_raw, submissions_raw, answers_raw, orga_raw, orga_sans_lien, links_raw, leads_raw, region_user_raw = load_data()

# ─── Préparation données ────────────────────────────────────────────────────────
LP_DATE = pd.Timestamp("2026-03-12", tz="UTC")

df_sessions = pd.DataFrame(sessions_raw, columns=["submitted","lastPageCode","has_email","createdAt"])
def _cat(r):
    if r.submitted: return "Terminé"
    if r.lastPageCode == "page-1-email" and not r.has_email: return "Abandonné — page email\n(sans id.)"
    return "Abandonné — en cours\n(avec email)"
df_sessions["cat"] = df_sessions.apply(_cat, axis=1)
df_sessions["periode"] = df_sessions["createdAt"].apply(
    lambda d: "Après LP" if pd.Timestamp(d, tz="UTC") >= LP_DATE else "Avant LP"
)
session_counts = Counter(df_sessions["cat"])

df_sub = pd.DataFrame(submissions_raw, columns=["userId","branch","organisation"])
total_submissions = len(df_sub)
branch_counts = df_sub["branch"].value_counts()
forms_per_user = df_sub.groupby("userId").size()
one_form = (forms_per_user == 1).sum()
two_forms = (forms_per_user == 2).sum()
total_users = len(forms_per_user)

df_ans = pd.DataFrame(answers_raw, columns=["questionCode","value","userId"])
def dedup(code): return df_ans[df_ans["questionCode"]==code].drop_duplicates(subset="userId")

df_secteur = dedup("Q2_SECTEUR").copy()
df_secteur["label"] = df_secteur["value"].map(lambda v: SECTEUR_LABELS.get(v, v))
secteur_counts = df_secteur["label"].value_counts().reset_index()
secteur_counts.columns = ["Secteur","Répondants"]

df_dept = dedup("Q3_DEPARTEMENT").copy()
df_dept["region"] = df_dept["value"].map(lambda v: DEPT_TO_REGION.get(str(v).strip(),"Autre / Inconnu"))
region_counts = df_dept["region"].value_counts().reset_index()
region_counts.columns = ["Région","Répondants"]

def clean_role(v):
    v = str(v).strip()
    if v.startswith("["):
        try: v = json.loads(v)[0]
        except: pass
    return ROLE_LABELS.get(v, v)
df_role = dedup("Q4_ROLES").copy()
df_role["label"] = df_role["value"].map(clean_role)
role_counts = df_role["label"].value_counts().reset_index()
role_counts.columns = ["Rôle","Répondants"]

df_orga = pd.DataFrame(orga_raw, columns=["Organisation","Répondants","Formulaires"])
sans_rep, sans_form = orga_sans_lien
df_public = pd.DataFrame([{"Organisation":"Public (accès direct)","Répondants":int(sans_rep),"Formulaires":int(sans_form)}])
df_orga_full = pd.concat([df_orga, df_public], ignore_index=True)
orgas_actives = int((df_orga["Répondants"] > 0).sum())

df_region_map = pd.DataFrame(region_user_raw, columns=["region","nb"]) if region_user_raw else pd.DataFrame(columns=["region","nb"])

df_links = pd.DataFrame(links_raw, columns=["Organisation","Lien","Répondants","Formulaires"]) if links_raw else pd.DataFrame(columns=["Organisation","Lien","Répondants","Formulaires"])

df_leads = pd.DataFrame(leads_raw, columns=["Organisation","Leads","Leads CTA"]) if leads_raw else pd.DataFrame(columns=["Organisation","Leads","Leads CTA"])
if not df_leads.empty:
    df_leads["Leads"] = df_leads["Leads"].astype(int)
    df_leads["Leads CTA"] = df_leads["Leads CTA"].astype(int)
    df_leads["Leads Option"] = df_leads["Leads"] - df_leads["Leads CTA"]

# ─── Helpers graphiques ─────────────────────────────────────────────────────────
CHART_FONT = dict(family="Inter, sans-serif", color="#111827", size=13)
BG = "#ffffff"

def _base_layout(height, t=20, b=16, l=12, r=48):
    return dict(
        height=height, margin=dict(t=t,b=b,l=l,r=r),
        paper_bgcolor=BG, plot_bgcolor=BG, font=CHART_FONT,
        xaxis=dict(showgrid=True, gridcolor="#f3f4f6", zeroline=False, showticklabels=False, showline=False),
        yaxis=dict(showgrid=False, showline=False, tickfont=dict(size=13, color="#374151")),
    )

def _donut_layout(title, height=320):
    return dict(
        title=dict(text=title, font=dict(family="Inter, sans-serif", size=14, color="#374151"), x=0.5, xanchor="center"),
        showlegend=False, height=height,
        margin=dict(t=44,b=16,l=16,r=16),
        paper_bgcolor=BG, font=CHART_FONT,
    )

def _hbar(df, x, y, color, height):
    df_s = df.sort_values(x)
    fig = go.Figure(go.Bar(
        x=df_s[x], y=df_s[y], orientation="h",
        marker=dict(color=color, line=dict(width=0)),
        text=df_s[x], textposition="outside",
        textfont=dict(size=13, color="#111827", family="Inter, sans-serif"),
        cliponaxis=False,
    ))
    fig.update_layout(**_base_layout(height))
    return fig

def _section_label(text):
    st.markdown(f'<div class="section-label">{text}</div>', unsafe_allow_html=True)

def _page_header(badge, title, subtitle):
    st.markdown(f"""
    <div class="page-header">
        <div>
            <div class="page-title">{title}</div>
            <div class="page-subtitle">{subtitle}</div>
        </div>
        <span class="page-badge">{badge}</span>
    </div>
    """, unsafe_allow_html=True)

# ─── Sidebar ────────────────────────────────────────────────────────────────────
_logo_path = Path(__file__).parent / "Logo OMDIE_white_Vectorisé.png"
try:
    logo_b64 = _img_b64(_logo_path)
    logo_tag = f'<img class="sidebar-logo" src="data:image/png;base64,{logo_b64}" alt="OMDIE"/>'
except Exception:
    logo_tag = ""

with st.sidebar:
    st.markdown(f"""
    {logo_tag}
    <div class="sidebar-brand">OMDIE Analytics</div>
    <div class="sidebar-date">Rapport répondants · {datetime.now().strftime("%d/%m/%Y")}</div>
    """, unsafe_allow_html=True)

    st.markdown('<hr class="sidebar-divider"/>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-section-label">Navigation</div>', unsafe_allow_html=True)

    page = st.radio(
        label="Navigation",
        options=[
            "01 · Répondants & parcours",
            "02 · Sessions",
            "03 · Profil des répondants",
            "04 · Organisations",
            "05 · Liens de diffusion",
            "06 · Leads",
        ],
        label_visibility="collapsed",
    )

    st.markdown('<hr class="sidebar-divider"/>', unsafe_allow_html=True)
    st.markdown('<div class="sidebar-section-label">Filtrer par organisation</div>', unsafe_allow_html=True)
    orga_options = ["Toutes"] + sorted(df_orga["Organisation"].tolist()) + ["Public (accès direct)"]
    filtre_orga = st.selectbox("Organisation", orga_options, label_visibility="collapsed")

    st.markdown('<hr class="sidebar-divider"/>', unsafe_allow_html=True)
    st.markdown(f"""
    <div style="padding:0 16px">
        <div style="font-size:10px;color:rgba(167,240,186,0.5);text-transform:uppercase;letter-spacing:1px;margin-bottom:8px">Données</div>
        <div style="font-size:12px;color:rgba(255,255,255,0.7)">Base Supabase</div>
        <div style="font-size:11px;color:rgba(167,240,186,0.5);margin-top:2px">Actualisation : 5 min</div>
    </div>
    """, unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 01 — Sessions
# ══════════════════════════════════════════════════════════════════════════════
# ── Filtre organisation sur les données ────────────────────────────────────────
if filtre_orga == "Toutes":
    df_sub_f   = df_sub
    df_links_f = df_links
    df_leads_f = df_leads
    df_orga_f  = df_orga_full
else:
    df_sub_f   = df_sub[df_sub["organisation"] == filtre_orga]
    df_links_f = df_links[df_links["Organisation"] == filtre_orga] if not df_links.empty else df_links
    df_leads_f = df_leads[df_leads["Organisation"] == filtre_orga] if not df_leads.empty else df_leads
    df_orga_f  = df_orga_full[df_orga_full["Organisation"] == filtre_orga]

# Recalcul données filtrées
total_submissions_f = len(df_sub_f)
branch_counts_f = df_sub_f["branch"].value_counts()
forms_per_user_f = df_sub_f.groupby("userId").size()
one_form_f  = (forms_per_user_f == 1).sum()
two_forms_f = (forms_per_user_f == 2).sum()
total_users_f = len(forms_per_user_f)

# ── Helper bannière de synthèse ────────────────────────────────────────────────
def _banner(kpis):
    """kpis = list of (label, value, color) tuples — affiche une bannière sombre"""
    items_html = ""
    for label, value, color in kpis:
        items_html += (
            '<div style="flex:1;min-width:140px">'
            '<div style="font-size:10px;font-weight:700;color:rgba(167,240,186,0.7);text-transform:uppercase;'
            'letter-spacing:1px;margin-bottom:6px">' + str(label) + '</div>'
            '<div style="font-size:48px;font-weight:800;color:' + str(color) + ';line-height:1">' + str(value) + '</div>'
            '</div>'
        )
    html = (
        '<div style="background:linear-gradient(135deg,#004144 0%,#09191A 100%);'
        'border-radius:16px;padding:28px 36px;margin-bottom:1.5rem;'
        'display:flex;align-items:center;gap:32px;flex-wrap:wrap;'
        'box-shadow:0 4px 24px rgba(0,65,68,0.2);">'
        + items_html +
        '</div>'
    )
    st.markdown(html, unsafe_allow_html=True)

def _stat_cards(stats):
    """stats = list of (label, value, color) — mini cards colorées en ligne"""
    cards = ""
    for label, value, color, bg in stats:
        cards += (
            '<div style="flex:1;background:' + str(bg) + ';border:1px solid ' + str(color) + '44;border-radius:12px;'
            'padding:16px 20px;text-align:center;min-width:120px">'
            '<div style="font-size:26px;font-weight:800;color:' + str(color) + '">' + str(value) + '</div>'
            '<div style="font-size:11px;color:#6b7280;margin-top:4px;font-weight:500">' + str(label) + '</div>'
            '</div>'
        )
    st.markdown(
        '<div style="display:flex;gap:12px;flex-wrap:wrap;margin-bottom:1.5rem">' + cards + '</div>',
        unsafe_allow_html=True
    )

# ══════════════════════════════════════════════════════════════════════════════
if page == "01 · Répondants & parcours":
    suffix = f" · {filtre_orga}" if filtre_orga != "Toutes" else ""
    _page_header("01", f"Répondants & parcours{suffix}",
                 f"{total_users_f} répondants uniques · {total_submissions_f} formulaires complétés")

    # Bannière
    pct_data = branch_counts_f.get("DATA",0)/total_submissions_f if total_submissions_f else 0
    pct_ia   = branch_counts_f.get("IA",0)/total_submissions_f if total_submissions_f else 0
    _banner([
        ("Répondants uniques", total_users_f, "#ffffff"),
        ("Formulaires complétés", total_submissions_f, "#A7F0BA"),
        ("Parcours DATA", branch_counts_f.get('DATA',0), "#ffffff"),
        ("Parcours IA",   branch_counts_f.get('IA',0), "#ffffff"),
    ])

    # Cards détail — 2 colonnes
    col_c1, col_c2 = st.columns(2)
    with col_c1:
        st.markdown(
            '<div style="background:#ffffff;border:1px solid #e5e7eb;border-top:4px solid #004144;'
            'border-radius:14px;padding:20px 24px;margin-bottom:1rem;">'
            '<div style="font-size:11px;font-weight:700;color:#6b7280;text-transform:uppercase;'
            'letter-spacing:0.8px;margin-bottom:12px">Nombre de parcours par répondant</div>'
            '<div style="display:flex;gap:16px">'
            '<div style="flex:1;text-align:center;background:#DFEFE1;border-radius:10px;padding:14px 8px">'
            '<div style="font-size:32px;font-weight:800;color:#004144">' + str(one_form_f) + '</div>'
            '<div style="font-size:11px;color:#6b7280;margin-top:4px">1 parcours</div>'
            '</div>'
            '<div style="flex:1;text-align:center;background:#f0fdf4;border-radius:10px;padding:14px 8px">'
            '<div style="font-size:32px;font-weight:800;color:#004144">' + str(two_forms_f) + '</div>'
            '<div style="font-size:11px;color:#6b7280;margin-top:4px">2 parcours</div>'
            '</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True
        )
    with col_c2:
        nb_data = branch_counts_f.get("DATA", 0)
        nb_ia   = branch_counts_f.get("IA", 0)
        st.markdown(
            '<div style="background:#ffffff;border:1px solid #e5e7eb;border-top:4px solid #A7F0BA;'
            'border-radius:14px;padding:20px 24px;margin-bottom:1rem;">'
            '<div style="font-size:11px;font-weight:700;color:#6b7280;text-transform:uppercase;'
            'letter-spacing:0.8px;margin-bottom:12px">Répartition par parcours thématique</div>'
            '<div style="display:flex;gap:16px">'
            '<div style="flex:1;text-align:center;background:#004144;border-radius:10px;padding:14px 8px">'
            '<div style="font-size:32px;font-weight:800;color:#A7F0BA">' + str(nb_data) + '</div>'
            '<div style="font-size:11px;color:rgba(255,255,255,0.7);margin-top:4px">DATA</div>'
            '</div>'
            '<div style="flex:1;text-align:center;background:#09191A;border-radius:10px;padding:14px 8px">'
            '<div style="font-size:32px;font-weight:800;color:#ffffff">' + str(nb_ia) + '</div>'
            '<div style="font-size:11px;color:rgba(255,255,255,0.5);margin-top:4px">IA</div>'
            '</div>'
            '</div>'
            '</div>',
            unsafe_allow_html=True
        )

    _section_label("Répartition des parcours")
    col_1f, col_2f = st.columns(2)
    with col_1f:
        fig_forms = go.Figure(go.Pie(
            labels=["1 parcours","2 parcours"], values=[one_form_f, two_forms_f], hole=0.58,
            marker=dict(colors=["#004144","#DFEFE1"], line=dict(color="#ffffff",width=3)),
            textinfo="label+percent+value", textfont=dict(size=13, family="Inter, sans-serif"),
        ))
        fig_forms.update_layout(**_donut_layout("Parcours par répondant"))
        st.plotly_chart(fig_forms, width='stretch')
    with col_2f:
        fig_branch = go.Figure(go.Pie(
            labels=["DATA","IA"],
            values=[branch_counts_f.get("DATA",0), branch_counts_f.get("IA",0)], hole=0.58,
            marker=dict(colors=["#A7F0BA","#004144"], line=dict(color="#ffffff",width=3)),
            textinfo="label+percent+value", textfont=dict(size=13, family="Inter, sans-serif"),
        ))
        fig_branch.update_layout(**_donut_layout("Répartition DATA / IA"))
        st.plotly_chart(fig_branch, width='stretch')

    # ── Carte France par région ───────────────────────────────────────────────
    _section_label("Répartition géographique")
    if not df_region_map.empty:
        import urllib.request, json as _json

        # GeoJSON régions françaises (source publique)
        geojson_url = "https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/regions-version-simplifiee.geojson"
        try:
            with urllib.request.urlopen(geojson_url, timeout=5) as r:
                geojson_regions = _json.loads(r.read())

            # Normalisation des noms de région pour correspondre au GeoJSON
            REGION_NORM = {
                "Auvergne-Rhône-Alpes": "Auvergne-Rhône-Alpes",
                "Bourgogne-Franche-Comté": "Bourgogne-Franche-Comté",
                "Bretagne": "Bretagne",
                "Centre-Val de Loire": "Centre-Val de Loire",
                "Corse": "Corse",
                "Grand Est": "Grand Est",
                "Hauts-de-France": "Hauts-de-France",
                "Île-de-France": "Île-de-France",
                "Normandie": "Normandie",
                "Nouvelle-Aquitaine": "Nouvelle-Aquitaine",
                "Occitanie": "Occitanie",
                "Pays de la Loire": "Pays de la Loire",
                "Provence-Alpes-Côte d'Azur": "Provence-Alpes-Côte d'Azur",
                "Guyane": "Guyane",
                "Martinique": "Martinique",
                "Guadeloupe": "Guadeloupe",
                "La Réunion": "La Réunion",
                "Mayotte": "Mayotte",
            }
            df_map = df_region_map.copy()
            df_map["region_norm"] = df_map["region"].map(lambda r: REGION_NORM.get(r, r))

            # Construire un df avec toutes les régions (0 pour celles sans répondants)
            all_regions = [f["properties"]["nom"] for f in geojson_regions["features"]]
            df_all = pd.DataFrame({"region_norm": all_regions})
            df_all = df_all.merge(df_map[["region_norm","nb"]], on="region_norm", how="left")
            df_all["nb"] = df_all["nb"].fillna(0).astype(int)

            fig_map = go.Figure(go.Choropleth(
                geojson=geojson_regions,
                locations=df_all["region_norm"],
                z=df_all["nb"],
                featureidkey="properties.nom",
                colorscale=[[0, "#f0fdf4"], [0.3, "#A7F0BA"], [1, "#004144"]],
                zmin=0,
                zmax=max(df_all["nb"].max(), 1),
                showscale=True,
                colorbar=dict(
                    title=dict(text="Répondants", font=dict(family="Inter, sans-serif", size=12, color="#6b7280")),
                    tickfont=dict(family="Inter, sans-serif", size=11, color="#6b7280"),
                    len=0.5, thickness=12, x=1.0,
                ),
                marker=dict(line=dict(color="#ffffff", width=1.5)),
                hovertemplate="<b>%{location}</b><br>%{z} répondants<extra></extra>",
            ))
            fig_map.update_layout(
                height=560,
                margin=dict(t=10, b=10, l=10, r=80),
                paper_bgcolor=BG,
                font=CHART_FONT,
                geo=dict(
                    bgcolor=BG,
                    visible=False,
                    projection=dict(type="mercator"),
                    lonaxis=dict(range=[-5.5, 10.0]),
                    lataxis=dict(range=[41.0, 51.5]),
                    fitbounds=False,
                ),
            )
            st.plotly_chart(fig_map, width='stretch')
        except Exception:
            # Fallback : barres horizontales si GeoJSON indisponible
            df_map_fb = df_region_map.sort_values("nb")
            fig_map_fb = go.Figure(go.Bar(
                x=df_map_fb["nb"], y=df_map_fb["region"], orientation="h",
                marker=dict(color="#004144", line=dict(width=0)),
                text=df_map_fb["nb"], textposition="outside", cliponaxis=False,
                textfont=dict(size=12, color="#111827", family="Inter, sans-serif"),
            ))
            fig_map_fb.update_layout(**_base_layout(max(300, len(df_map_fb)*40+60), t=20, r=50))
            st.plotly_chart(fig_map_fb, width='stretch')
    else:
        st.info("Données géographiques non disponibles dans la table User.")

elif page == "02 · Sessions":
    _page_header("02", "Complétion des sessions",
                 "Depuis le 24/02 · La landing page ajouté le 12/03/2026 · Sessions bloquées page email isolées")

    total_sessions = len(df_sessions)
    finished       = session_counts.get("Terminé", 0)
    dropped_email  = session_counts.get("Abandonné — page email\n(sans id.)", 0)
    dropped_inprog = session_counts.get("Abandonné — en cours\n(avec email)", 0)
    pct_ok = finished / total_sessions if total_sessions else 0

    # ── Bannière de synthèse ──────────────────────────────────────────────────
    _section_label("Vue globale")
    st.markdown(f"""
    <div style="background:linear-gradient(135deg,#004144 0%,#09191A 100%);
                border-radius:16px;padding:28px 36px;margin-bottom:1.5rem;
                display:flex;align-items:center;gap:40px;flex-wrap:wrap;">
        <div style="flex:1;min-width:160px">
            <div style="font-size:11px;font-weight:700;color:#A7F0BA;text-transform:uppercase;
                        letter-spacing:1px;margin-bottom:6px">Total sessions</div>
            <div style="font-size:52px;font-weight:800;color:#ffffff;line-height:1">{total_sessions}</div>
        </div>
        <div style="flex:1;min-width:160px">
            <div style="font-size:11px;font-weight:700;color:#A7F0BA;text-transform:uppercase;
                        letter-spacing:1px;margin-bottom:6px">Taux de complétion</div>
            <div style="font-size:52px;font-weight:800;color:#A7F0BA;line-height:1">{pct_ok:.0%}</div>
        </div>
        <div style="flex:2;min-width:220px">
            <div style="font-size:11px;font-weight:700;color:rgba(255,255,255,0.5);
                        text-transform:uppercase;letter-spacing:1px;margin-bottom:10px">Répartition globale</div>
            <div style="display:flex;gap:8px;flex-wrap:wrap">
                <div style="background:rgba(167,240,186,0.15);border:1px solid rgba(167,240,186,0.3);
                            border-radius:10px;padding:10px 18px;text-align:center">
                    <div style="font-size:22px;font-weight:800;color:#A7F0BA">{finished}</div>
                    <div style="font-size:11px;color:rgba(255,255,255,0.6);margin-top:2px">Terminées</div>
                </div>
                <div style="background:rgba(245,158,11,0.12);border:1px solid rgba(245,158,11,0.3);
                            border-radius:10px;padding:10px 18px;text-align:center">
                    <div style="font-size:22px;font-weight:800;color:#f59e0b">{dropped_inprog}</div>
                    <div style="font-size:11px;color:rgba(255,255,255,0.6);margin-top:2px">Abandonnées</div>
                </div>
                <div style="background:rgba(255,255,255,0.07);border:1px solid rgba(255,255,255,0.12);
                            border-radius:10px;padding:10px 18px;text-align:center">
                    <div style="font-size:22px;font-weight:800;color:rgba(255,255,255,0.5)">{dropped_email}</div>
                    <div style="font-size:11px;color:rgba(255,255,255,0.4);margin-top:2px">Page email</div>
                </div>
            </div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Comparaison Avant / Après LP ─────────────────────────────────────────
    _section_label("Avant vs Après Landing Page · 12/03/2026")

    df_avant = df_sessions[df_sessions["periode"] == "Avant LP"]
    df_apres = df_sessions[df_sessions["periode"] == "Après LP"]

    def _skpis(df):
        n  = len(df)
        t  = (df["cat"] == "Terminé").sum()
        de = (df["cat"] == "Abandonné — page email\n(sans id.)").sum()
        dp = (df["cat"] == "Abandonné — en cours\n(avec email)").sum()
        return n, t, dp, de

    n_av,t_av,dp_av,de_av = _skpis(df_avant)
    n_ap,t_ap,dp_ap,de_ap = _skpis(df_apres)

    col_av, col_ap = st.columns(2)

    def _periode_card(col, n, t, dp, de, label, accent, period_label):
        with col:
            pct = f"{t/n:.0%}" if n else "—"
            st.markdown(f"""
            <div style="background:#ffffff;border:1px solid #e5e7eb;border-top:4px solid {accent};
                        border-radius:14px;padding:24px 28px;margin-bottom:1rem;">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:20px">
                    <div>
                        <div style="font-size:11px;font-weight:700;color:#6b7280;text-transform:uppercase;
                                    letter-spacing:0.8px;margin-bottom:4px">{period_label}</div>
                        <div style="font-size:36px;font-weight:800;color:#09191A;line-height:1">{n} <span style="font-size:15px;font-weight:500;color:#9ca3af">sessions</span></div>
                    </div>
                    <div style="background:{accent}22;border:1px solid {accent}55;border-radius:10px;
                                padding:8px 16px;text-align:center">
                        <div style="font-size:24px;font-weight:800;color:{accent}">{pct}</div>
                        <div style="font-size:10px;color:#6b7280;font-weight:600;text-transform:uppercase;letter-spacing:0.5px">terminées</div>
                    </div>
                </div>
                <div style="display:flex;gap:10px">
                    <div style="flex:1;background:#f9fafb;border-radius:10px;padding:12px 16px">
                        <div style="font-size:20px;font-weight:800;color:#A7F0BA">{t}</div>
                        <div style="font-size:11px;color:#6b7280;margin-top:2px">Terminées</div>
                    </div>
                    <div style="flex:1;background:#f9fafb;border-radius:10px;padding:12px 16px">
                        <div style="font-size:20px;font-weight:800;color:#f59e0b">{dp}</div>
                        <div style="font-size:11px;color:#6b7280;margin-top:2px">Abandonnées</div>
                    </div>
                    <div style="flex:1;background:#f9fafb;border-radius:10px;padding:12px 16px">
                        <div style="font-size:20px;font-weight:800;color:#9ca3af">{de}</div>
                        <div style="font-size:11px;color:#6b7280;margin-top:2px">Page email</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            fig = go.Figure(go.Pie(
                labels=["Terminé","Abandonné","Page email"],
                values=[t, dp, de], hole=0.65,
                marker=dict(colors=[accent,"#f59e0b","#e5e7eb"], line=dict(color="#ffffff",width=3)),
                textinfo="percent",
                textfont=dict(size=12, family="Inter, sans-serif"),
                direction="clockwise",
            ))
            fig.add_annotation(
                text=f"<b>{pct}</b><br><span style='font-size:11px;color:#6b7280'>terminées</span>",
                x=0.5, y=0.5, showarrow=False,
                font=dict(size=18, family="Inter, sans-serif", color="#09191A"), align="center"
            )
            fig.update_layout(
                showlegend=True,
                legend=dict(orientation="h", y=-0.08, x=0.5, xanchor="center",
                            font=dict(size=11, family="Inter, sans-serif")),
                height=300, margin=dict(t=10,b=10,l=10,r=10),
                paper_bgcolor="#ffffff", font=CHART_FONT,
            )
            st.plotly_chart(fig, width='stretch')

    _periode_card(col_av, n_av, t_av, dp_av, de_av, "Avant LP", "#9ca3af", "Avant Landing Page")
    _periode_card(col_ap, n_ap, t_ap, dp_ap, de_ap, "Après LP", "#A7F0BA", "Après Landing Page")


# ══════════════════════════════════════════════════════════════════════════════
# PAGE 03 — Profil des répondants
# ══════════════════════════════════════════════════════════════════════════════
elif page == "03 · Profil des répondants":
    suffix = f" · {filtre_orga}" if filtre_orga != "Toutes" else ""
    _page_header("03", f"Profil des répondants{suffix}",
                 "Dédupliqué par répondant · 1 réponse par personne · source : réponses au formulaire")

    nb_secteurs = len(secteur_counts)
    nb_roles    = len(role_counts)
    nb_regions  = len(region_counts)
    top_secteur = secteur_counts.iloc[0]["Secteur"] if not secteur_counts.empty else "—"
    top_role    = role_counts.iloc[0]["Rôle"] if not role_counts.empty else "—"
    top_region  = region_counts.iloc[0]["Région"] if not region_counts.empty else "—"

    _banner([
        ("Secteurs représentés", nb_secteurs, "#ffffff"),
        ("Top secteur", top_secteur, "#A7F0BA"),
        ("Fonctions identifiées", nb_roles, "#ffffff"),
        ("Régions représentées", nb_regions, "#ffffff"),
    ])

    _stat_cards([
        ("Top fonction", top_role, "#004144", "#DFEFE1"),
        ("Top région", top_region, "#004144", "#f0fdf4"),
        ("Répondants total", total_users_f, "#09191A", "#f9fafb"),
    ])

    _section_label("Secteur & Fonction")
    col_s, col_r = st.columns(2)
    with col_s:
        fig_sect = _hbar(secteur_counts, "Répondants", "Secteur", "#004144", 420)
        fig_sect.update_layout(title=dict(text="Par secteur d'activité",
            font=dict(size=13, color="#6b7280", family="Inter, sans-serif")), margin_t=36)
        st.plotly_chart(fig_sect, width='stretch')
    with col_r:
        fig_role = _hbar(role_counts, "Répondants", "Rôle", "#A7F0BA", 420)
        fig_role.update_layout(title=dict(text="Par poste / fonction",
            font=dict(size=13, color="#6b7280", family="Inter, sans-serif")), margin_t=36)
        st.plotly_chart(fig_role, width='stretch')

    _section_label("Géographie")
    fig_region = _hbar(region_counts, "Répondants", "Région", "#004144",
                       max(320, len(region_counts)*50+80))
    fig_region.update_layout(title=dict(text="Par région (via département déclaré)",
        font=dict(size=13, color="#6b7280", family="Inter, sans-serif")), margin_t=36)
    st.plotly_chart(fig_region, width='stretch')

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 04 — Organisations
# ══════════════════════════════════════════════════════════════════════════════
elif page == "04 · Organisations":
    suffix = f" · {filtre_orga}" if filtre_orga != "Toutes" else ""
    _page_header("04", f"Répondants par organisation partenaire{suffix}",
                 "Chaîne : Submission → AdminLink → Admin → Organisation")

    nb_orga_f     = len(df_orga_f[df_orga_f["Organisation"] != "Public (accès direct)"])
    orgas_act_f   = int((df_orga_f[df_orga_f["Organisation"] != "Public (accès direct)"]["Répondants"] > 0).sum())
    rep_via_orga  = int(df_orga_f[df_orga_f["Organisation"] != "Public (accès direct)"]["Répondants"].sum())
    rep_public_f  = int(df_orga_f[df_orga_f["Organisation"] == "Public (accès direct)"]["Répondants"].sum()) if filtre_orga == "Toutes" else int(sans_rep)
    top_orga_row  = df_orga_f[df_orga_f["Organisation"] != "Public (accès direct)"].sort_values("Répondants", ascending=False)
    top_orga_name = top_orga_row.iloc[0]["Organisation"] if not top_orga_row.empty else "—"
    top_orga_val  = int(top_orga_row.iloc[0]["Répondants"]) if not top_orga_row.empty else 0

    _banner([
        ("Organisations partenaires", nb_orga_f, "#ffffff"),
        ("Organisations actives", orgas_act_f, "#A7F0BA"),
        ("Répondants via orga", rep_via_orga, "#ffffff"),
        ("Répondants accès direct", rep_public_f, "#ffffff"),
    ])

    _stat_cards([
        ("Top organisation", top_orga_name, "#004144", "#DFEFE1"),
        ("Répondants (top orga)", top_orga_val, "#004144", "#f0fdf4"),
        ("Taux activation", f"{orgas_act_f/nb_orga_f:.0%}" if nb_orga_f else "—", "#09191A", "#f9fafb"),
    ])

    _section_label("Visualisation")
    df_pie = df_orga_f[df_orga_f["Répondants"] > 0].copy()
    total_rep_vis = int(df_pie["Répondants"].sum())
    df_pie["Pct"] = (df_pie["Répondants"] / total_rep_vis * 100).round(1) if total_rep_vis else 0

    def _tree_color(row):
        if row["Organisation"] == "Public (accès direct)": return "#9ca3af"
        if row["Pct"] >= 20: return "#004144"
        if row["Pct"] >= 5:  return "#09191A"
        if row["Pct"] >= 2:  return "#A7F0BA"
        return "#DFEFE1"
    df_pie["Color"] = df_pie.apply(_tree_color, axis=1)

    col_tree, col_bar = st.columns(2)
    with col_tree:
        fig_tree = go.Figure(go.Treemap(
            labels=df_pie["Organisation"], parents=[""]*len(df_pie),
            values=df_pie["Répondants"],
            texttemplate="<b>%{label}</b><br>%{value} · %{percentRoot:.0%}",
            textfont=dict(family="Inter, sans-serif", size=13),
            marker=dict(colors=df_pie["Color"], line=dict(color="#ffffff", width=2)),
            hovertemplate="<b>%{label}</b><br>%{value} répondants · %{percentRoot:.1%}<extra></extra>",
        ))
        fig_tree.update_layout(
            height=420, margin=dict(t=36,b=8,l=8,r=8),
            paper_bgcolor=BG, font=CHART_FONT,
            title=dict(text="Répartition par organisation",
                       font=dict(size=13, color="#6b7280", family="Inter, sans-serif")),
        )
        st.plotly_chart(fig_tree, width='stretch')

    with col_bar:
        df_z = df_orga_f[df_orga_f["Répondants"]==0].sort_values("Organisation")
        df_a = df_orga_f[df_orga_f["Répondants"]>0].sort_values("Répondants")
        df_orga_s = pd.concat([df_z, df_a], ignore_index=True)
        bar_colors = [
            "#9ca3af" if r["Organisation"]=="Public (accès direct)"
            else ("#004144" if r["Répondants"]>0 else "#e5e7eb")
            for _,r in df_orga_s.iterrows()
        ]
        fig_orga = go.Figure(go.Bar(
            x=df_orga_s["Répondants"], y=df_orga_s["Organisation"],
            orientation="h", marker=dict(color=bar_colors, line=dict(width=0)),
            text=df_orga_s["Répondants"], textposition="outside",
            textfont=dict(size=13, color="#111827", family="Inter, sans-serif"),
            customdata=df_orga_s["Formulaires"],
            hovertemplate="<b>%{y}</b><br>%{x} répondants · %{customdata} formulaires<extra></extra>",
            cliponaxis=False,
        ))
        fig_orga.update_layout(
            **_base_layout(max(420, len(df_orga_f)*42+60)),
            title=dict(text="Répondants par organisation",
                       font=dict(size=13, color="#6b7280", family="Inter, sans-serif")),
        )
        fig_orga.update_layout(margin_t=36)
        st.plotly_chart(fig_orga, width='stretch')

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 05 — Liens de diffusion
# ══════════════════════════════════════════════════════════════════════════════
elif page == "05 · Liens de diffusion":
    suffix = f" · {filtre_orga}" if filtre_orga != "Toutes" else ""
    _page_header("05", f"Répondants par lien de diffusion{suffix}",
                 "Détail par lien AdminLink · identifie les canaux les plus performants par partenaire")

    if df_links_f.empty:
        st.info("Données de diffusion non disponibles (colonne 'label' introuvable dans AdminLink).")
    else:
        total_links  = len(df_links_f[df_links_f["Lien"].notna()])
        links_actifs = int((df_links_f["Répondants"] > 0).sum())
        avg_rep      = df_links_f[df_links_f["Répondants"]>0]["Répondants"].mean() if links_actifs else 0
        top_lien_row = df_links_f[df_links_f["Répondants"]>0].sort_values("Répondants", ascending=False)
        top_lien_val = int(top_lien_row.iloc[0]["Répondants"]) if not top_lien_row.empty else 0
        top_lien_orga = top_lien_row.iloc[0]["Organisation"] if not top_lien_row.empty else "—"
        nb_orgas_liens = df_links_f["Organisation"].nunique()

        _banner([
            ("Liens créés", total_links, "#ffffff"),
            ("Liens avec répondants", links_actifs, "#A7F0BA"),
            ("Moy. / lien actif", f"{avg_rep:.1f}" if links_actifs else "—", "#ffffff"),
            ("Partenaires avec liens", nb_orgas_liens, "#ffffff"),
        ])

        _stat_cards([
            ("Top lien — Organisation", top_lien_orga, "#004144", "#DFEFE1"),
            ("Répondants (top lien)", top_lien_val, "#004144", "#f0fdf4"),
            ("Liens inactifs", total_links - links_actifs, "#9ca3af", "#f9fafb"),
        ])

        _section_label("Classement des liens")
        df_lp = df_links_f[(df_links_f["Lien"].notna()) & (df_links_f["Répondants"]>0)].copy()
        df_lp["Lien_court"] = df_lp["Lien"].astype(str).str[:55]
        df_lp_sorted = df_lp.sort_values("Répondants", ascending=True)

        fig_links = go.Figure(go.Bar(
            x=df_lp_sorted["Répondants"],
            y=df_lp_sorted["Lien_court"],
            orientation="h",
            marker=dict(color="#004144", line=dict(width=0)),
            text=df_lp_sorted["Répondants"],
            textposition="outside",
            textfont=dict(size=12, color="#111827", family="Inter, sans-serif"),
            customdata=df_lp_sorted["Organisation"],
            hovertemplate="<b>%{y}</b><br>%{x} répondants<br>%{customdata}<extra></extra>",
            cliponaxis=False,
        ))
        fig_links.update_layout(
            **_base_layout(max(400, len(df_lp_sorted)*38+80), t=36, r=60),
            showlegend=False,
            title=dict(text="Répondants par lien de diffusion (ordre décroissant)",
                       font=dict(size=13, color="#6b7280", family="Inter, sans-serif")),
        )
        st.plotly_chart(fig_links, width='stretch')

        with st.expander("Voir le tableau détaillé"):
            st.dataframe(
                df_links_f[df_links_f["Répondants"]>0]
                    .sort_values(["Organisation","Répondants"], ascending=[True,False])
                    .reset_index(drop=True),
                width='stretch', hide_index=True,
                column_config={
                    "Répondants": st.column_config.NumberColumn(format="%d"),
                    "Formulaires": st.column_config.NumberColumn(format="%d"),
                }
            )

# ══════════════════════════════════════════════════════════════════════════════
# PAGE 06 — Leads
# ══════════════════════════════════════════════════════════════════════════════
elif page == "06 · Leads":
    suffix = f" · {filtre_orga}" if filtre_orga != "Toutes" else ""
    _page_header("06", f"Leads générés & attribués{suffix}",
                 "Lead = wantsToBeContacted=true · Lead CTA = lead avec numéro de téléphone renseigné")

    if df_leads_f.empty:
        st.info("Données de leads non disponibles — vérifiez les colonnes 'wantsToBeContacted' et 'phone' dans la table User.")
    else:
        total_leads  = int(df_leads_f["Leads"].sum())
        total_cta    = int(df_leads_f["Leads CTA"].sum())
        total_option = int(df_leads_f["Leads Option"].sum())
        pct_cta      = total_cta / total_leads if total_leads else 0
        nb_orgas_leads = df_leads_f[df_leads_f["Leads"]>0]["Organisation"].nunique()

        _banner([
            ("Total leads", total_leads, "#ffffff"),
            ("Leads CTA", total_cta, "#A7F0BA"),
            ("Leads coche activée", total_option, "#ffffff"),
            ("% CTA", f"{pct_cta:.0%}", "#ffffff"),
        ])

        top_lead_row  = df_leads_f.sort_values("Leads", ascending=False)
        top_lead_orga = top_lead_row.iloc[0]["Organisation"] if not top_lead_row.empty else "—"
        top_lead_val  = int(top_lead_row.iloc[0]["Leads"]) if not top_lead_row.empty else 0

        _stat_cards([
            ("Top organisation", top_lead_orga, "#004144", "#DFEFE1"),
            ("Leads (top orga)", top_lead_val, "#004144", "#f0fdf4"),
            ("Orgas avec leads", nb_orgas_leads, "#09191A", "#f9fafb"),
        ])

        _section_label("Répartition")
        col_donut, col_bar = st.columns([1,1.4])
        with col_donut:
            fig_donut = go.Figure(go.Pie(
                labels=["CTA","Coche activée"],
                values=[total_cta, total_option], hole=0.58,
                marker=dict(colors=["#004144","#A7F0BA"], line=dict(color="#ffffff",width=3)),
                textinfo="label+percent+value",
                textfont=dict(size=13, family="Inter, sans-serif"),
            ))
            fig_donut.update_layout(**_donut_layout("CTA vs Coche activée", height=340))
            st.plotly_chart(fig_donut, width='stretch')

        with col_bar:
            df_lp = df_leads_f[df_leads_f["Leads"]>0].sort_values("Leads", ascending=False)
            fig_leads_bar = go.Figure()
            fig_leads_bar.add_trace(go.Bar(
                name="CTA", x=df_lp["Organisation"], y=df_lp["Leads CTA"],
                marker=dict(color="#004144", line=dict(width=0)),
                text=df_lp["Leads CTA"], textposition="inside",
                textfont=dict(size=12, color="#ffffff", family="Inter, sans-serif"),
            ))
            fig_leads_bar.add_trace(go.Bar(
                name="Coche activée", x=df_lp["Organisation"], y=df_lp["Leads Option"],
                marker=dict(color="#A7F0BA", line=dict(width=0)),
                text=df_lp["Leads Option"], textposition="inside",
                textfont=dict(size=12, color="#09191A", family="Inter, sans-serif"),
            ))
            fig_leads_bar.update_layout(
                barmode="stack", height=340,
                margin=dict(t=44,b=60,l=12,r=12),
                paper_bgcolor=BG, plot_bgcolor=BG, font=CHART_FONT,
                legend=dict(orientation="h", y=1.06, font=dict(size=11)),
                xaxis=dict(tickangle=-30, showgrid=False),
                yaxis=dict(showgrid=True, gridcolor="#f3f4f6"),
                title=dict(text="Leads par organisation",
                           font=dict(size=13, color="#6b7280", family="Inter, sans-serif")),
            )
            st.plotly_chart(fig_leads_bar, width='stretch')

        with st.expander("Voir le tableau détaillé"):
            st.dataframe(
                df_leads_f.sort_values("Leads", ascending=False).reset_index(drop=True),
                width='stretch', hide_index=True,
                column_config={
                    "Leads": st.column_config.NumberColumn(format="%d"),
                    "Leads CTA": st.column_config.NumberColumn(format="%d"),
                    "Leads Option": st.column_config.NumberColumn(format="%d"),
                }
            )

# ── Scroll indicator + Footer ────────────────────────────────────────────────
st.markdown("""
<div class="scroll-indicator">
    <span>Défiler</span>
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none"
         stroke="#004144" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
        <polyline points="6 9 12 15 18 9"></polyline>
    </svg>
</div>
""", unsafe_allow_html=True)

st.markdown(
    f'<div class="page-footer">OMDIE Analytics &nbsp;·&nbsp; '
    f'{datetime.now().strftime("%d/%m/%Y à %H:%M")} &nbsp;·&nbsp; '
    f'Données Supabase (actualisation toutes les 5 min)</div>',
    unsafe_allow_html=True
)
