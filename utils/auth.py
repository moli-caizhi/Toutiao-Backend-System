from fastapi import Header, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from crud import users


# 整合 根据 Token 查询用户，返回用户
# Header: 告诉 FastAPI：这个参数不是从请求体 / 查询参数来的，而是从 HTTP 请求头里读取
# ...: 表示这个参数为必填，请求头里不带这个字段时，FastAPI 直接报 422 错误
async def get_current_user(
        authorization: str = Header(..., alias="Authorization"),
        db: AsyncSession = Depends(get_db)
):
    # Header 取出请求头里整段字符串："Bearer xxxx..." --> xxxxx就是token
    # token = authorization.split(" ")[1] --> 切割，取索引为1的元素, 即 token
    token = authorization.replace("Bearer ", "") # --> 替换 "Bearer "为空字符串，即 token
    user = await users.get_user_by_token(db, token)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="无效的令牌或已经过期的令牌")

    return user