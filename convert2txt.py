import os
import win32com.client


def convert_doc_to_txt_win32(doc_path, txt_path):
    """
    在 Windows 上使用 Word COM 接口将 .doc 转换为 .txt。
    需要安装 Microsoft Office Word 和 pywin32 库。
    """
    if not os.path.exists(doc_path):
        print(f"错误: 输入文件 '{doc_path}' 不存在。")
        return False

    # 获取文件的绝对路径，COM接口有时对相对路径处理不佳
    doc_path_abs = os.path.abspath(doc_path)
    txt_path_abs = os.path.abspath(txt_path)

    word_app = None
    try:
        print("正在启动 Microsoft Word 应用程序...")
        # 创建一个Word应用程序对象
        word_app = win32com.client.Dispatch("Word.Application")
        # 在后台运行，不显示Word界面
        word_app.Visible = False

        print(f"正在打开文档: {doc_path}")
        doc = word_app.Documents.Open(doc_path_abs)

        # FileFormat=2 代表纯文本格式 (wdFormatText)
        # 更多格式常量可以查询MSDN文档
        print(f"正在另存为文本文件: {txt_path}")
        doc.SaveAs(txt_path_abs, FileFormat=2)

        doc.Close()
        print("转换成功！")
        return True

    except Exception as e:
        print(f"转换过程中发生错误: {e}")
        return False
    finally:
        # 确保无论成功还是失败，都关闭Word应用程序，避免进程残留
        if word_app:
            word_app.Quit()
            print("已关闭 Microsoft Word 应用程序。")


# --- 使用示例 ---
if __name__ == "__main__":
    # 确保在Windows系统上运行
    if os.name == 'nt':
        input_doc = "./data/龚自珍文选.doc"
        output_txt = "./data/龚自珍文选.txt"
        convert_doc_to_txt_win32(input_doc, output_txt)
    else:
        print("此方法仅适用于 Windows 系统。")
