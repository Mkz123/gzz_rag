# 文件名: prepare_data.py

import pandas as pd
import re
import json
import os

# --- 配置 ---
EXCEL_FILE_PATH = "./data/backend_knowledge.xlsx"
OUTPUT_JSONL_PATH = "./data/prepared_data.jsonl"  # JSON Lines 输出文件


def clean_text(value):
    """健壮的数据清洗函数。"""
    if pd.isna(value):
        return ""
    text = str(value)
    # 移除ASCII控制字符
    text = re.sub(r'[\x00-\x1f\x7f]', '', text)
    # 将多种空白符合并为单个空格
    return re.sub(r'\s+', ' ', text).strip()


def main():
    """
    独立执行数据准备工作：读取Excel，清洗，并保存为JSONL格式。
    """
    print("--- 开始执行数据准备脚本 ---")

    # 1. 检查并创建输出目录
    output_dir = os.path.dirname(OUTPUT_JSONL_PATH)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    # 2. 读取Excel文件
    try:
        df = pd.read_excel(EXCEL_FILE_PATH)
        print(f"成功从 '{EXCEL_FILE_PATH}' 读取 {len(df)} 条记录。")
    except Exception as e:
        print(f"读取Excel文件时出错: {e}")
        return

    # 3. 逐行处理并写入JSONL文件
    try:
        with open(OUTPUT_JSONL_PATH, 'w', encoding='utf-8') as f:
            print(f"正在清洗数据并写入到 '{OUTPUT_JSONL_PATH}'...")
            for index, row in df.iterrows():
                # 清洗并构建用于向量化的文档
                doc_text = (
                    f"原文：{clean_text(row.get('原文'))}\n"
                    f"核心问题：{clean_text(row.get('核心问题'))}\n"
                    f"注疏：{clean_text(row.get('注疏'))}\n"
                    f"翻译：{clean_text(row.get('译文'))}"
                )

                # 清洗元数据
                metadata = {}
                for key, value in row.to_dict().items():
                    if key == '编号':
                        metadata[key] = -1 if pd.isna(value) else int(value)
                    else:
                        metadata[key] = clean_text(value)

                # 构建最终的JSON对象
                item = {
                    "id": f"gzz_{index}",
                    "document": doc_text,
                    "metadata": metadata
                }

                # 将这个字典转换为JSON字符串并写入文件，每行一个
                f.write(json.dumps(item, ensure_ascii=False) + '\n')

        print(f"\n🎉 数据准备完成！共处理 {len(df)} 条记录。")
        print(f"中间文件已保存至: {OUTPUT_JSONL_PATH}")

    except Exception as e:
        print(f"处理并写入JSONL文件时出错: {e}")


if __name__ == "__main__":
    main()
