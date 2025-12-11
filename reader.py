import streamlit as st
import edge_tts  # 换回微软语音库
import asyncio   # 异步处理库
import requests
import re
import os
import time
from openai import OpenAI

# --- 1. 页面配置 ---
st.set_page_config(page_title="DeepRead", layout="centered", page_icon="🎧")

# --- 2. CSS 样式 (保持 iOS 高级感) ---
st.markdown("""
<style>
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    .stApp {
        background-color: #F5F5F7;
    }

    /* 手机端适配优化 */
    .app-card {
        background: rgba(255, 255, 255, 0.9); /* 稍微不透明一点，提升手机阅读体验 */
        backdrop-filter: blur(20px);
        -webkit-backdrop-filter: blur(20px);
        border-radius: 20px;
        padding: 20px; /* 手机屏幕小，边距调小 */
        box-shadow: 0 4px 20px rgba(0, 0, 0, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.8);
        margin-bottom: 15px;
    }

    .hero-title {
        font-family: -apple-system, sans-serif;
        font-size: 1.8rem; /* 手机上字体稍微调小 */
        font-weight: 700;
        color: #1D1D1F;
        text-align: center;
        margin-top: 10px;
    }
    .hero-subtitle {
        font-size: 0.85rem;
        color: #86868B;
        text-align: center;
        margin-bottom: 20px;
    }

    .stButton > button {
        width: 100%;
        border-radius: 15px;
        background-color: #007AFF;
        color: white;
        font-weight: 600;
        padding: 10px 0;
        border: none;
    }
    
    /* 错误提示框美化 */
    .error-box {
        background-color: #FFF2F2;
        border-left: 4px solid #FF3B30;
        padding: 15px;
        border-radius: 8px;
        color: #C0392B;
        font-size: 0.9rem;
        margin-top: 10px;
    }
</style>
""", unsafe_allow_html=True)

# --- 3. 核心逻辑 ---

def clean_text_strict(text):
    """强力清洗逻辑"""
    if "Markdown Content:" in text:
        text = text.split("Markdown Content:")[-1]
    text = re.sub(r'!\[.*?\]\(.*?\)', '', text) # 去图片
    text = re.sub(r'\[(.*?)\]\(.*?\)', r'\1', text) # 去链接
    text = re.sub(r'<[^>]+>', '', text) # 去HTML
    text = re.sub(r'http[s]?://\S+', '', text) # 去网址
    text = re.sub(r'\s+', ' ', text).strip() # 去空格
    return text

def get_web_content(url):
    # 使用 jina.ai
    reader_url = f"https://r.jina.ai/{url}"
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        response = requests.get(reader_url, headers=headers, timeout=20)
        return response.text
    except Exception as e:
        return None # 返回 None 表示失败

def ask_deepseek(text, api_key):
    try:
        client = OpenAI(api_key=api_key, base_url="https://api.deepseek.com")
        input_text = text[:4000] # 截断防止超长
        prompt = f"""
        任务：作为专业播客主持人，阅读这篇文章。
        要求：
        1. 一句话概括核心主旨。
        2. 提炼3个关键点。
        3. 语气自然、口语化。
        文章：{input_text}
        """
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[{"role": "user", "content": prompt}],
            stream=False
        )
        return response.choices[0].message.content
    except Exception as e:
        # 捕捉所有 Key 或网络错误
        return f"AI_ERROR: {str(e)}"

async def run_edge_tts(text, filename="output_audio.mp3"):
    """使用微软 Edge-TTS (云端专用)"""
    # 再次确保文本干净，防止报错
    clean_content = clean_text_strict(text)[:2000] # 限制长度防止生成太久
    if not clean_content:
        raise ValueError("内容为空，无法朗读")
        
    communicate = edge_tts.Communicate(clean_content, "zh-CN-XiaoxiaoNeural")
    await communicate.save(filename)
    return filename

# --- 4. 界面布局 ---

st.markdown('<div class="hero-title">DeepRead</div>', unsafe_allow_html=True)
st.markdown('<div class="hero-subtitle">阅听万物 · 你的知识外脑</div>', unsafe_allow_html=True)

