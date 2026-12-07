from dotenv import load_dotenv
load_dotenv()
import streamlit as st, pandas as pd, io, json, re, hashlib
from pathlib import Path
from datetime import date, timedelta, datetime, timezone
from src.ingest import load_reviews
from src.validation import validate_reviews
from src.windows import apply_window, window_options
from src.analytics import compare_windows
from src.theme_analysis import analyze_themes
from src.fee_explainer import detect_fee_issue, build_fee_explainer, validate_fee_explainer
from src.product_pulse import generate_product_pulse, validate_product_pulse
from src.publishing import build_publish_payload, approved_envelope, publish_approved, run_optional_actions, append_audit_record, payload_fingerprint
from src.activity import read_activity, workflow_summary

st.set_page_config(page_title='Kuvera Product Pulse', page_icon='◆', layout='wide')
PAGES=['Workflow Overview','Upload Dataset','Review Analytics','Fee Explainer + Weekly Product Pulse','Approval & Publish','Activity & Completion']
COLORS=['#E64B4B','#F28C28','#E9C547','#A8D94A','#38B86B']

def go(page):
    # Widget-owned page_nav is never mutated after st.radio is instantiated.
    st.session_state._nav_target = page

def apply_nav_target():
    target = st.session_state.pop('_nav_target', None)
    if target in PAGES:
        st.session_state.page_nav = target

def init():
    defaults={'page_nav':PAGES[0],'uploaded_csv_bytes':None,'uploaded_csv_name':None,'analysis':None,'pulse_text':None,'saved_draft':None,'approval':None,'decision':None,'events':[],'upload_cycle':0}
    for k,v in defaults.items():
        if k not in st.session_state: st.session_state[k]=v

def event(action,status='complete',detail=''):
    st.session_state.events.append({'time':datetime.now().astimezone().isoformat(timespec='seconds'),'action':action,'status':status,'detail':detail})
def event_once(action,status='complete',detail=''):
    if not any(x.get('action')==action for x in st.session_state.events): event(action,status,detail)

def start_new_draft():
    # Reset workflow/session payload and force a fresh uploader widget instance.
    for key in ('uploaded_csv_bytes','uploaded_csv_name','analysis','pulse_text','saved_draft','approval','decision','publish_result','analysis_window_value','analysis_as_of','analysis_custom_start','analysis_custom_end'):
        st.session_state[key]=None
    st.session_state.events=[]
    st.session_state.upload_cycle=int(st.session_state.get('upload_cycle',0))+1
    event('New draft started','saved','Ready to upload a fresh CSV')
    go(PAGES[1])

def get_report():
    b=st.session_state.get('uploaded_csv_bytes')
    if not b: return None
    df=load_reviews(io.BytesIO(b)); return validate_reviews(df)

def get_analysis():
    if st.session_state.get('analysis') is not None: return st.session_state.analysis
    report=get_report()
    if not report or report['valid_rows']==0: return None
    choice=st.session_state.get('analysis_window_value',st.session_state.get('window_choice','Last 2 weeks')); asof=st.session_state.get('analysis_as_of',st.session_state.get('as_of',date.today()))
    cs=st.session_state.get('analysis_custom_start',st.session_state.get('custom_start')); ce=st.session_state.get('analysis_custom_end',st.session_state.get('custom_end'))
    filtered,start,end=apply_window(report['valid'],choice,asof,cs,ce)
    if filtered.empty: return None
    comp=compare_windows(report['valid'],start,end); themes=analyze_themes(filtered,max_themes=5)
    fee_issue=detect_fee_issue(filtered); fee=build_fee_explainer(fee_issue)
    st.session_state.analysis={'report':report,'filtered':filtered,'start':start,'end':end,'comparison':comp,'themes':themes,'fee_issue':fee_issue,'fee':fee}
    event_once('Analytics','complete',f'{len(filtered)} selected-window reviews; {len(themes["themes"])} themes')
    return st.session_state.analysis

