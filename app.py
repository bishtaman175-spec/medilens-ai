import os, io, requests, streamlit as st
import pandas as pd
import plotly.express as px
from dotenv import load_dotenv
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import inch

load_dotenv()
st.set_page_config(page_title="MediScan AI", page_icon="🩺", layout="wide")
API = os.getenv("MEDISCAN_API_URL", "http://localhost:8000").rstrip("/")
DISCLAIMER = "Educational information only. Not a medical diagnosis or treatment plan. Verify results with a qualified healthcare professional."

def api(method, path, token=None, **kwargs):
    headers = kwargs.pop("headers", {})
    if token: headers["Authorization"] = f"Bearer {token}"
    try:
        response = requests.request(method, API + path, headers=headers, timeout=180, **kwargs)
    except requests.RequestException as e:
        st.error(f"Cannot reach backend at {API}: {e}")
        return None
    if not response.ok:
        try: detail = response.json().get("detail", response.text)
        except Exception: detail = response.text
        st.error(f"API error ({response.status_code}): {detail}")
        return None
    return response.json() if response.content else {}

def init_state():
    for k,v in {"token":None,"user":None,"active_report":None,"chat":[]}.items():
        if k not in st.session_state: st.session_state[k]=v
init_state()

def login_panel():
    st.title("🩺 MediScan AI")
    st.caption("Multimodal medical report analysis and explanation")
    tab1, tab2 = st.tabs(["Sign in","Create account"])
    with tab1:
        with st.form("login"):
            email=st.text_input("Email")
            password=st.text_input("Password",type="password")
            submit=st.form_submit_button("Sign in", type="primary")
        if submit:
            data=api("POST","/auth/login",json={"email":email,"password":password})
            if data:
                st.session_state.token=data["access_token"]; st.session_state.user=data["full_name"]; st.rerun()
    with tab2:
        with st.form("register"):
            name=st.text_input("Full name")
            email=st.text_input("Email address")
            password=st.text_input("Password (at least 8 characters)",type="password")
            submit=st.form_submit_button("Create account",type="primary")
        if submit:
            data=api("POST","/auth/register",json={"full_name":name,"email":email,"password":password})
            if data:
                st.session_state.token=data["access_token"]; st.session_state.user=data["full_name"]; st.rerun()

def pdf_bytes(filename, analysis):
    buf=io.BytesIO()
    doc=SimpleDocTemplate(buf,pagesize=letter,rightMargin=42,leftMargin=42,topMargin=42,bottomMargin=42)
    styles=getSampleStyleSheet(); story=[]
    story += [Paragraph("MediScan AI – Report Explanation",styles["Title"]),Spacer(1,10)]
    story.append(Paragraph(f"<b>File:</b> {filename}",styles["Normal"]))
    story.append(Paragraph(f"<b>Report type:</b> {analysis.get('report_type','Unknown')}",styles["Normal"]))
    story.append(Spacer(1,10))
    story.append(Paragraph("Summary",styles["Heading2"]))
    story.append(Paragraph(analysis.get("summary",""),styles["BodyText"]))
    story.append(Spacer(1,10))
    story.append(Paragraph("Extracted markers",styles["Heading2"]))
    rows=[["Test","Result","Unit","Reference","Status"]]
    for m in analysis.get("markers",[]):
        rows.append([m.get("test_name",""),m.get("result",""),m.get("unit",""),
                     m.get("reference_range",""),m.get("status","")])
    t=Table(rows,repeatRows=1,colWidths=[1.35*inch,0.8*inch,0.55*inch,1.25*inch,0.8*inch])
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#243B53")),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),("GRID",(0,0),(-1,-1),.4,colors.grey),
        ("VALIGN",(0,0),(-1,-1),"TOP"),("FONTSIZE",(0,0),(-1,-1),7),("PADDING",(0,0),(-1,-1),5)]))
    story.append(t)
    for title,key in [("Key observations","key_observations"),("Questions for your clinician","questions_for_clinician"),("Limitations","limitations")]:
        story += [Spacer(1,10),Paragraph(title,styles["Heading2"])]
        for item in analysis.get(key,[]): story.append(Paragraph("• "+item,styles["BodyText"]))
    story += [Spacer(1,14),Paragraph(DISCLAIMER,styles["Italic"])]
    doc.build(story); return buf.getvalue()

