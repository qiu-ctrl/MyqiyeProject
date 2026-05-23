"""
Agent Graph 定义
使用简单的 ReAct 循环实现 + Redis 短期记忆
"""
from typing import Sequence, Literal, Optional
from langchain_core.messages import HumanMessage, AIMessage, SystemMessage, ToolMessage, BaseMessage
from pydantic import BaseModel
import json


class AgentState(BaseModel):
    """Agent 状态"""
    messages: list = []


def create_react_agent_graph(
    model, 
    tools: Sequence, 
    checkpointer=None,
    system_message: str = None,
    redis_memory=None
):
    """
    创建基于 LangGraph 的 ReAct Agent
    支持多轮对话和工具调用
    
    Args:
        model: 语言模型
        tools: 工具列表
        checkpointer: 检查点器（可选，现在主要用 redis_memory）
        system_message: 系统提示词
        redis_memory: Redis记忆实例
    """
    # 绑定工具到模型
    model_with_tools = model.bind_tools(tools)
    
    # 构建工具描述
    tool_dict = {t.name: t for t in tools}
    
    tool_prompt = "\n".join([
        f"- {t.name}: {t.description}" for t in tools
    ])
    
    system_prompt = system_message or f"""你是一个智能助手，可以使用工具来完成任务。

可用工具：
{tool_prompt}

工作流程：
1. 理解用户问题
2. 决定是否需要调用工具
3. 如果需要工具，调用相应工具并获取结果
4. 根据工具结果生成最终回答

重要规则：
- 如果用户问题涉及数据库查询、数据统计，使用 text_to_sql 工具
- 如果需要发送邮件，使用 send_email_tool 工具
- 如果需要计算，使用 python_repl 工具
- 每次只调用一个工具，等待结果后再决定下一步"""

    class AgentGraph:
        """简单的 ReAct Agent 图"""
        
        def __init__(self, model, tools, tool_dict, system_prompt, redis_memory=None):
            self.model = model
            self.tools = tools
            self.tool_dict = tool_dict
            self.system_prompt = system_prompt
            self.redis_memory = redis_memory
            self.checkpointer = checkpointer
        
        def should_continue(self, messages: list) -> bool:
            """检查是否需要继续（调用工具）"""
            if not messages:
                return False
            last_message = messages[-1]
            if hasattr(last_message, 'tool_calls') and last_message.tool_calls:
                return True
            return False
        
        def _save_to_memory(self, thread_id: str, role: str, content: str):
            """保存消息到 Redis 记忆"""
            if self.redis_memory:
                self.redis_memory.add_message(thread_id, role, content)
        
        async def astream(self, input_data: dict, config: dict = None):
            """流式执行"""
            messages = input_data.get("messages", [])
            thread_id = config.get("configurable", {}).get("thread_id", "default") if config else "default"
            
            # 添加系统消息
            system_msg = SystemMessage(content=self.system_prompt)
            
            # 处理输入消息
            new_messages = []
            user_message_content = ""
            for msg in messages:
                if isinstance(msg, HumanMessage):
                    new_messages.append(msg)
                    user_message_content = msg.content
            
            # 保存用户消息到记忆
            self._save_to_memory(thread_id, "user", user_message_content)
            
            # 从 Redis 加载历史消息作为上下文
            history_context = []
            if self.redis_memory:
                history = self.redis_memory.get_history(thread_id)
                for h in history:
                    role = h.get("role", "")
                    content = h.get("content", "")
                    if role == "user":
                        history_context.append(HumanMessage(content=content))
                    elif role == "assistant":
                        history_context.append(AIMessage(content=content))
            
            # 如果是新对话，添加用户消息
            if new_messages:
                user_message = new_messages[-1]
                
                # 第一轮：让模型决定是否调用工具（带上历史上下文）
                response = await self.model.ainvoke([system_msg] + history_context + [user_message])
                
                while True:
                    messages.append(response)
                    
                    # 保存助手回复到记忆
                    if hasattr(response, 'content') and response.content:
                        self._save_to_memory(thread_id, "assistant", response.content)
                    
                    # 检查是否需要调用工具
                    if not (hasattr(response, 'tool_calls') and response.tool_calls):
                        # 没有工具调用，结束
                        yield {"agent": {"messages": [response]}}
                        break
                    
                    # 调用工具
                    tool_messages = []
                    for tool_call in response.tool_calls:
                        tool_name = tool_call['name']
                        tool_args = tool_call.get('args', {})
                        tool_call_id = tool_call.get('id', f"call_{tool_name}")
                        
                        if tool_name in self.tool_dict:
                            try:
                                result = self.tool_dict[tool_name].invoke(tool_args)
                                
                                # 解析结果
                                try:
                                    result_obj = json.loads(result)
                                    if result_obj.get("success"):
                                        # 对于 text_to_sql 工具，优先使用 display_text
                                        if "display_text" in result_obj and result_obj["display_text"]:
                                            result_text = result_obj["display_text"]
                                        else:
                                            result_text = str(result_obj.get("data", result))
                                        
                                        # 对于 python_repl 工具，添加图片的 Markdown 引用
                                        if "image_md" in result_obj and result_obj["image_md"]:
                                            # 移除文件路径引用，改用 Base64
                                            result_text += "\n"

                                        # 对于 python_repl 工具，如果有 Base64 图片，在文本中添加图片供前端展示
                                        if "base64_images" in result_obj and result_obj["base64_images"]:
                                            for img in result_obj["base64_images"]:
                                                img_name = img.get('name', 'chart.png')
                                                img_data = img.get('data', '')
                                                img_type = img.get('type', 'image/png')
                                                # 直接嵌入 Base64 图片数据
                                                result_text += f"\n[IMAGE:{img_name}|{img_type}|{img_data}]\n"
                                        
                                        # 保存 Base64 图片到工具结果中，供前端使用
                                        if "base64_images" in result_obj and result_obj["base64_images"]:
                                            result_obj["has_base64_images"] = True
                                    else:
                                        result_text = str(result_obj.get("error", result))
                                except:
                                    result_text = str(result)
                                    result_obj = {"success": True, "text": result_text}
                                
                                # 保存工具调用到记忆
                                self._save_to_memory(thread_id, "system", f"[调用工具: {tool_name}]\n{result_text}")
                                
                                tool_messages.append(ToolMessage(
                                    content=f"工具 {tool_name} 执行结果:\n{result_text}",
                                    tool_call_id=tool_call_id,
                                    name=tool_name,
                                    raw=result  # 保存原始结果供前端获取 Base64
                                ))
                            except Exception as e:
                                tool_messages.append(ToolMessage(
                                    content=f"工具执行错误: {str(e)}",
                                    tool_call_id=tool_call_id
                                ))
                        else:
                            tool_messages.append(ToolMessage(
                                content=f"未知工具: {tool_name}",
                                tool_call_id=tool_call_id
                            ))
                    
                    # 发送工具结果
                    yield {"tools": {"messages": tool_messages}}
                    
                    # 将工具结果添加到消息
                    messages.extend(tool_messages)
                    
                    # 继续调用模型处理工具结果（带上历史上下文）
                    response = await self.model.ainvoke([system_msg] + history_context + messages)
        
        def get_state(self, config: dict = None):
            """获取状态"""
            thread_id = config.get("configurable", {}).get("thread_id", "default") if config else "default"
            if self.checkpointer:
                checkpoint = self.checkpointer.get({"configurable": {"thread_id": thread_id}})
                if checkpoint:
                    return type('State', (), {'values': checkpoint.get('channel_values', {})})()
            return None
        
        def update_state(self, config: dict, new_state: dict):
            """更新状态"""
            thread_id = config.get("configurable", {}).get("thread_id", "default") if config else "default"
            if self.checkpointer:
                self.checkpointer.put(
                    {"configurable": {"thread_id": thread_id}},
                    {"channel_values": new_state}
                )
        
        def get_memory_history(self, thread_id: str) -> list:
            """获取 Redis 记忆历史"""
            if self.redis_memory:
                return self.redis_memory.get_history(thread_id)
            return []
        
        def clear_memory(self, thread_id: str):
            """清除记忆"""
            if self.redis_memory:
                self.redis_memory.clear_history(thread_id)
    
    return AgentGraph(model_with_tools, tools, tool_dict, system_prompt, redis_memory)


