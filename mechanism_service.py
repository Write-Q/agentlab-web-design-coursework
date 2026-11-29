"""一次模型调用生成完整教学流程；其中澄清、用户补充和业务动作均可模拟。"""
import json
import time
from api_client import ProviderError

CONCEPTS = {"model-guide", "context-guide", "rag-guide", "tool-guide", "paradigm-guide",
            "collaboration-guide", "interaction-guide", "evaluation-guide", "evolution-guide", "workflow-guide"}
PHASES = {"understand", "clarify", "user_reply", "context", "memory", "plan", "think", "tool_call",
          "rag", "tool_result", "reflect", "collaborate", "verify", "improve", "answer"}
# 课设的覆盖清单；每项必须有说明，不把所有研究机制说成每次任务必需。
MECHANISMS = {
    "clarification": ("需求理解与澄清", "context-guide"),
    "model_context": ("模型、提示与上下文", "model-guide"),
    "memory": ("记忆的读取与保存", "context-guide"),
    "rag": ("RAG 与知识库检索", "rag-guide"),
    "tools": ("工具调用、Skills 与协议", "tool-guide"),
    "planning": ("规划与任务分解", "paradigm-guide"),
    "reflection": ("反馈与反思修正", "paradigm-guide"),
    "collaboration": ("多智能体协作", "collaboration-guide"),
    "interaction": ("交互与观察、动作空间", "interaction-guide"),
    "runtime": ("Harness 与运行边界", "evaluation-guide"),
    "evaluation": ("评估、核验与停止", "evaluation-guide"),
    "evolution": ("持续改进与模型训练", "evolution-guide")
}
PROMPT = """为网页设计课设生成一条具体、清楚、完整的 Agent 教学演示时间线。
用户只说日常需求。只有本次大模型生成真实发生；工具、检索、记忆、角色活动和补充对话均为模拟，不执行业务。

完成一整轮：
1. 保留用户明确给出的对象、数字、时间和偏好。信息不足时自行模拟澄清，不停下来等待真实用户。
2. 需要澄清时先给phase=clarify的模拟问题，紧接phase=user_reply的“假设用户回复”，随后继续处理。假设回复必须列入case.assumptions，不能覆盖用户已有条件，也不能作为用户真实偏好或事实。
3. 用8到14个简短步骤说明理解、组织上下文、计划、行动判断、请求、返回、反馈调整、核验与结果。根据需求展示记忆、RAG、协作等相关机制。一次调用就给出完整演示。
4. “思考”是面向读者的一句行动摘要，不是长思维链或完整内部推理。
5. 工具请求用tool_call单独成步，tool_name非空，并写具体参数。随后用同名tool_result返回，不合并请求和结果。RAG也可由内置检索模块完成：此时rag项tool_name为空；若作为工具调用则rag返回同名工具。
6. rag仅表示从示例知识库检索，给出检索词和带名称的模拟片段；网页搜索不能冒称RAG。RAG结果用rag项返回即可，不再重复tool_result。
7. 返回后展示反馈怎样进入上下文、改变下一步。任务分解不等于把“第1天、第2天”写成Agent动作。
8. 最后一项必须answer，output给出覆盖整个需求的具体模拟产物，不只写最后一个子任务。

全体系对照：
coverage必须恰好包含以下12个id，各一次：clarification,model_context,memory,rag,tools,planning,reflection,collaboration,interaction,runtime,evaluation,evolution。
每项说明本例怎样体现，或为什么不需要/属于扩展。status只能是demonstrated、not_needed、extension。
demonstrated必须列出对应步骤编号step_numbers（从1开始）；其他状态编号用空数组。
不要为了填满清单强塞不适用技术。上下文不等于长期记忆；普通函数调用不等于MCP；角色模拟不等于启动多个模型；模型训练不是每轮推理都发生的动作。
涉及训练时说明SFT/RL或系统改进的位置与作用，不宣称本轮真的训练模型。MCP/Skills/A2A、多模态等可作为相关模块的扩展说明。

模拟事实与表达：
假设城市、价格、资料、记忆与用户回复必须标清为演示假设。数据前后一致，不编造真实引用或网址。
每项explanation一句话，input/output给具体内容；避免重复免责声明和空话。历史中的演示假设不能当成真实用户资料。

只返回JSON：
{"title":"案例名称","overview":"一句概括",
"case":{"request_summary":"需求","constraints":["用户给定条件"],"assumptions":["演示假设，包括模拟用户补充"]},
"steps":[{"phase":"understand","title":"具体动作","explanation":"一句理由，30字以内","input":"具体输入，60字以内","output":"本步模拟产出，90字以内；最后答案可250字","tool_name":"非工具步骤为空","concept":"知识主题ID"}],
"coverage":[{"id":"clarification","status":"demonstrated","note":"本例的作用与边界，50字以内","step_numbers":[1]}]}。
phase只可为understand,clarify,user_reply,context,memory,plan,think,tool_call,rag,tool_result,reflect,collaborate,verify,improve,answer。
concept只可为model-guide,context-guide,rag-guide,tool-guide,paradigm-guide,collaboration-guide,interaction-guide,evaluation-guide,evolution-guide,workflow-guide。
不要代码围栏。
"""


