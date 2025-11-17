import streamlit as st
import requests
import os

# --- 配置 Dify API ---
# 强烈建议使用 Streamlit 的 Secrets management 来管理你的 API 密钥，而不是硬编码在代码里。
# 部署时，在 Streamlit Community Cloud 的设置中配置 Secrets。
# 本地运行时，创建一个 .streamlit/secrets.toml 文件，内容如下：
# api_url = "https-://api.dify.ai/v1" # 替换为你的 API Base URL
# api_key = "sk-..." # 替换为你的 API Secret Key

# 从 Streamlit Secrets 中获取配置
try:
# 正确的代码
    API_URL = st.secrets["api_url"]  # 使用键 "api_url"
    API_KEY = st.secrets["api_key"]  # 使用键 "api_key"
# 如果本地没有配置 secrets.toml，则使用 os.environ 或直接写在这里（不推荐）
except FileNotFoundError:
    # 这是一个备用方案，更推荐使用 st.secrets
    API_URL = os.environ.get("DIFY_API_URL", "https://dify.yytt.kylechoy.top/v1") # 替换为你的 API Base URL
    API_KEY = os.environ.get("DIFY_API_KEY", "app-ohfxm5kVmb4G1I2YABEA5xmx") # 替换为你的 API Secret Key

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json"
}


# --- Streamlit 界面 ---

st.title("评论组文风优化智能体")

# 使用 st.columns 创建一个更美观的布局
col1, col2,col3 = st.columns(3)

# 在第一列中创建模型选择的下拉菜单
with col1:
    selected_model = st.selectbox(
        label="请选择生成模式：",
        options=['分段生成', '整篇生成'], # <-- 这里的选项列表最好和 Dify 中保持一致
        index=1  # 默认选中第一个选项
    )

# 在第二列中创建字数输入的数字框
with col2:
    word_count = st.number_input(
        label="请输入期望字数：",
        min_value=50,      # 允许输入的最小值
        max_value=2000,    # 允许输入的最大值
        value=1800,         # 默认显示的数值
        step=50            # 每次点击加减按钮变化的步长
    )
with col3:
    model_object = st.selectbox(
        label="请选择模仿账号：",
        options=['牛弹琴', '刘润'], # <-- 这里的选项列表最好和 Dify 中保持一致
        index=0  # 默认选中第一个选项
    )
st.caption("本应用由 Dify 后端和 Streamlit 前端驱动")

# 初始化 session state
# `st.session_state` 是 Streamlit 中用于在用户交互（如点击按钮）之间保存变量状态的机制。
if "messages" not in st.session_state:
    st.session_state.messages = []
if "conversation_id" not in st.session_state:
    st.session_state.conversation_id = "" # 用于存储 Dify 的会话 ID

# 显示历史聊天记录
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# 获取用户输入
if prompt := st.chat_input("你好，请选择需求后直接输入文本内容"):
    # 1. 将用户输入显示在界面上
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # 2. 调用 Dify API
    with st.chat_message("assistant"):
        message_placeholder = st.empty()
        message_placeholder.markdown("思考中... 🤔")

        payload = {
             "inputs": {
            "model": selected_model,      # <-- 将下拉框选择的值赋给 "model" 变量
            "reduced_count": word_count,   # <-- 将数字输入框的值赋给 "reduced_count" 变量
            "model_object":model_object
        },
            "query": prompt,
            "response_mode": "streaming",  # 使用流式响应以获得更好的体验
            "user": "streamlit-user",  # 唯一标识用户，可以是 session id
            "conversation_id": st.session_state.conversation_id # 传入会话ID
        }
        # st.write("发送的 Payload:")
        # st.json(payload)
        try:
            # 发送 POST 请求到 Dify API
            response = requests.post(f"{API_URL}/chat-messages", headers=HEADERS, json=payload, stream=True)
            response.raise_for_status() # 如果请求失败（例如4xx或5xx错误），则抛出异常

            full_response = ""
            # 处理流式响应
            for line in response.iter_lines():
                if line: 
                    decoded_line = line.decode('utf-8')
                    # Dify 流式响应以 "data: " 开头
                    if decoded_line.startswith('data: '):
                        import json
                        try:
                            # 解析 JSON 数据
                            data = json.loads(decoded_line[6:])
                            # 如果是消息块，并且内容是文本
                            if data['event'] == 'message' and 'answer' in data:
                                chunk = data['answer']
                                full_response += chunk
                                message_placeholder.markdown(full_response + "▌")
                            # 会话结束时，获取 conversation_id
                            if data['event'] == 'message_end':
                                st.session_state.conversation_id = data['conversation_id']
                        except json.JSONDecodeError:
                            print(f"无法解析的JSON行: {decoded_line}")


            message_placeholder.markdown(full_response)
            # 3. 将助手的完整回复保存到 session state
            st.session_state.messages.append({"role": "assistant", "content": full_response})

        except requests.exceptions.RequestException as e:
            error_message = f"API 请求失败: {e}"
            st.error(error_message)
            st.session_state.messages.append({"role": "assistant", "content": error_message})