def render_analysis(report):
    a=report["analysis"]
    st.subheader("Report overview")
    c1,c2,c3=st.columns(3)
    c1.metric("Report type",a.get("report_type","Unknown"))
    c2.metric("Markers extracted",len(a.get("markers",[])))
    c3.metric("Report date",a.get("report_date","Not visible"))
    st.markdown("### AI summary")
    st.write(a.get("summary",""))
    markers=a.get("markers",[])
    if markers:
        df=pd.DataFrame(markers)
        st.markdown("### Test markers")
        st.dataframe(df[["test_name","result","unit","reference_range","status","explanation"]],
                     use_container_width=True, hide_index=True)
        numeric=[]
        for m in markers:
            try:
                value=float(str(m["result"]).replace(",","").split()[0])
                numeric.append({"Test":m["test_name"],"Value":value,"Status":m["status"]})
            except (ValueError,TypeError,IndexError): pass
        if numeric:
            st.markdown("### Numeric result visualization")
            chart_df=pd.DataFrame(numeric)
            st.plotly_chart(px.bar(chart_df,x="Test",y="Value",color="Status",
                                   title="Extracted numeric values (not a clinical reference-range chart)"),
                            use_container_width=True)
    for title,key in [("Key observations","key_observations"),
                      ("Questions to ask your clinician","questions_for_clinician"),
                      ("Analysis limitations","limitations")]:
        st.markdown(f"### {title}")
        items=a.get(key,[])
        if items:
            for item in items: st.markdown(f"- {item}")
        else: st.caption("None provided.")
    st.warning(a.get("disclaimer",DISCLAIMER))
    st.download_button("⬇️ Download PDF summary",pdf_bytes(report["filename"],a),
                       file_name="mediscan_summary.pdf",mime="application/pdf")

def main_app():
    with st.sidebar:
        st.title("🩺 MediScan AI")
        st.write(f"Signed in as **{st.session_state.user}**")
        page=st.radio("Navigation",["New analysis","Report history","About"])
        if st.button("Sign out"):
            for k in ["token","user","active_report","chat"]: st.session_state[k]=None if k!="chat" else []
            st.rerun()
        st.divider()
        st.caption("Private demo account • Keep your credentials secure")
    token=st.session_state.token
    st.title("MediScan AI")
    st.caption("Understand your medical reports with multimodal AI")
    st.info(DISCLAIMER)
    if page=="New analysis":
        st.subheader("Upload a report")
        file=st.file_uploader("Select PDF, PNG or JPEG",type=["pdf","png","jpg","jpeg"])
        if file:
            st.caption(f"{file.name} • {file.size/1024:.1f} KB")
            if st.button("Analyze report",type="primary"):
                with st.spinner("Analyzing report with AI..."):
                    result=api("POST","/reports/analyze",token=token,
                               files={"file":(file.name,file.getvalue(),file.type)})
                if result:
                    st.session_state.active_report=result; st.session_state.chat=[]; st.rerun()
        if st.session_state.active_report:
            report=st.session_state.active_report
            render_analysis(report)
            st.divider(); st.subheader("Ask about this report")
            for item in st.session_state.chat:
                with st.chat_message(item["role"]): st.write(item["content"])
            question=st.chat_input("Ask a question about the report...")
            if question:
                st.session_state.chat.append({"role":"user","content":question})
                with st.chat_message("user"): st.write(question)
                with st.spinner("Preparing answer..."):
                    answer=api("POST",f"/reports/{report['id']}/chat",token=token,
                               json={"question":question})
                if answer:
                    st.session_state.chat.append({"role":"assistant","content":answer["answer"]})
                    with st.chat_message("assistant"): st.write(answer["answer"])
    elif page=="Report history":
        st.subheader("Your saved analyses")
        rows=api("GET","/reports",token=token)
        if rows:
            for r in rows:
                with st.expander(f"{r['filename']} · {r['report_type']} · {r['created_at'][:10]}"):
                    if st.button("Open report",key=f"open_{r['id']}"):
                        item=api("GET",f"/reports/{r['id']}",token=token)
                        if item: st.session_state.active_report=item; st.session_state.chat=[]; st.rerun()
                    if st.button("Delete report",key=f"delete_{r['id']}"):
                        if api("DELETE",f"/reports/{r['id']}",token=token):
                            st.success("Deleted."); st.rerun()
        elif rows==[]: st.caption("No reports yet. Upload your first report.")
    else:
        st.subheader("About this project")
        st.markdown("""
**MediScan AI** is an educational multimodal report-explanation prototype.

- Frontend: Streamlit
- Backend: FastAPI
- AI: OpenAI Responses API
- Database: SQLite
- Visualization: Plotly
- PDF summary: ReportLab

The AI can misread medical values. Verify extracted values against the original document.
Do not use this application for diagnosis, treatment, medication changes or emergency care.
""")

if not st.session_state.token:
    login_panel()
else:
    main_app()