def generate_mechanism_demo(goal, client, history=None):
    if not isinstance(goal, str) or not goal.strip() or len(goal) > 1500:
        raise ValueError("请填写不超过1500字的演示需求。")
    history = [] if history is None else history
    if not isinstance(history, list) or len(history) > 6:
        raise ValueError("本页会话过长，请新开一个话题。")
    for item in history:
        if (not isinstance(item, dict) or item.get("role") not in ("user", "assistant")
                or not isinstance(item.get("content"), str) or not item["content"].strip() or len(item["content"]) > 1500):
            raise ValueError("会话内容无效。")
    started = time.monotonic()
    messages = [{"role": "system", "content": PROMPT}] + [
        {"role": item["role"], "content": item["content"]} for item in history]
    messages.append({"role": "user", "content": goal.strip()})
    message = client.complete(messages, 60)
    try:
        data = json.loads(message.get("content") or "")
        if not isinstance(data, dict):
            raise ValueError()
        for key in ("title", "overview"):
            if not isinstance(data.get(key), str) or not data[key].strip() or len(data[key]) > 300:
                raise ValueError()
        if not isinstance(data.get("steps"), list) or not 4 <= len(data["steps"]) <= 24:
            raise ValueError()
        case = data.get("case")
        if not isinstance(case, dict) or not isinstance(case.get("request_summary"), str) or not case["request_summary"].strip() or len(case["request_summary"]) > 800:
            raise ValueError()
        for key in ("constraints", "assumptions"):
            if (not isinstance(case.get(key), list) or len(case[key]) > 12
                    or any(not isinstance(item, str) or not item.strip() or len(item) > 200 for item in case[key])):
                raise ValueError()
        steps, pending_tools = [], []
        for index, step in enumerate(data["steps"]):
            if not isinstance(step, dict) or step.get("concept") not in CONCEPTS or step.get("phase") not in PHASES:
                raise ValueError()
            phase = step["phase"]
            if phase == "clarify" and (index + 1 >= len(data["steps"]) or data["steps"][index + 1].get("phase") != "user_reply"):
                raise ValueError()
            if phase == "user_reply" and (index == 0 or data["steps"][index - 1].get("phase") != "clarify"):
                raise ValueError()
            tool = step.get("tool_name", "")
            if not isinstance(tool, str) or len(tool) > 100:
                raise ValueError()
            if phase == "tool_call":
                if not tool.strip(): raise ValueError()
                pending_tools.append(tool)
            elif phase == "tool_result" or (phase == "rag" and tool):
                if not tool or tool not in pending_tools: raise ValueError()
                pending_tools.remove(tool)
            for key in ("title", "explanation", "input", "output"):
                if not isinstance(step.get(key), str) or not step[key].strip() or len(step[key]) > 800:
                    raise ValueError()
            steps.append({key: step[key] for key in ("title", "explanation", "input", "output", "concept", "phase")})
            steps[-1]["tool_name"] = tool
        if pending_tools or steps[-1]["phase"] != "answer": raise ValueError()
        if any(step["phase"] == "user_reply" for step in steps) and not case["assumptions"]: raise ValueError()
        rows = data.get("coverage")
        if not isinstance(rows, list) or len(rows) != len(MECHANISMS): raise ValueError()
        coverage = {}
        for row in rows:
            if not isinstance(row, dict) or row.get("id") not in MECHANISMS or row["id"] in coverage: raise ValueError()
            if row.get("status") not in ("demonstrated", "not_needed", "extension"): raise ValueError()
            if not isinstance(row.get("note"), str) or not row["note"].strip() or len(row["note"]) > 200: raise ValueError()
            refs = row.get("step_numbers")
            if (not isinstance(refs, list) or len(refs) > len(steps)
                    or any(type(n) is not int or not 1 <= n <= len(steps) for n in refs)): raise ValueError()
            if (row["status"] == "demonstrated") != bool(refs): raise ValueError()
            title, concept = MECHANISMS[row["id"]]
            coverage[row["id"]] = {"id": row["id"], "title": title, "concept": concept,
                                    "status": row["status"], "note": row["note"], "step_numbers": refs}
        if set(coverage) != set(MECHANISMS): raise ValueError()
    except (ValueError, TypeError, AttributeError):
        raise ProviderError("模型返回的流程或体系对照不完整，请重试；未作为完整演示显示。") from None
    return {"mode": "model_generated_simulation", "title": data["title"], "overview": data["overview"],
            "original_request": goal.strip(), "needs_clarification": False, "clarification_question": "",
            "clarification_simulated": any(step["phase"] == "user_reply" for step in steps),
            "case": {"request_summary": case["request_summary"], "constraints": case["constraints"],
                     "assumptions": case["assumptions"], "outcome": steps[-1]["output"]},
            "steps": steps, "coverage": [coverage[key] for key in MECHANISMS],
            "model_calls": 1, "real_tool_calls": 0, "elapsed_ms": round((time.monotonic() - started) * 1000)}
