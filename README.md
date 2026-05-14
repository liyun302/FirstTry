# 学生心理咨询语音对话（DeepSeek / 智谱）

## 你反馈的两个问题已处理
1. **音色不自然**：改为后端 `edge-tts` 生成语音（微软 Neural 声线），可在页面选择音色。
2. **互动慢**：做了三项优化：
   - 复用 HTTP 连接（`requests.Session`）
   - 降低输出长度与温度（`max_tokens=80`、`temperature=0.4`）
   - 回复仍限制在 40 字内，减少等待与播报时长
3. **点击开始后不识别语音**：已调整识别策略为“单次识别 + 自动续听”，兼容性优于 `continuous=true`。

## 运行
```bash
pip install -r requirements.txt
python app.py
```
打开：`http://127.0.0.1:8000`

## 说明
- 点击“开始”后进入持续对话，点击“退出”结束。
- TTS 音色来自 `/tts/voices`：
  - `zh-CN-XiaoxiaoNeural`
  - `zh-CN-YunxiNeural`
  - `zh-CN-XiaochenNeural`
  - `zh-CN-XiaoyiNeural`
