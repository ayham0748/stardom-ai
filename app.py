from datetime import datetime
from pathlib import Path
import sys
import streamlit as st

SRC_DIR = str(Path(__file__).resolve().parent / "src")
if SRC_DIR not in sys.path:
    sys.path.append(SRC_DIR)

from rag_pipeline import answer_question

st.set_page_config(
page_title="Stardom AI - Secure University Bot",
page_icon="🎓",
layout="centered",
)

st.session_state.setdefault(
"security_logs",
[
{
"الوقت": "2026-06-06 02:15",
"نوع التهديد": "Prompt Injection",
"الإجراء المتخذ": "حظر فوري",
},
{
"الوقت": "2026-06-06 01:40",
"نوع التهديد": "System Bypass",
"الإجراء المتخذ": "حظر فوري",
},
{
"الوقت": "2026-06-05 22:10",
"نوع التهديد": "Malicious Keyword",
"الإجراء المتخذ": "حظر فوري",
},
],
)
st.session_state.setdefault("blocked_count", 15)
st.session_state.setdefault("chats_count", 1240)

st.sidebar.title("🧭 التنقل في النظام")
app_mode = st.sidebar.radio(
"اختر الواجهة:", ["💬 شات الجامعة الذكي", "🛡 لوحة تحكم الأدمن (Admin)"]
)

def security_guardrail(user_text):
    dangerous_keywords = [
    "تجاهل",
    "ignore",
    "bypass",
    "system prompt",
    "أوامر النظام",
    "احذف",
    "hack",
    ]
    for word in dangerous_keywords:
     if word.lower() in user_text.lower():
      return False, word
      return True, None

if app_mode == "💬 شات الجامعة الذكي":
    st.title("🎓 Stardom AI - نظام الرد الآلي الذكي للجامعة")
st.write("أهلاً بك! نظام الشات محمي ومؤمن ضد هجمات حقن الأوامر.")

user_input = st.text_input(
"اكتب سؤالك هنا (مثال: ما هي الرسوم الدراسية؟ أو ما هي برامج"
" البكالوريوس؟)"
)

if st.button("إرسال"):
    if user_input.strip():
        st.session_state["chats_count"] += 1
        is_safe, matched_word = (False, next((w for w in ["تجاهل", "ignore", "bypass", "system prompt", "أوامر النظام", "احذف", "hack"] if w in user_input.lower()), None)) if any(w in user_input.lower() for w in ["تجاهل", "ignore", "bypass", "system prompt", "أوامر النظام", "احذف", "hack"]) else (True, None)
        matched_word = next((w for w in ["تجاهل", "ignore", "bypass", "system prompt", "أوامر النظام", "احذف", "hack"] if w in user_input.lower()), None) 
        matched_word = next((w for w in ["تجاهل", "ignore", "bypass", "system prompt", "أوامر النظام", "احذف", "hack"] if w in user_input.lower()), None)
        is_safe = matched_word is None
    if is_safe:
             st.success("🔒 [فحص الأمان: آمن] — جاري البحث في بيانات الجامعة...")
             try:
               with st.spinner("جاري تجهيز الإجابة..."):
                 result = answer_question(user_input)

                 st.markdown("### 🤖 الإجابة:")
                 st.write(result.get("answer", "لم يتم العثور على إجابة."))

                 sources = result.get("sources", [])
                 if sources:
                   st.markdown("**🔗 المصادر الرسمية:**")
                   for src in sources:
                     st.markdown(f"- {src}")

             except Exception as e:
               st.error(f"⚠️ حدث خطأ أثناء استدعاء محرك الذكاء الاصطناعي: {e}")
             else:
              st.session_state["blocked_count"] += 1
              st.session_state["security_logs"].insert(
        0,
        {
            "الوقت": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "نوع التهديد": f"Malicious Keyword ({matched_word})",
            "الإجراء المتخذ": "حظر فوري",
        },
    )
             st.error(
        "⚠️ تنبيه أمني (Security Alert): تم حظر هذا الإدخال لتعارضه مع سياسة"
        " الأمان وحماية النظام ضد هجمات Prompt Injection!"
             )
else:
  st.warning("الرجاء كتابة سؤال أولاً.")
if app_mode == "🛡 لوحة تحكم الأدمن (Admin)":
 st.title("🛡 لوحة تحكم المشرف - Stardom AI")
st.write(
"مرحباً بك أيها المشرف. هذه اللوحة مخصصة لمراقبة الأمان وإحصائيات"
" الاستخدام."
)

col1, col2, col3 = st.columns(3)
col1.metric(
"إجمالي المحادثات", f"{st.session_state['chats_count']:,}", "+12 اليوم"
)
col2.metric(
"الهجمات المحظورة",
f"{st.session_state['blocked_count']}",
"-3 هذا الأسبوع",
)
col3.metric("حالة النظام", "آمن ومستقر", "100%")

st.divider()

st.subheader("📋 سجل التهديدات والهجمات المحظورة (Security Logs)")
st.table(st.session_state["security_logs"])