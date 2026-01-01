import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import requests
from openai import OpenAI
from datetime import datetime

# --- 1. 页面配置 ---
st.set_page_config(page_title="Crypto AI Analyst", layout="wide")
st.title("₿ Bitcoin 智能分析台 (AI Powered)")

# --- 2. 侧边栏：配置与密钥 ---
st.sidebar.header("🧠 AI 大脑配置")

# 灵活支持 OpenAI 或 DeepSeek/Kimi
api_key = st.sidebar.text_input("API Key", type="password", placeholder="sk-...")
base_url = st.sidebar.text_input("Base URL (可选)", value="https://api.openai.com/v1", placeholder="例如 https://api.deepseek.com")
model_name = st.sidebar.text_input("模型名称", value="gpt-4o", placeholder="例如 deepseek-chat")

st.sidebar.markdown("---")
st.sidebar.header("数据设置")
days_range = st.sidebar.select_slider("分析时间跨度", options=[7, 14, 30, 90], value=14)

# --- 3. 获取数据函数 ---
def get_crypto_data(days):
    url = f"https://api.coingecko.com/api/v3/coins/bitcoin/market_chart?vs_currency=usd&days={days}&interval=daily"
    try:
        response = requests.get(url, timeout=10)
        data = response.json()
        prices = data['prices']
        df = pd.DataFrame(prices, columns=['timestamp', 'price'])
        df['date'] = pd.to_datetime(df['timestamp'], unit='ms')
        df.set_index('date', inplace=True)
        return df
    except Exception as e:
        st.error(f"数据获取失败: {e}")
        return pd.DataFrame()

# --- 4. AI 分析函数 ---
def analyze_with_ai(df, key, base, model):
    if not key:
        return "请在左侧侧边栏输入 API Key 以启动 AI 分析。"
    
    # 准备发给 AI 的数据摘要（不发送全部数据，节省 Token）
    latest_price = df['price'].iloc[-1]
    start_price = df['price'].iloc[0]
    change_pct = ((latest_price - start_price) / start_price) * 100
    highest = df['price'].max()
    lowest = df['price'].min()
    
    prompt = f"""
    你是一位资深的加密货币市场分析师。
    以下是比特币最近 {len(df)} 天的行情数据摘要：
    - 当前价格: ${latest_price:.2f}
    - 期间涨跌幅: {change_pct:.2f}%
    - 期间最高价: ${highest:.2f}
    - 期间最低价: ${lowest:.2f}
    
    请根据这些数据：
    1. 用简练的语言总结市场趋势（是牛市、熊市还是震荡？）。
    2. 给出 3 个关键的风险提示或操作建议。
    3. 语气要专业、客观，使用中文回答。
    """
    
    try:
        client = OpenAI(api_key=key, base_url=base)
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"AI 思考时短路了: {e}"

# --- 5. 主逻辑执行 ---
with st.spinner('正在连接区块链网络...'):
    df = get_crypto_data(days_range)

if not df.empty:
    # --- 基础指标 ---
    latest = df['price'].iloc[-1]
    change = latest - df['price'].iloc[0]
    pct = (change / df['price'].iloc[0]) * 100
    
    col1, col2 = st.columns([1, 2]) # 左边指标，右边图表
    with col1:
        st.metric("BTC 当前价格", f"${latest:,.2f}")
        st.metric("期间涨跌", f"${change:,.2f}", f"{pct:.2f}%")
        
        st.write("---")
        st.subheader("🤖 AI 研报")
        
        # 放置一个按钮，避免每次刷新都扣费
        if st.button("生成 AI 分析"):
            with st.spinner("AI 正在阅读行情..."):
                analysis = analyze_with_ai(df, api_key, base_url, model_name)
                st.info(analysis)
        else:
            st.caption("👈 在左侧填入 Key，然后点击上方按钮开始分析")

    with col2:
        # 画图
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df.index, y=df['price'], mode='lines', line=dict(color='#F7931A', width=2)))
        fig.update_layout(title="BTC 价格走势", height=500, margin=dict(l=20, r=20, t=40, b=20))
        st.plotly_chart(fig, use_container_width=True)

else:
    st.warning("暂无数据")