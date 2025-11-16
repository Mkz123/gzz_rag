from flask import Flask, request, jsonify, render_template, send_from_directory
from flask_cors import CORS
from rag_query import perform_rag
from tts import synthesize_speech  # <--- 导入新的TTS函数
import base64  # <--- 导入base64库
import os

app = Flask(__name__)
CORS(app)

VIDEO_PATH = "gzz_talking.mp4"


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/query', methods=['POST'])
def query():
    user_query = request.json.get('query')
    if not user_query:
        return jsonify({"answer": "请输入您的问题。", "context": ""}), 400

    print(f"接收到前端查询: {user_query}")

    # 1. 执行 RAG 流程获取文本回答和上下文
    rag_result = perform_rag(user_query)
    text_answer = rag_result.get("answer", "")
    context = rag_result.get("context", "")

    # 2. 使用 RAG 的回答来合成语音
    audio_data = synthesize_speech(text_answer)

    # 3. 将二进制音频数据进行 Base64 编码，以便在 JSON 中传输
    audio_base64 = None
    if audio_data:
        audio_base64 = base64.b64encode(audio_data).decode('utf-8')
        print("音频已成功合成并编码为 Base64。")
    else:
        print("音频合成失败，本次响应将不包含音频。")

    # 4. 将所有数据打包成一个 JSON 返回给前端
    response_data = {
        "answer": text_answer,
        "context": context,
        "audio": audio_base64  # 将编码后的音频字符串加入响应
    }

    return jsonify(response_data)


@app.route('/video')
def get_video():
    if os.path.exists(VIDEO_PATH):
        return send_from_directory('.', os.path.basename(VIDEO_PATH))
    else:
        return "Video not found", 404


if __name__ == '__main__':
    # 确保在启动前已设置好 DASHSCOPE_API_KEY 环境变量
    if not os.getenv("DASHSCOPE_API_KEY"):
        print("警告: 环境变量 DASHSCOPE_API_KEY 未设置！语音合成功能将无法使用。")
    app.run(debug=True, port=5000)
