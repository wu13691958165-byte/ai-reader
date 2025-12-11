import streamlit as st
import pyttsx3
import requests
import re
import os
import time
from openai import OpenAI

# --- 1. 页面配置与美化 (CSS) ---
st.set_page_config(page_title="AI 知识胶囊", layout="centered", page_icon="💊")

# 自定义 CSS 注入：让界面变好看的关键
st.markdown("""
<style>
    /* 隐藏默认菜单 */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* 大标题样式 */
    .main-title {
        font-size: 3rem;
        font-weight: 700;
        color: #FF4B4B;
        text-align: center;
        margin-bottom: 0px;
    }
    .sub-title {
        text-align: center;
        color: #666;
        margin-bottom: 30px;
    }
    
    /* 结果卡片样式 */
    .result-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 10px;
        border-left: 5px solid #FF4B4B;
        margin-top: 20px;
    }
</style>
""", unsafe_allow_html=True)

# --- 2. 核心逻辑 (保持不变) ---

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
    2. 提炼 3 个反直觉或最有价值的观点。
    3. 输出风格要像朋友聊天一样自然。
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
    output_file = f"audio_{int(time.time())}.mp3" # 避免文件名冲突
    engine.save_to_file(text, output_file)
    engine.runAndWait()
    return output_file

# --- 3. 界面布局 ---

st.markdown('<p class="main-title">💊 AI 知识胶囊</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-title">把长文章变成好吞咽的“知识胶囊”</p>', unsafe_allow_html=True)

# 优先尝试从系统密钥里获取 Key (为了发给朋友用)
# 如果本地没有配置 secrets，就显示输入框
try:
    default_key = st.secrets["DEEPSEEK_KEY"]
    api_key = default_key # 既然有密钥，就默默用，不显示输入框
    has_secret_key = True
except:
    # 如果没有配置密钥（比如你本地运行），就弹窗让用户填
    with st.expander("🔐 配置 API Key (仅首次需要)"):
        api_key = st.text_input("DeepSeek Key", type="password")
    has_secret_key = False

col1, col2 = st.columns([3, 1])
with col1:
    url_input = st.text_input("文章网址", placeholder="粘贴公众号、知乎、新闻链接...", label_visibility="collapsed")
with col2:
    run_btn = st.button("⚡ 制作胶囊", use_container_width=True)

if run_btn:
    if not url_input:
        st.warning("🫙 瓶子是空的，请先放入网址")
    elif not api_key:
        st.error("🔑 缺少钥匙 (API Key)")
    else:
        status = st.empty()
        
        with st.spinner("🕷️ 正在织网抓取..."):
            raw_text = get_web_content(url_input)
        
        if "Error" in raw_text:
            st.error("抓取失败，可能是网站反爬虫。")
        else:
            clean_text = clean_text_strict(raw_text)
            
            with st.spinner("🧠 AI 正在提炼精华..."):
                summary = ask_deepseek(clean_text, api_key)
            
            if "失败" in summary:
                st.error(summary)
            else:
                # 成功展示区
                st.success("✅ 胶囊制作完成！")
                
                # 使用 HTML 卡片美化结果
                st.markdown(f"""
                <div class="result-card">
                    <h3>📝 知识精华</h3>
                    <div style="line-height: 1.6;">{summary.replace(chr(10), '<br>')}</div>
                </div>
                """, unsafe_allow_html=True)
                
                with st.spinner("🎙️ 正在录制解说..."):
                    try:
                        audio_file = run_offline_tts(summary)
                        st.audio(audio_file)
                    except Exception as e:
                        st.error("本地语音引擎故障，但文字总结已生成。")