#-----------------------------模块化路由----------------------------
# 模块化路由就是把每个业务功能的接口拆分到独立文件里，再统一挂载到主应用中。

# APIRouter：路由器类，把一组相关接口打包，最后统一挂到 app 上, 让 app 知道这些接口存在
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from cache import news_cache
from config.db_conf import get_db
from crud import news
from crud import news_cache
"""
接口实现流程:
    1. 模块化路由 → API 接口规范文档
    2. 定义模型类 → 数据库表（数据库设计文档）
    3. 在 crud 文件夹里面创建文件，封装操作数据库的方法
    4. 在路由处理函数里面调用 crud 封装好的方法，响应结果
"""


# 创建路由器实例
# prefix：路由前缀(API 接口规范文档)
# tags：分组 标签
router = APIRouter(prefix="/api/news", tags=["news"])


# 注册 GET 接口 --> 获取新闻分类
# 语法: @路由实例.请求方式(路径)
# @router.get：装饰器，绑定 HTTP 方法
@router.get("/categories")
async def get_categories(skip: int = 0, limit: int = 100, db: AsyncSession = Depends(get_db)):
    # 先获取数据库里面新闻分类数据 → 先定义模型类 → 封装查询数据的方法
    categories = await news_cache.get_categories(db, skip, limit)
    return {
        "code": 200,
        "message": "Success",
        "data": categories
    }


"""
出现的问题: --> 查询参数没写对
我写成   alias="categoryID"    ← 结尾是 大写 ID
文档要求 alias="categoryId"    ← 结尾是 小写 Id
前端实际发送 categoryId=1
结果：后端找不到必填参数 → 422
"""

@router.get("/list")
async def get_news_list(
        category_id: int = Query(..., alias="categoryId"), # alias：别名
        page: int = 1,
        page_size: int = Query(10, alias="pageSize", le=100), # le=100 表示 page_size(每页) 最大值为 100
        db: AsyncSession = Depends(get_db)
):
    # 思路：处理分页规则 → 查询新闻列表 → 计算总量 → 计算是否还有更多
    offset = (page - 1) * page_size
    # 该分类下、第 page 页的那几条新闻的完整数据
    news_list = await news_cache.get_news_list(db, category_id, offset, page_size)
    # 这个查的是该分类下的新闻总条数
    total = await news.get_news_count(db, category_id)
    # (跳过的 + 当前列表里面的数量) < 总量 --> 剩余的新闻数量
    has_more = (offset + len(news_list)) < total
    return {
        "code": 200,
        "message": "获取新闻列表成功",
        "data": {
            "list": news_list,
            "total": total,
            "hasMore": has_more
        }
    }


@router.get("/detail")
async def get_news_detail(news_id: int = Query(..., alias="id"), db: AsyncSession = Depends(get_db)):
    # 获取新闻详情 + 浏览量+1 + 相关新闻
    news_detail = await news_cache.get_news_detail(db, news_id)
    if not news_detail: # 有值 → True → 加了 not 变 False → 不进 if → 正常返回数据
                        # 没值 → False → 加了 not 变 True → 进 if → 报 404
        raise HTTPException(status_code=404, detail="新闻不存在")

    views_res = await news.increase_new_views(db, news_detail.id)
    if not views_res:
        raise HTTPException(status_code=404, detail="新闻不存在")

    related_news = await news_cache.get_related_news(db, news_detail.id, news_detail.category_id)

    return {
        "code": 200,
        "message": "success",
        "data": {
            "id": news_detail.id,
            "title": news_detail.title,
            "content": news_detail.content,
            "image": news_detail.image,
            "author": news_detail.author,
            "publishTime": news_detail.publish_time,
            "categoryId": news_detail.category_id,
            "views": news_detail.views, # 浏览次数
            "relatedNews": related_news  # 相关新闻(同分类 id 的新闻)
        }
    }







