import uuid
from datetime import datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from models.users import User, UserToken
from schemas.users import UserRequest
from utils import security


# 根据用户名查询数据库
async def get_user_by_username(db: AsyncSession, username: str):
    query = select(User).where(User.username == username)
    result = await db.execute(query)
    return result.scalar_one_or_none()


# 创建用户
async def create_user(db: AsyncSession, user_data: UserRequest):
    # 先密码加密处理 → add
    hashed_password = security.get_hash_password(user_data.password)
    # 实例化 User 对象，只填用户名和加密后的密码，其余字段由模型默认值补齐，此时还未入库
    user = User(username=user_data.username, password=hashed_password)
    db.add(user)
    await db.commit()
    await db.refresh(user)  # 从数据库读回最新的 user, 因为数据库更新了, 需要 refresh 刷新以获取最新数据
    return user


# 生成 Token
async def create_token(db: AsyncSession, user_id: int):
    # 生成 Token + 设置过期时间 → 查询数据库当前用户是否有 Token → 有：更新；没有：添加
    # uuid 模块: 生成 token
    token = str(uuid.uuid4())
    # timedelta: 设置过期时间
    # datetime.now(): 当前时间
    # timedelta(days=7, hours=2, minutes=30, seconds=10)
    # 设置过期时间为 7 天
    expires_at = datetime.now() + timedelta(days=7)
    query = select(UserToken).where(UserToken.user_id == user_id)
    result = await db.execute(query)
    user_token = result.scalar_one_or_none()

    if user_token:
        # 更新 Token
        user_token.token = token
        # 更新过期时间
        user_token.expires_at = expires_at
    else:
        # 添加新的 Token
        user_token = UserToken(user_id=user_id, token=token, expires_at=expires_at)
        db.add(user_token)
        await db.commit()

    # 返回 Token
    return token