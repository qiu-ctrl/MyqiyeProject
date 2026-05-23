# 1. 导入 PythonREPLTool（来自 langchain_experimental）

from langchain_core.prompts import PromptTemplate
from langchain_experimental.tools.python.tool import PythonREPLTool
from langchain.agents import create_agent
from Agent.LMM import LMM_QWEN

# 3. 定义工具列表
tools = [PythonREPLTool()]
tool_names = ["PythonREPLTool"]

