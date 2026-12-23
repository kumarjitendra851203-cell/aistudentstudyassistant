import logging, random
from datetime import date
import pandas as pd, plotly.express as px, streamlit as st
import config, db, services as sv

st.set_page_config(page_title="AI Study Assistant", page_icon="📘", layout="wide")
st.markdown("<style>[data-testid=stMetric]{border:1px solid #d5deea;border-left:5px solid #2456a6;border-radius:8px;padding:12px}</style>", unsafe_allow_html=True)
ss = st.session_state

if "uid" not in ss:
    st.title("AI Study Assistant")
    mode = st.radio("Account", ["Log in", "Register"], horizontal=True)
    name = st.text_input("Username").strip()
    pw = st.text_input("Password", type="password")
    if st.button(mode):
        found = db.rows(db.User, username=name)
        if mode == "Register":
            if len(name) < 3 or len(pw) < 8: st.error("Use 3+ characters for the username and 8+ for the password.")
            elif found: st.error("That username is taken.")
            else:
                ss.uid = db.add(db.User(username=name, password_hash=sv.hash_pw(pw))).id; st.rerun()
        elif found and sv.check_pw(pw, found[0].password_hash):
            ss.uid = found[0].id; st.rerun()
        else: st.error("Wrong username or password.")
    st.stop()

uid = ss.uid
page = st.sidebar.radio("Go to", ["Dashboard","My Documents","Upload PDF","AI Chat","PDF Summarizer","Quiz Generator","Flashcards","Study Planner","Progress Analytics","Settings"])
if st.sidebar.button("Log out"): ss.clear(); st.rerun()
if not config.KEY: st.sidebar.warning("Demo mode: AI features are off.")
docs = db.rows(db.Document, user_id=uid)

def pick():
    if not docs: st.info("Upload a PDF first."); st.stop()
    d = st.selectbox("Document", docs, format_func=lambda d: f"{d.filename} (#{d.id})")
    return d, db.rows(db.Chunk, document_id=d.id)

