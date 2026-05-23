"""
Agent 服务 - 使用 Redis 短期记忆
支持 Text2SQL 和 PythonREPL 工具，以及邮件发送
"""
import asyncio
import os
import time
import json
from typing import Optional, AsyncIterator
from pydantic import BaseModel

from langchain_core.messages import AIMessage, ToolMessage, HumanMessage
from langchain_core.runnables import RunnableConfig

from app.services.agent.tools import get_all_tools
from app.services.agent.redis_memory import get_conversation_memory


def format_output(step_name: str, content: str, is_tool: bool = False) -> str:
    """格式化输出"""
    separator = "-" * 50
    if is_tool:
        return f"\n🔄 【工具调用】{step_name}\n{separator}\n{content.strip()}\n{separator}\n"
    else:
        return f"\n💭 【{step_name}】\n{separator}\n{content.strip()}\n{separator}\n"


class AgentMessage(BaseModel):
    """Agent 消息请求"""
    message: str
    thread_id: str = "default"
    user_id: Optional[str] = None


class AgentResponse(BaseModel):
    """Agent 响应"""
    message: str
    tool_calls: list
    thread_id: str


class AgentService:
    """Agent 服务类 - 使用 Redis 短期记忆"""
    
    def __init__(self):
        self.model = None
        self.agent_graph = None
        self.memory = None
        self.tools = []
        self._initialized = False
    
    async def initialize(self):
        """初始化 Agent"""
        if self._initialized:
            return
        
        from app.services import LLM_QWEN
        from app.services.agent.agent_graph import create_react_agent_graph
        
        print("🔄 正在加载 Agent...")
        
        # 初始化 Redis 记忆
        self.memory = get_conversation_memory()
        print("✅ Redis 记忆模块已加载")
        
        print("🔄 正在加载工具...")
        self.tools = get_all_tools()
        print(f"✅ 工具已加载: {len(self.tools)} 个")
        for tool in self.tools:
            print(f"   - {tool.name}")
        
        # 系统提示词
        system_message = """你是一个智能助手，可以帮助用户完成各种任务。

可用工具：
1. text_to_sql - 自然语言转 SQL 查询工具，可以查询数据库、统计数据
2. python_repl - Python 代码执行工具，可以进行计算和数据处理，支持图表生成（返回 Base64）
3. send_email_tool - 发送邮件工具，支持 base64_attachments 参数发送图表
4. search_contact - 搜索通讯录工具，可以通过姓名、备注、邮箱搜索联系人
5. get_all_contacts - 获取所有通讯录联系人

【工作流程 - 必须严格遵守】

第一步：查询数据
- 当用户询问数据时（如"各部门平均薪资"、"各部门员工数量"、"查询薪资"等）
- 【必须】先调用 text_to_sql 工具获取数据
- 【禁止】跳过查询直接回答或发送邮件

第二步：展示表格
- 将 text_to_sql 返回的 display_text 完整展示给用户
- 列出每个部门的具体数值

第三步：等待用户指示
- 【重要】不要自动生成图表！
- 用户会说"生成饼图"、"做成柱状图"、"分析一下"等时才生成图表
- 如果用户没有要求图表，只展示表格即可

第四步：生成图表（仅当用户要求时）
- 当用户明确要求生成图表时：
  1. 使用 python_repl 生成图表
  2. 图表会自动转为 Base64 格式返回
  3. 在回复中展示图片

第五步：发送邮件（仅当用户明确要求时）
- 【禁止】自动发送邮件，必须等用户明确说"发送"、"发给XX"等
- 当用户要求发送时：
  1. 搜索通讯录获取收件人邮箱
  2. 生成邮件正文（300字以上分析总结 + 表格）
  3. 先展示预览，确认后再发送

【邮件要求】
- 正文包含：背景、数据分析结论、问题建议、结论
- 如有图表，使用 base64_attachments 参数发送

【重要规则】
- 【绝对禁止】跳过查询直接回答
- 【绝对禁止】未询问就自动生成图表
- 【绝对禁止】未确认就自动发送邮件
- 所有操作都需要用户明确授权"""
        
        # 创建 Agent（使用 Redis 记忆）
        self.agent_graph = create_react_agent_graph(
            model=LLM_QWEN,
            tools=self.tools,
            checkpointer=None,
            system_message=system_message,
            redis_memory=self.memory
        )
        
        self._initialized = True
        print("✅ Agent 初始化完成")
    
    async def chat(self, message: str, thread_id: str = "default") -> AgentResponse:
        """聊天 - 支持记忆功能"""
        if not self._initialized:
            await self.initialize()
        
        tool_calls = []
        final_message = ""
        
        try:
            print(f"\n{'='*60}")
            print(f"[AgentService] 收到消息: {message}")
            print(f"[AgentService] Thread ID: {thread_id}")
            print(f"{'='*60}\n")
            
            # 使用 Agent 进行对话，自动管理记忆
            config = RunnableConfig(
                configurable={"thread_id": thread_id}
            )
            
            # 构建输入
            input_message = HumanMessage(content=message)
            
            # 流式调用 agent
            final_message_parts = []
            tool_call_count = 0
            
            async for event in self.agent_graph.astream(
                {"messages": [input_message]},
                config=config
            ):
                if isinstance(event, dict):
                    for node_name, node_output in event.items():
                        if node_name == "agent":
                            messages = node_output.get("messages", [])
                            for msg in messages:
                                if isinstance(msg, AIMessage):
                                    content = msg.content if hasattr(msg, 'content') else str(msg)
                                    if content:
                                        final_message_parts.append(content)
                        elif node_name == "tools":
                            messages = node_output.get("messages", [])
                            for msg in messages:
                                if isinstance(msg, ToolMessage):
                                    tool_call_count += 1
                                    tool_calls.append({
                                        "name": "tool_call",
                                        "content": msg.content[:100]  # 截断
                                    })
            
            final_message = "\n\n".join(final_message_parts)
            
            print(f"\n{'='*60}")
            print(f"[AgentService] 工具调用次数: {tool_call_count}")
            print(f"[AgentService] 回复: {final_message[:200]}...")
            print(f"{'='*60}\n")
            
        except Exception as e:
            final_message = f"处理出错: {str(e)}"
            import traceback
            traceback.print_exc()
        
        return AgentResponse(
            message=final_message,
            tool_calls=tool_calls,
            thread_id=thread_id
        )
    
    async def stream_chat(self, message: str, thread_id: str = "default") -> AsyncIterator[str]:
        """流式聊天"""
        if not self._initialized:
            await self.initialize()
        
        try:
            config = RunnableConfig(
                configurable={"thread_id": thread_id}
            )
            
            input_message = HumanMessage(content=message)
            
            async for event in self.agent_graph.astream(
                {"messages": [input_message]},
                config=config
            ):
                if isinstance(event, dict):
                    for node_name, node_output in event.items():
                        if node_name == "agent":
                            messages = node_output.get("messages", [])
                            for msg in messages:
                                if isinstance(msg, AIMessage):
                                    content = msg.content if hasattr(msg, 'content') else str(msg)
                                    if content:
                                        yield content
                        elif node_name == "tools":
                            messages = node_output.get("messages", [])
                            for msg in messages:
                                if isinstance(msg, ToolMessage):
                                    yield f"\n[工具执行]: {msg.content[:200]}...\n"
        
        except Exception as e:
            yield f"处理出错: {str(e)}"
    
    async def get_history(self, thread_id: str) -> list:
        """获取对话历史"""
        if not self._initialized:
            await self.initialize()
        
        try:
            return self.agent_graph.get_memory_history(thread_id)
        except Exception as e:
            print(f"获取历史失败: {e}")
            return []
    
    async def clear_history(self, thread_id: str):
        """清除对话历史"""
        if not self._initialized:
            await self.initialize()
        
        try:
            self.agent_graph.clear_memory(thread_id)
        except Exception as e:
            print(f"清除历史失败: {e}")


# 全局单例
_agent_service: Optional[AgentService] = None


async def get_agent_service() -> AgentService:
    """获取 Agent 服务实例"""
    global _agent_service
    if _agent_service is None:
        _agent_service = AgentService()
        await _agent_service.initialize()
    return _agent_service


def format_debug_output(step_name: str, content: str, is_tool_call: bool = False) -> None:
    """打印调试信息"""
    if is_tool_call:
        print(f'🔄 【工具调用】 {step_name}')
        print("-" * 50)
        print(content.strip())
        print("-" * 50)
    else:
        print(f"💭 【{step_name}】")
        print("-" * 50)
        print(content.strip())
        print("-" * 50)