init()
# Bright, color-forward visual system with accessible contrast and restrained motion.
st.markdown('''<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{--gold:#FFD34E;--gold2:#F0A928;--bg:#101010;--panel:#1b1b1b}
html,body,[class*="css"]{font-family:Inter,sans-serif}.stApp{background:radial-gradient(ellipse at 8% 0%,rgba(255,196,46,.10),transparent 35%),#101010;color:#F7F4ED}
[data-testid="stSidebar"]{background:linear-gradient(180deg,#050505 0%,#101010 75%,#211704 100%);border-right:1px solid #4B3712}
[data-testid="stSidebar"] [data-testid="stRadio"] label{font-size:1.13rem!important;font-weight:700!important;padding:.5rem .65rem!important;border-radius:12px;transition:all .22s ease;color:#F5F0E6!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label:hover{background:rgba(255,211,78,.16);color:#FFE68B!important;transform:translateX(4px)}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked){background:linear-gradient(100deg,#FFD34E 0%,#EFAE32 100%);color:#171006!important;box-shadow:inset 4px 0 #FFF0A8,0 5px 22px #E7A72B45;font-weight:800!important}
[data-testid="stSidebar"] [data-testid="stRadio"] label:has(input:checked) *{color:#171006!important}
.block-container{max-width:1450px;padding-top:1.45rem;animation:enter .32s ease-out}h1,h2,h3{color:#FFF9ED!important;letter-spacing:-.025em}p,label{color:#EDE7DC}
[data-testid="stMetric"]{border:1px solid #7C62C9;border-radius:15px;padding:1rem;background:linear-gradient(145deg,#4A2E78,#251B3C);box-shadow:0 7px 24px #0005}
[data-testid="stMetricLabel"]{color:#E8D5A0!important}[data-testid="stMetricValue"]{color:#FFF!important;font-weight:850!important}
.stButton>button,.stDownloadButton>button,[data-testid="stFormSubmitButton"] button{border-radius:11px;min-height:2.7rem;font-weight:750;border:1px solid #FFD34E;transition:all .22s cubic-bezier(.2,.8,.2,1)!important}
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"] button[kind="primary"]{background:linear-gradient(110deg,#FFE27A,#F0AE2C);color:#1B1203;box-shadow:0 5px 20px #F3B83A30}
.stButton>button[kind="secondary"],.stDownloadButton>button{background:linear-gradient(120deg,#30220D,#211A10);color:#FFE18A;border-color:#D9A52D}
.stButton>button:hover,.stDownloadButton>button:hover{transform:translateY(-3px) scale(1.018)!important;box-shadow:0 10px 28px #F0B32F45!important;filter:brightness(1.12)}
.stButton>button:active,.stDownloadButton>button:active{transform:scale(.975)!important}
[data-testid="stFileUploader"]{border:1px dashed #DDAA35;border-radius:16px;background:#17140E;padding:.7rem}
[data-testid="stExpander"]{border:1px solid #45391F!important;border-radius:13px!important;background:#181818}
[data-baseweb="select"]>div,[data-baseweb="input"]>div,[data-baseweb="textarea"]{background:#171717!important;border-color:#55452A!important}
.eyebrow{display:inline-block;padding:7px 14px;border-radius:99px;background:linear-gradient(110deg,#FFE27A,#EBAA2B);color:#1B1203;font-weight:850;font-size:12px;margin-bottom:8px}
.card{padding:17px 18px;border-radius:15px;border:1px solid #45403A;background:#1B1B1B;margin:.35rem 0}
.theme1{background:linear-gradient(145deg,#331919,#201616);border-color:#9C4A4A}.theme2{background:linear-gradient(145deg,#302414,#201A12);border-color:#B17C35}.theme3{background:linear-gradient(145deg,#1D2C38,#171D23);border-color:#4A8AB7}
.positive{background:#183326;border:1px solid #4DA879;border-radius:14px;padding:16px}.pain{background:#351C20;border:1px solid #D16B72;border-radius:14px;padding:16px}.neutral{background:#1D2A38;border:1px solid #6C9CCB;border-radius:14px;padding:16px}
.timeline{display:flex;gap:10px;align-items:stretch;flex-wrap:wrap}.timeline-step{flex:1;min-width:125px;padding:13px;border-radius:12px;border:1px solid var(--c);background:color-mix(in srgb,var(--c) 15%,#171717);border-top:4px solid var(--c)}
@keyframes enter{from{opacity:0;transform:translateY(8px)}to{opacity:1;transform:translateY(0)}}
/* Premium motion: restrained 3D hover, luminous brand and KPI depth */
.brand-hero{display:flex;align-items:center;gap:13px;margin:4px 0 18px;padding:13px 17px;border:1px solid #72551B;border-radius:17px;background:linear-gradient(115deg,#211805,#15130F 58%,#241A35);box-shadow:0 12px 28px #0006;perspective:900px;animation:brandRise .65s cubic-bezier(.2,.8,.2,1)}
.brand-mark{font-size:34px;color:#FFD34E;display:inline-block;filter:drop-shadow(0 0 9px #FFC83D88);animation:markFloat 3.8s ease-in-out infinite}
.brand-word{font-size:clamp(1.15rem,2vw,1.55rem);font-weight:900;letter-spacing:.075em;background:linear-gradient(100deg,#FFF4BE,#FFD34E,#FFF9E2,#E9A92B);background-size:220% auto;background-clip:text;-webkit-background-clip:text;color:transparent;animation:goldShimmer 5s linear infinite}
.brand-sub{font-size:.72rem;letter-spacing:.19em;color:#C9B98C;font-weight:700}
[data-testid="stMetric"]{transform-style:preserve-3d;transition:transform .28s ease,box-shadow .28s ease,filter .28s ease;animation:metricIn .55s both}
[data-testid="stMetric"]:hover{transform:translateY(-6px) rotateX(2deg) rotateY(-2deg);box-shadow:0 18px 34px #0007,0 0 0 1px #B99BFF;filter:brightness(1.12)}
.chart-panel{padding:16px 18px 10px;border:1px solid #34313B;border-radius:16px;background:linear-gradient(145deg,#171717,#121212);box-shadow:0 10px 26px #0005;margin:8px 0 18px}.chart-title{font-weight:800;color:#F4EBDD;margin-bottom:8px;letter-spacing:.02em}
.rating-track{height:24px;background:#292929;border-radius:999px;overflow:hidden;box-shadow:inset 0 2px 6px #0008}
.rating-fill{height:100%;border-radius:999px;animation:barGrow .9s cubic-bezier(.16,1,.3,1) both;transform-origin:left;box-shadow:0 0 12px color-mix(in srgb,var(--barcolor) 35%,transparent)}
.rating-summary{display:flex;height:18px;border-radius:99px;overflow:hidden;background:#292929;margin:8px 0 17px;box-shadow:0 4px 14px #0005}
.rating-summary span{height:100%;animation:barGrow 1.1s ease-out both;transform-origin:left}
@keyframes brandRise{from{opacity:0;transform:translateY(-12px) rotateX(-7deg)}to{opacity:1;transform:translateY(0) rotateX(0)}}
@keyframes markFloat{0%,100%{transform:translateY(0) rotateY(0)}50%{transform:translateY(-3px) rotateY(18deg)}}
@keyframes goldShimmer{to{background-position:220% center}}
@keyframes metricIn{from{opacity:.35;transform:translateY(12px) scale(.985)}to{opacity:1;transform:translateY(0) scale(1)}}
@keyframes barGrow{from{transform:scaleX(.03);opacity:.45}to{transform:scaleX(1);opacity:1}}
/* Stage-specific motion language */
.stage-overview{--stageGlow:#F2C15A;animation:overviewReveal .7s ease both}
.stage-upload{--stageGlow:#55C7A5;animation:uploadReveal .6s cubic-bezier(.2,.8,.2,1) both}
.stage-analytics{--stageGlow:#78AFFF;animation:analyticsReveal .65s ease-out both}
.stage-pulse{--stageGlow:#B58BFF;animation:pulseReveal .7s ease both}
.stage-approval{--stageGlow:#F2A45D;animation:approvalReveal .65s ease both}
.stage-activity{--stageGlow:#55D4C2;animation:activityReveal .7s ease both}
.stage-heading{border-left:4px solid var(--stageGlow);padding-left:13px;text-shadow:0 0 22px color-mix(in srgb,var(--stageGlow) 20%,transparent)}
@keyframes overviewReveal{from{opacity:0;transform:translateY(10px)}to{opacity:1;transform:none}}
@keyframes uploadReveal{from{opacity:0;transform:translateX(-14px)}to{opacity:1;transform:none}}
@keyframes analyticsReveal{from{opacity:0;filter:blur(3px);transform:translateY(8px)}to{opacity:1;filter:none;transform:none}}
@keyframes pulseReveal{from{opacity:0;transform:scale(.985)}to{opacity:1;transform:scale(1)}}
@keyframes approvalReveal{from{opacity:0;transform:translateY(9px) rotateX(-2deg)}to{opacity:1;transform:none}}
@keyframes activityReveal{from{opacity:0;transform:translateX(10px)}to{opacity:1;transform:none}}
/* Global dark alert/status surfaces: no pale Streamlit notification boxes */
div[data-testid="stAlert"]{background:#1B1B1F!important;color:#F8F6F0!important;border:1px solid #5A4930!important;border-left:5px solid #C9A43B!important;border-radius:13px!important;box-shadow:0 6px 22px #0005!important}
div[data-testid="stAlert"] *,div[data-testid="stAlert"] p,div[data-testid="stAlert"] span{color:#F8F6F0!important}
div[data-testid="stAlert"] svg{filter:drop-shadow(0 0 4px #C9A43B55)}
/* Text editors remain dark with high-contrast copy and caret */
.stTextArea textarea,[data-testid="stTextArea"] textarea{background:#171719!important;color:#FFFFFF!important;border:1px solid #6B5835!important;border-radius:12px!important;caret-color:#FFD34E!important; -webkit-text-fill-color:#FFFFFF!important}
.stTextArea textarea::placeholder{color:#BDB7AA!important;opacity:1!important}
/* Select control and open dropdown menu */
[data-baseweb="select"]>div{background:#171719!important;color:#F8F6F0!important;border:1px solid #6B5835!important}
[data-baseweb="popover"] [role="listbox"],[data-baseweb="menu"],[data-baseweb="popover"] ul{background:#1B1B1F!important;color:#F8F6F0!important;border:1px solid #8C6A2A!important}
[data-baseweb="popover"] [role="option"],[data-baseweb="menu"] li{background:#1B1B1F!important;color:#F8F6F0!important}
[data-baseweb="popover"] [role="option"]:hover,[data-baseweb="popover"] [aria-selected="true"],[data-baseweb="menu"] li:hover{background:#332746!important;color:#FFE27A!important}
/* Gold primary controls retain their animation, now with black iconography and text */
.stButton>button[kind="primary"],[data-testid="stFormSubmitButton"] button[kind="primary"]{color:#111006!important}
.stButton>button[kind="primary"] *,[data-testid="stFormSubmitButton"] button[kind="primary"] *{color:#111006!important;fill:#111006!important}
/* Complete the existing Kuvera hero frame while retaining its gradient and shimmer */
.brand-hero{position:relative;min-height:72px;overflow:hidden;border:1px solid #72551B;background:linear-gradient(115deg,#211805 0%,#15130F 54%,#241A35 100%);box-shadow:0 12px 28px #0006,0 0 0 1px #6E552A22 inset}
.brand-hero:after{content:"";position:absolute;right:0;top:0;bottom:0;width:26%;pointer-events:none;background:linear-gradient(90deg,transparent,rgba(126,79,185,.10));border-right:1px solid rgba(191,153,77,.25)}
/* Streamlit-version-resistant dark surfaces: alert internals, uploader dropzone, and native toolbar */
[data-testid="stAlert"], [data-testid="stAlert"] > div, [data-testid="stAlert"] [data-testid="stMarkdownContainer"], [data-testid="stAlert"] [data-testid="stMarkdownContainer"] > div,
[data-testid="stAlert"] p, [data-testid="stAlert"] ul, [data-testid="stAlert"] li {
  background-color:#1B1B1F!important;color:#F8F6F0!important;-webkit-text-fill-color:#F8F6F0!important;
}
[data-testid="stAlert"]{background:#1B1B1F!important;border:1px solid #5A4930!important;border-left:5px solid #C9A43B!important}
[data-testid="stAlert"] svg{color:#FFD34E!important;fill:currentColor!important}
[data-testid="stFileUploader"]{background:#17140E!important;color:#F8F6F0!important;border:1px dashed #DDAA35!important}
[data-testid="stFileUploader"] section,[data-testid="stFileUploaderDropzone"],section[data-testid="stFileUploaderDropzone"]{background:#1B1B1F!important;color:#F8F6F0!important;border:1px dashed #8C6A2A!important}
[data-testid="stFileUploader"] section *,[data-testid="stFileUploaderDropzone"] *{color:#F8F6F0!important;-webkit-text-fill-color:#F8F6F0!important}
[data-testid="stFileUploader"] button{background:#30220D!important;color:#FFE18A!important;border:1px solid #D9A52D!important}
[data-testid="stHeader"],[data-testid="stToolbar"],header[data-testid="stHeader"]{background:rgba(16,16,16,.98)!important;color:#F8F6F0!important}
[data-testid="stHeader"] *,[data-testid="stToolbar"] *{color:#F8F6F0!important}
[data-testid="stDecoration"]{background:linear-gradient(90deg,#FFD34E,#6B4AA0,#FFD34E)!important;height:2px!important}
/* Targeted fee-signal state: deep green, bright white, gold count, contrasting emerald glow */
.fee-signal{display:flex;align-items:center;gap:18px;padding:17px 20px;margin:8px 0 18px;border:1px solid #20D66A;border-left:5px solid #12C85A;border-radius:14px;background:linear-gradient(110deg,#06351D 0%,#052718 60%,#07351F 100%);color:#FFFFFF;box-shadow:0 0 0 1px #0C8B43 inset,0 0 20px #0AC65A25;animation:feeSignalIn .55s ease-out both}
.fee-signal-icon{display:grid;place-items:center;flex:0 0 42px;width:42px;height:42px;border-radius:50%;background:#0CBF4A;color:#FFFFFF!important;font-size:26px;font-weight:900;box-shadow:0 0 15px #16D65C55}
.fee-signal-copy{display:flex;flex-direction:column;gap:5px;color:#FFFFFF!important}
.fee-signal-copy strong{font-size:1.16rem;font-weight:850;color:#FFFFFF!important}
.fee-signal-copy span{color:#FFFFFF!important}
.fee-signal-copy span b{color:#FFD34E!important}
@keyframes feeSignalIn{from{opacity:0;transform:translateY(7px);box-shadow:0 0 0 #0AC65A00}to{opacity:1;transform:translateY(0);box-shadow:0 0 0 1px #0C8B43 inset,0 0 20px #0AC65A25}}
@media(prefers-reduced-motion:reduce){*,*:before,*:after{animation:none!important;transition:none!important}}
</style>''',unsafe_allow_html=True)

