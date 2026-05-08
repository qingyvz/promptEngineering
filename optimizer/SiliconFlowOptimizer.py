import openai
import json
import os
import time
from dotenv import load_dotenv # 导入读取库




class SiliconFlowOptimizer:
    def __init__(self, api_key):
        # 初始化 SiliconFlow 客户端
        self.client = openai.OpenAI(
            api_key=api_key,
            base_url="https://api.siliconflow.cn/v1"
        )

        # 模型配置
        self.model_opt = "Qwen/Qwen2.5-7B-Instruct"  # 优化器使用强力模型
        self.model_exe = "Qwen/Qwen2.5-7B-Instruct"  # 执行者使用你物色的 Qwen3.5-4B
        self.model_cri = "Qwen/Qwen2.5-7B-Instruct"  # 裁判使用强力模型确保公正

        # 加载 Markdown 提示词
        self.prompt_templates = self._load_all_prompts()

    def _load_all_prompts(self):
        """读取 prompts 文件夹内的所有 .md 文件"""
        prompts = {}
        paths = {
            "optimizer": "systemPrompt/optimizer.md",
            "executor": "systemPrompt/executor.md",
            "critic": "systemPrompt/critic.md"
        }
        for key, path in paths.items():
            if not os.path.exists(path):
                # 如果文件不存在，创建默认目录和文件逻辑
                os.makedirs("prompts", exist_ok=True)
                raise FileNotFoundError(f"请在 prompts 文件夹下创建 {path}")
            with open(path, "r", encoding="utf-8") as f:
                prompts[key] = f.read()
        return prompts

    # def call_llm(self, model, system, user):
    #     print(f"   [调试] 正在请求模型: {model} ...")
    #     try:
    #         # 简化所有参数，只保留最基础的
    #         response = self.client.chat.completions.create(
    #             model=model,
    #             messages=[
    #                 {"role": "system", "content": system},
    #                 {"role": "user", "content": user}
    #             ],
    #             temperature=0.7,
    #             max_tokens=512,
    #             # 暂时注释掉思维链，看看速度
    #             # extra_body={"enable_thinking": True}
    #         )
    #         content = response.choices[0].message.content
    #         print(f"   [调试] 收到回执，长度: {len(content)}")
    #         return content
    #     except Exception as e:
    #         print(f"   [调试] API 报错: {e}")
    #         return str(e)
    #
    # def optimize_loop(self, original_task, max_rounds=1):
    #     print(f"🌟 原始任务: {original_task}")
    #
    #     # 1. 优化阶段
    #     print("\n--- [ 正在进行第 1 轮优化 ] ---")
    #     opt_sys = "你是一个助手，请重写这段文字，让它更像小红书风格。"
    #     refined_prompt = self.call_llm("Qwen/Qwen2.5-7B-Instruct", opt_sys, original_task)
    #
    #     print(f"\n结果: {refined_prompt}")
    #     return refined_prompt
    def call_llm(self, model, system, user, is_json=False, enable_thinking=False):
        """通用调用接口，适配 SiliconFlow 特有参数"""

        # 构造请求参数
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user}
            ],
            "temperature": 0.7,
            "stream": False
        }

        # 开启思维链 (SiliconFlow 文档要求放在 extra_body)
        # if enable_thinking:
        #     payload["extra_body"] = {
        #         "enable_thinking": True,
        #         "thinking_budget": 250
        #     }

        # 开启 JSON 强制格式
        if is_json:
            payload["response_format"] = {"type": "json_object"}

        try:
            response = self.client.chat.completions.create(**payload)
            return response.choices[0].message.content
        except Exception as e:
            return f"Error calling {model}: {str(e)}"

    def optimize_loop(self, original_task, max_rounds=3):
        print(f"🌟 原始任务: {original_task}")
        current_best_prompt = original_task
        feedback = "这是第一次迭代，请将其重构为专业的结构化 Prompt。"

        for i in range(max_rounds):
            print(f"\n--- [ 正在进行第 {i + 1} 轮优化 ] ---")

            # 1. 优化器工作 (开启思维链)
            opt_input = f"原始任务: {original_task}\n当前 Prompt: {current_best_prompt}\n改进建议: {feedback}"
            refined_prompt = self.call_llm(
                self.model_opt,
                self.prompt_templates["optimizer"],
                opt_input,
                enable_thinking=False
            )
            print(">> 优化器：新 Prompt 已生成 (已深度思考)")

            # 2. 执行者工作 (使用 Qwen/Qwen3.5-4B 测试)
            test_output = self.call_llm(
                self.model_exe,
                self.prompt_templates["executor"],
                refined_prompt,
                enable_thinking=False  # 这个 4B 模型也支持思考
            )
            print(">> 执行者：任务模拟运行完成")

            # 3. 裁判评价 (强制 JSON)
            critic_input = f"任务: {original_task}\n测试的 Prompt: {refined_prompt}\n生成的结果: {test_output}"
            evaluation_json = self.call_llm(
                self.model_cri,
                self.prompt_templates["critic"],
                critic_input,
                is_json=True
            )

            # 解析评分
            try:
                eval_data = json.loads(evaluation_json)
                score = eval_data.get("score", 0)
                feedback = eval_data.get("suggestion", "继续精简指令。")

                print(f">> 裁判打分: {score}/100")
                print(f">> 改进建议: {feedback}")

                if score >= 90:
                    print("\n✅ 达到预定质量标准！")
                    return refined_prompt
            except:
                print(">> 裁判输出解析失败，进入下一轮迭代")

            current_best_prompt = refined_prompt
            # 休息 1 秒防止请求过快
            time.sleep(1)

        print("\n⚠️ 已达到最大迭代次数。")
        return current_best_prompt