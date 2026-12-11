# FastAPI：应用类，全项目只实例化一次
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
# 导入的是模块 news.py，所以下面必须写 news.router，不能直接写 router
from routers import news, users, favorite, history
from utils.exception_handlers import register_exception_handlers

# 创建应用实例，所有路由最终都挂到它身上
app = FastAPI()

# 注册异常处理器
register_exception_handlers(app)


# 添加中间件 --> 解决跨域问题
app.add_middleware(
    CORSMiddleware,  # 添加的中间件
    allow_origins=["*"],     # 允许的源，开发阶段允许所有源，生产环境需要指定源
                             # 源 = 协议 + 域名 + 端口
                             # URL 就是完整的网络地址: URL = 协议 + 域名 + 端口 + 路径 + 查询参数 + 锚点
    allow_credentials=True,  # 允许携带cookie,
                             # cookie 是服务器存在浏览器里的一小段数据，浏览器会自动在之后每次请求同一网站时带上它
    allow_methods=["*"],     # 允许的请求方法
    allow_headers=["*"],     # 允许的请求头
)


# 根路由：直接挂在 app 上，访问路径就是 /
@app.get("/")
async def root():
    return {"Hello": "World"}

# include_router：批量注册，把 router 里的所有接口挂到 app
# news.router：传对象，不加括号 --> 挂载 news 路由器下的所有接口
app.include_router(news.router)
app.include_router(users.router)
app.include_router(favorite.router)
app.include_router(history.router)

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8000)

"""
前端 Vue: http://localhost:5173/
后端 FastAPI: http://127.0.0.1:8000/
跨域问题:
跨域资源共享（CORS）是一种浏览器安全机制，用于允许运行在一个源（Origin）的 Web 应用，通过浏览器向另一
个源的服务器发起跨域 HTTP 请求，并在服务器授权的前提下获取资源。
同源的三个条件：协议、域名、端口需要完全相同
解决办法:
1. 添加中间件：CORS --> FastAPI 内置了, 需要导入
2. 配置允许的源、方法、头
"""