with st.sidebar:
    st.markdown('<div style="display:flex;gap:10px;align-items:center;padding:10px 4px 22px"><span style="font-size:28px;color:#FFD34E">◆</span><div><b style="font-size:20px;color:#fff">Kuvera</b><div style="font-size:12px;color:#D7C9A4;letter-spacing:.08em">PRODUCT PULSE</div></div></div><div style="font-size:12px;font-weight:800;color:#FFD34E;margin:4px 4px 12px">PRODUCT INTELLIGENCE</div>',unsafe_allow_html=True)
    # Apply requested programmatic navigation before instantiating the radio widget.
    _target = st.session_state.pop('_nav_target', None)
    if _target in PAGES:
        st.session_state.page_nav = _target
    nav=st.radio('Workflow',PAGES,key='page_nav',label_visibility='collapsed')
    st.caption('Evidence-first · Approval-gated')

st.markdown('<div class="brand-hero"><span class="brand-mark">◆</span><div><div class="brand-word">KUVERA PRODUCT PULSE</div><div class="brand-sub">CUSTOMER SIGNAL → PRODUCT INTELLIGENCE</div></div><div style="margin-left:auto;color:#D8B65B;font-size:12px;font-weight:800;letter-spacing:.12em">EVIDENCE · ACTION · IMPACT</div></div>',unsafe_allow_html=True)
st.markdown(f'<span class="eyebrow">STAGE {PAGES.index(nav)+1} / 6</span>',unsafe_allow_html=True)
stage_class={PAGES[0]:"stage-overview",PAGES[1]:"stage-upload",PAGES[2]:"stage-analytics",PAGES[3]:"stage-pulse",PAGES[4]:"stage-approval",PAGES[5]:"stage-activity"}.get(nav,"stage-overview")
stage_title={PAGES[0]:"Workflow Overview",PAGES[1]:"Upload Dataset",PAGES[2]:"Review Analytics",PAGES[3]:"Fee Explainer + Weekly Product Pulse",PAGES[4]:"Approval & Publish",PAGES[5]:"Activity & Completion"}.get(nav,"Kuvera")
st.markdown(f'<div class="{stage_class} stage-heading"><span style="font-weight:850;color:var(--stageGlow)">{stage_title}</span></div>',unsafe_allow_html=True)


