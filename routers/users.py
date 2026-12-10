from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from starlette import status

from config.db_conf import get_db
from crud import users
from models.users import User
from schemas.users import UserRequest, UserAuthResponse, UserInfoResponse, UserUpdateRequest, UserChangePasswordRequest
from utils.response import success_response
from utils.auth import get_current_user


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


@router.post("/login")
async def login(user_data: UserRequest, db: AsyncSession = Depends(get_db)):
    # 登录逻辑：验证用户是否存在 --> 验证密码 --> 生成 Token --> 响应结果
    user = await users.authenticate_user(db, user_data.username, user_data.password)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")
    token = await users.create_token(db, user.id)

    response_data = UserAuthResponse(token=token, user_info=UserInfoResponse.model_validate(user))
    return success_response(message="登录成功啦", data=response_data)



# 查Token查用户 → 封装crud → 功能整合成一个工具函数 → 路由导入使用: 依赖注入
@router.get("/info")
async def get_user_info(user: User = Depends(get_current_user)):
    return success_response(message="获取用户信息成功", data=UserInfoResponse.model_validate(user))


# 修改用户信息：验证Token → 更新（用户输入数据 put 提交 → 请求体参数 → 定义Pydantic模型类） → 响应结果
# 参数：用户输入的 + 验证Token的 + db（调用更新的方法）
@router.put("/update")
async def update_user_info(user_data: UserUpdateRequest,  user: User = Depends(get_current_user),
                           db: AsyncSession = Depends(get_db)):
    user = await users.update_user(db, user.username, user_data)
    return success_response(message="更新用户信息成功", data=UserInfoResponse.model_validate(user))


# 修改密码：验证Token → 校验旧密码 → 更新密码 → 返回结果
@router.put("/password")
async def update_password(
        password_data: UserChangePasswordRequest,
        user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):
    res_change_pwd = await users.change_password(db, user, password_data.old_password, password_data.new_password)
    if not res_change_pwd:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="旧密码错误，修改密码失败")
    return success_response(message="修改密码成功")
