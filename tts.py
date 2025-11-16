# coding=utf-8
import os
import dashscope
from dashscope.audio.tts_v2 import SpeechSynthesizer

# --- 1. 配置 API Key ---
API_KEY = "sk-****"

if not API_KEY:
    raise ValueError("请在环境变量中设置 DASHSCOPE_API_KEY，或在 tts.py 文件中直接赋值。")
dashscope.api_key = API_KEY


# --- 2. 配置语音合成参数 ---
# 您可以在这里更换模型和音色
MODEL = "cosyvoice-v2"
# 龙小春，一个不错的男声音色，适合古人形象
VOICE = "longlaobo"
# 更多音色请参考 DashScope 官方文档


def synthesize_speech(text_to_speak: str) -> bytes:
    """
    使用 DashScope CosyVoice-V2 将文本合成为语音。

    参数:
        text_to_speak (str): 需要合成语音的文本。

    返回:
        bytes: MP3 格式的音频二进制数据，如果失败则返回 None。
    """
    if not text_to_speak or not text_to_speak.strip():
        print("TTS 警告: 输入文本为空，跳过语音合成。")
        return None

    try:
        print(f"正在为文本合成语音: '{text_to_speak[:40]}...'")

        # 实例化语音合成器
        synthesizer = SpeechSynthesizer(model=MODEL, voice=VOICE)

        # 调用 call 方法获取 Result 对象
        result = synthesizer.call(text_to_speak)

        # 从 Result 对象中获取音频数据
        if result is not None:
            print("语音合成成功！")
            return result
        else:
            print(
                f"语音合成失败。请求 ID: {result.get_request_id()}, 错误信息: {result.get_message()}")
            return None

    except Exception as e:
        print(f"调用语音合成 API 时发生异常: {e}")
        return None


# --- 用于独立测试的模块 ---
if __name__ == '__main__':
    print("--- 正在进行语音合成独立测试 ---")
    test_text = "龚自珍认为文章应以 “真” 为最高标准，强调情感的真诚、思想的独立与人格的坦荡，反对虚伪、摹古、言不由衷的文风；文章须有 “老波澜”，即具备经世致用的深刻主题、忧国忧民的情感与雄奇壮阔的艺术境界；其艺术风格追求平易近人，却自然流露出精深特质，体现内在人格与外在表达的统一，主张 “我手写我心”，实现个性解放与真实思想的自然流露。"
    audio_bytes = synthesize_speech(test_text)

    if audio_bytes:
        output_filename = "./audio/tts_test_output.mp3"
        with open(output_filename, "wb") as f:
            f.write(audio_bytes)
        print(f"🎉 测试成功！音频已保存至 '{output_filename}'")
    else:
        print("❌ 测试失败。")