if nav==PAGES[0]:
    st.title('Turn user reviews into product insights')
    st.markdown('Transform customer feedback into evidence-backed product decisions—with explicit review and approval controls.')
    steps=[('01','#E7B83D','Upload & validate','CSV schema, date coverage, duplicates and data quality.'),('02','#4AA8F0','Review analytics','Rating distribution, themes and customer evidence.'),('03','#A78BFA','Explain & synthesize','Fee transparency explainer and weekly product pulse.'),('04','#38B86B','Approve & publish','Human-controlled save, approve, reject and publishing actions.'),('05','#D77BB7','Audit completion','Color-coded run history and completion summary.')]
    cols=st.columns(5)
    for c,(n,color,title,desc) in zip(cols,steps):
        c.markdown(f'<div class="card" style="border-top:5px solid {color};min-height:180px"><div style="color:{color};font-weight:900">{n}</div><h3>{title}</h3><p>{desc}</p></div>',unsafe_allow_html=True)
    st.button('Start workflow →',type='primary',on_click=go,args=(PAGES[1],))

elif nav==PAGES[1]:
    st.title('Upload dataset')
    st.write('Upload and validate a review CSV. Analysis begins only after you select the reporting window and run it.')
    up=st.file_uploader('CSV · maximum 200 MB',type=['csv'],key=f'csv_upload_{st.session_state.upload_cycle}')
    st.download_button('⬇ Download sample CSV',data=(Path(__file__).parent/'assets/sample_reviews.csv').read_bytes(),file_name='kuvera_sample_reviews.csv',mime='text/csv')
    st.info('Required columns: review_id, date, review_text. Optional: rating, helpful_votes, developer_replied.')
    if up:
        if up.size>200*1024*1024: st.error('File exceeds 200 MB.')
        else:
            try:
                report=validate_reviews(load_reviews(up)); k=st.columns(3)
                k[0].metric('Rows received',report['input_rows']);k[1].metric('Valid rows',report['valid_rows']);k[2].metric('Quarantined',report['quarantined_rows'])
                st.caption(f'{up.name} · {up.size/1024:.1f} KB · coverage {report["date_min"]} to {report["date_max"]}')
                for w in report['warnings']:st.warning(w)
                choice=st.selectbox('Analysis window',list(window_options().keys()),key='window_choice')
                asof=st.date_input('As-of date',date.today(),key='as_of')
                cs=ce=None
                if choice=='Custom date range':
                    a,b=st.columns(2);cs=a.date_input('Start date',asof-timedelta(days=13),key='custom_start');ce=b.date_input('End date',asof,key='custom_end')
                if st.button('Run analysis →',type='primary',disabled=report['valid_rows']==0):
                    st.session_state.uploaded_csv_bytes=up.getvalue();st.session_state.uploaded_csv_name=up.name;st.session_state.analysis=None;st.session_state.pulse_text=None;st.session_state.approval=None;st.session_state.decision=None
                    st.session_state.analysis_window_value=choice;st.session_state.analysis_as_of=asof;st.session_state.analysis_custom_start=cs;st.session_state.analysis_custom_end=ce
                    event('CSV uploaded','complete',f'{report["valid_rows"]} valid rows');event('Validation','complete',f'{report["quarantined_rows"]} quarantined')
                    go(PAGES[2]);st.rerun()
            except Exception as e:st.error(f'CSV validation failed: {e}')
    if st.session_state.uploaded_csv_bytes: st.success(f'Loaded dataset: {st.session_state.uploaded_csv_name}. Use sidebar to revisit or proceed to analytics.')

