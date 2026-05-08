from google import genai
import json
import time
import os
from google.genai import types

class GeminiOptimizer:
    def __init__(self, api_key):
        # 1. 代理依然保留
        os.environ['http_proxy'] = 'http://127.0.0.1:7890'
        os.environ['https_proxy'] = 'http://127.0.0.1:7890'

        # 2. 初始化 Client：移除 http_options，让 SDK 自动处理版本
        self.client = genai.Client(api_key=api_key)

        # 3. 尝试使用具体版本号，这是解决 404 的最有效手段
        # 如果 gemini-1.5-flash 报错，就用 gemini-1.5-flash-latest
        # self.model_flash = "gemini-3-flash-preview"
        # self.model_flash = "gemini-2.5-pro"
        # self.model_pro = "gemini-robotics-er-1.5-preview"
        # self.model_pro = "gemini-2.5-pro"
        self.model_flash = "gemini-3.1-flash-lite-preview"

        # --- 调试代码：查看你的 Key 到底能用哪些模型 ---
        print("🔍 正在检查可用模型列表...")
        try:
            for m in self.client.models.list():
                # 打印前几个看看，确认你的环境下模型名字长什么样
                # if "1.5" in m.name:
                    print(f"   发现可用模型: {m.name}")
        except:
            pass

        self.prompt_templates = self._load_all_prompts()

    def _load_all_prompts(self):
        """保持原有的读取逻辑"""
        paths = {
            "optimizer": "systemPrompt/optimizer.md",
            "executor": "systemPrompt/executor.md",
            "critic": "systemPrompt/critic.md"
        }
        loaded = {}
        for key, path in paths.items():
            if not os.path.exists(path):
                raise FileNotFoundError(f"找不到文件: {path}")
            with open(path, "r", encoding="utf-8") as f:
                loaded[key] = f.read()
        return loaded

    def call_gemini_stream(self, label, system_prompt, user_prompt, use_pro=False, is_json=False):
        model_id = self.model_pro if use_pro else self.model_flash

        print(f"\n{'=' * 20} {label} 正在生成 {'=' * 20}")

        full_response = ""
        try:
            # 最新 SDK generate_content_stream 的正确姿势
            for chunk in self.client.models.generate_content_stream(
                    model=model_id,
                    contents=user_prompt,
                    config=types.GenerateContentConfig(
                        system_instruction=system_prompt,
                        temperature=0.7,
                        max_output_tokens=4000,
                        response_mime_type="application/json" if is_json else "text/plain"
                    )
            ):
                if chunk.text:
                    print(chunk.text, end="", flush=True)
                    full_response += chunk.text

            print(f"\n{'=' * 50}\n")
            return full_response

        except Exception as e:
            # 如果报错 404，尝试去掉模型名字里的 models/ 前缀（虽然 SDK 通常会自动处理）
            print(f"\n❌ {label} 出错: {e}")
            return "{}" if is_json else ""

    def optimize_loop(self, original_task, max_rounds=1):
        # ... 这里保持之前的 optimize_loop 逻辑即可 ...
        current_best_prompt = original_task
        feedback = "初始重构。"
        refined_prompt=""
        for i in range(max_rounds):
            print(f"\n💠 [ 迭代轮次 {i + 1} / {max_rounds} ]")

            refined_prompt = self.call_gemini_stream(
                "优化器 (Optimizer)",
                self.prompt_templates["optimizer"],
                f"任务: {original_task}\n反馈: {feedback}",
                use_pro=True
            )

            test_output = self.call_gemini_stream(
                "执行者 (Executor)",
                self.prompt_templates["executor"],
                refined_prompt,
                use_pro=False
            )

            evaluation_json = self.call_gemini_stream(
                "裁判 (Critic)",
                self.prompt_templates["critic"],
                f"需求: {original_task}\n测试结果: {test_output}",
                use_pro=True,
                is_json=True
            )

            try:
                eval_data = json.loads(evaluation_json)
                score = eval_data.get("score", 0)
                feedback = eval_data.get("suggestion", "继续。")
                print(f"📢 裁判打分: {score} | 建议: {feedback}")
                if score >= 90: break
            except:
                print("⚠️ JSON 解析失败")


            time.sleep(1)
        current_best_prompt = refined_prompt

        return current_best_prompt