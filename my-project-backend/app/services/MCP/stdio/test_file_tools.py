from langchain_community.agent_toolkits import FileManagementToolkit
from langchain_community.tools import ShellTool

file_toolkit = FileManagementToolkit(root_dir=r"H:\AI 自动化工作流")
file_tools = file_toolkit.get_tools()
shell_tools = ShellTool()