elif nav==PAGES[2]:
    st.title('Review analytics')
    if not st.session_state.uploaded_csv_bytes: st.warning('Upload a dataset first.');st.button('Go to upload',on_click=go,args=(PAGES[1],));st.stop()
    try:
        a=get_analysis()
        if not a: st.warning('No eligible reviews in the selected period. Return to Upload Dataset and choose another window.');st.stop()
        r=a['report'];cur=a['comparison']['current'];f=a['filtered'];themes=a['themes']
        st.caption(f'{a["start"]} – {a["end"]} inclusive · {len(f)} eligible reviews · deterministic, evidence-based analysis')
        m=st.columns(4)
        m[0].metric('Valid reviews',r['valid_rows']);m[1].metric('Selected reviews',cur['review_count']);m[2].metric('Average rating',cur['average_rating']);m[3].metric('Positive 4–5★',f'{cur["positive_pct"]}%')
        if len(f)<10:st.warning(f'Exploratory sample only: {len(f)} reviews (<10). Interpret theme ranks cautiously.')
        st.subheader('Rating distribution')
        dist=pd.DataFrame({'Rating':[f'{i} ★' for i in range(1,6)],'Reviews':[cur['rating_distribution'][str(i)] for i in range(1,6)],'Share (%)':[cur['rating_percentages'][str(i)] for i in range(1,6)]})
        # Actual vertical bar chart (not a stacked-share strip), using rating-specific palette.
        st.markdown('<div class="chart-panel"><div class="chart-title">Rating counts by star · multicolor bars</div>',unsafe_allow_html=True)
        chart_data=dist.set_index("Rating")[["Reviews"]]
        try:
            import altair as alt
            rating_chart=alt.Chart(dist).mark_bar(
                cornerRadiusTopLeft=8,cornerRadiusTopRight=8,
                stroke="#171717",strokeWidth=0.8
            ).encode(
                x=alt.X("Rating:N",sort=[f"{i} ★" for i in range(1,6)],title="Rating"),
                y=alt.Y("Reviews:Q",title="Number of reviews"),
                color=alt.Color("Rating:N",scale=alt.Scale(domain=[f"{i} ★" for i in range(1,6)],range=COLORS),legend=None),
                tooltip=["Rating","Reviews","Share (%)"]
            ).properties(height=270)
            st.altair_chart(rating_chart,width="stretch")
        except Exception:
            # Accessible fallback chart: each bar rendered as a distinct colored progress row.
            for i,row in dist.iterrows():
                w=max(2,int(float(row["Reviews"])/max(float(dist["Reviews"].max()),1)*100))
                st.markdown(f'<div style="display:flex;gap:12px;align-items:center;margin:9px 0"><b style="width:52px;color:{COLORS[i]}">{row["Rating"]}</b><div class="rating-track" style="flex:1"><div class="rating-fill" style="width:{w}%;background:{COLORS[i]}"></div></div><b>{row["Reviews"]}</b></div>',unsafe_allow_html=True)
        st.markdown('</div>',unsafe_allow_html=True)
        max_count=max(dist['Reviews'].max(),1)
        for i,row in dist.iterrows():
            width=max(2,int(row['Reviews']/max_count*100));color=COLORS[i]
            st.markdown(f'<div style="display:flex;align-items:center;gap:12px;margin:10px 0"><b style="width:52px;color:{color}">{row["Rating"]}</b><div class="rating-track" style="flex:1"><div class="rating-fill" style="--barcolor:{color};width:{width}%;background:linear-gradient(90deg,{color},{color}CC);"></div></div><b style="min-width:145px;text-align:right">{row["Reviews"]} reviews · {row["Share (%)"]}%</b></div>',unsafe_allow_html=True)
        st.subheader('Top 3 themes')
        theme_colors=['#B58BFF','#55C7A5','#F2A45D']
        for idx,t in enumerate(themes['top_themes'][:3]):
            color=theme_colors[idx%3]
            st.markdown(f'<div class="card" style="background:{color}18;border:1px solid {color};border-left:7px solid {color}"><div style="color:{color};font-weight:850">THEME {idx+1}</div><h3>{t["theme"]}</h3><b>{t["count"]} reviews · {t["share_pct"]}% · average {t["avg_rating"]}</b></div>',unsafe_allow_html=True)
            with st.expander(f'Inspect evidence — {t["theme"]}'):
                for e in t['evidence']:st.markdown(f'**{e["review_id"]} · {e["date"]} · {e["rating"]}★**\n\n{e["review_text"]}')
        pcol,ncol,zcol=st.columns(3)
        with pcol:
            st.markdown('<div class="positive"><h3>Positive signals</h3>',unsafe_allow_html=True)
            for x in themes['positive_signals'][:4]:st.write(f'{x["rating"]}★ · {x["text"]}');st.caption(x['review_id'])
            st.markdown('</div>',unsafe_allow_html=True)
        with ncol:
            st.markdown('<div class="pain"><h3>Pain points</h3>',unsafe_allow_html=True)
            for x in themes['pain_points'][:4]:st.write(f'{x["rating"]}★ · {x["text"]}');st.caption(x['review_id'])
            st.markdown('</div>',unsafe_allow_html=True)
        with zcol:
            st.markdown('<div class="neutral"><h3>Neutral signals</h3>',unsafe_allow_html=True)
            for x in themes['neutral_signals'][:4]:st.write(f'3★ · {x["text"]}');st.caption(x['review_id'])
            st.markdown('</div>',unsafe_allow_html=True)
        st.subheader('Verbatim customer quotes')
        for q in themes['quotes']:st.markdown(f'> {q["quote"]}');st.caption(f'{q["review_id"]} · {q["date"]} · {q["rating"]}★')
        st.download_button('⬇ Download selected-window CSV',f.to_csv(index=False).encode(),file_name='selected_reviews.csv',mime='text/csv')
        st.button('Continue to Fee Explainer & Pulse →',type='primary',on_click=go,args=(PAGES[3],))
    except Exception as e:st.error(f'Analytics could not be rendered: {e}')

