import os
import json
import re

# --- 1. 配置区域 ---
# 输入的TXT文件路径
INPUT_TXT_PATH = "./data/龚自珍文选.txt"
# 输出独立JSON文件的目录
OUTPUT_DIR = "./data/chunk"


def parse_text_block_by_lines(block_raw_content: str) -> dict:
    """
    解析单个文本块，依靠行内容和空行来区分题目、内容、分析和注释。
    不使用正则表达式来匹配内容部分。
    """
    parsed_data = {
        "title": "",
        "content": "",
        "analysis": "",
        "notes": []
    }

    lines = [line.strip() for line in block_raw_content.split('\n')]

    current_section = "title"  # 初始状态
    temp_content_buffer = []  # 用于暂存内容和分析部分
    temp_note_buffer = []  # 用于暂存注释文本，直到遇到下一个注释ID

    for i, line in enumerate(lines):
        if not line:  # 遇到空行
            if current_section == "content_or_analysis":
                # 空行可能意味着 content 和 analysis 的分隔，或者 analysis 结束
                # 我们先将 content_or_analysis 缓冲区的内容合并
                if not parsed_data["content"] and temp_content_buffer:
                    parsed_data["content"] = temp_content_buffer.pop(
                        0)  # 第一行作为content
                    if temp_content_buffer:
                        parsed_data["analysis"] = "\n".join(
                            temp_content_buffer)
                elif temp_content_buffer:  # 如果content已经有了，剩下的就是analysis
                    parsed_data["analysis"] = "\n".join(temp_content_buffer)
                temp_content_buffer = []  # 清空缓冲区
            elif current_section == "note_text" and temp_note_buffer:
                # 如果当前是注释文本，空行不改变状态，但如果注释文本已有多行，此处可以考虑合并
                # 为了简化，我们假设注释内容是连续的，空行也属于它
                pass  # 注释文本中允许空行，后续合并时处理
            continue

        # 判断行的类型
        if current_section == "title":
            parsed_data["title"] = line
            current_section = "content_or_analysis"  # 题目后通常是内容或分析
        elif line.startswith('[') and line[1].isdigit():  # 看起来像注释ID
            # 如果之前有暂存的注释文本，先保存起来
            if temp_note_buffer:
                last_note = parsed_data["notes"][-1]
                last_note["note_text"] = "\n".join(temp_note_buffer).strip()
                temp_note_buffer = []  # 清空缓冲区

            # 如果 content_or_analysis 还没有处理，这里是切换点
            if current_section == "content_or_analysis" and temp_content_buffer:
                if not parsed_data["content"]:
                    parsed_data["content"] = temp_content_buffer.pop(0)
                if temp_content_buffer:
                    parsed_data["analysis"] = "\n".join(temp_content_buffer)
                temp_content_buffer = []

            # 这是一个新的注释
            # 仍然使用一个简单的正则表达式来捕获 [数字] 部分和其后的文本
            import re
            note_id_match = re.match(r'^(\[\d+\])(.*)', line)
            if note_id_match:
                note_id = note_id_match.group(1).strip()
                note_text_initial = note_id_match.group(2).strip()
                parsed_data["notes"].append(
                    {"note_id": note_id, "note_text": ""})
                if note_text_initial:
                    temp_note_buffer.append(note_text_initial)  # 初始文本加入缓冲区
                current_section = "note_text"
            else:
                # 这是一个不符合预期的行，但它在注释区内，所以添加到当前注释
                if parsed_data["notes"]:
                    temp_note_buffer.append(line)
        elif current_section == "content_or_analysis":
            temp_content_buffer.append(line)
        elif current_section == "note_text":
            temp_note_buffer.append(line)

    # 循环结束后，处理剩余的缓冲区内容
    if current_section == "content_or_analysis" and temp_content_buffer:
        if not parsed_data["content"]:
            parsed_data["content"] = temp_content_buffer.pop(0)
        if temp_content_buffer:
            parsed_data["analysis"] = "\n".join(temp_content_buffer)
    elif current_section == "note_text" and temp_note_buffer and parsed_data["notes"]:
        last_note = parsed_data["notes"][-1]
        last_note["note_text"] = "\n".join(temp_note_buffer).strip()

    # 最后清理一下，确保空字符串的字段是空字符串
    parsed_data["content"] = parsed_data["content"].strip()
    parsed_data["analysis"] = parsed_data["analysis"].strip()

    return parsed_data


