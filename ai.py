import streamlit as st
import requests
from typing import List, Dict, Optional

# ========== 从 Streamlit Secrets 读取配置 ==========
BASE_URL = st.secrets.get("BASE_URL", "https://api.apiyi.com/v1")

# 两个模型的独立配置
MODEL_CHATGPT = st.secrets.get("MODEL_CHATGPT", "gpt-5-mini")
API_KEY_CHATGPT = st.secrets["API_KEY_CHATGPT"]

MODEL_GEMINI = st.secrets.get("MODEL_GEMINI", "gemini-3-flash-preview")
API_KEY_GEMINI = st.secrets["API_KEY_GEMINI"]


# ========== AI 聊天类（动态支持不同 api_key 和 model）==========
class AIChat:
    def __init__(self, api_key: str, model: str, base_url: str):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip('/')
        self.conversation_history: List[Dict[str, str]] = []

    def _call_api(self, messages: List[Dict[str, str]]) -> Optional[str]:
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False
        }
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=60)
            resp.raise_for_status()
            data = resp.json()
            if "choices" in data and len(data["choices"]) > 0:
                return data["choices"][0]["message"]["content"]
            else:
                st.error(f"响应格式异常: {data}")
                return None
        except Exception as e:
            st.error(f"API 请求失败: {e}")
            return None

    def send_message(self, user_input: str) -> Optional[str]:
        self.conversation_history.append({"role": "user", "content": user_input})
        reply = self._call_api(self.conversation_history)
        if reply:
            self.conversation_history.append({"role": "assistant", "content": reply})
        return reply

    def clear_history(self):
        self.conversation_history = []


# ========== Streamlit UI ==========
st.set_page_config(page_title="双模型 AI 聊天", page_icon="🤖", layout="centered")

st.title("🤖 双模型 AI 聊天助手")
st.caption("支持 ChatGPT 和 Gemini 自由切换")

# 侧边栏：模型切换 + 控制
with st.sidebar:
    st.header("⚙️ 设置")

    # 模型选择（这就是你要的“小窗口”）
    model_option = st.radio(
        "选择模型",
        ("ChatGPT (gpt-5-mini)", "Gemini (gemini-3-flash-preview)"),
        index=0,
        help="切换模型会自动清空对话历史"
    )

    # 根据选择确定使用的 api_key 和 model
    if model_option == "ChatGPT (gpt-5-mini)":
        current_api_key = API_KEY_CHATGPT
        current_model = MODEL_CHATGPT
        model_name_display = "ChatGPT"
    else:
        current_api_key = API_KEY_GEMINI
        current_model = MODEL_GEMINI
        model_name_display = "Gemini"

    # 清空按钮
    if st.button("🧹 清空当前对话"):
        st.session_state.chat.clear_history()
        st.session_state.messages = []
        st.rerun()

# 初始化或切换模型时的处理
if "chat" not in st.session_state or st.session_state.get("current_model_key") != current_model:
    # 模型发生变化，重新创建 AIChat 实例并清空历史
    st.session_state.chat = AIChat(current_api_key, current_model, BASE_URL)
    st.session_state.messages = []
    st.session_state.current_model_key = current_model
    # 可选：提示切换成功
    st.toast(f"已切换到 {model_name_display} 模型，对话已重置", icon="🔄")

# 显示聊天记录
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# 聊天输入框
if prompt := st.chat_input("在这里输入你的问题..."):
    # 用户消息
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # AI 回复
    with st.chat_message("assistant"):
        with st.spinner(f"{model_name_display} 思考中..."):
            reply = st.session_state.chat.send_message(prompt)
        if reply:
            st.markdown(reply)
            st.session_state.messages.append({"role": "assistant", "content": reply})
        else:
            st.error("😥 未收到有效回复，请检查 API 配置或网络")