elif nav==PAGES[3]:
    st.title('Fee Explainer + Weekly Product Pulse')
    a=get_analysis()
    if not a:st.warning('Complete dataset upload and analysis first.');st.button('Go to upload',on_click=go,args=(PAGES[1],));st.stop()
    fee_issue=a['fee_issue'];fee=a['fee'];themes=a['themes'];cur=a['comparison']['current']
    with st.container(border=True):
        st.markdown('### Fee explainer')
        if fee.get('status')=='grounded' and not validate_fee_explainer(fee):
            st.markdown(f'<div class="fee-signal"><span class="fee-signal-icon">✓</span><div class="fee-signal-copy"><strong>Customer signal detected</strong><span><b>{fee["evidence_count"]} fee-related review(s)</b> in selected window</span></div></div>',unsafe_allow_html=True)
            st.markdown("**What the official pricing disclosure says**")
            for b in fee['bullets']: st.write('• '+b)
            st.markdown("**Matched customer evidence (perception, not verified transaction facts)**")
            for ev in fee.get('evidence',[])[:5]:
                st.markdown(f'> {ev["quote"]}')
                st.caption(f'Review ID: {ev["review_id"]} · {ev["date"]} · {ev["rating"] if ev["rating"] is not None else "Unrated"}★')
            st.download_button('⬇ Download fee explainer',json.dumps(fee,indent=2,ensure_ascii=False),file_name='fee_explainer.json',mime='application/json')
        else:
            st.info(fee.get('message','No FX/fee-related reviews matched this window.'))
            st.markdown("**Official pricing reference (general information—not a window-specific review insight)**")
            st.write("Kuvera's pricing page publishes its current US Stocks charges and notes that bank remittance fees and FX spreads may vary. Use the official page for current terms.")
        st.markdown("#### Official source links")
        st.caption(f"Sources surfaced by the prototype · reviewed in this build on {fee.get('last_checked') or date.today().isoformat()}. Always confirm the live page before publishing.")
        for source in fee.get('sources',[]):
            st.markdown(f'🔗 **[{source["title"]}]({source["url"]})**  ')
            st.caption(f'{source["source_type"]} — {source.get("supports","")}')
        st.caption("Source applicability caveat: Kuvera's product routes/disclosures can differ. Check the pricing page and disclosure applicable to the account journey under review.")
    with st.container(border=True):
        st.markdown('### Weekly Product Pulse')
        pulse=generate_product_pulse(cur,themes,fee_issue,fee,themes['quotes'],a['start'],a['end'])
        if st.session_state.pulse_text is None:
            st.session_state.pulse_text=pulse['body'];event_once('Weekly pulse drafted','complete',f'{pulse["word_count"]} words')
        edited=st.text_area('Edit pulse (maximum 250 words)',value=st.session_state.pulse_text,height=360,key='pulse_editor')
        st.session_state.pulse_text=edited
        wc=len(re.findall(r'\b\w+\b',edited));st.metric('Word count',wc)
        if wc>250:st.error('Pulse exceeds 250 words; reduce before continuing.')
        st.download_button('⬇ Download weekly pulse Markdown',edited.encode(),file_name='weekly_product_pulse.md',mime='text/markdown')
        st.download_button('⬇ Download theme evidence JSON',json.dumps(themes,indent=2,ensure_ascii=False,default=str),file_name='theme_evidence.json',mime='application/json')
    if st.button('Continue to Approval & Publish →',type='primary',disabled=wc>250 or not edited.strip()):
        event_once('Pulse reviewed','complete',f'{wc} words reviewed')
        st.session_state._nav_target = PAGES[4]
        st.rerun()

