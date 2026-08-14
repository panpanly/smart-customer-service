import streamlit as st
import requests
import uuid
from dotenv import load_dotenv
import os

load_dotenv()


def init_session():
    if "user_id" not in st.session_state:
        st.session_state.user_id = str(uuid.uuid4())
    if "messages" not in st.session_state:
        st.session_state.messages = [{"role":"assistant","content":"您好！我是智能客服，请问有什么可以帮您？"}]


def send_message(message:str):
    st.session_state.messages.append({"role":"user","content":message})

    try:
        response = requests.post(
            f"{os.getenv("API_BASE_URL")}/chat",
            json={"user_id":st.session_state.user_id,"message":message}
        )
        response.raise_for_status()
        data = response.json()
        st.session_state.messages.append({"role":"assistant","content":data["response"]})
    except Exception as e:
        st.session_state.messages.append({"role":"assistant","content":f"抱歉！服务暂不可用: {str(e)}"})


def main():
    st.title("智能客服系统")

    # 初始化用户信息
    init_session()

    # 渲染历史消息
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])

    # 调试
    with st.expander("会话消息状态"):
        st.json(st.session_state.messages)

    if prompt := st.chat_input("请输入您的问题..."):
        send_message(prompt)
        # 重新渲染脚本，为了渲染UI
        st.rerun()

if __name__ == "__main__":
    main()

