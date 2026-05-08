from optimizer.SiliconFlowOptimizer import SiliconFlowOptimizer
from optimizer.GeminiOptimizer import GeminiOptimizer
from dotenv import load_dotenv
import os

# ================= 配置区 (超参数) =================
FILE_PATH = "./prompts/temple_10"
# 在这里填写你希望生成的 Markdown 文件路径
OUTPUT_FILE_PATH = "./output/optimized_prompt1.md"


# =================================================

def loadInput(filePath: str):
    with open(filePath, "r", encoding='utf-8') as f:
        return f.read()  # 修改为 read() 通常更适合作为提示词输入


def save_to_markdown(content: str, save_path: str):
    """将结果保存到指定的 Markdown 文件中"""
    # 自动创建不存在的文件夹
    dir_name = os.path.dirname(save_path)
    if dir_name and not os.path.exists(dir_name):
        os.makedirs(dir_name)
        print(f"📂 已创建目录: {dir_name}")

    with open(save_path, "w", encoding='utf-8') as f:
        f.write("# 优化后的优质提示词\n\n")
        f.write("--- \n\n")
        f.write(content)
        f.write("\n\n--- \n")
        f.write(f"> 生成时间: {os.popen('date').read().strip() if os.name != 'nt' else ''}")

    print(f"📝 结果已成功写入 Markdown 文件: {os.path.abspath(save_path)}")


def run():
    # 代理设置
    os.environ['http_proxy'] = 'http://127.0.0.1:7890'
    os.environ['https_proxy'] = 'http://127.0.0.1:7890'
    os.environ['all_proxy'] = 'http://127.0.0.1:7890'

    print("✅ 已强制 Python 走 Clash 代理端口 7890")
    load_dotenv()

    YOUR_KEY = os.getenv("GEMINI_KEY")

    if YOUR_KEY is None:
        print("❌ 错误：未能从 .env 文件中读取到 GEMINI_KEY！")
        return
    else:
        print(f"✅ 成功读取 Key: {YOUR_KEY[:8]}********")

    # 初始化优化器
    lab = GeminiOptimizer(YOUR_KEY)

    # 加载输入
    if not os.path.exists(FILE_PATH):
        print(f"❌ 错误：找不到输入文件 {FILE_PATH}")
        return

    user_input = loadInput(FILE_PATH)

    # 运行优化循环
    print("🚀 正在优化提示词，请稍候...")
    final_prompt = lab.optimize_loop(user_input)

    # 终端打印预览
    print("\n" + "=" * 60)
    print("【 最终生成的优质提示词 】\n")
    print(final_prompt)
    print("=" * 60)

    # 保存到指定的 Markdown 文件
    save_to_markdown(final_prompt, OUTPUT_FILE_PATH)


if __name__ == "__main__":
    run()