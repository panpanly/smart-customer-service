from langgraph.graph.state import StateGraph,START,END
from langgraph.checkpoint.memory import InMemorySaver
from langchain.chat_models import init_chat_model
from langchain_core.messages import SystemMessage,ToolMessage,HumanMessage

from src.smart_customer_service.agent import tools
from dotenv import load_dotenv
from src.smart_customer_service.agent.state import AgentState


load_dotenv()

local_tools = [tools.search_knowledge_base]
all_tools = local_tools + tools.mcp_tools
tools_by_name = {t.name:t for t in all_tools}


model = init_chat_model("deepseek-chat")
model_with_tools = model.bind_tools(all_tools)

# 系统提示词
SYSTEM_PROMPT = """你是一个智能客服助手。请根据用户意图选择合适的工具：
- 如果用户询问产品政策、使用方法等，使用 search_knowledge_base
- 如果用户查询订单，使用 get_order 或 list_orders（来自MCP服务）
- 如果用户要求退货或换货，先查询订单状态再给出建议
- 如果问题复杂无法处理，直接告知用户并建议转人工

请用友好、专业的语气回答。"""

# 大模型调用节点
async def llm_node(state:AgentState):
    messages = [SystemMessage(content=SYSTEM_PROMPT)] + state["messages"]
    response = model_with_tools.invoke(messages)
    return {"messages":[response]}

# 工具节点
async def tool_node(state:AgentState):
    last_message = state["messages"][-1]
    results = []
    if hasattr(last_message,"tool_calls") and last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            tool = tools_by_name.get(tool_call["name"])
            if tool:
                try:
                    result = await tool.ainvoke(tool_call["args"])
                    results.append(ToolMessage(content=str(result),tool_call_id=tool_call["id"]))
                except Exception as e:
                    results.append(ToolMessage(content=f"工具执行错误：{str(e)}",tool_call_id = tool_call["id"]))
            else:
                results.append(ToolMessage(content=f"工具{tool_call["name"]}不可用",tool_call_id=tool_call["id"]))
    return {"messages":results}

# 条件边
def should_continue(state:AgentState) ->str:
    last_message = state["messages"][-1]
    if hasattr(last_message,"tool_calls") and last_message.tool_calls:
        return 'tools'
    return END

# 人工客服节点
def human_review_node(state:AgentState):
    return {"messages":[HumanMessage(content=f"已转人工客服，请稍后...")]}

def check_escalation(state:AgentState):
    last_message = state["messages"][-1]
    if hasattr(last_message,"content") and '转人工' in last_message.content:
        return 'human_review'
    return should_continue(state)

# 创建Agent图
def create_agent():
    graph = StateGraph(AgentState)
    graph.add_node("llm",llm_node)
    graph.add_node("tools",tool_node)
    graph.add_node("human_review",human_review_node)
    graph.add_edge(START,'llm')
    graph.add_conditional_edges("llm",check_escalation)
    graph.add_edge("tools","llm")
    graph.add_edge("human_review",END)
    return graph.compile(checkpointer=InMemorySaver())

agent = create_agent()
