from langchain_core.tools import tool
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv
from langgraph_cli.schemas import IndexConfig
from langgraph.store.memory import InMemoryStore
from langchain_community.embeddings import DashScopeEmbeddings
import os
from pathlib import Path
import asyncio

load_dotenv()

mcp_tools = []

store = InMemoryStore(index=IndexConfig(
    embed=DashScopeEmbeddings(model="text-embedding-v3",dashscope_api_key=os.getenv("DASHSCOPE_API_KEY")),
    dims=1024,
))

# 初始化知识库
knowledge_base = [
    {"id": "1", "content": "7天无理由退货政策..."},
    {"id": "2", "content": "产品保修期限说明..."},
]

for item in knowledge_base:
    store.put(("knowledge_base"), item["id"],item)

@tool(description="语义知识库检索")
def semantic_search(query:str):
    results = store.search(("knowledge_base"),query=query,limit=3)
    return '\n\n'.join([r.value["content"] for r in results])

# 知识库工具
@tool
def search_knowledge_base(query:str) ->str:
    """ 搜索产品知识库，回答用户咨询问题"""
    knowledge_base = {
        "退货政策": "7天无理由退货，需保持商品完好，运费由买家承担",
        "换货政策": "15天内可换货，需提供质检报告",
        "保修政策": "整机保修1年，配件保修3个月",
        "配送时间": "一线城市次日达，其他地区3-5天",
        "退款时间": "退款审核通过后3-7个工作日到账",
    }

    for key,value in knowledge_base:
        if query in key or key in query:
            return value
    return f"未找到{query}相关的信息，请转人工客服"

def get_mcp_tools():
    """获取MCP工具（同步包装）"""
    BASE_DIR = Path(__file__).parent.parent
    print("BASE_DIR = ", BASE_DIR)
    order_file_path = BASE_DIR  / "mcps" / "order_server.py"
    async def _get_tools():
        client = MultiServerMCPClient({
            "orders": {
                "transport": "stdio",
                "command": "python",
                "args": [str(order_file_path)]
            }
        })
        return await client.get_tools()

    try:
        return asyncio.run(_get_tools())
    except Exception as e:
        print(f"Failed to connect to MCP server: {e}")
        return []


mcp_tools = get_mcp_tools()