def show():
    st.title(page)
    if page in ("Dashboard", "Progress Analytics"):
        att, tasks = db.rows(db.Attempt, user_id=uid), db.rows(db.Task, user_id=uid)
        avg = sum(a.score / a.total for a in att) / len(att) * 100 if att else 0
        for c, (label, v) in zip(st.columns(4), [("Documents", len(docs)), ("Questions asked", len(db.rows(db.Message, user_id=uid, role="user"))),
                ("Quizzes completed", len(att)), ("Average score", f"{avg:.0f}%")]):
            c.metric(label, v)
        if att:
            st.plotly_chart(px.line(x=[a.created_at for a in att], y=[100*a.score/a.total for a in att], markers=True, labels={"x":"Date","y":"Score %"}, title="Quiz performance"))
        else: st.info("Complete a quiz to see your progress chart.")
        if page == "Dashboard":
            st.subheader("Recent documents")
            for d in docs[::-1][:5]: st.write(f"{d.filename} · {d.created_at:%d %b %Y}")
        else:
            if docs: st.plotly_chart(px.histogram(x=[d.created_at.date() for d in docs], labels={"x":"Date"}, title="Documents uploaded"))
            if tasks: st.plotly_chart(px.histogram(pd.DataFrame([{"Subject":t.subject, "Status":"Done" if t.done else "Pending"} for t in tasks]), x="Subject", color="Status", title="Tasks by subject"))
    elif page == "Upload PDF":
        f = st.file_uploader("Choose a PDF", type="pdf")
        if f and st.button("Process PDF"):
            with st.spinner("Reading the PDF"):
                n, chunks = sv.extract(f.name, f.getvalue())
                d = db.add(db.Document(user_id=uid, filename=f.name, page_count=n, status="Text extracted"))
                db.add(*[db.Chunk(document_id=d.id, page=p, text=t) for p, t in chunks])
            st.success(f"Processed {n} pages.")
    elif page == "My Documents":
        if not docs: st.info("No documents yet.")
        for d in docs:
            st.write(f"**{d.filename}** · {d.page_count} pages · {d.created_at:%d %b %Y} · {d.status}")
            if st.button("Delete", key=f"del{d.id}"):
                db.remove(db.Chunk, document_id=d.id); db.remove(db.Message, document_id=d.id, user_id=uid)
                db.remove(db.Document, id=d.id, user_id=uid); st.rerun()
    elif page == "AI Chat":
        d, chunks = pick()
        history = db.rows(db.Message, user_id=uid, document_id=d.id)
        if st.button("Clear conversation"): db.remove(db.Message, user_id=uid, document_id=d.id); st.rerun()
        for m in history: st.chat_message(m.role).write(m.content)
        q = st.chat_input("Ask about this document")
        if q:
            st.chat_message("user").write(q)
            with st.spinner("Searching the document"): a = sv.answer(chunks, q[:2000], history)
            db.add(db.Message(user_id=uid, document_id=d.id, role="user", content=q),
                   db.Message(user_id=uid, document_id=d.id, role="assistant", content=a))
            st.chat_message("assistant").write(a)
    elif page == "PDF Summarizer":
        d, chunks = pick()
        kind = st.selectbox("Summary type", ["Short summary","Detailed summary","Chapter-wise summary","Important points","Exam-oriented summary","Revision notes"])
        if st.button("Generate summary"):
            with st.spinner("Summarizing"): ss.summary = (d.id, sv.ask("Summarize only the given study material.", f"{kind}:\n{sv.material(chunks)}"))
        if ss.get("summary", (None,))[0] == d.id:
            text = ss.summary[1]
            st.code(text, language=None, wrap_lines=True)  # has a copy button
            st.download_button("Download TXT", text, "summary.txt")
            st.download_button("Download PDF", sv.to_pdf(text), "summary.pdf")
    elif page == "Quiz Generator":
        d, chunks = pick()
        kind = st.selectbox("Type", ["multiple-choice (4 options)","true/false","short-answer"])
        level = st.selectbox("Difficulty", ["Beginner","Intermediate","Advanced"])
        n = st.slider("Questions", 3, 15, 5)
        if st.button("Generate quiz"):
            with st.spinner("Writing questions"):
                quiz = db.add(db.Quiz(user_id=uid, title=d.filename, difficulty=level, questions=sv.make_quiz(chunks, kind, level, n)))
            ss.quiz, ss.i, ss.given, ss.result = quiz, 0, [], None
        if ss.get("quiz"):
            qs, i = ss.quiz.questions, ss.i
            if i < len(qs):
                q = qs[i]
                st.progress(i / len(qs), f"Question {i+1} of {len(qs)}")
                st.write(q["question"])
                key = f"q{ss.quiz.id}_{i}"
                g = st.radio("Options", q["options"], index=None, key=key) if q["options"] else st.text_input("Your answer", key=key)
                if st.button("Submit answer") and g: ss.given.append(g); ss.i += 1; st.rerun()
            else:
                if ss.result is None:
                    ss.result = [sv.is_correct(q, g) for q, g in zip(qs, ss.given)]
                    db.add(db.Attempt(user_id=uid, quiz_id=ss.quiz.id, score=sum(ss.result), total=len(qs)))
                st.success(f"Score: {sum(ss.result)}/{len(qs)}")
                for q, g, ok in zip(qs, ss.given, ss.result):
                    st.write(f"{'✅' if ok else '❌'} {q['question']}\n\nYou: {g} · Correct: {q['answer']}\n\n{q['explanation']}")
        st.subheader("History")
        titles = {q.id: f"{q.title} ({q.difficulty})" for q in db.rows(db.Quiz, user_id=uid)}
        for a in db.rows(db.Attempt, user_id=uid)[::-1]: st.write(f"{titles[a.quiz_id]}: {a.score}/{a.total} on {a.created_at:%d %b}")
    elif page == "Flashcards":
        sets = db.rows(db.CardSet, user_id=uid)
        if docs:
            d, chunks = pick()
            if st.button("Generate flashcards"):
                with st.spinner("Making cards"): ss.cards, ss.n, ss.title = sv.make_cards(chunks, 10), 0, d.filename
        if sets:
            s = st.selectbox("Saved sets", sets, format_func=lambda s: f"{s.title} (#{s.id})")
            if st.button("Open set"): ss.cards, ss.n, ss.title = list(s.cards), 0, s.title
        if ss.get("cards"):
            a, b, c, e = st.columns(4)
            if a.button("Previous"): ss.n -= 1
            if b.button("Next"): ss.n += 1
            if c.button("Shuffle"): random.shuffle(ss.cards); ss.n = 0
            if e.button("Save set"): db.add(db.CardSet(user_id=uid, title=ss.title, cards=ss.cards)); st.success("Saved.")
            i = ss.n % len(ss.cards)
            st.progress((i+1) / len(ss.cards), f"Card {i+1} of {len(ss.cards)}")
            st.subheader(ss.cards[i]["front"])
            with st.expander("Show answer"): st.write(ss.cards[i]["back"])
    elif page == "Study Planner":
        with st.form("task", clear_on_submit=True):
            subject, topic, due = st.text_input("Subject"), st.text_input("Topic"), st.date_input("Target date", date.today())
            if st.form_submit_button("Add task"):
                if subject.strip() and topic.strip(): db.add(db.Task(user_id=uid, subject=subject.strip(), topic=topic.strip(), due=due))
                else: st.error("Enter both subject and topic.")
        tasks = db.rows(db.Task, user_id=uid)
        if tasks: st.progress(sum(t.done for t in tasks) / len(tasks), "Study progress")
        for done, label in [(False, "Pending"), (True, "Completed")]:
            st.subheader(label)
            for t in [t for t in tasks if t.done == done]:
                if st.checkbox(f"{t.subject}: {t.topic} (due {t.due:%d %b})", value=done, key=f"t{t.id}") != done:
                    t.done = not done; db.add(t); st.rerun()
    else:
        st.write(f"Model: `{config.MODEL}`  \nEmbeddings: `{config.EMBED}`  \nAPI key: {'set' if config.KEY else 'missing'}  \nUpload limit: {config.MAX_MB} MB")
        st.caption("Change these in .env and restart. For dark mode, open the ⋮ menu, then Settings.")

try: show()
except (ValueError, RuntimeError) as e: st.error(str(e))
except Exception as e:
    logging.error("Request failed: %s", type(e).__name__)
    hints = {"AuthenticationError":"The API key is invalid.", "RateLimitError":"API quota or rate limit reached.", "APIConnectionError":"Network problem. Check your connection."}
    st.error(hints.get(type(e).__name__, "Something went wrong. Please try again."))

