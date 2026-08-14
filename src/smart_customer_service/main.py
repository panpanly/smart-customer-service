from fastapi import FastAPI,HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from langchain_core.messages import HumanMessage
import uvicorn
from contextlib import asynccontextmanager
from src.smart_customer_service.agent import tools
from src.smart_customer_service.agent.graph import agent

# 定义生命周期函数
@asynccontextmanager
async def lifespan(app:FastAPI):
    # 初始化工具集
    print(f"服务启动，初始化项目")
    yield
    print(f"服务关闭，释放资源")



app = FastAPI(title="智能客服系统 API",lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins = ["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class ChatRequest(BaseModel):
    user_id:str
    message:str

class ChatResponse(BaseModel):
    response:str

@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    try:
        config = {"configurable":{"thread_id":request.user_id}}
        response = await agent.ainvoke(
            {"messages":[HumanMessage(content=request.message)]},
            config
        )
        last_message = response["messages"][-1]
        return {"response":last_message.content}
    except Exception as e:
        raise HTTPException(status_code=500,detail=str(e))

@app.get("/health")
async def health():
    return {"status":"ok"}

if __name__ == "__main__":
    uvicorn.run(app,host="0.0.0.0",port=8000)