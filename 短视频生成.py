#!/usr/bin/env python
# coding: utf-8

# In[1]:


import streamlit as st
import requests
import json
import time
import os
from datetime import datetime
import uuid

# 页面配置
st.set_page_config(
    page_title="AI视频生成器",
    page_icon="🎬",
    layout="wide"
)

# 初始化session state
if 'video_history' not in st.session_state:
    st.session_state.video_history = []
if 'current_task_id' not in st.session_state:
    st.session_state.current_task_id = None

# 标题
st.title("🎬 AI视频生成器 - 通义万相")
st.markdown("基于阿里云通义万相大模型，文本生成视频")

# 侧边栏配置
with st.sidebar:
    st.header("⚙️ 配置")
    
    # API Key输入
    api_key = st.text_input(
        "阿里云API Key",
        type="password",
        value=os.environ.get("DASHSCOPE_API_KEY", ""),
        help="请输入您的DashScope API Key"
    )
    
    # 保存API Key到环境变量
    if api_key:
        os.environ["DASHSCOPE_API_KEY"] = api_key
    
    st.markdown("---")
    
    # 视频参数设置
    st.subheader("视频参数")
    
    model = st.selectbox(
        "模型选择",
        ["wan2.7-t2v","wan2.7-r2v"],
        help="当前支持文本生成视频"
    )
    
    col1, col2 = st.columns(2)
    with col1:
        resolution = st.selectbox(
            "分辨率",
            ["720P", "480P"]
        )
    
    with col2:
        ratio = st.selectbox(
            "宽高比",
            ["16:9", "9:16", "1:1"]
        )
    
    duration = st.slider(
        "视频时长(秒)",
        min_value=5,
        max_value=15,
        value=10,
        step=1,
        help="生成的视频时长，最长15秒"
    )
    
    watermark = st.checkbox("添加水印", value=True)
    prompt_extend = st.checkbox("提示词优化", value=True, help="是否对提示词进行自动优化")
    
    st.markdown("---")
    
    # 清除历史按钮
    if st.button("🗑️ 清除历史记录"):
        st.session_state.video_history = []
        st.success("历史记录已清除")
    
    st.caption("💡 提示：首次使用需要先申请阿里云通义万相API Key")

# 主界面
col1, col2 = st.columns([2, 1])

with col1:
    st.subheader("📝 文本提示词")
    
    # 预设示例
    example_prompts = {
        "选择示例...": "",
        "紧张刺激的侦探故事": """一段紧张刺激的侦探追查故事，展现电影级叙事能力。
第1个镜头[0-3秒] 全景：雨夜的纽约街头，霓虹灯闪烁，一位身穿黑色风衣的侦探快步行走。
第2个镜头[3-6秒] 中景：侦探进入一栋老旧建筑，雨水打湿了他的外套，门在他身后缓缓关闭。
第3个镜头[6-9秒] 特写：侦探的眼神坚毅专注，远处传来警笛声，他微微皱眉思考。
第4个镜头[9-12秒] 中景：侦探在昏暗走廊中小心前行，手电筒照亮前方。
第5个镜头[12-15秒] 特写：侦探发现关键线索，脸上露出恍然大悟的表情。""",
        
        "浪漫日落": "一个浪漫的海边日落场景，金色的阳光洒在波光粼粼的海面上，一对情侣手牵手在沙滩上漫步，远处有海鸥飞翔，画面温馨唯美",
        
        "科幻城市": "未来科幻城市景观，高耸的摩天大楼被全息投影覆盖，飞行汽车在城市上空穿梭，霓虹灯光闪烁，展现繁华的未来都市景象",
        
        "自然风光": "壮丽的山脉风光，清晨的薄雾笼罩着群山，阳光从云层中透出，照亮了远处的雪山，近处是茂密的森林和流动的溪水",
        
        "可爱动物": "一只毛茸茸的小熊猫在竹林里玩耍，它灵巧地攀爬竹子，偶尔停下来吃竹叶，表情呆萌可爱，背景是绿色的竹林和柔和的阳光"
    }
    
    selected_example = st.selectbox(
        "快速示例",
        options=list(example_prompts.keys()),
        key="example_selector"
    )
    
    if selected_example != "选择示例...":
        prompt = st.text_area(
            "提示词内容",
            value=example_prompts[selected_example],
            height=250,
            help="描述您想要生成的视频内容",
            key="prompt_input"
        )
    else:
        prompt = st.text_area(
            "提示词内容",
            placeholder="请详细描述您想要生成的视频内容，包括场景、动作、氛围等...\n\n例如：一只可爱的小猫在阳光明媚的草地上追逐蝴蝶，远处有花朵盛开，画面温馨欢快",
            height=250,
            key="prompt_input"
        )
    
    # 生成按钮
    generate_button = st.button(
        "🚀 生成视频",
        type="primary",
        use_container_width=True
    )