elif nav==PAGES[4]:
    st.title('Approval & Publish')
    a=get_analysis()
    if not a or not st.session_state.pulse_text:st.warning('Generate/review the pulse first.');st.button('Go to Pulse',on_click=go,args=(PAGES[3],));st.stop()
    pulse=st.session_state.pulse_text;fee=a['fee'] if a['fee'].get('status')=='grounded' and not validate_fee_explainer(a['fee']) else {'status':'blocked','bullets':[],'sources':[]}
    payload=build_publish_payload(date.today(),a['start'],a['end'],a['themes'],pulse,a['fee_issue'],fee);finger=payload_fingerprint(payload)
    st.markdown('<div class="card"><b>Review exact content</b><p>Approval is tied to this content fingerprint. Editing the pulse returns you to review and requires fresh approval.</p></div>',unsafe_allow_html=True)
    st.caption('Fingerprint: '+finger[:16]);st.markdown('#### Weekly pulse');st.write(pulse)
    st.markdown('#### Fee clarification');
    if payload['explanation_bullets']:
        for b in payload['explanation_bullets']:st.write('• '+b)
    else:st.info('Fee explanation unavailable for this evidence window. Pulse can still be saved; fee-related publishing content remains omitted.')
    c1,c2,c3=st.columns(3)
    with c1:
        if st.button('🟢 Approve exact version',type='primary',width="stretch"):st.session_state.approval=finger;st.session_state.decision='approved';event('Approval','approved',finger);st.success('Exact version approved.')
    with c2:
        if st.button('🔴 Reject',width="stretch"):st.session_state.approval=None;st.session_state.decision='rejected';event('Review','rejected','Rejected by reviewer');st.warning('Rejected. Publishing is disabled.')
    with c3:
        if st.button('🔵 Save draft',width="stretch"):st.session_state.saved_draft={'fingerprint':finger,'pulse':pulse,'saved_at':datetime.now().isoformat()};event('Draft saved','saved');st.success('Draft saved in this session.')
    st.divider()
    if st.session_state.approval==finger and st.session_state.decision=='approved':
        if st.button('🟡 Publish approved version',type='primary'):
            envelope=approved_envelope(payload);results={'internal_publish':{'status':'complete','message':'Approved pulse recorded locally. External document append and Gmail draft are separate optional actions below.'}}
            path=str(Path(__file__).parent/'activity_log.jsonl');record=append_audit_record(path,envelope,results)
            st.session_state.publish_result=results;st.session_state.publish_record=record;event('Publish','complete','Approved fingerprint '+finger);st.success('Publish action completed; destination statuses are below.')
    else:st.button('🟡 Publish approved version',disabled=True,help='Approve this exact version first.')
    if st.session_state.get('publish_result'):
        for dest,outcome in st.session_state.publish_result.items():st.markdown(f'**{dest.replace("_"," ").title()}** · {outcome.get("status",outcome.get("mode"))}');st.caption(outcome.get('message',''))
    st.download_button('⬇ Download reviewed pulse',pulse,file_name='approved_or_reviewed_pulse.md',mime='text/markdown')
    st.markdown("### Optional external actions")
    st.caption("Independent opt-in actions. Approval alone triggers nothing. Gmail integration creates a draft only; this app will never send it.")
    approved_now=(st.session_state.approval==finger and st.session_state.decision=="approved")
    if not approved_now:
        st.info("Approve this exact content above before enabling external actions.")
    opt1,opt2=st.columns(2)
    with opt1:
        do_notion=st.checkbox("Append approved pulse to Notion",key="optional_notion_append",disabled=not approved_now)
        st.caption("Requires KUVERA_NOTION_MCP_BRIDGE_URL. Runs only when you click below.")
    with opt2:
        do_gmail=st.checkbox("Create Gmail draft (never send)",key="optional_gmail_draft",disabled=not approved_now)
        st.caption("Requires KUVERA_GMAIL_MCP_BRIDGE_URL. No send action is invoked.")
    selected=[k for k,enabled in (("notion_append",do_notion),("gmail_draft",do_gmail)) if enabled]
    if st.button("Run selected optional actions",type="secondary",disabled=(not approved_now or not selected),key="run_optional_external_actions"):
        env=approved_envelope(payload)
        results=run_optional_actions(env,selected)
        st.session_state.optional_action_results=results
        event("Optional external actions","complete",", ".join(selected))
        append_audit_record(str(Path(__file__).parent/'activity_log.jsonl'),env,results)
        st.success("Selected action(s) attempted. Review destination statuses below.")
    for dest,outcome in st.session_state.get("optional_action_results",{}).items():
        color={"complete":"#38B86B","not_configured":"#E7B83D","error":"#E64B4B"}.get(outcome.get("status"),"#4AA8F0")
        st.markdown(f'<div class="card" style="border-left:5px solid {color}"><b>{dest.replace("_"," ").title()}</b> · {outcome.get("status","unknown")}</div>',unsafe_allow_html=True)
        st.caption(outcome.get("message",outcome.get("response","")))

    st.button('View Activity & Completion →',type='primary',on_click=go,args=(PAGES[5],))

