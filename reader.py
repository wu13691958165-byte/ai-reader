import streamlit as st
import pyttsx3
import requests
import re
import os
import time
from openai import OpenAI

# --- 1. 页面配置与超级美化 (CSS Magic) ---
st.set_page_config(page_title="DeepRead - AI知识胶囊", layout="centered", page_icon="🎧")

# 注入自定义 CSS，这是整容手术的核心
st.markdown("""
<style>
    /* 全局字体与背景 */
    @import url('https://fonts.googleapis.com/css2?family=Noto+Sans+SC:wght@400;700&display=swap');
    html, body, [class*="css"] {
        font-family: 'Noto Sans SC', sans-serif;
        background-color: #F7F9FC; /* 极淡的灰蓝色背景 */
    }

    /* 隐藏 Streamlit 默认元素 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

    /* 主标题样式 (参考图0的大标题) */
    .main-title {
        font-size: 3.5rem;
        font-weight: 800;
        color: #1E293B; /* 深色蓝灰 */
        text-align: center;
        margin-top: 40px;
        margin-bottom: 10px;
        letter-spacing: -1px;
    }
    .sub-title {
        text-align: center;
        color: #64748B;
        font-size: 1.1rem;
        margin-bottom: 50px;
    }

    /* 卡片容器样式 (参考图11的卡片布局) */
    .content-card {
        background-color: #FFFFFF;
        padding: 30px;
        border-radius: 20px;
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
        margin-bottom: 25px;
        border: 1px solid #E2E8F0;
    }

    /* 美化输入框 */
    .stTextInput > div > div > input {
        border-radius: 12px;
        border: 2px solid #E2E8F0;
        padding: 15px;
        font-size: 1rem;
        transition: all 0.3s;
    }
    .stTextInput > div > div > input:focus {
        border-color: #3B82F6; /* 聚焦时变蓝 */
        box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.2);
    }

    /* 美化按钮 */
    .stButton > button {
        border-radius: 12px;
        background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%); /* 科技蓝渐变 */
        color: white;
        font-weight: bold;
        padding: 15px 30px;
        border: none;
        font-size: 1.1rem;
        transition: all 0.3s;
        box-shadow: 0 4px 15px rgba(37, 99, 235, 0.3);
    }
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(37, 99, 235, 0.4);
    }
    
    /* 美化单选框 */
    .stRadio > div {
        background-color: #F1F5F9;
        padding: 15px;
        border-radius: 12px;
    }

    /* 结果标题 */
    .result-header {
        font-size: 1.5rem;
        font-weight: 700;
        color: #1E293B;
        margin-bottom: 20px;
        display: flex;
        align-items: center;
    }
    .result-icon {
        margin-right: 10px;
        font-size: 1.8rem;
    }

</style>
""", unsafe_allow_html=True)

# --- 2. 核心逻辑 (保持不变，功能最重要) ---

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
    你是我的知识胶囊助手。请阅读文章，完成以下任务：
    1. 用极其精炼的语言概括主旨。
    2. 提炼 3 个反直觉或最有价值的观点，使用emoji作为列表开头。
    3. 输出风格要像朋友聊天一样自然、简洁。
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
    # 尝试设置更自然的声音 (如果有的话)
    voices = engine.getProperty('voices')
    for voice in voices:
        if 'zh' in voice.id.lower() or 'chinese' in voice.name.lower():
            try:
                engine.setProperty('voice', voice.id)
                break
            except: pass
            
    output_file = f"audio_{int(time.time())}.mp3"
    engine.save_to_file(text, output_file)
    engine.runAndWait()
    return output_file

# --- 3. 界面布局重构 ---

# 头部大标题
st.markdown('<div class="main-title">DeepRead</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">阅听万物，重塑认知 · 你的 AI 知识胶囊</div>', unsafe_allow_html=True)

# 侧边栏（藏起来，保持主界面干净）
with st.sidebar:
    st.header("🔐 密钥设置")
    try:
        default_key = st.secrets["DEEPSEEK_KEY"]
        api_key = default_key
        st.success("已检测到云端密钥 ✅")
    except:
        api_key = st.text_input("请输入 DeepSeek API Key", type="password")
        st.caption("本地运行时需手动输入")

# 主输入卡片
st.markdown('<div class="content-card">', unsafe_allow_html=True)
col_input, col_btn = st.columns([4, 1])
with col_input:
    url_input = st.text_input("文章网址", placeholder="粘贴公众号、知乎、新闻链接...", label_visibility="collapsed")
with col_btn:
    # 为了让按钮和输入框对齐，加一点空隙
    st.markdown('<div style="margin-top: 2px;"></div>', unsafe_allow_html=True)
    run_btn = st.button("🚀 生成胶囊", use_container_width=True)

mode = st.radio("处理模式", ["💡 AI 智能总结 + 朗读 精华", "📄 仅朗读原文 (机械)"], horizontal=True, label_visibility="collapsed")
st.markdown('</div>', unsafe_allow_html=True) # 结束输入卡片


# 结果反馈区
if run_btn:
    if not url_input:
        st.toast("🫙 请先输入文章网址", icon="⚠️")
    elif "智能" in mode and not api_key:
        st.toast("🔑 请在侧边栏配置 API Key", icon="❌")
    else:
        # 开始处理的动画占位
        with st.status("🟢 正在全速处理中...", expanded=True) as status:
            st.write("🕸️ 正在抓取并清洗网页...")
            raw_text = get_web_content(url_input)
            
            if "Error" in raw_text:
                status.update(label="抓取失败", state="error", expanded=False)
                st.error("无法读取该网页，可能是反爬虫限制。")
            else:
                clean_text = clean_text_strict(raw_text)
                final_content = ""
                
                if "智能" in mode:
                    st.write("🧠 AI 大脑正在疯狂运转提炼精华...")
                    summary = ask_deepseek(clean_text, api_key)
                    if "失败" in summary:
                        status.update(label="AI 思考失败", state="error")
                        st.error(summary)
                        st.stop()
                    final_content = summary
                else:
                    st.write("📄 准备朗读原文...")
                    final_content = clean_text[:1000] # 原文截断

                st.write("🎙️ 正在合成语音胶囊...")
                try:
                    audio_file = run_offline_tts(final_content)
                    status.update(label="✅ 胶囊制作完成！", state="complete", expanded=False)
                    
                    # --- 结果展示卡片 ---
                    st.markdown('<div class="content-card" style="border-left: 5px solid #3B82F6;">', unsafe_allow_html=True)
                    
                    if "智能" in mode:
                        st.markdown('<div class="result-header"><span class="result-icon">🧠</span>AI 知识精华</div>', unsafe_allow_html=True)
                        # 使用 Markdown 显示，支持 bold 等格式
                        st.markdown(final_content)
                    else:
                         st.markdown('<div class="result-header"><span class="result-icon">📄</span>原文预览 (前1000字)</div>', unsafe_allow_html=True)
                         st.caption(final_content)

                    st.markdown('---')
                    st.markdown('<div class="result-header"><span class="result-icon">🎧</span>点击收听</div>', unsafe_allow_html=True)
                    st.audio(audio_file)
                    st.markdown('</div>', unsafe_allow_html=True)
                    
                except Exception as e:
                    status.update(label="语音合成失败", state="error")
                    st.error(f"本地语音引擎故障: {e}")