with col2:
    st.subheader("📋 任务状态")
    status_placeholder = st.empty()
    progress_placeholder = st.empty()

# 视频生成函数
def generate_video(api_key, prompt, model, resolution, ratio, duration, watermark, prompt_extend):
    """调用通义万相API生成视频"""
    
    url = "https://dashscope.aliyuncs.com/api/v1/services/aigc/video-generation/video-synthesis"
    
    headers = {
        "X-DashScope-Async": "enable",
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    
    payload = {
        "model": model,
        "input": {
            "prompt": prompt
        },
        "parameters": {
            "resolution": resolution,
            "ratio": ratio,
            "prompt_extend": prompt_extend,
            "watermark": watermark,
            "duration": duration
        }
    }
    
    try:
        # 发送请求
        response = requests.post(url, headers=headers, json=payload, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        
        if "output" in result and "task_id" in result["output"]:
            task_id = result["output"]["task_id"]
            return {"success": True, "task_id": task_id}
        else:
            error_msg = result.get("message", "未能获取任务ID")
            return {"success": False, "error": error_msg}
            
    except requests.exceptions.Timeout:
        return {"success": False, "error": "请求超时，请检查网络连接"}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"网络错误: {str(e)}"}
    except Exception as e:
        return {"success": False, "error": f"未知错误: {str(e)}"}

# 查询任务状态函数
def query_task_status(api_key, task_id):
    """查询视频生成任务状态"""
    
    url = f"https://dashscope.aliyuncs.com/api/v1/tasks/{task_id}"
    
    headers = {
        "Authorization": f"Bearer {api_key}"
    }
    
    try:
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        
        if "output" in result:
            status = result["output"].get("task_status")
            
            if status == "SUCCEEDED":
                video_url = result["output"].get("results", {}).get("video_url")
                return {"status": "completed", "video_url": video_url}
            elif status == "FAILED":
                error_msg = result["output"].get("message", "未知错误")
                return {"status": "failed", "error": error_msg}
            elif status in ["PENDING", "RUNNING"]:
                return {"status": "processing"}
            else:
                return {"status": "unknown", "status_code": status}
        else:
            return {"status": "unknown"}
            
    except requests.exceptions.RequestException as e:
        return {"status": "error", "error": str(e)}

# 处理视频生成
if generate_button:
    if not api_key:
        st.error("❌ 请在侧边栏输入API Key")
    elif not prompt or prompt.strip() == "":
        st.error("❌ 请输入提示词")
    else:
        # 清空状态显示
        status_placeholder.empty()
        progress_placeholder.empty()
        
        # 显示生成中状态
        with st.spinner("正在提交视频生成任务..."):
            result = generate_video(
                api_key, prompt.strip(), model, resolution, 
                ratio, duration, watermark, prompt_extend
            )
        
        if result["success"]:
            task_id = result["task_id"]
            st.success(f"✅ 任务已提交！")
            
            # 显示任务ID
            with st.expander("查看任务详情"):
                st.code(f"任务ID: {task_id}", language="text")
            
            # 轮询任务状态
            status_text = status_placeholder.info("⏳ 视频生成中，请稍候...")
            progress_bar = progress_placeholder.progress(0)
            
            # 设置最大等待时间（秒）
            max_wait_time = 600  # 10分钟
            start_time = time.time()
            poll_interval = 3
            
            while True:
                # 检查是否超时
                if time.time() - start_time > max_wait_time:
                    status_placeholder.error("❌ 生成超时，请稍后重试")
                    break
                
                # 查询任务状态
                task_status = query_task_status(api_key, task_id)
                
                if task_status["status"] == "completed":
                    video_url = task_status["video_url"]
                    status_placeholder.success("✅ 视频生成完成！")
                    progress_bar.progress(100)
                    
                    # 显示视频
                    st.subheader("🎥 生成的视频")
                    st.video(video_url)
                    
                    # 提供下载链接
                    st.markdown(f"[📥 点击下载视频]({video_url})")
                    
                    # 保存记录
                    st.session_state.video_history.append({
                        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "prompt": prompt[:100] + ("..." if len(prompt) > 100 else ""),
                        "video_url": video_url,
                        "task_id": task_id
                    })
                    break
                    
                elif task_status["status"] == "failed":
                    status_placeholder.error(f"❌ 生成失败: {task_status.get('error', '未知错误')}")
                    break
                    
                elif task_status["status"] == "processing":
                    # 更新进度条
                    elapsed_time = time.time() - start_time
                    progress = min(int((elapsed_time / max_wait_time) * 100), 99)
                    progress_bar.progress(progress)
                    status_placeholder.info(f"⏳ 视频生成中... (已等待 {int(elapsed_time)}秒)")
                    time.sleep(poll_interval)
                    
                elif task_status["status"] == "error":
                    status_placeholder.error(f"❌ 查询出错: {task_status.get('error', '未知错误')}")
                    break
                    
                else:
                    status_placeholder.warning(f"⚠️ 状态: {task_status.get('status_code', 'unknown')}，继续等待...")
                    time.sleep(poll_interval)
                    
        else:
            st.error(f"❌ 提交失败: {result.get('error', '未知错误')}")

# 历史记录
if st.session_state.video_history:
    st.markdown("---")
    st.subheader("📜 历史记录")
    
    # 显示最近5条记录
    for i, record in enumerate(reversed(st.session_state.video_history[-5:])):
        with st.expander(f"{record['timestamp']} - {record['prompt']}"):
            st.video(record['video_url'])
            st.caption(f"任务ID: {record.get('task_id', 'N/A')}")

# 使用说明
with st.expander("📖 使用说明"):
    st.markdown("""
    ### 使用步骤
    1. **获取API Key**
       - 访问 [阿里云DashScope控制台](https://dashscope.console.aliyun.com/)
       - 注册/登录阿里云账号
       - 开通通义万相服务
       - 在API Key管理页面创建并复制API Key
    
    2. **配置参数**
       - 在左侧边栏输入API Key
       - 选择视频分辨率（建议720P）
       - 选择画面比例和时长
    
    3. **编写提示词**
       - 详细描述想要的视频内容
       - 可以使用提供的示例快速开始
       - 包含场景、动作、氛围等细节
    
    4. **生成视频**
       - 点击"生成视频"按钮
       - 等待1-3分钟
       - 在线观看或下载视频
    
    ### 提示词写作技巧
    - ✅ **好的示例**："一只橘猫在阳光明媚的窗台上打哈欠，然后慵懒地伸懒腰，背景是温馨的客厅"
    - ❌ **不好的示例**："猫在睡觉"
    
    - 可以指定镜头语言：全景、中景、特写
    - 包含时间信息：[0-3秒]、[3-6秒]
    - 使用形容词增强画面感：温暖的、紧张的、梦幻的
    
    ### 注意事项
    - ⏱️ 生成时间：通常1-3分钟
    - 💰 费用：每日有免费额度
    - 📝 提示词长度：建议200字以内
    - 🔒 API Key安全：请勿分享给他人
    - 💾 视频保存：建议及时下载保存
    
    ### 常见问题
    **Q: 生成失败怎么办？**
    A: 检查API Key是否正确，网络是否稳定，提示词是否合理
    
    **Q: 视频质量如何？**
    A: 支持720P分辨率，质量较好，适合预览和社交媒体使用
    
    **Q: 可以商用吗？**
    A: 请参考阿里云通义万相的服务条款
    """)

# 页脚
st.markdown("---")
st.caption("Powered by 阿里云通义万相 | AI视频生成 | 版本 1.0.0")


# In[ ]:




