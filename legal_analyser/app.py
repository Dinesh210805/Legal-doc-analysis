import streamlit as st
import json
from extractor import extract_text_by_page, build_annotated_text, get_document_stats
from analyser import analyze_document, ask_question
from engine.models import RiskLevel

# ─── Page config ────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Legal Analyzer",
    page_icon="⚖️",
    layout="wide",
)

# ─── Color helpers ───────────────────────────────────────────────────────────
RISK_COLORS = {
    RiskLevel.HIGH:   ("#ff4b4b", "🔴"),
    RiskLevel.MEDIUM: ("#ffa500", "🟡"),
    RiskLevel.LOW:    ("#21c354", "🟢"),
}

def risk_badge(level: RiskLevel) -> str:
    color, emoji = RISK_COLORS[level]
    return f'<span style="background:{color}22; color:{color}; padding:2px 10px; border-radius:12px; font-size:13px; font-weight:600;">{emoji} {level.value}</span>'

# ─── Session state init ──────────────────────────────────────────────────────
if "report" not in st.session_state:
    st.session_state.report = None
if "doc_text" not in st.session_state:
    st.session_state.doc_text = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

# ─── Header ──────────────────────────────────────────────────────────────────
st.title("⚖️ AI Legal Document Analyzer")
st.caption("Upload any contract or legal document — get an instant risk report with clause citations.")
st.divider()

# ─── Sidebar ─────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("📄 Upload Document")
    uploaded_file = st.file_uploader("Choose a PDF", type=["pdf"])

    if uploaded_file:
        pdf_bytes = uploaded_file.read()
        chunks = extract_text_by_page(pdf_bytes)
        stats = get_document_stats(chunks)
        doc_text = build_annotated_text(chunks)

        st.success(f"✅ Loaded: **{uploaded_file.name}**")
        st.metric("Pages", stats["pages"])
        st.metric("Words", f"{stats['words']:,}")
        st.metric("Est. Tokens", f"~{stats['estimated_tokens']:,}")

        if st.button("🔍 Analyze Document", type="primary", use_container_width=True):
            with st.spinner("Analyzing clauses and flagging risks…"):
                try:
                    report = analyze_document(doc_text)
                    st.session_state.report = report
                    st.session_state.doc_text = doc_text
                    st.session_state.chat_history = []
                    st.rerun()
                except Exception as e:
                    st.error(f"Analysis failed: {e}")

    st.divider()
    st.caption("Powered by Groq · Llama 3.3 70B")

# ─── Main content ─────────────────────────────────────────────────────────────
if st.session_state.report is None:
    st.info("👈 Upload a PDF and click **Analyze Document** to get started.")
    st.markdown("""
    **What this tool does:**
    - 📋 Identifies and categorizes all major clauses
    - 🚨 Flags risky or one-sided provisions with severity ratings
    - 💬 Lets you ask follow-up questions about the document
    - 📥 Exports a structured JSON report
    """)
else:
    report = st.session_state.report

    # ── Top metrics ───────────────────────────────────────────────────────────
    col1, col2, col3, col4 = st.columns(4)
    high   = sum(1 for r in report.risk_flags if r.severity == RiskLevel.HIGH)
    medium = sum(1 for r in report.risk_flags if r.severity == RiskLevel.MEDIUM)
    low    = sum(1 for r in report.risk_flags if r.severity == RiskLevel.LOW)

    col1.metric("Document Type",    report.document_type)
    col2.metric("🔴 High Risks",    high)
    col3.metric("🟡 Medium Risks",  medium)
    col4.metric("🟢 Low Risks",     low)

    st.divider()

    # ── Overall risk + summary ────────────────────────────────────────────────
    risk_color, _ = RISK_COLORS[report.overall_risk]
    st.markdown(f"### {report.document_title}")
    st.markdown(
        f'**Overall Risk:** {risk_badge(report.overall_risk)}',
        unsafe_allow_html=True,
    )
    st.info(report.executive_summary)

    # ── Tabs ──────────────────────────────────────────────────────────────────
    tab1, tab2, tab3, tab4 = st.tabs(
        ["🚨 Risk Flags", "📋 Clauses", "💡 Recommendations", "💬 Ask a Question"]
    )

    # ── Tab 1: Risk Flags ─────────────────────────────────────────────────────
    with tab1:
        if not report.risk_flags:
            st.success("No significant risk flags found.")
        else:
            # Sort: High → Medium → Low
            order = {RiskLevel.HIGH: 0, RiskLevel.MEDIUM: 1, RiskLevel.LOW: 2}
            sorted_flags = sorted(report.risk_flags, key=lambda r: order[r.severity])

            for flag in sorted_flags:
                color, emoji = RISK_COLORS[flag.severity]
                with st.expander(f"{emoji} {flag.title}  —  {flag.risk_type.value}", expanded=(flag.severity == RiskLevel.HIGH)):
                    st.markdown(
                        f'**Severity:** {risk_badge(flag.severity)}',
                        unsafe_allow_html=True,
                    )
                    st.markdown(f"**Why it's risky:** {flag.explanation}")
                    st.code(f'"{flag.exact_quote}"', language=None)
                    st.markdown(f"💡 **Recommendation:** {flag.recommendation}")

    # ── Tab 2: Clauses ────────────────────────────────────────────────────────
    with tab2:
        if not report.clauses:
            st.write("No clauses extracted.")
        else:
            # Group by clause type
            from collections import defaultdict
            grouped = defaultdict(list)
            for clause in report.clauses:
                grouped[clause.clause_type.value].append(clause)

            for clause_type, clauses in grouped.items():
                st.markdown(f"#### {clause_type}")
                for c in clauses:
                    page_label = f" *(Page {c.page_number})*" if c.page_number else ""
                    with st.expander(c.summary[:80] + "…" + page_label):
                        st.markdown(f"**Summary:** {c.summary}")
                        st.code(f'"{c.exact_quote}"', language=None)
                st.divider()

            # Missing clauses
            if report.missing_clauses:
                st.markdown("#### ⚠️ Missing Clauses")
                for mc in report.missing_clauses:
                    st.warning(f"**Not found:** {mc}")

    # ── Tab 3: Recommendations ────────────────────────────────────────────────
    with tab3:
        st.markdown("### Top Recommendations")
        for i, rec in enumerate(report.recommendations, 1):
            st.markdown(f"**{i}.** {rec}")

        st.divider()
        st.markdown("### 📥 Export Report")
        report_json = json.dumps(report.model_dump(), indent=2, default=str)
        st.download_button(
            label="Download JSON Report",
            data=report_json,
            file_name="legal_analysis_report.json",
            mime="application/json",
        )

    # ── Tab 4: Q&A ────────────────────────────────────────────────────────────
    with tab4:
        st.markdown("Ask anything about the document — cite specific clauses, compare terms, check for loopholes.")

        # Display chat history
        for msg in st.session_state.chat_history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])

        # Input
        if question := st.chat_input("e.g. What happens if I terminate early?"):
            st.session_state.chat_history.append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.write(question)

            with st.chat_message("assistant"):
                with st.spinner("Analyzing…"):
                    answer = ask_question(st.session_state.doc_text, question)
                st.write(answer)
                st.session_state.chat_history.append({"role": "assistant", "content": answer})