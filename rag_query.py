import chromadb
from openai import OpenAI
import os
import time
import json

# --- 1. 配置区域 (与 build_db.py 保持一致) ---
# 数据库路径和集合名称
CHROMA_PERSIST_DIR = "./gzz_knowledge_db_isolated"
COLLECTION_NAME = "gzz_chromadb"

# API 配置
API_KEY = os.getenv("SILICONFLOW_API_KEY",
                    "sk-****")
API_BASE = "https://api.siliconflow.cn/v1"

# 模型名称
EMBEDDING_MODEL = "Qwen/Qwen3-Embedding-8B"
GENERATION_MODEL = "Qwen/Qwen3-30B-A3B-Instruct-2507"

# 初始化统一的API客户端
client = OpenAI(api_key=API_KEY, base_url=API_BASE)


def perform_rag(user_query: str):
    """
    执行完整的RAG流程：接收问题，从ChromaDB检索，然后调用LLM生成答案。
    修改为返回最终答案和上下文。
    """
    final_answer = ""
    context_display = "未能检索到任何相关信息。"

    # 1. 初始化ChromaDB客户端
    # print("正在连接到向量数据库...") # 前端运行时不需要打印这些
    try:
        db_client = chromadb.PersistentClient(path=CHROMA_PERSIST_DIR)
        collection = db_client.get_collection(name=COLLECTION_NAME)
        # print(f"成功连接到集合 '{COLLECTION_NAME}'，其中包含 {collection.count()} 条知识。")
    except Exception as e:
        # print(f"错误：无法连接到数据库或集合。请确保已成功运行 'build_db.py'。")
        # print(f"详细错误: {e}")
        return {"answer": "后端服务错误：无法连接到知识库。", "context": ""}

    # 2. 将用户问题向量化
    # print("\n--- 步骤 1: 正在将您的问题向量化 ---")
    try:
        response = client.embeddings.create(
            input=[user_query], model=EMBEDDING_MODEL)
        query_embedding = response.data[0].embedding
        # print("问题向量化成功。")
    except Exception as e:
        # print(f"!! 调用嵌入API时出错: {e}")
        return {"answer": "后端服务错误：嵌入模型调用失败。", "context": ""}

    # 3. 在数据库中进行相似性搜索
    # print("\n--- 步骤 2: 正在数据库中检索相关知识 ---")
    try:
        results = collection.query(
            query_embeddings=[query_embedding],
            n_results=3
        )
    except Exception as e:
        # print(f"!! 查询数据库时出错: {e}")
        return {"answer": "后端服务错误：知识库查询失败。", "context": ""}

    # 4. 构建上下文 (Context)
    retrieved_metadatas = results.get('metadatas', [[]])[0]

    if not retrieved_metadatas:
        # print("未能检索到任何相关信息。请尝试换一个问题。")
        context_str = "未能检索到任何相关信息。"  # 更新上下文变量
        # 即使没有检索到，也要尝试用LLM生成一个一般性回答（如果允许的话）
        # 或者在这里直接返回一个提示
        return {"answer": "未能检索到任何相关信息，请尝试换一个问题。", "context": context_str}

    context_parts = []
    for i, meta in enumerate(retrieved_metadatas):
        part = f"--- 相关知识点 {i+1} ---\n"
        part += f"原文: {meta.get('原文', 'N/A')}\n"
        part += f"注疏: {meta.get('注疏', 'N/A')}\n"
        part += f"核心问题: {meta.get('核心问题', 'N/A')}\n"
        context_parts.append(part)
    context_str = "\n".join(context_parts)
    context_display = context_str  # 供前端显示

    # 5. 构建RAG Prompt并调用LLM
    # print("\n--- 步骤 3: 正在结合上下文生成最终答案 ---")
    rag_prompt = f"""
请严格根据以下提供的上下文信息，简洁而准确地回答用户的问题。
请直接回答问题，不要自己编造信息，也不要提及“根据上下文”之类的词语。

--- 上下文 ---
{context_str}
--- 问题 ---
{user_query}

--- 回答 ---
"""

    try:
        response = client.chat.completions.create(
            model=GENERATION_MODEL,
            messages=[
                {"role": "system", "content": "你是一位博学的历史与文学专家，能够根据提供的材料回答问题。"},
                {"role": "user", "content": rag_prompt}
            ],
            temperature=0.2,
            max_tokens=500
        )
        final_answer = response.choices[0].message.content

        # print("\n" + "="*25 + " 最终答案 " + "="*25)
        # print(final_answer)
        # print("="*58)

    except Exception as e:
        # print(f"!! 调用生成式LLM时出错: {e}")
        final_answer = f"后端服务错误：LLM生成答案失败。详情：{e}"

    return {"answer": final_answer, "context": context_display}


# 保持原有的 __main__ 块用于本地测试
if __name__ == "__main__":
    question1 = "龚自珍对旧事物和开拓创新的看法是什么？"
    print(f"正在查询问题: “{question1}”")
    result = perform_rag(question1)
    print("\n" + "="*25 + " 最终答案 " + "="*25)
    print(result["answer"])
    print("="*58)
    print("\n" + "="*25 + " 检索上下文 " + "="*25)
    print(result["context"])
    print("="*58)

    print("\n\n" + "#"*60 + "\n\n")

    question2 = "士大夫的羞耻心为什么对国家很重要？"
    print(f"正在查询问题: “{question2}”")
    result = perform_rag(question2)
    print("\n" + "="*25 + " 最终答案 " + "="*25)
    print(result["answer"])
    print("="*58)
    print("\n" + "="*25 + " 检索上下文 " + "="*25)
    print(result["context"])
    print("="*58)

    print("\n\n" + "#"*60 + "\n\n")

    print("--- 进入交互式查询模式 (输入 '退出' 或 'exit' 来结束) ---")
    while True:
        try:
            user_input = input("请输入您的问题: ")
            if user_input.lower() in ['退出', 'exit']:
                print("感谢使用，再见！")
                break
            if user_input:
                result = perform_rag(user_input)
                print("\n" + "="*25 + " 最终答案 " + "="*25)
                print(result["answer"])
                print("="*58)
                print("\n" + "="*25 + " 检索上下文 " + "="*25)
                print(result["context"])
                print("="*58)
        except (KeyboardInterrupt, EOFError):
            print("\n感谢使用，再见！")
            break