tab_home, tab_me = st.tabs(["🏠 首页", "👤 我的"])

# --- Tab 1: 首页 ---
with tab_home:
    st.markdown('<div class="app-card">', unsafe_allow_html=True)
    
    url_input = st.text_input("文章链接", placeholder="长按粘贴公众号/新闻链接...")
    mode = st.radio("模式", ["✨ AI 智能提炼", "📄 朗读原文"], horizontal=True, label_visibility="collapsed")
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    if st.button("开始处理"):
        # 获取 Key
        api_key = st.session_state.get('user_api_key', '')
        try:
            if not api_key: api_key = st.secrets["DEEPSEEK_KEY"]
        except: pass

        # 校验逻辑
        if not url_input:
            st.toast("⚠️ 请先粘贴链接")
        elif "AI" in mode and not api_key:
            st.warning("温馨提示：使用智能模式需要在「我的」页面填入 Key")
        else:
            status = st.status("正在连接云端...", expanded=True)
            
            try:
                # 1. 抓取
                status.write("🕸️ 正在抓取内容...")
                raw_text = get_web_content(url_input)
                
                if not raw_text or "Error" in raw_text:
                    status.update(label="抓取失败", state="error")
                    st.markdown(f"""
                    <div class="error-box">
                    <b>温馨提示：无法读取该网页</b><br>
                    可能是该网站开启了防爬虫保护（如微信公众号有时会拦截）。<br>
                    建议尝试：知乎、百度百科或新闻网站。
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    clean_text = clean_text_strict(raw_text)
                    final_content = ""
                    
                    # 2. AI 处理
                    if "AI" in mode:
                        status.write("🧠 AI 正在思考...")
                        summary = ask_deepseek(clean_text, api_key)
                        
                        if "AI_ERROR" in summary:
                            status.update(label="AI 连接失败", state="error")
                            st.markdown(f"""
                            <div class="error-box">
                            <b>温馨提示：AI 大脑罢工了</b><br>
                            原因：Key 可能无效或余额不足。<br>
                            错误详情：{summary.replace('AI_ERROR:', '')}
                            </div>
                            """, unsafe_allow_html=True)
                            st.stop()
                        else:
                            final_content = summary
                    else:
                        final_content = clean_text[:800] # 原文模式限制字数

                    # 3. 语音合成 (核心修改点)
                    status.write("🎙️ 正在生成语音...")
                    audio_path = f"audio_{int(time.time())}.mp3"
                    
                    # 运行异步 TTS
                    asyncio.run(run_edge_tts(final_content, audio_path))
                    
                    status.update(label="处理完成", state="complete", expanded=False)
                    
                    # 结果展示
                    st.success("✅ 生成成功")
                    st.audio(audio_path)
                    
                    with st.expander("查看文字内容", expanded=True):
                        st.markdown(final_content)

            except Exception as e:
                status.update(label="发生错误", state="error")
                # 统一的错误拦截
                st.markdown(f"""
                <div class="error-box">
                <b>温馨提示：运行出错了</b><br>
                这就去修理机器人。<br>
                <small>错误代码：{str(e)}</small>
                </div>
                """, unsafe_allow_html=True)

    st.markdown('</div>', unsafe_allow_html=True)

# --- Tab 2: 我的 ---
with tab_me:
    st.markdown('<div class="app-card">', unsafe_allow_html=True)
    st.markdown("### ⚙️ 设置")
    
    current_key = st.session_state.get('user_api_key', '')
    new_key = st.text_input("DeepSeek API Key", value=current_key, type="password", placeholder="sk-...")
    
    if st.button("💾 保存配置"):
        st.session_state['user_api_key'] = new_key
        st.toast("✅ 配置已保存")
        
    st.caption("温馨提示：如果您是部署在 Streamlit Cloud，建议在后台 Secrets 设置中配置 Key，这样无需每次输入。")
    st.markdown('</div>', unsafe_allow_html=True)