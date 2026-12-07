"""Visual theme and small HTML helpers for the AskAgent Streamlit interface."""
import html

import streamlit as st


CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600;9..144,700&family=DM+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400&display=swap');
:root{--ink:#031B2E;--panel:#062B45;--panel2:#0A3558;--line:#0E4468;--text:#EAF4FB;--muted:#8FB3CC;--accent:#0A8FDC;--accent-dark:#0877BC;--gold:#F2C230;--ok:#4BB3F0;--red:#FF5C5C;}
html,body,[data-testid="stAppViewContainer"]{background:radial-gradient(900px 420px at 85% -10%,rgba(10,143,220,.10),transparent 60%),radial-gradient(800px 500px at -10% 110%,rgba(242,194,48,.08),transparent 60%),var(--ink)!important;font-family:'DM Sans',sans-serif;color:var(--text);}
[data-testid="stHeader"]{background:transparent;}#MainMenu,footer,.stDeployButton{visibility:hidden;}[data-testid="stSidebarCollapsedControl"]{visibility:visible!important;display:flex!important;opacity:1!important;z-index:9999!important;}
.block-container{max-width:920px;padding-top:2.7rem;padding-bottom:2rem;}
[data-testid="stSidebar"]{background:var(--panel);border-right:1px solid var(--line);}[data-testid="stSidebar"] *{color:var(--text);}
.aa-sidebar-brand{font-family:'Fraunces',serif;font-size:1.25rem;font-weight:700;text-align:center;margin:.3rem 0 1.8rem;color:var(--text)}.aa-sidebar-brand span{color:var(--gold);padding:0 .25rem}.aa-sidebar-meta{border-top:1px solid var(--line);padding-top:1rem;color:var(--muted);font-size:.78rem;line-height:1.7;margin-top:1.7rem;overflow-wrap:anywhere}.aa-sidebar-meta span{display:block;font-size:.7rem;letter-spacing:.1em;color:var(--muted);margin-bottom:.35rem}.aa-sidebar-meta div{display:flex;justify-content:space-between;gap:.5rem}.aa-sidebar-meta b{font-weight:600;color:var(--text)}.aa-sidebar-meta small{display:block;margin-top:.55rem;color:var(--muted)}
.aa-hero h1{font-family:'Fraunces',Georgia,serif;font-weight:700;font-size:3.4rem;line-height:1.05;letter-spacing:-.02em;margin:0 0 .4rem;color:#FFFFFF}.aa-hero h1 .aa-title-ask{color:#FFFFFF!important}.aa-hero h1 .aa-title-agent{color:#0A8FDC!important}.aa-hero p{color:var(--muted);font-size:1.05rem;max-width:650px;margin:0 0 1.25rem}.aa-examples-title{color:var(--muted);font-size:.8rem;letter-spacing:.04em;margin:.4rem 0 .6rem}.aa-examples-note{color:var(--muted);font-size:.75rem;margin:.45rem 0 1.4rem}.st-key-sample_q01 button,.st-key-sample_q16 button,.st-key-sample_q27 button,.st-key-sample_q13 button{background:var(--panel)!important;color:var(--muted)!important;border:1px solid var(--line)!important;border-radius:999px!important;font-size:.77rem!important;font-weight:500!important;min-height:2.5rem;height:auto!important;white-space:normal!important;text-align:left!important;line-height:1.3!important;padding:.45rem .75rem!important}.st-key-sample_q01 button:hover,.st-key-sample_q16 button:hover,.st-key-sample_q27 button:hover,.st-key-sample_q13 button:hover{background:var(--panel2)!important;color:var(--text)!important;border-color:var(--accent)!important}
.stTextInput label p{color:var(--muted);font-size:.85rem}.stTextInput input{background:var(--panel)!important;color:var(--text)!important;border:1px solid var(--line)!important;border-radius:14px!important;min-height:3.1rem;padding:.8rem 1rem!important;font-size:1rem!important;transition:border-color .15s,box-shadow .15s}.stTextInput input:focus{border-color:var(--accent)!important;box-shadow:0 0 0 3px rgba(10,143,220,.18)!important}
.stButton>button,[data-testid="stFormSubmitButton"] button{background:var(--panel);color:var(--text);border:1px solid var(--line);border-radius:12px;padding:.55rem 1rem;font-weight:600;transition:all .15s}.stButton>button:hover{border-color:var(--accent);color:var(--accent);background:var(--panel2)}[data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primary"]{background:#0A8FDC!important;color:#FFFFFF!important;border:0!important;border-radius:12px!important;font-weight:700!important;min-height:3.1rem;box-shadow:0 6px 18px rgba(10,143,220,.18)}[data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primary"] *{color:#FFFFFF!important;fill:#FFFFFF!important}[data-testid="stFormSubmitButton"] [data-testid="stBaseButton-primary"]:hover{background:#0877BC!important;color:#FFFFFF!important;box-shadow:0 8px 22px rgba(10,143,220,.28)}
[data-testid="stVerticalBlockBorderWrapper"]{background:var(--panel);border:1px solid var(--line)!important;border-left:4px solid var(--accent)!important;border-radius:16px!important;padding:.65rem .8rem}.aa-cites{display:flex;flex-wrap:wrap;gap:.5rem;margin-top:.85rem}.aa-cite{font-family:'JetBrains Mono',monospace;font-size:.72rem;color:var(--gold);background:rgba(242,194,48,.08);border:1px solid rgba(242,194,48,.35);padding:.25rem .55rem;border-radius:8px}
[data-testid="stExpander"]{background:var(--panel);border:1px solid var(--line);border-radius:14px}.aa-step{display:flex;gap:.7rem;padding:.5rem 0;border-bottom:1px dashed var(--line)}.aa-step:last-child{border-bottom:0}.aa-dot{width:10px;height:10px;border-radius:50%;margin-top:.4rem;flex:none;background:var(--ok)}.aa-dot.warn{background:var(--gold)}.aa-dot.fail{background:var(--red)}.aa-step b{display:block;font-size:.9rem;color:var(--text)}.aa-step small{display:block;color:var(--muted);margin-top:.1rem;overflow-wrap:anywhere}.aa-route{font-size:.78rem;color:var(--muted);text-transform:uppercase;letter-spacing:.08em;margin:.5rem 0}.aa-footer{text-align:center;color:var(--muted);font-size:.75rem;padding:2rem 0 0}.aa-footer span{color:var(--gold);padding:0 .3rem}
.st-key-agent_trace{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:1rem 1.2rem;margin-top:1rem}
@media(max-width:640px){.block-container{padding:1.5rem 1rem}.aa-hero h1{font-size:2.8rem}.aa-hero p{font-size:.95rem}}
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def hero():
    st.markdown(
        f"""<div class="aa-hero">
        <h1><span class="aa-title-ask">Ask</span><span class="aa-title-agent">Agent</span></h1>
        <p>Straight answers from FAST-NUCES rules, handbooks, fee schedules and academic calendars, with sources beside every answer.</p></div>""",
        unsafe_allow_html=True,
    )


def citation_chips(sources):
    chips = "".join(f'<span class="aa-cite">{html.escape(str(source))}</span>' for source in sources)
    if chips:
        st.markdown(f'<div class="aa-cites">{chips}</div>', unsafe_allow_html=True)


def trace_step(title, detail="", status="ok"):
    cls = status if status in {"warn", "fail"} else ""
    st.markdown(
        f'<div class="aa-step"><div class="aa-dot {cls}"></div><div><b>{html.escape(str(title))}</b>'
        f'<small>{html.escape(str(detail))}</small></div></div>',
        unsafe_allow_html=True,
    )
