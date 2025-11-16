import os
import json
import pandas as pd
from openai import OpenAI
import re  # 导入re模块，用于文件名清理

# --- 1. 配置区域 ---
SILICONFLOW_API_KEY = os.getenv(
    "SILICONFLOW_API_KEY", "sk-****")
SILICONFLOW_BASE_URL = "https://api.siliconflow.cn/v1"
LLM_MODEL = "Qwen/Qwen3-30B-A3B-Instruct-2507"

# 注意：这里现在指向你之前生成JSON文件的目录
CHUNK_DIR = "./data/chunk"  # 或者你之前使用的 chunk_json
OUTPUT_EXCEL_PATH = "./data/龚自珍全集_JSON分析提取_new.xlsx"  # 修改输出Excel文件名以区分


# --- 2. 【核心修改】: 优化后的Prompt模板 ---
# 移除强制生成五个要点的要求，强调模型自行判断，至少生成一个。
PROMPT_TEMPLATE = """
你是一位专业的古文研究学者和数据提取专家。你的任务是深入分析我提供的文本段落，并从中提取出【若干个】不同的核心要点。

请你根据文本内容的丰富程度和重要性，自行判断并提取出最恰当数量的要点。每个文本段落【至少应提取一个要点】。

对于每一个要点，请遵循以下六个维度进行分析：
1. "编号": 整数，代表这个要点所属的文本部分编号。
2. "原文": 为这个要点提取一句最具代表性的引文。
3. "注疏": 对“原文”的深层含义、背景、思想和影响进行详细的分析。
4. "注释": 对“原文”中出现的具体名词、典故或关键词进行解释说明。
5. "译文": 将“原文”翻译成通俗易懂的现代白话文。
6. "核心问题": 用关键词高度概括这个要点探讨的中心问题。

请将你的分析结果封装在一个名为 "results" 的JSON数组中，并作为一个完整的JSON对象返回。除了这个JSON对象本身，不要添加任何额外的解释。

输出格式必须严格如下：
{{
  "results": [
    {{
      "编号": {section_number},
      "原文": "...", "注疏": "...", "注释": "...", "译文": "...", "核心问题": "..."
    }},
    // ... (可能包含更多或更少的抽取结果，由模型自行决定，注意模型最后的格式应该满足json解析要求，不要留下.....)
  ]
}}

---
现在，请处理以下文本，其原始内容如下（已解析为JSON格式）：

{section_text_json}
"""


def call_llm_for_extraction(client: OpenAI, section_number: int, section_content_json: dict) -> list:
    """
    调用LLM API，预期返回一个包含JSON列表的对象，并从中提取该列表。
    """
    if not section_content_json:
        print(f"第 {section_number} 部分内容为空，跳过API调用。")
        return None

    # 将传入的JSON内容转换为字符串，以便放入prompt
    section_text_json_str = json.dumps(
        section_content_json, ensure_ascii=False, indent=2)

    prompt = PROMPT_TEMPLATE.format(
        section_number=section_number, section_text_json=section_text_json_str)

    try:
        print(f"正在向模型发送第 {section_number} 部分的请求...")
        response = client.chat.completions.create(
            model=LLM_MODEL,
            messages=[
                {"role": "system", "content": "You are a helpful assistant designed to output a JSON object containing a list of results."},
                {"role": "user", "content": prompt}
            ],
            response_format={"type": "json_object"}
        )
        result_text = response.choices[0].message.content

        # 解析返回的JSON对象
        data = json.loads(result_text)

        # 从解析出的对象中提取 "results" 列表
        result_list = data.get("results")

        if not result_list or not isinstance(result_list, list):
            print(
                f"错误：模型返回的JSON中没有找到 'results' 列表，或其不是列表。实际返回内容: {result_text[:200]}...")
            return None

        if not result_list:  # 如果返回了空列表，也视为错误或没有提取到有效数据
            print(f"警告：模型为第 {section_number} 部分返回了空的 'results' 列表。")
            return None

        print(f"成功接收到第 {section_number} 部分的响应，并解析出 {len(result_list)} 个条目。")
        return result_list

    except json.JSONDecodeError:
        print(f"错误：无法解析第 {section_number} 部分返回的JSON。内容：{result_text[:500]}...")
        return None
    except Exception as e:
        print(f"错误：调用API处理第 {section_number} 部分时出错: {e}")
        return None


def main():
    print("--- 正在加载分块JSON文件 ---")

    json_files = sorted(
        [f for f in os.listdir(CHUNK_DIR) if f.endswith('.json')])

    if not json_files:
        print(f"错误：在目录 '{CHUNK_DIR}' 中未找到任何JSON文件。请确保JSON文件已生成。")
        return

    all_json_contents = []
    # 按照文件名（通常是按编号）排序，确保处理顺序
    for file_name in json_files:
        file_path = os.path.join(CHUNK_DIR, file_name)
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = json.load(f)
                all_json_contents.append(content)
            print(f"成功加载: {file_name}")
        except FileNotFoundError:  # 理论上不会发生，因为我们已经列出了文件
            print(f"警告: 文件 '{file_path}' 未找到，将跳过。")
        except json.JSONDecodeError:
            print(f"错误: 文件 '{file_path}' 不是一个有效的JSON格式，已跳过。")
        except Exception as e:
            print(f"读取文件 '{file_path}' 时出错: {e}")

    if not all_json_contents:
        print("\n错误：未能加载任何有效的JSON内容，程序终止。")
        return

    print("\n初始化OpenAI客户端...")
    client = OpenAI(api_key=SILICONFLOW_API_KEY, base_url=SILICONFLOW_BASE_URL)

    all_extracted_results = []

    for i, json_content in enumerate(all_json_contents):
        section_num = i + 1  # 使用处理顺序作为编号
        print("-" * 50)
        print(f"开始处理第 {section_num} 部分 (来自 JSON 文件)...")

        # 将整个JSON对象作为内容传递给LLM
        if section_num != 43:
            continue
        extracted_data = call_llm_for_extraction(
            client, section_num, json_content)

        if extracted_data and isinstance(extracted_data, list):
            # 将每个结果的“编号”字段更新为当前处理的section_num
            # 确保即使模型忘记设置编号，或设置了错误的编号，这里也能修正
            for item in extracted_data:
                item["编号"] = section_num
            all_extracted_results.extend(extracted_data)
        else:
            print(f"第 {section_num} 部分处理失败或返回格式不正确，已跳过。")

    if not all_extracted_results:
        print("没有成功处理任何数据，无法生成Excel文件。")
        return

    print("-" * 50)
    print("所有部分处理完毕，正在生成Excel文件...")

    try:
        df = pd.DataFrame(all_extracted_results)
        column_order = ["编号", "原文", "注疏", "注释", "译文", "核心问题"]
        # 确保所有列都存在，如果模型没有返回某个字段，Pandas会用NaN填充
        # 这里进行一次填充，以避免后续可能的问题
        for col in column_order:
            if col not in df.columns:
                df[col] = ''  # 填充空字符串

        df = df[column_order]  # 重新排序
        df.to_excel(OUTPUT_EXCEL_PATH, index=False)
        print(f"🎉 成功！数据已保存至 '{OUTPUT_EXCEL_PATH}'")
    except Exception as e:
        print(f"错误：保存Excel文件时出错: {e}")


if __name__ == "__main__":
    main()