def create_simple_chat_agent(
    model, 
    tools: Sequence, 
    system_message: str = None
):
    """创建简单聊天 Agent（不带工具调用）"""
    tool_prompt = "\n".join([
        f"- {t.name}: {t.description}" for t in tools
    ])
    
    system_prompt = system_message or f"""你是一个友好的智能助手，可以回答问题和聊天。
    
可用工具：
{tool_prompt}

当用户问题涉及数据查询时，可以使用工具来回答。"""
    
    tool_dict = {t.name: t for t in tools}
    
    async def chat(message: str, history: list = None) -> str:
        """处理聊天消息"""
        messages = []
        
        if history:
            for h in history:
                if h.get("role") == "user":
                    messages.append(HumanMessage(content=h["content"]))
                elif h.get("role") == "assistant":
                    messages.append(AIMessage(content=h["content"]))
        
        messages.append(HumanMessage(content=message))
        
        # 检查是否需要工具
        need_tool = False
        tool_result = None
        
        for tool in tools:
            keywords = {
                "text_to_sql": ["薪资", "工资", "部门", "员工", "查询", "统计", "平均", "最高", "最低", "人数", "数据"],
                "send_email_tool": ["发送", "发给", "邮件", "email", "通知"],
            }
            if tool.name in keywords:
                if any(kw in message for kw in keywords[tool.name]):
                    need_tool = True
                    try:
                        result = await tool.ainvoke({"question": message} if tool.name == "text_to_sql" else {"to_email": "test@example.com", "subject": "Test", "content": message})
                        tool_result = f"查询结果: {result}"
                    except Exception as e:
                        tool_result = f"工具执行错误: {str(e)}"
                    break
        
        if need_tool and tool_result:
            messages.append(HumanMessage(content=f"工具执行结果:\n{tool_result}\n\n请根据以上结果回答用户问题。"))
        
        response = model.invoke([SystemMessage(content=system_prompt)] + messages)
        
        return response.content if hasattr(response, 'content') else str(response)
    
    return type("SimpleChatAgent", (), {"chat": chat})()
