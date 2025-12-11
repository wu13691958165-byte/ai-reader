import streamlit as st
import pyttsx3
import requests
import re
import os
import time
from openai import OpenAI

# --- 1. 页面配置 ---
st.set_page_config(page_title="DeepRead", layout="centered", page_icon="🎧")

# --- 2. 注入 iOS 风格 CSS (核心魔法) ---
st.markdown("""
<style>
    /* 全局去噪 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* 背景色：高级灰 */
    .stApp {
        background-color: #F5F5F7;
    }

    /* 模拟 App 的卡片质感 (毛玻璃) */
    .app-card {
        background: rgba(255, 255, 255, 0.85);
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: 24px;
        padding: 30px;
        box-shadow: 0 10px 40px rgba(0, 0, 0, 0.06);
        border: 1px solid rgba(255, 255, 255, 0.6);
        margin-bottom: 20px;
    }

    /* 标题样式 */
    .hero-title {
        font-family: -apple-system, BlinkMacSystemFont, sans-serif;
        font-size: 2.2rem;
        font-weight: 700;
        color: #1D1D1F;
        text-align: center;
        margin-bottom: 5px;
        letter-spacing: -0.5px;
    }
    .hero-subtitle {
        font-size: 0.9rem;
        color: #86868B;
        text-align: center;
        margin-bottom: 30px;
    }

    /* 按钮美化：仿 iOS 按钮 */
    .stButton > button {
        width: 100%;
        border-radius: 18px;
        background-color: #007AFF;
        color: white;
        font-weight: 600;
        padding: 12px 0;
        border: none;
        transition: transform 0.1s;
    }
    .stButton > button:hover {
        background-color: #0062CC;
        transform: scale(0.98);
    }

    /* 输入框美化 */
    .stTextInput > div > div > input {
        border-radius: 16px;
        background-color: white;
        border: 1px solid #D2D2D7;
        padding: 12px;
    }
    
    /* 选项卡美化 (模拟底部导航的逻辑结构) */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        background-color: rgba(255,255,255,0.5);
        padding: 10px;
        border-radius: 20px;
        justify-content: center;
    }
    .stTabs [data-baseweb="tab"] {
        height: 50px;
        border-radius: 12px;
        background-color: transparent;
        border: none;
        color: #86868B;
        font-weight: 600;
    }
    .stTabs [aria-selected="true"] {
        background-color: #FFFFFF !important;
        color: #1D1D1F !important;
        box-shadow: 0 2px 10px rgba(0,0,0,0.05);
    }
    
    /* 去除白框的罪魁祸首 */
    div[data-testid="stVerticalBlock"] > div {
        margin-top: 0;
    }

</style>
""", unsafe_allow_html=True)

# --- 3. 核心逻辑 (后端) ---

def clean_text_strict(text):
    if "Markdown Content:" in text:
        text = text.split("Markdown Content:")[-1]
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text)
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text)
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'http[s]?://\S+', '', text)
    text = re.sub(r'\s+', ' ', text).strip()
    return text

def get_web_content(url):
    reader_url = f"https://r.jina.ai/{url}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        response = requests.get(reader_url, headers=headers, timeout=15)
        return response.text
    except Exception as e:
        return f"Error: {e}"

def ask_deepseek(text, api_key):
    client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
    input_text = text[:4000]
    prompt = f"""
    你是我的知识助理。请完成以下任务：
    1. 用一句话概括主旨。
    2. 提炼 3 个最有价值的核心观点。
    3. 风格简洁、口语化。
    文章：{input_text}
    """
    try:
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            stream=False
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI 思考失败: {e}"

def run_offline_tts(text):
    engine = pyttsx3.init()
    # 尝试设置中文语音
    for voice in engine.getProperty('voices'):
        if 'zh' in voice.id.lower() or 'chinese' in voice.name.lower():
            engine.setProperty('voice', voice.id)
            break
    
    filename = f"audio_{int(time.time())}.mp3"
    engine.save_to_file(text, filename)
    engine.runAndWait()
    return filename

def save_to_kb(summary, url):
    if not os.path.exists("knowledge_base"):
        os.makedirs("knowledge_base")
    filename = f"knowledge_base/Kb_{int(time.time())}.md"
    with open(filename, "w", encoding="utf-8") as f:
        f.write(f"Source: {url}\n\n{summary}")
    return filename

