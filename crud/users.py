import uuid
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession
from models.users import User, UserToken
from schemas.users import UserRequest, UserUpdateRequest
from utils import security



"""
疑惑: 为什么有时候提交数据需要await db.execute,有时候不需要就直接commit了?
    await db.execute(): 主动执行一条 SQL 语句（select、update、delete 等）
    直接改模型对象属性、db.add()：属于 ORM 跟踪，不需要 execute，最后 await db.commit() 就会自动生成 SQL
"""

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


# 验证用户是否存在，即用户名和密码是否正确
async def authenticate_user(db: AsyncSession, username: str, password: str):
    user = await get_user_by_username(db, username)
    if not user:
        return None
    if not security.verify_password(password, user.password):
        return None

    return user


# 根据 Token 查询用户：验证 Token → 查询用户
async def get_user_by_token(db: AsyncSession, token: str):
    query = select(UserToken).where(UserToken.token == token)
    result = await db.execute(query)
    db_token = result.scalar_one_or_none()

    # db_token.expires_at: 过期时间
    # datetime.now(): 当前时间
    if not db_token or db_token.expires_at < datetime.now():
        return None

    query = select(User).where(User.id == db_token.user_id)
    result = await db.execute(query)
    return result.scalar_one_or_none()


# 更新用户信息: update更新 → 检查是否命中 → 获取更新后的用户返回
async def update_user(db: AsyncSession, username: str, user_data: UserUpdateRequest):
    # update(User).where(User.username == username).values(字段=值, 字段=值)
    # user_data 是一个Pydantic类型，得到字典 → ** 解包
    # 没有设置值的不更新
    query = update(User).where(User.username == username).values(**user_data.model_dump(
        exclude_unset=True,
        exclude_none=True
    ))
    result = await db.execute(query)
    await db.commit()

    # 检查更新
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="用户不存在")

    # 获取一下更新后的用户
    updated_user = await get_user_by_username(db, username)
    return updated_user


# 修改密码: 验证旧密码 → 新密码加密 → 修改密码
async def change_password(db: AsyncSession, user: User, old_password: str, new_password: str):
    # 把用户传过来的 旧密码明文 和 数据库里存的加密后的密码 做比对
    # 如果比对失败，返回 False
    if not security.verify_password(old_password, user.password):
        return False  # 旧密码不正确

    hashed_new_pwd = security.get_hash_password(new_password)
    user.password = hashed_new_pwd
    # db.add(user):
    # 更新: 由SQLAlchemy真正接管这个 User 对象，确保可以 commit
    # 规避 session 过期或关闭导致的不能提交的问题
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return True