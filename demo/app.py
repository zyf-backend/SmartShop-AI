import streamlit as st
import requests

API_URL = "http://127.0.0.1:8000/chat"

st.title("🛍️ AI 电商导购助手")

# 初始化聊天记录
if "messages" not in st.session_state:
    st.session_state.messages = []

# 显示历史聊天
for msg in st.session_state.messages:
    st.chat_message(msg["role"]).write(msg["content"])

# 接收用户输入
if prompt := st.chat_input("想买点什么？"):
    # 把"这一轮之前"的历史一起发给后端，后端才能理解"它多少钱"这种指代
    history = st.session_state.messages[:-1] if st.session_state.messages else []

    st.session_state.messages.append({"role": "user", "content": prompt})
    st.chat_message("user").write(prompt)

    with st.spinner("思考中..."):
        try:
            response = requests.post(
                API_URL,
                json={"question": prompt, "history": history},
                timeout=60,
            )
            response.raise_for_status()
            answer = response.json().get("answer", "出错了")
        except Exception as exc:
            answer = f"请求失败：{exc}"

    st.session_state.messages.append({"role": "assistant", "content": answer})
    st.chat_message("assistant").write(answer)