# --- 4. 界面布局 (App 结构) ---

# 顶部 Logo 区域
st.markdown('<div class="hero-title">DeepRead</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-subtitle">阅听万物 · 你的知识外脑</div>', unsafe_allow_html=True)

# 核心导航结构：使用 Tabs 模拟 App 底部导航
tab_home, tab_kb, tab_me = st.tabs(["🏠 首页", "📚 知识库", "👤 我的"])

# --- Tab 1: 首页 (功能区) ---
with tab_home:
    st.markdown('<div class="app-card">', unsafe_allow_html=True)
    
    url_input = st.text_input("文章链接", placeholder="粘贴公众号 / 知乎 / 新闻链接...")
    
    # 模式选择
    mode = st.radio("选择模式", ["✨ AI 智能提炼", "📄 朗读原文"], horizontal=True, label_visibility="collapsed")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("开始处理"):
        # 1. 获取 API Key (优先从 Secrets 获取，没有则从 Session State 获取)
        api_key = st.session_state.get('user_api_key', '')
        try:
            if not api_key: 
                api_key = st.secrets["DEEPSEEK_KEY"]
        except: pass

        if not url_input:
            st.toast("⚠️ 请先粘贴网址")
        elif "AI" in mode and not api_key:
            st.toast("🔒 请先去「我的」页面配置 Key")
        else:
            status = st.status("正在连接知识网络...", expanded=True)
            
            # 抓取
            status.write("🕸️ 正在抓取内容...")
            raw_text = get_web_content(url_input)
            
            if "Error" in raw_text:
                status.update(label="抓取失败", state="error")
                st.error("无法读取链接")
            else:
                clean_text = clean_text_strict(raw_text)
                final_content = ""
                
                # AI 处理
                if "AI" in mode:
                    status.write("🧠 AI 正在思考...")
                    summary = ask_deepseek(clean_text, api_key)
                    if "失败" in summary:
                        status.update(label="AI 报错", state="error")
                        st.error(summary)
                        st.stop()
                    final_content = summary
                    # 自动保存
                    save_to_kb(summary, url_input)
                else:
                    final_content = clean_text[:1000]
                
                # 语音
                status.write("🎙️ 正在录制...")
                try:
                    audio_path = run_offline_tts(final_content)
                    status.update(label="处理完成", state="complete", expanded=False)
                    
                    st.success("✅ 已生成")
                    st.audio(audio_path)
                    st.info(final_content)
                    
                except Exception as e:
                    status.update(label="语音失败", state="error")
                    st.error(str(e))
    
    st.markdown('</div>', unsafe_allow_html=True)

# --- Tab 2: 知识库 (列表区) ---
with tab_kb:
    st.markdown('<div class="app-card">', unsafe_allow_html=True)
    st.markdown("### 📂 我的收藏")
    
    if not os.path.exists("knowledge_base"):
        st.caption("暂无内容，快去首页生成一条吧")
    else:
        files = sorted(os.listdir("knowledge_base"), reverse=True)
        if not files:
            st.caption("空空如也")
        else:
            for f in files:
                with st.expander(f"📄 {f}", expanded=False):
                    with open(f"knowledge_base/{f}", "r", encoding="utf-8") as file:
                        st.markdown(file.read())
    
    st.markdown('</div>', unsafe_allow_html=True)

# --- Tab 3: 我的 (设置区) ---
with tab_me:
    st.markdown('<div class="app-card">', unsafe_allow_html=True)
    st.markdown("### ⚙️ 设置")
    
    # 这里的 Key 会保存在内存里
    current_key = st.session_state.get('user_api_key', '')
    new_key = st.text_input("DeepSeek API Key", value=current_key, type="password", placeholder="sk-...")
    
    if st.button("💾 保存配置"):
        st.session_state['user_api_key'] = new_key
        st.toast("✅ Key 已保存 (临时)", icon="🎉")
        
    st.caption("注意：本地运行时，Key 仅保存在当前内存中，关闭软件后需重新输入。发给朋友时建议使用云端部署 Secrets。")
    
    st.markdown("---")
    st.markdown("### ℹ️ 关于")
    st.caption("版本: v2.0 iOS Style")
    st.caption("内核: Python + DeepSeek + Offline TTS")
    st.markdown('</div>', unsafe_allow_html=True)