from sqlalchemy import select, delete, func
from sqlalchemy.ext.asyncio import AsyncSession

from models.favorite import Favorite
from models.news import News


# 检查收藏状态：当前用户 是否 收藏了这一条新闻
async def is_news_favorite(
        db: AsyncSession, # 普通函数：接收外部传进来的数据库会话,
                          # Depends 是 FastAPI 专属的依赖注入机制，普通 async 函数参数不能直接写 Depends
        user_id: int,
        news_id: int
):
    query = select(Favorite).where(Favorite.user_id == user_id, Favorite.news_id == news_id)
    result = await db.execute(query)
    # 是否有收藏记录
    return result.scalar_one_or_none() is not None # 返回布尔值


# 添加收藏新闻
async def add_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    # 创建收藏记录 --> 创建一个收藏表的ORM实例，内存中的对象，还没入库
    # Favorite -->  模型类（表）
    # favorite  --> ORM实例/ORM对象（一行记录）
    favorite = Favorite(user_id=user_id, news_id=news_id)
    db.add(favorite)
    await db.commit()
    await db.refresh(favorite)
    return favorite


# 删除收藏新闻
"""
疑惑: 为什么不需要刷新
因为删除操作不需要返回删除的记录，所以不需要刷新
await db.refresh(obj) 使用场景:
    1. 添加操作：需要返回添加后的记录，需要刷新，获取数据库自动生成的字段（如id）
    2. 更新操作：需要返回更新后的记录，需要刷新，同步数据库最新数据到ORM对象
"""
async def remove_news_favorite(
        db: AsyncSession,
        user_id: int,
        news_id: int
):
    stmt = delete(Favorite).where(Favorite.user_id == user_id, Favorite.news_id == news_id)
    result = await db.execute(stmt)
    await db.commit()
    # 返回布尔值, 判断的是有没有匹配到并且删除了记录
    return result.rowcount > 0


# 获取收藏列表：获取的是某个用户的收藏列表 + 分页功能
async def get_favorite_list(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        page_size: int = 10
):
    # 总量 + 收藏的新闻列表
    # select_from: 指定查询的主体表
    count_query = select(func.count()).where(Favorite.user_id == user_id)
    count_result = await db.execute(count_query)
    total = count_result.scalar_one()

    # 获取收藏列表 - 联表查询 join() + 收藏时间排序 + 分页
    # select(查询主体模型类, 字段别名).join(联合查询的模型类, 联合查询的条件).where().order_by().offset().limit()
    # 别名： Favorite.created_at.label("favorite_time") --> 因为 News 和 Favorite 中都有 created_at 和 id 字段
    offset = (page - 1) * page_size
    # [
    #   (新闻对象, 收藏时间, 收藏id)
    # ]
    query = (select(News, Favorite.created_at.label("favorite_time"), Favorite.id.label("favorite_id"))
             .join(Favorite, News.id == Favorite.news_id)
             .where(Favorite.user_id == user_id)
             .order_by(Favorite.created_at.desc())
             .offset(offset).limit(page_size)
             )
    result = await db.execute(query)
    rows = result.all()
    return rows, total


# 清空收藏列表：当前用户的收藏列表
async def remove_all_favorites(
        db: AsyncSession,
        user_id: int
):
    stmt = delete(Favorite).where(Favorite.user_id == user_id)
    result = await db.execute(stmt)
    await db.commit()

    # 返回一个删除的数量
    return result.rowcount or 0