elif nav==PAGES[5]:
    st.title('Activity & Completion')
    a=get_analysis();published=bool(st.session_state.get('publish_result'));approved=st.session_state.get('decision')=='approved'
    workflow=[('Upload','#E7B83D',bool(st.session_state.uploaded_csv_bytes)),('Validate','#4AA8F0',bool(st.session_state.uploaded_csv_bytes)),('Analyze','#A78BFA',bool(a)),('Insights','#38B86B',bool(a)),('Pulse draft','#E59A43',bool(st.session_state.pulse_text)),('Review','#55C5D5',bool(st.session_state.pulse_text)),('Approve','#37B66B',approved),('Reject','#E64B4B',st.session_state.get('decision')=='rejected'),('Publish','#F0C340',published)]
    cols=st.columns(3)
    for i,(name,color,done) in enumerate(workflow):
        status=('REJECTED' if name=='Reject' and st.session_state.get('decision')=='rejected' else ('COMPLETED' if done else 'PENDING'))
        cols[i%3].markdown(f'<div class="card" style="border-top:5px solid {color};background:{color}18"><div style="color:{color};font-weight:900">● {status}</div><h3>{name}</h3><small>{"Recorded in this session" if done else "Awaiting workflow action"}</small></div>',unsafe_allow_html=True)
    st.subheader('Session activity timeline')
    rows=st.session_state.events[:]
    for row in rows[::-1]:st.markdown(f'<div class="card" style="border-left:5px solid { {"complete":"#38B86B","approved":"#38B86B","rejected":"#E64B4B","saved":"#4AA8F0"}.get(row["status"],"#E7B83D")}"><b>{row["action"]}</b> · {row["status"]}<br><small>{row["time"]} · {row["detail"]}</small></div>',unsafe_allow_html=True)
    path=Path(__file__).parent/'activity_log.jsonl';records=read_activity(path)
    if records:st.dataframe(pd.DataFrame([{'Timestamp':x.get('timestamp_utc'),'Fingerprint':x.get('payload_sha256'),'Destinations':', '.join(x.get('results',{}).keys())} for x in records]),width="stretch")
    if a:
        summary=workflow_summary(st.session_state.uploaded_csv_name,a['report'],a['start'],a['end'],len(a['filtered']),len(a['themes']['themes']),a['fee'].get('status'),len(re.findall(r'\b\w+\b',st.session_state.pulse_text or '')),st.session_state.get('publish_result'))
        st.download_button('⬇ Download completion summary',json.dumps(summary,indent=2,default=str),file_name='workflow_completion.json',mime='application/json')
    st.success('Workflow state shown above. Pending steps remain clearly marked; simulation destinations do not imply live writes.')
    st.markdown('<style>div[data-testid="stButton"]:has(button#new_draft_gold) button{background:linear-gradient(110deg,#FFE27A,#F0AE2C)!important;color:#1B1203!important;border:1px solid #FFD34E!important;font-weight:900!important;box-shadow:0 5px 20px #F3B83A30!important}</style>',unsafe_allow_html=True)
    st.button('✦ Create New Draft · Upload another CSV',key='new_draft_gold',type='primary',width="stretch",on_click=start_new_draft)

# Always visible, explicit next-step guidance for stage orientation.
if nav not in [PAGES[0],PAGES[5]]:
    st.caption('Workflow navigation is available in the sidebar. Each stage is rendered independently; prior stages are not stacked on this page.')
