from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from crud import users
from schemas.users import UserRequest, UserAuthResponse, UserInfoResponse
from utils.response import success_response

router = APIRouter(prefix="/api/user", tags=["users"])


"""
token：是服务器发给客户端的一段字符串，用来在后续请求中证明 “你已经登录过了”
作用：解决 HTTP 是无状态的问题，在每次请求中 “自我证明身份”
流程: 登录或注册 → 后端生成Token → 后端返回Token → 前端保存Token → 每次请求时携带Token → 后端验证Token
Token 在请求中的位置：请求头
Authorization: Bearer < token >
- Authorization：专门用来放身份信息
- Bearer：表示 “持有者令牌”
- <token>：真正的身份凭证
"""
@router.post("/register")
async def register(user_data: UserRequest, db: AsyncSession = Depends(get_db)):  # 用户信息 和 db
    # 注册逻辑：验证用户是否存在 -> 创建用户 → 生成 Token  → 响应结果
    # 验证用户是否存在
    existing_user = await users.get_user_by_username(db, user_data.username)
    if existing_user:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="用户已存在")
    # 创建用户
    user = await users.create_user(db, user_data)
    # 生成 Token
    token = await users.create_token(db, user.id)
    # return {
    #   "code": 200,
    #   "message": "注册成功",
    #   "data": {
    #     "token": token,
    #     "userInfo": {
    #       "id": user.id,
    #       "username": user.username,
    #       "bio": user.bio,
    #       "avatar": user.avatar
    #     }
    #   }
    # }
    # 方式一：直接构造，需要把字段拆成关键字参数
    # UserInfoResponse(id=user.id, username=user.username, ...)  # 字段多了很麻烦

    # 方式二: model_validate，直接把整个对象/字典丢进去，会自动匹配字段
    # 不管数据是字典还是 ORM 对象，都用 model_validate，靠 from_attributes 决定能不能读属性。
    # 这也是为什么 UserInfoResponse 必须配 from_attributes=True，否则这里会报错
    response_data = UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
    return success_response(message="注册成功", data=response_data)