def split_text_by_blank_lines_and_parse(file_path: str) -> list:
    """
    通过查找连续的空行来分割整个文本文件为独立的块，然后逐行解析每个块。
    """
    print(f"正在读取文件: {file_path}")
    if not os.path.exists(file_path):
        print(f"错误：文件不存在 '{file_path}'")
        return []

    text_content = None
    encodings_to_try = ['utf-8', 'gbk', 'gb18030', 'latin-1']
    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as f:
                text_content = f.read()
            print(f"成功使用 '{encoding}' 编码读取文件。")
            break
        except UnicodeDecodeError:
            print(f"尝试使用 '{encoding}' 编码失败，将尝试下一种...")
            continue
        except Exception as e:
            print(f"读取文件时发生未知错误: {e}")
            return []

    if text_content is None:
        print(
            f"错误：尝试了 {encodings_to_try} 等多种编码后，仍无法正确读取文件。请检查文件是否损坏或使用了更特殊的编码。")
        return []

    raw_blocks = []
    current_block_lines = []

    # 将整个文本内容按行分割
    all_lines = text_content.split('\n')

    for line in all_lines:
        if line.strip() == "":  # 遇到空行
            if current_block_lines:  # 如果当前块有内容，则表示一个块结束
                raw_blocks.append("\n".join(current_block_lines))
                current_block_lines = []  # 重置当前块
        else:
            current_block_lines.append(line)

    # 处理文件末尾可能存在的最后一个块
    if current_block_lines:
        raw_blocks.append("\n".join(current_block_lines))

    if not raw_blocks:
        print("错误：未找到任何文本块，文件可能为空或只包含空行。")
        return []

    print(f"通过空行分割，定位到 {len(raw_blocks)} 个文本块，准备逐行解析...")

    parsed_chunks = []

    for i, block_raw_content in enumerate(raw_blocks):
        # 使用逐行解析函数
        parsed_chunk = parse_text_block_by_lines(block_raw_content)
        # 只有成功解析出标题的块才添加。如果文件开头有非标题内容，会被忽略。
        if parsed_chunk["title"]:
            parsed_chunks.append(parsed_chunk)
        else:
            print(
                f"警告: 块 {i+1} 未能解析出标题，已跳过。内容开头为: '{block_raw_content[:50]}...'")

    print(f"分割并解析完成！成功提取出 {len(parsed_chunks)} 个有效文本块。")
    return parsed_chunks


def main():
    """主执行函数：分割文本并保存为独立JSON文件"""
    parsed_data_list = split_text_by_blank_lines_and_parse(INPUT_TXT_PATH)

    if parsed_data_list:
        print(f"\n准备将JSON文件保存到目录: {OUTPUT_DIR}")
        os.makedirs(OUTPUT_DIR, exist_ok=True)

        for i, data in enumerate(parsed_data_list):
            file_name_prefix = data.get("title", f"untitled_{i+1}")
            file_name_prefix = re.sub(
                r'[\\/:*?"<>|]', '', file_name_prefix)  # 仍需正则清理文件名
            output_file_path = os.path.join(
                OUTPUT_DIR, f"{file_name_prefix}.json")

            counter = 1
            while os.path.exists(output_file_path):
                output_file_path = os.path.join(
                    OUTPUT_DIR, f"{file_name_prefix}_{counter}.json")
                counter += 1

            try:
                with open(output_file_path, 'w', encoding='utf-8') as f:
                    json.dump(data, f, ensure_ascii=False, indent=4)
                print(f"-> 已保存: {output_file_path}")
            except Exception as e:
                print(f"错误：保存文件 {output_file_path} 时失败: {e}")

        print("\n🎉 分块处理并保存JSON文件完成！")


if __name__ == "__main__":
    main()
