# 文件名: build_db.py

import chromadb
from openai import OpenAI
import os
import time
import json

# --- 配置 ---
INPUT_JSONL_PATH = "./data/prepared_data.jsonl"  # 从上一个脚本生成的中间文件读取
CHROMA_PERSIST_DIR = "./gzz_knowledge_db_isolated"
COLLECTION_NAME = "gzz_chromadb"

API_KEY = os.getenv("SILICONFLOW_API_KEY",
                    "sk-****")
API_BASE = "https://api.siliconflow.cn/v1"

EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-8B"

client = OpenAI(api_key=API_KEY, base_url=API_BASE)


def main():
    """
    独立执行数据库构建工作：读取纯净的JSONL数据，嵌入并存入ChromaDB。
    """
    print("--- 开始执行数据库构建脚本 ---")

    # 1. 从JSONL文件读取数据
    if not os.path.exists(INPUT_JSONL_PATH):
        print(f"错误: 中间文件 '{INPUT_JSONL_PATH}' 未找到。请先运行 'prepare_data.py'。")
        return

    data_to_process = []
    try:
        with open(INPUT_JSONL_PATH, 'r', encoding='utf-8') as f:
            for line in f:
                data_to_process.append(json.loads(line.strip()))
        print(f"成功从 '{INPUT_JSONL_PATH}' 读取 {len(data_to_process)} 条记录。")
    except Exception as e:
        print(f"读取JSONL文件时出错: {e}")
        return

    # 2. 初始化ChromaDB
    print("正在初始化ChromaDB客户端...")
    db_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
    collection = db_client.get_or_create_collection(name=COLLECTION_NAME)

    # 3. 逐条处理并存入数据库
    total_items = len(data_to_process)
    print(f"准备【逐条】向数据库中添加 {total_items} 条数据...")

    for i, item in enumerate(data_to_process):
        print(f"\n--- 正在处理第 {i+1}/{total_items} 条数据 (ID: {item['id']}) ---")
        try:
            # 获取嵌入向量
            response = client.embeddings.create(
                input=[item['document']], model=EMBEDDING_MODEL)
            embedding_vector = response.data[0].embedding
            print("  - 获取嵌入向量成功。")

            # 存入数据库
            collection.upsert(
                ids=[item['id']],
                embeddings=[embedding_vector],
                documents=[item['document']],
                metadatas=[item['metadata']]
            )
            print("  - 成功存入数据库。")
        except Exception as e:
            print(f"!! 在处理第 {i+1} 条数据时发生错误: {e}")
            return
        time.sleep(0.5)

    print("\n🎉 向量数据库构建完成！")
    print(f"总共 {collection.count()} 条知识被存入数据库。")


if __name__ == "__main__":
    main()
