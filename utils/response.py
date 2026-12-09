from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder


def success_response(message: str = "success", data=None):
    content = {
        "code": 200,
        "message": message,
        "data": data
    }

    # 目标：把任何的 FastAPI、Pydantic、ORM 对象 都要正常响应 → code、message、data
    # jsonable_encoder 是 FastAPI 提供的 “可 JSON 化转换器”，
    # 作用是把各种 Python 对象转换成字典、列表、字符串、数字这类能被 json.dumps 直接序列化的基础类型
    # 例: 把 Pydantic 对象转换成字典; ORM 对象转换成字典; datetime 转换成 ISO 格式字符串 2026-12-09T20:01:14
    # JSONResponse 内部走的是标准 JSON 序列化，只认这些类型：dict、list、str、int、float、bool、None
    return JSONResponse(content=jsonable_encoder(content))